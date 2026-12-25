import re
import uuid
from pathlib import Path

from fastapi import HTTPException, status

ALLOWED_EXTENSIONS = {".csv"}
SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]")


def sanitize_filename(filename: str) -> str:
    """Validate and sanitize an uploaded filename, preventing path traversal."""
    if not filename or not filename.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename must not be empty.",
        )

    # Reject explicit path traversal attempts
    if ".." in filename or "/" in filename or "\\" in filename:
        # Check basename only if browser sent path, but reject traversal tokens
        if ".." in filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid filename: path traversal characters are not allowed.",
            )

    base_name = Path(filename).name.strip()
    ext = Path(base_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'none'}'. Only .csv files are accepted.",
        )

    cleaned = SAFE_FILENAME_RE.sub("_", base_name)
    if not cleaned or cleaned.startswith("."):
        cleaned = f"upload_{uuid.uuid4().hex[:8]}.csv"
    return cleaned


def validate_upload_bytes(content: bytes, max_size_mb: int) -> None:
    """Validate file size and ensure file is non-empty."""
    if not content or len(content.strip()) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded CSV file is empty.",
        )

    max_bytes = max_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {max_size_mb} MB.",
        )


def build_stored_filename(dataset_type: str, sanitized_name: str) -> str:
    """Create a collision-free controlled filename inside storage."""
    token = uuid.uuid4().hex[:10]
    return f"{dataset_type}_{token}_{sanitized_name}"


def safe_resolve_path(base_dir: Path, filename: str) -> Path:
    """Resolve a file inside base_dir and guarantee it cannot escape base_dir."""
    if not filename or ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file identifier.",
        )
    base_resolved = base_dir.resolve()
    target = (base_resolved / filename).resolve()
    if not target.is_relative_to(base_resolved):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access to requested resource is forbidden.",
        )
    return target
