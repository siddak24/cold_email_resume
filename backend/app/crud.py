# backend/app/crud.py
from sqlalchemy.orm import Session
from . import models, schemas

def get_recipient_by_email(db: Session, email: str):
    return db.query(models.Recipient).filter(models.Recipient.email == email).first()

def create_recipient(db: Session, recipient: schemas.RecipientCreate):
    db_rec = models.Recipient(
        email=recipient.email,
        name=recipient.name,
        company=recipient.company,
        job_title=recipient.job_title,
        company_website=recipient.company_website
    )
    db.add(db_rec)
    db.commit()
    db.refresh(db_rec)
    return db_rec

def should_send(db: Session, email: str):
    if db.query(models.Unsubscribe).filter(models.Unsubscribe.email == email).first():
        return False
    rec = get_recipient_by_email(db, email)
    if rec and rec.do_not_contact:
        return False
    return True

def create_resume_version(db: Session, original_path: str, tailored_path: str = None, metadata: dict = None):
    rv = models.ResumeVersion(
        original_file_path=original_path,
        tailored_file_path=tailored_path,
        metadata_json=metadata or {}
    )
    db.add(rv)
    db.commit()
    db.refresh(rv)
    return rv

def create_send(db: Session, recipient_id: int, resume_version_id: int, subject: str):
    s = models.Send(
        recipient_id=recipient_id,
        resume_version_id=resume_version_id,
        subject=subject,
        status='queued'
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return s

def get_resume(db: Session, resume_id: int):
    return db.query(models.Resume).filter(models.Resume.id == resume_id).first()

def create_resume(db: Session, owner_email: str, filename: str = None, raw_text: str = ""):
    r = models.Resume(
        owner_email=owner_email,
        filename=filename,
        raw_text=raw_text
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return r
