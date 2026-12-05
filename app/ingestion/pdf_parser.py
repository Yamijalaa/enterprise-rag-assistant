from pathlib import Path
from app.ingestion.base import BaseParser, IngestionError
from app.schemas.ingestion import ExtractedPage
import pymupdf

class PDFParser(BaseParser):

    def parse(self, file_path: Path) -> list[ExtractedPage]:
        pages: list[ExtractedPage] = []
        try:
            with pymupdf.open(file_path) as doc:
                if doc.is_encrypted:
                    raise IngestionError("Encrypted PDF files are not supported.")
                for idx, page in enumerate(doc, start=1):
                    raw_text = page.get_text("text", sort=True)
                    cleaned_text = raw_text.strip()
                    char_count = len(cleaned_text)
                    extracted_page = ExtractedPage(
                        page_number=idx,
                        text=cleaned_text,
                        char_count=char_count,
                        is_empty=(char_count == 0),
                    )
                    pages.append(extracted_page)
        except Exception as e:
            raise IngestionError(f"Failed to parse PDF file '{file_path.name}': {e}") from e
        return pages
                