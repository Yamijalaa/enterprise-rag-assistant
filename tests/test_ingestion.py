from pathlib import Path
from app.ingestion import (
    EmptyDocumentError,
    IngestionError,
    IngestionService,
    UnsupportedFileTypeError,
)
from docx import Document
import pymupdf
import pytest


@pytest.fixture
def service() -> IngestionService:
  return IngestionService()


def test_pdf_multipage_and_blank_page_tracking(
    tmp_path: Path, service: IngestionService
) -> None:
  pdf_path = tmp_path / "policy.pdf"
  doc = pymupdf.open()
  doc.new_page().insert_text((72, 72), "Page one content.")
  doc.new_page()  # Blank page (simulates un-OCRed scanned page)
  doc.new_page().insert_text((72, 72), "Page three content.")
  doc.save(pdf_path)
  doc.close()

  result = service.ingest_file(pdf_path)

  assert result.source_filename == "policy.pdf"
  assert result.file_extension == ".pdf"
  assert len(result.file_hash) == 64
  assert result.total_pages == 3
  assert result.non_empty_pages == 2
  assert result.pages[0].page_number == 1
  assert result.pages[0].is_empty is False
  assert result.pages[1].page_number == 2
  assert result.pages[1].is_empty is True
  assert "Page three content." in result.pages[2].text


def test_docx_extracts_paragraphs_and_tables_in_order(
    tmp_path: Path, service: IngestionService
) -> None:
  docx_path = tmp_path / "sla.docx"
  doc = Document()
  doc.add_paragraph("Intro paragraph")
  table = doc.add_table(rows=2, cols=2)
  table.cell(0, 0).text = "Tier"
  table.cell(0, 1).text = "Latency"
  table.cell(1, 0).text = "Enterprise"
  table.cell(1, 1).text = "200ms"
  doc.add_paragraph("Closing paragraph")
  doc.save(docx_path)

  result = service.ingest_file(docx_path)

  assert result.total_pages == 1
  assert result.non_empty_pages == 1
  text = result.pages[0].text
  assert "Intro paragraph" in text
  assert "Tier | Latency" in text
  assert "Enterprise | 200ms" in text
  assert text.index("Intro paragraph") < text.index("Tier | Latency") < text.index("Closing paragraph")


def test_sha256_hash_is_deterministic_and_sensitive(
    tmp_path: Path, service: IngestionService
) -> None:
  f1 = tmp_path / "v1.docx"
  d1 = Document()
  d1.add_paragraph("Version 1")
  d1.save(f1)

  f2 = tmp_path / "v2.docx"
  d2 = Document()
  d2.add_paragraph("Version 2")
  d2.save(f2)

  res1_a = service.ingest_file(f1)
  res1_b = service.ingest_file(f1)
  res2 = service.ingest_file(f2)

  assert res1_a.file_hash == res1_b.file_hash
  assert res1_a.file_hash != res2.file_hash


def test_rejects_zero_byte_file(
    tmp_path: Path, service: IngestionService
) -> None:
  empty_pdf = tmp_path / "empty.pdf"
  empty_pdf.touch()

  with pytest.raises(EmptyDocumentError, match="0 bytes"):
    service.ingest_file(empty_pdf)


def test_rejects_all_blank_pdf(
    tmp_path: Path, service: IngestionService
) -> None:
  scanned_pdf = tmp_path / "scanned.pdf"
  doc = pymupdf.open()
  doc.new_page()
  doc.new_page()
  doc.save(scanned_pdf)
  doc.close()

  with pytest.raises(EmptyDocumentError, match="no extractable text"):
    service.ingest_file(scanned_pdf)


def test_rejects_unsupported_extension(
    tmp_path: Path, service: IngestionService
) -> None:
  txt_file = tmp_path / "notes.txt"
  txt_file.write_text("plain text")

  with pytest.raises(UnsupportedFileTypeError):
    service.ingest_file(txt_file)


def test_rejects_missing_file(service: IngestionService) -> None:
  with pytest.raises(IngestionError, match="File not found"):
    service.ingest_file("non_existent_doc.pdf")