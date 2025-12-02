# backend/app/tasks.py
import os
import shutil
import time
import traceback
from pathlib import Path
from typing import Optional, Dict, Any
import json
import re
from docx import Document
from docx.shared import Inches

from . import crud, models, database
from .utils.emailer import send_email_with_attachment
from .utils.llm_utils import call_llm_analyze_and_generate

# Where we save tailored copies
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static_storage")
os.makedirs(STATIC_DIR, exist_ok=True)


def _build_cover_letter_html(recipient: models.Recipient, sender_name: str = "Applicant") -> str:
    """
    Build a simple HTML cover note tailored to the recipient.
    """
    name = recipient.name or "Hiring Manager"
    company = recipient.company or ""
    job_title = recipient.job_title or ""

    html = f"""
    <html>
      <body>
        <p>Dear {name},</p>
        <p>
          I hope you are doing well. I came across the {job_title or 'role'} at {company or 'your organisation'} and
          believe my background is a strong match. Please find my resume attached.
        </p>
        <p>
          I’m especially experienced in software development and bring hands-on experience in backend systems,
          automation, and delivering production-ready applications.
        </p>
        <p>Thanks for your time — looking forward to the possibility of connecting.</p>
        <p>Best regards,<br>{sender_name}</p>
      </body>
    </html>
    """
    return html


def _safe_copy_file(src: str, dst: str):
    """
    Copy file from src to dst with error handling.
    """
    shutil.copyfile(src, dst)
    # optionally, you could sanitize permissions or run other checks here


def _is_likely_client_path(p: Path) -> bool:
    """Simple heuristic: windows absolute paths or user home references indicate client-local paths."""
    try:
        if p.drive:  # e.g., "C:\"
            return True
    except Exception:
        pass
    return False


def _extract_text_from_resume(resume_path: str) -> str:
    """Extract text from resume file (DOCX, PDF, TXT)."""
    p = Path(resume_path)
    if p.suffix.lower() == '.docx':
        from docx import Document
        doc = Document(resume_path)
        text = '\n'.join([para.text for para in doc.paragraphs])
    elif p.suffix.lower() == '.pdf':
        raw_text = "" 
    elif p.suffix.lower() == '.txt':
        with open(resume_path, 'r', encoding='utf-8') as f:
            text = f.read()
    else:
        raise ValueError(f"Unsupported file type: {p.suffix}")
    return text.strip()


def _parse_resume_into_sections(raw_text: str) -> Dict[str, Any]:
    """Parse raw text into structured sections."""
    sections = {"experience": [], "skills": [], "projects": [], "education": [], "summary": ""}
    lines = raw_text.split('\n')
    current_section = None
    for line in lines:
        line = line.strip()
        if not line:
            continue
        lower = line.lower()
        if 'experience' in lower or 'work' in lower:
            current_section = 'experience'
        elif 'skills' in lower:
            current_section = 'skills'
        elif 'projects' in lower:
            current_section = 'projects'
        elif 'education' in lower:
            current_section = 'education'
        elif 'summary' in lower or 'objective' in lower:
            current_section = 'summary'
        elif current_section:
            if current_section == 'summary':
                sections[current_section] += line + ' '
            else:
                if line.startswith('-') or line.startswith('•'):
                    sections[current_section].append(line[1:].strip())
                else:
                    sections[current_section].append(line)
    sections['summary'] = sections['summary'].strip()
    return sections


def _markdown_to_docx(markdown_text: str, output_path: str):
    """Convert markdown to DOCX."""
    doc = Document()
    lines = markdown_text.split('\n')
    for line in lines:
        line = line.strip()
        if line.startswith('# '):
            doc.add_heading(line[2:], level=1)
        elif line.startswith('## '):
            doc.add_heading(line[3:], level=2)
        elif line.startswith('- ') or line.startswith('* '):
            doc.add_paragraph(line[2:], style='List Bullet')
        else:
            doc.add_paragraph(line)
    doc.save(output_path)


def _convert_docx_to_pdf(docx_path: str, pdf_path: str = None):
    """Convert DOCX to PDF using docx2pdf."""
    from docx2pdf import convert
    if pdf_path is None:
        pdf_path = docx_path.replace(".docx", ".pdf")
    convert(docx_path, pdf_path)
    return pdf_path


def tailor_resume_and_create_send(
    email: str,
    resume_path: str,
    subject: Optional[str] = None,
    company_name: Optional[str] = None,
    job_title: Optional[str] = None,
    job_requirements: Optional[str] = None,
    sender_name: Optional[str] = None,
    sender_email: Optional[str] = None,
    smtp_host: Optional[str] = None,
    smtp_port: Optional[int] = None,
    smtp_user: Optional[str] = None,
    smtp_pass: Optional[str] = None,
    smtp_use_tls: Optional[bool] = None,
    db_config: Optional[str] = None,
    raw_text: Optional[str] = None
) -> Dict[str, Any]:
    """
    Tailor the resume (copy + rename) and send an email with the tailored resume attached.

    Returns a structured dict:
      - ok: bool
      - status/detail on success
      - error and traceback on failure
    """
    db = database.SessionLocal()
    # ensure recipient exists and the variable 'recipient' is defined
    recipient = crud.get_recipient_by_email(db, email)
    if not recipient:
        # if you prefer creating recipients automatically, replace the block below
        # with creation logic. For now we return an informative error.
        return {"ok": False, "error": "recipient not found", "email": email}

    result = {"ok": False, "logs": []}
    try:
        # 1. Validate inputs
        if not raw_text and (not resume_path or not isinstance(resume_path, str) or resume_path.strip() == ""):
            return {"ok": False, "error": "resume_path not provided or invalid"}

        if raw_text:
            # Use a dummy path for raw_text case
            p = Path(STATIC_DIR) / "dummy_resume.docx"
        else:
            p = Path(resume_path)
            if not p.exists():
                # Try fallbacks
                candidate = Path(STATIC_DIR) / p.name
                if candidate.exists():
                    p = candidate
                else:
                    candidate2 = Path.cwd() / resume_path
                    if candidate2.exists():
                        p = candidate2
                    else:
                        if _is_likely_client_path(Path(resume_path)):
                            return {"ok": False, "error": "resume_not_found_on_server"}
                        return {"ok": False, "error": "resume file not found"}

        # 2. Extract text from resume or use provided raw_text
        if raw_text:
            # Use provided raw_text
            pass
        else:
            # Extract from file
            try:
                raw_text = _extract_text_from_resume(str(p))
                if not raw_text:
                    result["logs"].append("extraction_warning")
                    raw_text = ""
            except Exception:
                result["logs"].append("extraction_warning")
                raw_text = ""

        # 3. Normalize & parse resume
        try:
            parsed_resume = _parse_resume_into_sections(raw_text)
        except Exception:
            parsed_resume = {"raw_text": raw_text}

        # 4. Call LLM
        try:
            llm_output = call_llm_analyze_and_generate(
                json.dumps(parsed_resume) if parsed_resume != {"raw_text": raw_text} else raw_text,
                company_name or recipient.company,
                job_title or recipient.job_title,
                job_requirements or ""
            )
        except Exception as e:
            result["logs"].append("llm_error")
            llm_output = {
                "summary": "",
                "subject": subject or f"Application - {recipient.job_title or 'Opportunity'}",
                "cover_letter_html": "",
                "top_bullets": [],
                "full_resume_markdown": ""
            }

        # 5. Validate LLM output
        required_keys = {"summary", "subject", "cover_letter_html", "top_bullets", "full_resume_markdown"}
        if not required_keys.issubset(llm_output.keys()):
            result["logs"].append("llm_warning")
            for key in required_keys:
                if key not in llm_output:
                    llm_output[key] = "" if key != "top_bullets" else []

        # 6. Create tailored file
        tailored_path = str(p)  # default to original
        if llm_output.get("full_resume_markdown"):
            try:
                ts = int(time.time())
                safe_email = email.replace("@", "_at_").replace(".", "_")
                docx_name = f"{safe_email}_{ts}.docx"
                docx_path = os.path.join(STATIC_DIR, docx_name)
                _markdown_to_docx(llm_output["full_resume_markdown"], docx_path)
                pdf_path = _convert_docx_to_pdf(docx_path)
                os.remove(docx_path)  # Remove intermediate DOCX file
                tailored_path = pdf_path
            except Exception:
                result["logs"].append("tailoring_error")
                tailored_path = str(p)
        else:
            result["tailored_used_original"] = True

        # 7. Create email body
        html_body = llm_output.get("cover_letter_html", "")
        if llm_output.get("top_bullets"):
            bullets_html = "<ul>" + "".join(f"<li>{b}</li>" for b in llm_output["top_bullets"]) + "</ul>"
            html_body = bullets_html + html_body

        # 8. Send email
        try:
            send_email_with_attachment(
                to_email=email,
                subject=llm_output.get("subject", subject),
                html_body=html_body,
                attachment_path=tailored_path,
                attachment_filename=os.path.basename(tailored_path),
            )
            result["ok"] = True
            result["status"] = "sent"
        except Exception as e:
            result["smtp_error"] = str(e)
            result["traceback"] = traceback.format_exc()
            return result

        # 9. Record in DB
        if db_config:
            try:
                from .models import Send, TailoredResume
                # Assume recipient exists
                tailored_resume = TailoredResume(
                    recipient_id=recipient.id,
                    source_path=str(p),
                    tailored_path=tailored_path,
                    summary=llm_output.get("summary", ""),
                    timestamp=time.time()
                )
                db.add(tailored_resume)
                db.commit()
                send_record = Send(
                    recipient_id=recipient.id,
                    resume_version_id=tailored_resume.id,
                    email=email,
                    status="sent"
                )
                db.add(send_record)
                db.commit()
            except Exception:
                result["db_error"] = "failed to record in DB"
        else:
            # Write to jobs_outbox
            job_id = f"{email}_{int(time.time())}"
            outbox_path = os.path.join(STATIC_DIR, f"../jobs_outbox/{job_id}.json")
            os.makedirs(os.path.dirname(outbox_path), exist_ok=True)
            with open(outbox_path, 'w') as f:
                json.dump({
                    "recipient_id": recipient.id,
                    "source_path": str(p),
                    "tailored_path": tailored_path,
                    "summary": llm_output.get("summary", ""),
                    "email": email,
                    "status": "sent"
                }, f)

        # 10. Return final JSON
        result.update({
            "email": email,
            "tailored_path": tailored_path,
            "subject": llm_output.get("subject", ""),
            "summary": llm_output.get("summary", ""),
            "logs": result["logs"]
        })
        return result

    except Exception:
        return {"ok": False, "error": "unexpected error in task", "traceback": traceback.format_exc()}

    finally:
        try:
            db.close()
        except Exception:
            pass
