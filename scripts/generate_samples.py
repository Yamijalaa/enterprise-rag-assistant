from pathlib import Path
from docx import Document
import pymupdf


def main() -> None:
  out_dir = Path("sample_docs")
  out_dir.mkdir(exist_ok=True)

  # 1. Multi-page PDF (Page 1: text, Page 2: intentionally blank/scanned simulation, Page 3: text)
  pdf_path = out_dir / "security_policy.pdf"
  pdf = pymupdf.open()
  p1 = pdf.new_page()
  p1.insert_text(
      (72, 72),
      "Enterprise Security Policy\nSection 1: Data Classification\nAll customer"
      " PII must be encrypted at rest.",
  )
  pdf.new_page()  # Page 2 left blank intentionally to verify partial-scan tracking
  p3 = pdf.new_page()
  p3.insert_text(
      (72, 72),
      "Section 2: Access Control\nVector search queries must enforce"
      " tenant_id pre-filtering.",
  )
  pdf.save(pdf_path)
  pdf.close()

  # 2. Structured DOCX with paragraphs + table
  docx_path = out_dir / "onboarding_guide.docx"
  doc = Document()
  doc.add_heading("Engineering Onboarding Guide", level=1)
  doc.add_paragraph(
      "Production services require structured logging and automated pytest"
      " coverage."
  )
  table = doc.add_table(rows=2, cols=2)
  table.cell(0, 0).text = "Component"
  table.cell(0, 1).text = "Owner"
  table.cell(1, 0).text = "Ingestion Pipeline"
  table.cell(1, 1).text = "AI Platform Team"
  doc.save(docx_path)

  # Clean up temporary smoke file if present
  smoke = out_dir / "smoke_test.docx"
  if smoke.exists():
    smoke.unlink()

  print("Generated sample_docs/security_policy.pdf and onboarding_guide.docx")


if __name__ == "__main__":
  main()