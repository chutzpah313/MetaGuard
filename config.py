from pathlib import Path

VERSION = "0.5"

# Resolve paths from the project folder, not the current working
# directory, so MetaGuard behaves the same wherever it is run from.
PROJECT_DIR = Path(__file__).resolve().parent
SAMPLES_DIR = PROJECT_DIR / "samples"
OUTPUT_DIR = PROJECT_DIR / "output"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
SUPPORTED_EXTENSIONS = IMAGE_EXTENSIONS | {".pdf", ".docx"}

LEGAL_NOTICE = (
    "For authorized local file analysis only.\n"
    "Unauthorized access may violate Malaysia's\n"
    "Computer Crimes Act 1997 (Act 563)."
)
