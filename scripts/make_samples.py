"""Generate the PDF and DOCX sample files used in the README.

Every name, date and tool string below is made up. Run from the project
folder with:  python scripts/make_samples.py
"""

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docx import Document  # noqa: E402
from pypdf import PdfWriter  # noqa: E402

from config import SAMPLES_DIR  # noqa: E402


def make_pdf(path):
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)  # A4 in points
    writer.add_metadata({
        "/Title": "Quarterly Budget Draft",
        "/Author": "Nur Aisyah Rahman",
        "/Creator": "Microsoft Word for Microsoft 365",
        "/Producer": "Microsoft Word for Microsoft 365",
        "/CreationDate": "D:20260314091522+08'00'",
        "/ModDate": "D:20260315174003+08'00'",
    })
    writer.write(path)


def make_docx(path, author, editor, title, revision, modified):
    document = Document()
    document.add_paragraph("Internal draft. Not for distribution.")

    properties = document.core_properties
    properties.author = author
    properties.last_modified_by = editor
    properties.title = title
    properties.keywords = "internal, draft"
    properties.created = datetime(2026, 3, 10, 9, 0)
    properties.modified = modified
    properties.revision = revision

    document.save(path)


if __name__ == "__main__":
    SAMPLES_DIR.mkdir(exist_ok=True)

    make_pdf(SAMPLES_DIR / "sample.pdf")

    make_docx(
        SAMPLES_DIR / "sample.docx",
        author="Nur Aisyah Rahman",
        editor="Nur Aisyah Rahman",
        title="Project Proposal",
        revision=3,
        modified=datetime(2026, 3, 12, 16, 45),
    )

    # Same document after a colleague edited it
    make_docx(
        SAMPLES_DIR / "modified.docx",
        author="Nur Aisyah Rahman",
        editor="Daniel Lim",
        title="Project Proposal v2",
        revision=7,
        modified=datetime(2026, 3, 18, 11, 20),
    )

    print(f"Samples written to {SAMPLES_DIR}")
