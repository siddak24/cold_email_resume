# backend/app/models.py
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func
from .database import Base
# add/modify these imports at the top of backend/app/models.py
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .database import Base


class Recipient(Base):
    __tablename__ = 'recipients'
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(320), unique=True, nullable=False)
    name = Column(String(255))
    company = Column(String(255))
    job_title = Column(String(255))
    company_website = Column(String(255))
    do_not_contact = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ResumeVersion(Base):
    __tablename__ = 'resume_versions'
    id = Column(Integer, primary_key=True, index=True)
    original_file_path = Column(String(1024))
    tailored_file_path = Column(String(1024))
    tailored_hash = Column(String(64))
    # Use a different attribute name to avoid conflict with Base.metadata,
    # but store it in th

class Unsubscribe(Base):
    __tablename__ = "unsubscribe"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)

class Send(Base):
    __tablename__ = "sends"

    id = Column(Integer, primary_key=True, index=True)
    recipient_id = Column(Integer, ForeignKey("recipients.id"), nullable=False, index=True)
    resume_version_id = Column(Integer, ForeignKey("resume_versions.id"), nullable=True, index=True)
    email = Column(String(320), nullable=False, index=True)
    status = Column(String(50), nullable=True)          # e.g. "queued", "sent", "failed"
    message_id = Column(String(255), nullable=True)     # provider message id if available
    error = Column(String(1024), nullable=True)         # error text if any
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    sent_at = Column(DateTime(timezone=True), nullable=True)    

    # models.py (excerpt)
class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    owner_email = Column(String(320), index=True, nullable=False)    # who owns this resume
    filename = Column(String(255), nullable=True)                    # original filename (optional)
    raw_text = Column(Text, nullable=False)                          # canonical markdown/plain text
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

