from datetime import datetime
from pathlib import Path

from docx import Document
from PIL import Image
from pypdf import PdfReader, PdfWriter

from config import IMAGE_EXTENSIONS, OUTPUT_DIR


def _clean_output_path(file_path):
    OUTPUT_DIR.mkdir(exist_ok=True)
    output_path = OUTPUT_DIR / f"{file_path.stem}_clean{file_path.suffix}"

    if output_path.exists():
        raise FileExistsError(
            f"{output_path.name} already exists in output/. "
            "Move or rename it before sanitizing again."
        )

    return output_path


def sanitize_image(file_path):
    file_path = Path(file_path)
    output_path = _clean_output_path(file_path)

    with Image.open(file_path) as image:
        image.load()

        # Rebuild the image from raw pixel data only. EXIF, GPS and
        # PNG text chunks live outside the pixels, so they are left behind.
        clean_image = Image.frombytes(image.mode, image.size, image.tobytes())

        save_options = {}

        # Palette images store their colours separately from the pixels.
        # Without copying the palette the cleaned copy comes out as noise.
        if image.mode == "P":
            clean_image.putpalette(image.getpalette())
            if "transparency" in image.info:
                save_options["transparency"] = image.info["transparency"]

        # Pillow defaults to JPEG quality 75, which visibly degrades photos.
        if image.format == "JPEG":
            save_options["quality"] = 95

        clean_image.save(output_path, format=image.format, **save_options)

    return output_path


def sanitize_pdf(file_path):
    file_path = Path(file_path)
    output_path = _clean_output_path(file_path)

    reader = PdfReader(file_path)

    if reader.is_encrypted:
        raise ValueError("Encrypted PDFs are not supported.")

    writer = PdfWriter()

    # Copy pages without the source document-level metadata dictionary
    writer.append_pages_from_reader(reader)

    # pypdf stamps its own /Producer field on new files. Drop it so the
    # cleaned copy does not reveal which tool produced it.
    writer.metadata = None

    writer.write(output_path)

    return output_path


def sanitize_docx(file_path):
    file_path = Path(file_path)
    output_path = _clean_output_path(file_path)

    document = Document(file_path)
    properties = document.core_properties

    # Clear identifying core properties
    properties.author = ""
    properties.last_modified_by = ""
    properties.title = ""
    properties.subject = ""
    properties.keywords = ""
    properties.comments = ""
    properties.category = ""
    properties.content_status = ""
    properties.identifier = ""
    properties.language = ""
    properties.version = ""

    # Replace existing dates with a neutral date
    neutral_date = datetime(2000, 1, 1)

    if properties.created is not None:
        properties.created = neutral_date

    if properties.modified is not None:
        properties.modified = neutral_date

    if properties.last_printed is not None:
        properties.last_printed = neutral_date

    properties.revision = 1

    document.save(output_path)

    return output_path


def sanitize_by_type(file_path):
    extension = Path(file_path).suffix.lower()

    if extension in IMAGE_EXTENSIONS:
        return sanitize_image(file_path)
    if extension == ".pdf":
        return sanitize_pdf(file_path)
    if extension == ".docx":
        return sanitize_docx(file_path)

    raise ValueError("Sanitization is not supported for this format.")
