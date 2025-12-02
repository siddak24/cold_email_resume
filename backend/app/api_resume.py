# backend/app/api_resume.py


from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from .database import get_db
from . import crud  # add crud functions for resume
from typing import Optional

router = APIRouter()

class SaveResumeIn(BaseModel):
    owner_email: str
    filename: Optional[str] = None
    raw_text: str   # markdown/plaintext

class SaveResumeOut(BaseModel):
    id: int
    owner_email: str

@router.post("/resume/save", response_model=SaveResumeOut)
def save_resume(data: SaveResumeIn, db=Depends(get_db)):
    # crud.create_resume should insert record and return model
    r = crud.create_resume(db, owner_email=data.owner_email, filename=data.filename, raw_text=data.raw_text)
    return {"id": r.id, "owner_email": r.owner_email}

class TailorIn(BaseModel):
    resume_id: int
    company: str
    job_title: str
    job_requirements: str
    dry_run: Optional[bool] = True

@router.post("/resume/tailor")
def tailor_resume(data: TailorIn, db=Depends(get_db)):
    resume = crud.get_resume(db, data.resume_id)
    if not resume:
        raise HTTPException(404, "resume not found")
    raw_text = resume.raw_text

    # call LLM util (you should implement llm_utils.call_llm_analyze_and_generate)
    llm_out = llm_utils.call_llm_analyze_and_generate(
        extracted_resume_text=raw_text,
        company=data.company,
        job_title=data.job_title,
        job_requirements=data.job_requirements
    )

    # optionally save a TailoredResume record (versioning) if you want
    tailored_id = crud.create_tailored_version(db, resume.id, llm_out["full_resume_markdown"], llm_out["summary"])

    return {"tailored_id": tailored_id, "llm": llm_out}

class SendIn(BaseModel):
    tailored_id: int
    to_email: str
    subject: Optional[str] = None
    dry_run: Optional[bool] = True

@router.post("/resume/send")
def send_tailored_resume(data: SendIn, db=Depends(get_db)):
    tr = crud.get_tailored_resume(db, data.tailored_id)
    if not tr:
        raise HTTPException(404, "tailored resume missing")

    md = tr.full_resume_markdown
    cover_html = tr.cover_letter_html or "<p></p>"

    # convert markdown to docx / pdf (see below functions)
    out_docx = convert_markdown_to_docx(md, out_path=f"./static_storage/{tr.id}.docx")
    out_pdf = convert_docx_to_pdf(out_docx)  # optional; alternative below

    # if dry_run: save .eml or return file path instead of sending
    if data.dry_run:
        return {"ok": True, "docx": out_docx, "pdf": out_pdf, "note": "dry run — not sent"}

    # send using your existing emailer
    send_email_with_attachment(
        to_email=data.to_email,
        subject=data.subject or tr.subject or "Application — Resume",
        html_body=cover_html,
        attachment_path=out_pdf or out_docx,
        attachment_filename=os.path.basename(out_pdf or out_docx)
    )

    # record send in DB via crud
    crud.record_send(db, tr_id=tr.id, email=data.to_email, path=out_pdf or out_docx)
    return {"ok": True, "sent_to": data.to_email}
