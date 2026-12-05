from abc import ABC, abstractmethod
from pathlib import Path
from app.schemas.ingestion import ExtractedPage


class IngestionError(Exception):
  """Base exception for all document ingestion failures."""


class UnsupportedFileTypeError(IngestionError):
  """Raised when a file extension has no registered parser."""


class EmptyDocumentError(IngestionError):
  """Raised when a document contains zero extractable text across all pages."""


class BaseParser(ABC):

  @abstractmethod
  def parse(self, file_path: Path) -> list[ExtractedPage]:
    """Extract ordered pages with text and quality metadata from a file."""