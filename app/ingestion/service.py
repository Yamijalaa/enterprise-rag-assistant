import hashlib
import logging
from pathlib import Path
from app.ingestion.base import (
    BaseParser,
    IngestionError,
    UnsupportedFileTypeError,
    EmptyDocumentError,
)
from app.ingestion.docx_parser import DOCXParser
from app.ingestion.pdf_parser import PDFParser
from app.schemas.ingestion import ExtractedDocument

logger = logging.getLogger(__name__)

class IngestionService:
    """Orchestrates file validation, hashing, parser routing, and quality checks for document ingestion."""

    def __init__(self, parsers: dict[str, BaseParser] | None = None) -> None:
        self._parsers: dict[str, BaseParser] = parsers or {
            ".pdf": PDFParser(),
            ".docx": DOCXParser(),
        }

    @staticmethod
    def compute_file_hash(file_path: Path) -> str:
        """Compute a deterministic SHA-256 hex digest using buffered streaming."""
        with file_path.open("rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest()

    def ingest_file(self, file_path: str | Path) -> ExtractedDocument:
        """Ingest a file, returning structured metadata and extracted pages."""
        path = Path(file_path)

        #1. File existance & type checks
        if not path.exists() or not path.is_file():
            raise IngestionError(f"File not found: '{path}' does not exist or is not a file.")
        extension = path.suffix.lower()
        parser = self._parsers.get(extension)
        if parser is None:
            raise UnsupportedFileTypeError(
                f"Unsupported file extension '{extension}' for '{path.name}'. "
                f"Supported types: {sorted(self._parsers.keys())}"
            )

        #2.Zero byte empty file guard
        if path.stat().st_size == 0:
            raise EmptyDocumentError(f"File '{path.name}' is empty (0 bytes).")

        #3. Deterministic content fingerprint for idempotency
        file_hash = self.compute_file_hash(path)

        #4. Delegate extraction to format specific parser
        pages = parser.parse(path)
        if not pages:
            raise EmptyDocumentError(
                f"No pages extracted from '{path.name}'."
            )

        #5. All-empty content quality gate (catches image-only scanned PDFs / blank docs)
        non_empty_pages = sum(1 for page in pages if not page.is_empty)
        if non_empty_pages == 0:
            raise EmptyDocumentError(
                f"'{path.name}' contains no extractable text "
                f"(all {len(pages)} pages are empty)."
            )
        logger.info(
            "Ingested document | file=%s hash=%s pages=%d non_empty=%d",
            path.name,
            file_hash[:12],
            len(pages),
            non_empty_pages,
        )

        return ExtractedDocument(
            source_filename=path.name,
            file_extension=extension,
            file_hash=file_hash,
            total_pages=len(pages),
            non_empty_pages=non_empty_pages,
            pages=pages,
        )