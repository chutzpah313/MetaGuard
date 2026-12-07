import sys
from pathlib import Path

import pytest
from PIL import Image
from pypdf import PdfWriter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
import sanitizer  # noqa: E402
from comparator import compare_metadata  # noqa: E402
from detector import detect_sensitive_metadata  # noqa: E402
from extractor import extract_by_type  # noqa: E402
from risk_analyzer import analyze_risk  # noqa: E402

SAMPLES = config.SAMPLES_DIR


@pytest.fixture(autouse=True)
def temp_output(tmp_path, monkeypatch):
    """Send sanitized files to a temp folder instead of output/."""
    monkeypatch.setattr(sanitizer, "OUTPUT_DIR", tmp_path)
    return tmp_path


def risk_of(path):
    return analyze_risk(detect_sensitive_metadata(extract_by_type(path)))


def test_gps_photo_is_flagged_as_location_risk():
    risk = risk_of(SAMPLES / "gps_test.jpg")
    assert risk["score"] == 35
    assert risk["level"] == "MEDIUM"


@pytest.mark.parametrize("name", ["gps_test.jpg", "sample.pdf"])
def test_sanitized_copy_has_no_findings_left(name):
    original = SAMPLES / name
    assert risk_of(original)["score"] > 0

    cleaned = sanitizer.sanitize_by_type(original)
    assert detect_sensitive_metadata(extract_by_type(cleaned)) == []


def test_sanitized_docx_keeps_only_neutral_dates():
    # DOCX dates are replaced with 2000-01-01 rather than removed, so the
    # detector still sees two timestamp fields. Identity fields must be gone.
    cleaned = sanitizer.sanitize_by_type(SAMPLES / "sample.docx")
    metadata = extract_by_type(cleaned)

    assert "Author" not in metadata
    assert "Last Modified By" not in metadata
    assert metadata["Created"].startswith("2000-01-01")
    assert risk_of(cleaned)["score"] == 5


def test_pdf_sanitizer_does_not_add_its_own_producer(tmp_path):
    source = tmp_path / "in.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.add_metadata({"/Author": "Someone"})
    writer.write(source)

    cleaned = sanitizer.sanitize_pdf(source)
    assert "/Producer" not in extract_by_type(cleaned)
    assert risk_of(cleaned)["score"] == 0


def test_palette_png_keeps_its_colours(tmp_path):
    source = tmp_path / "palette.png"
    image = Image.new("P", (2, 1))
    image.putpalette([255, 0, 0, 0, 0, 255] + [0] * 762)
    image.putpixel((0, 0), 0)
    image.putpixel((1, 0), 1)
    image.save(source)

    cleaned = sanitizer.sanitize_image(source)
    with Image.open(cleaned) as result:
        rgb = result.convert("RGB")
        assert rgb.getpixel((0, 0)) == (255, 0, 0)
        assert rgb.getpixel((1, 0)) == (0, 0, 255)


def test_sanitizing_twice_refuses_to_overwrite():
    sanitizer.sanitize_by_type(SAMPLES / "gps_test.jpg")
    with pytest.raises(FileExistsError):
        sanitizer.sanitize_by_type(SAMPLES / "gps_test.jpg")


def test_compare_reports_changed_editor():
    result = compare_metadata(
        extract_by_type(SAMPLES / "sample.docx"),
        extract_by_type(SAMPLES / "modified.docx"),
    )
    assert result["changed"]["Last Modified By"] == {
        "before": "Nur Aisyah Rahman",
        "after": "Daniel Lim",
    }


def test_compare_rejects_mixed_formats():
    with pytest.raises(ValueError):
        compare_metadata(
            extract_by_type(SAMPLES / "sample.docx"),
            extract_by_type(SAMPLES / "sample.pdf"),
        )
