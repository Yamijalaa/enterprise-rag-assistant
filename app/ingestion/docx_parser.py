from pathlib import Path
from app.ingestion.base import BaseParser, IngestionError
from app.schemas.ingestion import ExtractedPage
from docx import Document
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph

class DOCXParser(BaseParser):

    def parse(self, file_path: Path) -> list[ExtractedPage]:
        try:
            doc = Document(str(file_path))
            blocks: list[str] = []

            for child in doc.element.body.iterchildren():
                if isinstance(child, CT_P):
                    text = Paragraph(child, doc).text.strip()
                    if text:
                        blocks.append(text)
                elif isinstance(child, CT_Tbl):
                    table = Table(child, doc)
                    for row in table.rows:
                        row_cells = [
                            cell.text.strip().replace("\n", " ") for cell in row.cells
                        ]
                        if any(row_cells):
                            blocks.append(" | ".join(row_cells))
            full_text = "\n".join(blocks).strip()
            char_count = len(full_text)
            return [
                ExtractedPage(
                    page_number=1,
                    text=full_text,
                    char_count=char_count,
                    is_empty=(char_count == 0),
                )
            ]
        except Exception as e:
            raise IngestionError(f"Failed to parse DOCX file '{file_path.name}': {e}") from e