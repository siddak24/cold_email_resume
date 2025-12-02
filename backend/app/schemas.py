# backend/app/schemas.py
from pydantic import BaseModel, EmailStr
from typing import List, Optional

class RecipientCreate(BaseModel):
    email: EmailStr
    name: Optional[str]
    company: Optional[str]
    job_title: Optional[str]
    company_website: Optional[str]

class RecipientOut(BaseModel):
    id: int
    email: EmailStr
    name: Optional[str]
    company: Optional[str]
    job_title: Optional[str]
    company_website: Optional[str]

    class Config:
        from_attributes = True

class UploadResponse(BaseModel):
    original_path: str

class SendNow(BaseModel):
    email: EmailStr
    resume_path: Optional[str] = None
    raw_text: Optional[str] = None
    subject: Optional[str] = None
    company_name: Optional[str] = None
    job_title: Optional[str] = None
    job_requirements: Optional[str] = None
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_pass: Optional[str] = None
    smtp_use_tls: Optional[bool] = None
    db_config: Optional[str] = None

class EmailJobDetails(BaseModel):
    email: EmailStr
    company_name: Optional[str] = None
    job_title: Optional[str] = None
    job_requirements: Optional[str] = None

class BulkSend(BaseModel):
    email_jobs: List[EmailJobDetails]
    resume_path: Optional[str] = None
    raw_text: Optional[str] = None
    resume_id: Optional[int] = None
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_pass: Optional[str] = None
    smtp_use_tls: Optional[bool] = None
    db_config: Optional[str] = None
