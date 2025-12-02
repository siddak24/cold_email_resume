# backend/app/utils/storage.py

from pathlib import Path
from fastapi import UploadFile
from ..config import settings

# Ensure storage path exists
STORAGE = Path(settings.storage_path)
STORAGE.mkdir(parents=True, exist_ok=True)


async def save_upload_file(upload_file: UploadFile, destination: Path) -> str:
    """
    Save an UploadFile to a Path asynchronously.
    Returns the destination path as a string.
    """
    # read file content asynchronously
    content = await upload_file.read()

    # ensure destination directory exists
    destination.parent.mkdir(parents=True, exist_ok=True)

    # write bytes to file (sync write is fine here because content is already in memory)
    with destination.open("wb") as buffer:
        buffer.write(content)

    return str(destination)


async def save_resume_file(upload_file: UploadFile) -> str:
    """
    Save a resume and ensure a unique filename in STORAGE.
    Returns the saved file path as a string.
    """
    filename = upload_file.filename or "uploaded_resume"
    dest = STORAGE / filename

    # ensure uniqueness
    counter = 1
    base = dest.stem
    suffix = dest.suffix or ""
    while dest.exists():
        dest = STORAGE / f"{base}_{counter}{suffix}"
        counter += 1

    path = await save_upload_file(upload_file, dest)
    return path
