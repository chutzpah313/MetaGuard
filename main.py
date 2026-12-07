import argparse
import sys
from pathlib import Path

from comparator import compare_metadata
from config import (
    LEGAL_NOTICE,
    OUTPUT_DIR,
    PROJECT_DIR,
    SAMPLES_DIR,
    SUPPORTED_EXTENSIONS,
    VERSION,
)
from detector import detect_sensitive_metadata
from extractor import extract_by_type
from reporter import generate_html_report
from risk_analyzer import analyze_risk
from sanitizer import sanitize_by_type


def create_parser():
    parser = argparse.ArgumentParser(
        description="MetaGuard - Metadata Privacy Analysis and Sanitization Tool",
        epilog=(
            "Examples:\n"
            "  python main.py --scan samples/gps_test.jpg\n"
            "  python main.py --scan samples/sample.pdf --report\n"
            "  python main.py --sanitize samples/gps_test.jpg\n"
            "  python main.py --compare samples/sample.docx samples/modified.docx\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    actions = parser.add_mutually_exclusive_group()
    actions.add_argument(
        "--scan",
        metavar="FILE",
        help="Extract metadata and assess privacy risk",
    )
    actions.add_argument(
        "--sanitize",
        metavar="FILE",
        help="Create a sanitized copy of a file",
    )
    actions.add_argument(
        "--compare",
        nargs=2,
        metavar=("ORIGINAL", "MODIFIED"),
        help="Compare metadata between two files",
    )

    parser.add_argument(
        "--report",
        action="store_true",
        help="Generate an HTML report for --scan",
    )
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Confirm you are authorized to analyze the files (skips the prompt)",
    )

    return parser


def validate_file(file_name, allow_output=False):
    file_path = Path(file_name).resolve()

    allowed_dirs = [SAMPLES_DIR]
    if allow_output:
        allowed_dirs.append(OUTPUT_DIR)

    if not any(file_path.is_relative_to(d) for d in allowed_dirs):
        raise ValueError(
            "Unauthorized file path. "
            "Only samples/ and permitted output/ files are allowed."
        )
    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file format.")

    return file_path


def display_path(path):
    """Show paths inside the project as short relative paths."""
    path = Path(path).resolve()
    if path.is_relative_to(PROJECT_DIR):
        return path.relative_to(PROJECT_DIR).as_posix()
    return str(path)


def ask_yes_no(prompt):
    return input(prompt).strip().lower() == "yes"


def print_banner(title):
    print("================================")
    print(f"         {title} v{VERSION}")
    print("================================")
    print(LEGAL_NOTICE)


# ---------------------------------------------------------------------------
# Shared actions, used by both the CLI flags and the interactive workflow
# ---------------------------------------------------------------------------

def scan(file_path):
    metadata = extract_by_type(file_path)
    findings = detect_sensitive_metadata(metadata)
    risk = analyze_risk(findings)

    print("\n--- METADATA RESULTS ---")
    for key, value in metadata.items():
        print(f"{key}: {value}")

    print("\n--- PRIVACY FINDINGS ---")
    if findings:
        for finding in findings:
            print(f"[!] {finding['category']}: {finding['field']}")
    else:
        print("No predefined sensitive metadata fields detected.")

    print("\n--- PRIVACY RISK ASSESSMENT ---")
    print(f"Risk Score: {risk['score']}/100")
    print(f"Risk Level: {risk['level']}")

    if risk["details"]:
        print("\nRisk Breakdown:")
        for detail in risk["details"]:
            print(f" - {detail['category']}: +{detail['points']} points")

    print("\nRecommendations:")
    if risk["recommendations"]:
        for recommendation in risk["recommendations"]:
            print(f" - {recommendation}")
    else:
        print(" - No predefined risk indicators detected.")

    return metadata, findings, risk


def sanitize(file_path, findings_before=None):
    if findings_before is None:
        findings_before = detect_sensitive_metadata(extract_by_type(file_path))

    cleaned_path = sanitize_by_type(file_path)
    findings_after = detect_sensitive_metadata(extract_by_type(cleaned_path))

    before = analyze_risk(findings_before)
    after = analyze_risk(findings_after)

    print("\n--- SANITIZATION RESULT ---")
    print(f"Original: {display_path(file_path)}")
    print(f"Cleaned copy: {display_path(cleaned_path)}")
    print(f"Original sensitive fields: {len(findings_before)}")
    print(f"Remaining sensitive fields: {len(findings_after)}")

    print("\n--- RISK COMPARISON ---")
    print(f"Before: {before['score']}/100")
    print(f"After: {after['score']}/100")

    if findings_after:
        print("\nRemaining findings:")
        for finding in findings_after:
            print(f" - {finding['field']}: {finding['category']}")

    print("\nNote: This checks detected metadata fields only.")

    return cleaned_path


def compare(first_metadata, second_metadata):
    comparison = compare_metadata(first_metadata, second_metadata)

    print("\n--- METADATA COMPARISON ---")
    for category in ["added", "removed", "changed", "unchanged"]:
        entries = comparison[category]
        print(f"\n{category.upper()} ({len(entries)}):")

        if not entries:
            print(" None")
            continue

        for key, value in entries.items():
            if category == "changed":
                print(f" {key}:")
                print(f"   Before: {value['before']}")
                print(f"   After:  {value['after']}")
            else:
                print(f" {key}: {value}")

    return comparison


# ---------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------

def run_cli(args):
    if args.report and not args.scan:
        raise ValueError("--report requires --scan.")

    if args.scan:
        file_path = validate_file(args.scan, allow_output=True)
        metadata, findings, risk = scan(file_path)

        if args.report:
            path = generate_html_report(metadata, findings, risk)
            print(f"\nReport saved to: {display_path(path)}")

    elif args.sanitize:
        sanitize(validate_file(args.sanitize))

    elif args.compare:
        first = validate_file(args.compare[0], allow_output=True)
        second = validate_file(args.compare[1], allow_output=True)
        compare(extract_by_type(first), extract_by_type(second))


def sample_file_from_input(prompt):
    """Return a path inside samples/, or None if the name is not acceptable."""
    file_name = input(prompt).strip()

    # Plain file names only, so the user cannot reach outside samples/
    if not file_name or Path(file_name).name != file_name:
        return None

    file_path = SAMPLES_DIR / file_name
    if not file_path.is_file():
        return None
    if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        return None

    return file_path


def interactive_mode():
    print_banner("MetaGuard")

    if not ask_yes_no("\nDo you own or have permission to analyze these files? (yes/no): "):
        print("Authorization not confirmed. Exiting.")
        raise SystemExit(1)

    file_path = sample_file_from_input("\nEnter file name (e.g. test.png): ")
    if file_path is None:
        print("Invalid file name or file not found in samples.")
        raise SystemExit(1)

    try:
        metadata, findings, risk = scan(file_path)

        if ask_yes_no("\nCompare with another file? (yes/no): "):
            second_path = sample_file_from_input("Enter second file name: ")
            if second_path is None:
                print("Invalid comparison file.")
            else:
                try:
                    compare(metadata, extract_by_type(second_path))
                except ValueError as error:
                    print(f"\nComparison error: {error}")

        if ask_yes_no("\nSanitize this file? (yes/no): "):
            try:
                sanitize(file_path, findings)
            except (OSError, ValueError) as error:
                print(f"\nSanitization failed: {error}")

        if ask_yes_no("\nGenerate HTML security report? (yes/no): "):
            report_path = generate_html_report(metadata, findings, risk)
            print("\n--- REPORT GENERATED ---")
            print(f"Report saved to: {display_path(report_path)}")
            print("Open the HTML file in your browser.")

    except (OSError, ValueError) as error:
        print(f"Unable to analyze file: {error}")


def main():
    args = create_parser().parse_args()

    try:
        if len(sys.argv) == 1:
            interactive_mode()
            return

        print_banner("MetaGuard CLI")

        if not args.yes and not ask_yes_no("Confirm authorization (yes/no): "):
            print("Authorization not confirmed.")
            sys.exit(1)

        run_cli(args)

    except KeyboardInterrupt:
        print("\nOperation cancelled.")
        sys.exit(130)
    except (OSError, ValueError) as error:
        print(f"\nError: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
