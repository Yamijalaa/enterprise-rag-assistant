from datetime import datetime, timezone
from pydantic import BaseModel, Field


class ExtractedPage(BaseModel):
    page_number: int = Field(..., ge=1)
    text: str
    char_count: int = Field(..., ge=0)
    is_empty: bool

class ExtractedDocument(BaseModel):
    source_filename: str
    file_extension: str
    file_hash: str
    total_pages: int = Field(..., ge=1)
    non_empty_pages: int = Field(..., ge=0)
    pages: list[ExtractedPage]
    extracted_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )