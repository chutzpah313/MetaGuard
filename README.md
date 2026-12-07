# MetaGuard

MetaGuard is a command-line tool that finds the hidden metadata in your files, tells you how much it gives away, and makes a clean copy without it. It works on JPEG, PNG, PDF and DOCX, and everything runs locally. No file ever leaves your machine.

![MetaGuard scanning a PDF, sanitizing it, and rescanning the clean copy](docs/images/demo.gif)

## The problem

When you send someone a file, you send more than what's on the page. A photo taken on a phone often carries the GPS coordinates of where it was taken. A Word document records who wrote it, who last edited it and how many times it was revised. A PDF usually names the software and version that produced it, plus the exact minute it was created.

None of this shows up when you open the file, so most people don't know it's there. That makes it easy to leak by accident: a student shares a report and reveals a different author, a seller posts a product photo with their home location attached, a company publishes a PDF that exposes its internal software versions. The best-known case is from 2012, when a photo published by journalists exposed John McAfee's location in Guatemala through its EXIF GPS data.

Tools like ExifTool can already read all of this, but they print hundreds of raw fields and leave you to work out which ones matter. We wanted something that answers three plain questions instead:

1. What does this file reveal about me?
2. How serious is it?
3. Can I get a copy that doesn't reveal it?

That's what MetaGuard does.

## What it does

| Feature | What you get |
| --- | --- |
| **Scan** | Every metadata field in the file, with the sensitive ones flagged by category (location, identity, device, software, timestamp) |
| **Risk score** | A 0–100 score and a LOW / MEDIUM / HIGH level, with a breakdown of where the points came from and what to do about each one |
| **Sanitize** | A cleaned copy in `output/`, rescanned automatically so you can see the before and after score. Your original is never modified |
| **Compare** | Two files of the same format side by side, showing which fields were added, removed, changed or left alone |
| **HTML report** | A self-contained report you can open in any browser or hand to someone else |

## Screenshots

**Scanning a photo with GPS data.** The location fields are flagged and push the score into MEDIUM.

![Scan output for a JPEG with GPS coordinates](docs/images/scan.png)

**Sanitizing a PDF.** Five sensitive fields go in, none come out.

![Sanitize output showing risk dropping from 35 to 0](docs/images/sanitize.png)

**Comparing two versions of a document.** You can see exactly who edited it and when.

![Compare output for two DOCX files](docs/images/compare.png)

<details>
<summary><b>HTML report</b> (click to expand)</summary>

![HTML report generated for a PDF](docs/images/report.png)

</details>

## Quick start

You need Python 3.11 or newer. We've tested on 3.13 and 3.14.

```bash
git clone https://github.com/chutzpah313/MetaGuard.git
cd MetaGuard
python -m venv .venv
```

Activate the virtual environment:

| Shell | Command |
| --- | --- |
| macOS / Linux | `source .venv/bin/activate` |
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Windows Command Prompt | `.venv\Scripts\activate.bat` |

Then install the dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Interactive mode

Run it with no arguments and MetaGuard walks you through each step:

```bash
python main.py
```

Confirm you're authorized, then type a file name from `samples/`, for example `sample.docx`. It scans the file and then asks whether you want to compare it with another file (try `modified.docx`), sanitize it, and generate a report.

### Command-line mode

```bash
python main.py --scan samples/gps_test.jpg
python main.py --scan samples/sample.pdf --report
python main.py --sanitize samples/gps_test.jpg
python main.py --compare samples/sample.docx samples/modified.docx
python main.py --help
```

Every command asks you to confirm that you own the files or have permission to analyze them. Add `-y` to confirm up front, which is handy in scripts.

### Which files it can open

On purpose, MetaGuard only reads files from `samples/`, plus `output/` for scans and comparisons. That stops it from being pointed at arbitrary paths on a shared machine. To analyze your own file, copy it into `samples/` first. Loosening this behind an explicit flag is on the roadmap.

### Sample files

`samples/` ships with test files that contain made-up metadata:

| File | What's in it |
| --- | --- |
| `gps_test.jpg` | A photo with GPS coordinates |
| `test.png` | A clean PNG with nothing sensitive |
| `sample.pdf` | Author, title, creating software and timestamps |
| `sample.docx` | Author, editor, title, keywords and revision count |
| `modified.docx` | The same document after a second person edited it |

To regenerate the PDF and DOCX samples, run `python scripts/make_samples.py`.

## How it works

```mermaid
flowchart LR
    U([You]) --> M["main.py<br/>CLI and interactive mode"]
    M --> V{"Path and format<br/>checks"}
    V --> E["extractor.py<br/>reads EXIF, PDF info,<br/>DOCX core properties"]
    E --> D["detector.py<br/>flags sensitive fields<br/>by category"]
    D --> R["risk_analyzer.py<br/>weights categories<br/>into a 0–100 score"]

    R --> OUT1[/Terminal output/]
    R --> REP["reporter.py"] --> OUT2[/HTML report/]
    E --> CMP["comparator.py"] --> OUT3[/Field-by-field diff/]
    M --> S["sanitizer.py"] --> OUT4[/Clean copy in output/]
    OUT4 -. rescanned .-> E

    R -. planned .-> AI["ai_context.py<br/>contextual analysis"]
    AI -.-> OUT1

    style AI stroke-dasharray: 5 5
```

Each module does one job:

| Module | Responsibility |
| --- | --- |
| `main.py` | Parses arguments, checks the file is allowed, and runs the scan, sanitize, compare or report action |
| `extractor.py` | Pulls metadata out of each format. Images go through Pillow (EXIF plus decoded GPS), PDFs through pypdf, DOCX through python-docx |
| `detector.py` | Matches field names against a list of known sensitive fields and tags each one with a category |
| `risk_analyzer.py` | Adds up a fixed weight for each category found and maps the total to a risk level |
| `sanitizer.py` | Writes a clean copy. Images are rebuilt from raw pixels, PDFs are rewritten without their info dictionary, and DOCX properties are blanked |
| `comparator.py` | Diffs two metadata dictionaries |
| `reporter.py` | Renders the HTML report, escaping every value so a malicious metadata field can't inject script |
| `config.py` | Shared paths and constants |

### How the score is calculated

Each category counts once, however many fields fall into it:

| Category | Points | Example fields |
| --- | --- | --- |
| Location | 35 | `GPSInfo`, `GPSLatitude`, `GPSLongitude` |
| Identity | 20 | `Author`, `Last Modified By` |
| Device | 10 | Camera `Make`, `Model` |
| Software | 10 | `Software`, `/Creator`, `/Producer` |
| Timestamp | 5 | `Created`, `Modified`, `/CreationDate` |

A score of 60 or more is HIGH, 30 to 59 is MEDIUM, and anything below 30 is LOW. These weights are our own judgement call, not an industry standard. Treat the score as a quick signal, not a measurement.

## Limitations

We'd rather you know where MetaGuard falls short than find out the hard way:

- It only checks a fixed list of field names. A sensitive value in a field we haven't listed won't be flagged.
- DOCX files can also carry metadata in `docProps/app.xml` (company name, application version) and in custom properties. MetaGuard doesn't read or clear those yet.
- When it sanitizes a DOCX, it replaces the dates with 2000-01-01 rather than deleting them, so a cleaned DOCX still scores 5 for timestamps.
- PDF sanitizing removes the document info dictionary but not XMP metadata streams, and it doesn't work on encrypted PDFs.
- Rebuilding an image from its pixels drops its embedded colour profile, and JPEGs are re-encoded at quality 95.
- It only looks at metadata. Names, addresses or faces in the visible content of the file aren't checked.

## Roadmap

**Done (v0.5)**
- [x] Metadata extraction for JPEG, PNG, PDF and DOCX
- [x] Sensitive field detection and weighted risk scoring
- [x] Sanitization with before and after rescanning
- [x] Metadata comparison and HTML reports
- [x] CLI flags alongside the interactive mode
- [x] Test suite and reproducible sample files

**Next (v0.6): close the gaps listed above**
- [ ] Read and clear DOCX `app.xml` and custom properties
- [ ] Remove DOCX dates entirely instead of neutralizing them
- [ ] Strip XMP metadata from PDFs
- [ ] An `--allow-any-path` flag for analyzing files outside `samples/`
- [ ] JSON output, so other tools can consume the results
- [ ] Scanning a whole folder in one go
- [ ] GitHub Actions running the tests on every push

**After that (v0.7): contextual risk analysis with AI.** See the next section.

**Later**
- [ ] More formats: HEIC photos, XLSX, PPTX and MP4
- [ ] Package it so it installs with `pip install metaguard`
- [ ] A small local web interface where you drag a file in and get the report back

## Planned: AI-assisted contextual risk analysis

The current score has an obvious blind spot. It knows *which* fields are present but not what they *mean together*. Some examples it can't catch today:

- A PDF titled "Termination letter" whose author is a named HR employee says far more than either field does alone.
- A run of photos all edited at 2 a.m. reveals someone's routine and roughly what time zone they're in.
- A `Software` field showing a version that's years out of date tells an attacker what to target.
- GPS coordinates that point to a home rather than a public landmark carry a different level of risk.

A fixed weights table can't reason about any of that. A language model can. The plan is an opt-in `--explain` flag that runs after the normal scan:

```bash
python main.py --scan samples/sample.pdf --explain
```

How we intend to build it:

- **Rules stay in charge.** The existing 0–100 score is still computed exactly as it is now. The model adds a written explanation and can suggest raising the level, but it never silently changes the score. If the AI part fails, you still get the normal result.
- **Only metadata goes out, and only after you say yes.** The file itself is never uploaded. MetaGuard sends the extracted findings, shows you exactly what it's about to send, and asks before sending. GPS coordinates are rounded to about 1 km unless you choose otherwise.
- **Grok API first, local model second.** The first backend will use xAI's Grok API through its OpenAI-compatible endpoint, with the key read from an `XAI_API_KEY` environment variable. For people who don't want anything leaving their machine, we'll add a local backend through Ollama. Since this is a privacy tool, local-only will always be an option.
- **Structured output.** The model will be asked to return JSON (combined risks found, suggested level, one-line reason for each) so the result can go straight into the terminal output and the HTML report, not just a blob of text.
- **Tested against fixed cases.** We'll build a set of sample files with known combined risks and check the explanations against them before calling the feature done.

This lives in a new `ai_context.py` module, shown dashed in the architecture diagram above.

## Running the tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests cover risk scoring, sanitizing each format, palette PNGs, overwrite protection and comparison.

## Responsible use

MetaGuard is for files you own or have permission to analyze. Accessing other people's data without authorization may be an offence under Malaysia's Computer Crimes Act 1997 (Act 563) and similar laws elsewhere, which is why the tool asks you to confirm before every run.

## Credits

MetaGuard started as a group project and is maintained in this fork. The original repository is [IkanPausGit/MetaGuard](https://github.com/IkanPausGit/MetaGuard), and everyone who has contributed is listed in the repository's contributor graph.

## License

MIT. See [LICENSE](LICENSE). You can use, modify and redistribute MetaGuard freely, including commercially, as long as the copyright notice comes with it.
