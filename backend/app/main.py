from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from .database import engine, Base, get_db
from . import crud, schemas, models
from .utils import storage
from rq import Queue
from redis import Redis
from .config import settings
import os
from . import tasks
from pathlib import Path
import traceback


# Create DB tables for development (use migrations for production)
Base.metadata.create_all(bind=engine)

app = FastAPI(title='Cold Email Resume App')

# Setup Redis queue (optional for development)
try:
    redis_conn = Redis.from_url(settings.redis_url)
    queue = Queue(connection=redis_conn)
    REDIS_AVAILABLE = True
except Exception as e:
    print(f"Redis not available: {e}. Running in synchronous mode only.")
    redis_conn = None
    queue = None
    REDIS_AVAILABLE = False


@app.post('/upload_resume', response_model=schemas.UploadResponse)
async def upload_resume(file: UploadFile = File(...)):
    # Accept only certain content types, but allow docx/pdf for now
    path = await storage.save_resume_file(file)
    return {'original_path': path}


@app.post('/recipients', response_model=schemas.RecipientOut)
def add_recipient(recipient: schemas.RecipientCreate, db: Session = Depends(get_db)):
    exist = crud.get_recipient_by_email(db, recipient.email)
    if exist:
        raise HTTPException(status_code=400, detail='recipient already exists')
    r = crud.create_recipient(db, recipient)
    return r


@app.post('/send_now')
def send_now(data: schemas.SendNow, db: Session = Depends(get_db)):
    email = data.email
    # If SendNow still contains resume_path/subject keep behaviour; prefer server-side resume management
    resume_path = getattr(data, 'resume_path', None)
    subject = getattr(data, 'subject', None)
    rec = crud.get_recipient_by_email(db, email)
    if not rec:
        raise HTTPException(status_code=404, detail='recipient not found')
    if not crud.should_send(db, email):
        return {'ok': False, 'reason': 'should not send'}
    try:
        task_result = tasks.tailor_resume_and_create_send(
            email=email,
            resume_path=resume_path,
            subject=subject,
            company_name=getattr(data, 'company_name', None),
            job_title=getattr(data, 'job_title', None),
            job_requirements=getattr(data, 'job_requirements', None),
            sender_name=getattr(data, 'sender_name', None),
            sender_email=getattr(data, 'sender_email', None),
            raw_text=getattr(data, 'raw_text', None),
        )
        return {"status": "ok", "detail": "task executed synchronously", "result": task_result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/send_bulk')
def send_bulk(data: schemas.BulkSend, db: Session = Depends(get_db)):
    # Basic validation
    email_jobs = getattr(data, "email_jobs", None)
    if not email_jobs or not isinstance(email_jobs, (list, tuple)):
        raise HTTPException(status_code=400, detail="`email_jobs` must be a non-empty list")

    # We no longer require a client-side resume_path or subject from the UI. Use server resumes or raw_text.
    resume_id = getattr(data, "resume_id", None)
    resume_path = getattr(data, "resume_path", None)
    raw_text = getattr(data, "raw_text", None)
    if resume_id and not raw_text and not resume_path:
        resume = crud.get_resume(db, resume_id)
        if resume:
            raw_text = resume.raw_text

    sender_name = getattr(data, "sender_name", None)
    sender_email = getattr(data, "sender_email", None)

    results = []

    for email_job in email_jobs:
        email = email_job.email
        company_name = email_job.company_name
        job_title = email_job.job_title
        job_requirements = email_job.job_requirements

        # basic email sanity check
        if not isinstance(email, str) or '@' not in email:
            results.append({"email": email, "status": "failed", "reason": "invalid email"})
            continue

        try:
            rec = crud.get_recipient_by_email(db, email)
        except Exception as e:
            tb = traceback.format_exc()
            print(f"DB lookup error for {email}:\n{tb}")
            results.append({"email": email, "status": "failed", "reason": "db lookup error", "traceback": tb})
            continue

        # create recipient if missing
        if not rec:
            parts = email.split('@')
            domain = parts[1] if len(parts) > 1 else ""
            company_website = f"https://{domain}" if domain else ""
            new_recipient = schemas.RecipientCreate(
                email=email, name="", company=company_name or "", job_title=job_title or "", company_website=company_website
            )
            try:
                rec = crud.create_recipient(db, new_recipient)
            except Exception as e:
                tb = traceback.format_exc()
                print(f"DB create error for {email}:\n{tb}")
                results.append({"email": email, "status": "failed", "reason": "db create error", "traceback": tb})
                continue

        # check send policy
        try:
            if not crud.should_send(db, email):
                results.append({"email": email, "status": "skipped", "reason": "should not send"})
                continue
        except Exception as e:
            tb = traceback.format_exc()
            print(f"should_send error for {email}:\n{tb}")
            results.append({"email": email, "status": "failed", "reason": "should_send error", "traceback": tb})
            continue

        # execute the tailoring/sending task synchronously (dev)
        try:
            task_result = tasks.tailor_resume_and_create_send(
                email=email,
                resume_path="backend/app/static_storage/dummy_resume.txt",  # use resume_path if provided
                subject=None,  # subject will be generated by the LLM
                company_name=company_name,
                job_title=job_title,
                job_requirements=job_requirements,
                sender_name=sender_name,
                sender_email=sender_email,
                raw_text=raw_text,
                db_config=getattr(data, 'db_config', None),
            )
            results.append({"email": email, "status": "ok", "result": task_result})
        except Exception as e:
            tb = traceback.format_exc()
            print(f"task error for {email}:\n{tb}")
            results.append({"email": email, "status": "failed", "reason": "task error", "traceback": tb})
            continue

    return {"status": "bulk send completed", "results": results}


@app.get('/ui')
def ui():
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Cold Email Resume Sender</title>
        <style>
            .email-job { border: 1px solid #ccc; padding: 10px; margin: 10px 0; }
            .email-job input, .email-job textarea { width: 100%; padding: 5px; margin: 5px 0; }
            button { padding: 10px; margin: 5px; }
        </style>
    </head>
    <body>
        <h1>Send Tailored Resume</h1>
        <div id="emailJobsContainer">
            <div class="email-job">
                <label>Email:</label><br>
                <input type="email" class="email" placeholder="email@example.com"><br>
                <label>Company Name:</label><br>
                <input type="text" class="company_name" placeholder="Company Name"><br>
                <label>Job Title:</label><br>
                <input type="text" class="job_title" placeholder="Job Title"><br>
                <label>Job Requirements:</label><br>
                <textarea class="job_requirements" rows="3" placeholder="Paste job description or requirements"></textarea><br>
                <button type="button" class="remove-job">Remove</button>
            </div>
        </div>
        <button type="button" id="addJob">Add Another Job</button><br><br>

        <label for="resume_id">Resume ID (optional):</label><br>
        <input type="text" id="resume_id" placeholder="resume id (leave empty to use default)" style="width: 100%; padding: 8px;"><br><br>

        <label for="sender_name">Your display name (optional):</label><br>
        <input type="text" id="sender_name" placeholder="Your name" style="width: 100%; padding: 8px;"><br><br>

        <label for="sender_email">Sender email (optional):</label><br>
        <input type="text" id="sender_email" placeholder="you@example.com" style="width: 100%; padding: 8px;"><br><br>

        <button type="button" id="sendButton">Tailor & Send</button>
        <div id="response"></div>
        <script>
            let jobCount = 1;

            document.getElementById('addJob').addEventListener('click', function() {
                jobCount++;
                const container = document.getElementById('emailJobsContainer');
                const newJob = document.createElement('div');
                newJob.className = 'email-job';
                newJob.innerHTML = `
                    <label>Email:</label><br>
                    <input type="email" class="email" placeholder="email@example.com"><br>
                    <label>Company Name:</label><br>
                    <input type="text" class="company_name" placeholder="Company Name"><br>
                    <label>Job Title:</label><br>
                    <input type="text" class="job_title" placeholder="Job Title"><br>
                    <label>Job Requirements:</label><br>
                    <textarea class="job_requirements" rows="3" placeholder="Paste job description or requirements"></textarea><br>
                    <button type="button" class="remove-job">Remove</button>
                `;
                container.appendChild(newJob);
            });

            document.addEventListener('click', function(e) {
                if (e.target.classList.contains('remove-job')) {
                    if (document.querySelectorAll('.email-job').length > 1) {
                        e.target.parentElement.remove();
                        jobCount--;
                    } else {
                        alert('At least one job entry is required.');
                    }
                }
            });

            document.getElementById('sendButton').addEventListener('click', function() {
                const emailJobs = [];
                const jobs = document.querySelectorAll('.email-job');
                jobs.forEach(job => {
                    const email = job.querySelector('.email').value.trim();
                    const company_name = job.querySelector('.company_name').value.trim();
                    const job_title = job.querySelector('.job_title').value.trim();
                    const job_requirements = job.querySelector('.job_requirements').value.trim();
                    if (email) {
                        emailJobs.push({ email, company_name, job_title, job_requirements });
                    }
                });

                if (emailJobs.length === 0) {
                    alert('Please add at least one email.');
                    return;
                }

                const resume_id = document.getElementById('resume_id').value || null;
                const sender_name = document.getElementById('sender_name').value || null;
                const sender_email = document.getElementById('sender_email').value || null;

                fetch('/send_bulk', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        email_jobs: emailJobs,
                        resume_id: resume_id,
                        sender_name: sender_name,
                        sender_email: sender_email
                    })
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error('HTTP ' + response.status + ': ' + response.statusText);
                    }
                    return response.json();
                })
                .then(data => {
                    document.getElementById('response').innerHTML = '<pre>' + JSON.stringify(data, null, 2) + '</pre>';
                })
                .catch(error => {
                    document.getElementById('response').innerHTML = 'Error: ' + error.message;
                });
            });
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)
