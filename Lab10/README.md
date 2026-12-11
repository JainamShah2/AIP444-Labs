# Lab 10 — Python Media Data URI Toolkit

A small Python library and command-line tool for encoding media files as
[Data URIs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Basics_of_HTTP/Data_URLs)
and inspecting existing Data URI files.  
All encoding, validation, and decoding logic lives in the `src/` package; the
CLI delegates entirely to that public API.

---

## Table of Contents

1. [Project layout](#1-project-layout)
2. [Setup](#2-setup)
3. [Running the tests](#3-running-the-tests)
4. [CLI usage](#4-cli-usage)
5. [Data URI format reference](#5-data-uri-format-reference)
6. [Supported MIME types and extensions](#6-supported-mime-types-and-extensions)
7. [Canonical Base64 rules](#7-canonical-base64-rules)
8. [1 MiB decoded-size limit](#8-1-mib-decoded-size-limit)
9. [Limitations](#9-limitations)
10. [File-write safety (`decode_to_file`)](#10-file-write-safety-decode_to_file)
11. [Model used](#11-model-used)

---

## 1. Project layout

```
Lab10/
├── src/
│   ├── __init__.py      # public API re-exports
│   ├── types.py         # DataURI model, MediaType/MediaCategory enums, DataURIError
│   ├── encode.py        # encode_file(), encode_bytes()
│   ├── decode.py        # parse_data_uri(), decode_to_bytes(), decode_to_file()
│   └── cli.py           # python -m src.cli entry point
├── tests/
│   ├── fixtures/
│   │   ├── test.png     # 70-byte 1×1 pixel PNG (read-only)
│   │   ├── test.svg     # 133-byte SVG with UTF-8 emoji (read-only)
│   │   └── bytes.bin    # unsupported extension, used for error-path tests
│   ├── test_encode.py
│   ├── test_decode.py
│   └── test_cli.py
├── pyproject.toml
└── requirements-dev.txt
```

---

## 2. Setup

### Prerequisites

- Python 3.10 or later (tested on 3.14)
- The only non-stdlib runtime dependency is **Pydantic v2**

### Create and activate a virtual environment

```bash
# from the Lab10/ directory
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows (Command Prompt)
.venv\Scripts\activate.bat

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
pip install -r requirements-dev.txt
```

`requirements-dev.txt` includes `pydantic` (runtime) and `pytest` (test-only).  
No other packages are needed; the library and CLI use only the Python standard
library plus Pydantic.

---

## 3. Running the tests

All commands assume the virtual environment is active and you are in `Lab10/`.

```bash
# Run the full test suite (221 tests across encode, decode, and CLI)
python -m pytest

# Run only CLI tests
python -m pytest tests/test_cli.py

# Run with verbose output
python -m pytest -v

# Run a single test by name
python -m pytest tests/test_cli.py::TestInspectNewlineHandling::test_double_trailing_newline_rejected
```

Expected result: **221 passed**.

---

## 4. CLI usage

The CLI is invoked as a Python module so that it works correctly regardless of
how the virtual environment is set up — no entry-point script is required.

### Global help

```
$ python -m src.cli --help

usage: python -m src.cli [-h] {encode,inspect} ...

Encode media files as Data URIs, or inspect existing Data URI files.

positional arguments:
  {encode,inspect}
    encode          Read a media file and print its Data URI to stdout.
    inspect         Read a UTF-8 file containing a Data URI and print JSON
                    to stdout.

options:
  -h, --help        show this help message and exit
```

---

### `encode` — convert a media file to a Data URI

```
python -m src.cli encode <media-file>
```

Reads `<media-file>`, infers the MIME type from its extension, Base64-encodes
the bytes, and prints the complete Data URI followed by a single newline to
**stdout**. Stderr is empty on success; exit code is `0`.

**Example**

```bash
$ python -m src.cli encode tests/fixtures/test.png
data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==

# Capture the URI to a file for later inspection
$ python -m src.cli encode tests/fixtures/test.png > uri.txt
```

**Error cases (exit code `1`, message on stderr, stdout empty)**

```bash
# Missing file
$ python -m src.cli encode ghost.png
Error: [WinError 2] The system cannot find the file specified: 'ghost.png'

# Unsupported extension
$ python -m src.cli encode archive.bin
Error: Unsupported or missing file extension: '.bin'

# Extra argument
$ python -m src.cli encode a.png b.png
usage: python -m src.cli [-h] {encode,inspect} ...
python -m src.cli: error: unrecognized arguments: b.png
```

---

### `inspect` — summarise an existing Data URI file

```
python -m src.cli inspect <data-uri-file>
```

Reads `<data-uri-file>` as strict UTF-8, strips an optional single trailing
`\n` or `\r\n` (nothing more), validates the Data URI, then prints a single
JSON object followed by one newline to **stdout**. Stderr is empty on success;
exit code is `0`.

**JSON keys — always exactly these four, in this order**

| Key | Type | Description |
|---|---|---|
| `mediaType` | string | MIME type (`"image/png"`, etc.) |
| `category` | string | `"image"`, `"audio"`, or `"video"` |
| `byteLength` | integer | Number of decoded media bytes |
| `sha256` | string | 64 lowercase hex digits — SHA-256 of the **decoded bytes** (not the URI or the Base64 text) |

**Example**

```bash
$ python -m src.cli encode tests/fixtures/test.png > uri.txt
$ python -m src.cli inspect uri.txt
{"mediaType": "image/png", "category": "image", "byteLength": 70, "sha256": "6a34118ba2e0bf5da5ab14cb63b121e2e8b2987a876668a9b2f9c30e1357470b"}

# Pretty-print by piping through python -m json.tool
$ python -m src.cli inspect uri.txt | python -m json.tool
{
  "mediaType": "image/png",
  "category": "image",
  "byteLength": 70,
  "sha256": "6a34118ba2e0bf5da5ab14cb63b121e2e8b2987a876668a9b2f9c30e1357470b"
}
```

**Error cases (exit code `1`, message on stderr, stdout empty)**

```bash
# Malformed Data URI
$ echo "not a uri" > bad.txt && python -m src.cli inspect bad.txt
Error: Data URI must start with 'data:'

# File contains non-UTF-8 bytes
$ python -m src.cli inspect binary.dat
Error: file contains invalid UTF-8: 'utf-8' codec can't decode byte 0x80 in position 0: invalid start byte

# Double trailing newline (only one is allowed)
$ printf 'data:image/png;base64,AA==\n\n' > double.txt && python -m src.cli inspect double.txt
Error: Data URI must start with 'data:'
```

---

### Filenames containing spaces

Arguments are always passed as a list — `shell=True` is never used — so
filenames with spaces work without quoting tricks:

```bash
python -m src.cli encode "my photo file.png"
python -m src.cli inspect "my uri file.txt"
```

---

## 5. Data URI format reference

The library accepts and produces **exactly** this form:

```
data:<mime-type>;base64,<payload>
```

| Part | Rule |
|---|---|
| `data:` | Literal prefix, case-sensitive lowercase |
| `<mime-type>` | One of the ten supported MIME strings, exact lowercase |
| `;base64,` | Literal separator, case-sensitive lowercase — no extra parameters |
| `<payload>` | Canonical standard Base64 (see [§7](#7-canonical-base64-rules)) |

**What is rejected**

- `data:image/png;BASE64,…` — uppercase marker
- `data:image/png;charset=utf-8;base64,…` — extra parameters
- `data:image/png,…` — plain-text (non-base64) form
- `data:;base64,…` — omitted MIME type
- `DATA:image/png;base64,…` — uppercase scheme

---

## 6. Supported MIME types and extensions

MIME type is inferred **strictly from the file extension** (case-insensitive).
File content is never inspected.

| Extension(s) | MIME type | Category |
|---|---|---|
| `.png` | `image/png` | image |
| `.jpg`, `.jpeg` | `image/jpeg` | image |
| `.gif` | `image/gif` | image |
| `.webp` | `image/webp` | image |
| `.svg` | `image/svg+xml` | image |
| `.mp3` | `audio/mpeg` | audio |
| `.wav` | `audio/wav` | audio |
| `.ogg` | `audio/ogg` | audio |
| `.mp4` | `video/mp4` | video |
| `.webm` | `video/webm` | video |

Any other extension — including no extension — raises `DataURIError`.  
Only the **final** extension is used: `photo.png.bak` → `.bak` → error.

---

## 7. Canonical Base64 rules

The library enforces the full set of RFC 4648 §4 requirements, going beyond
what Python's `base64.b64decode` checks by default.

**Allowed alphabet**: `A–Z a–z 0–9 + /`  
URL-safe characters (`-` and `_`) are **rejected**.

**Required padding**

| Decoded bytes mod 3 | Trailing padding |
|---|---|
| 0 | none |
| 1 | `==` |
| 2 | `=` |

**Non-canonical padding bits rejected**  
After decoding and re-encoding, the result must equal the original payload
exactly. For example, `/x==` and `YR==` are structurally valid Base64 but
encode different padding bits than their canonical equivalents (`/w==` and
`YQ==`) and are therefore rejected.

**No whitespace, no line breaks**  
Any space, newline, tab, or other non-alphabet character anywhere in the
payload is rejected.

---

## 8. 1 MiB decoded-size limit

The maximum allowed **decoded media size** is **1,048,576 bytes (1 MiB),
inclusive**.

> The limit applies to the decoded bytes, not to the URI string or the
> Base64 text. A URI file for a 1 MiB payload is approximately 1.33 MiB on
> disk (Base64 ≈ 4/3 overhead); this is accepted.

This limit is enforced identically by `encode_file`, `encode_bytes`,
`parse_data_uri`, `decode_to_bytes`, `decode_to_file`, and
`python -m src.cli inspect`.

An empty payload (zero decoded bytes) is also rejected.

---

## 9. Limitations

### MIME type from extension only

The library derives the MIME type from the file's final extension and never
reads the file's contents to determine its actual format.

```
# A JPEG file saved with a .png extension:
$ python -m src.cli encode mislabeled.png
data:image/png;base64,/9j/4AA...   ← labeled image/png, not image/jpeg
```

This is intentional and documented. The library is a byte-faithful transport
layer; format detection and validation are the caller's responsibility.

### SVG files are preserved byte-for-byte

SVG files are encoded and decoded without any XML parsing, sanitisation, or
normalisation. Malformed XML, embedded scripts, and external entity references
pass through unchanged. If you are serving SVG to a browser, sanitise the
content with a dedicated SVG library **before** encoding.

---

## 10. File-write safety (`decode_to_file`)

`decode_to_file(uri, output_path)` uses **exclusive creation** (`open(path, "xb")`)
to write the decoded bytes:

- If `output_path` already exists → `FileExistsError` is raised; the
  existing file is **never overwritten**.
- The URI is **fully validated before any file is created**; a bad URI leaves
  no partial file on disk.
- If the parent directory does not exist → `FileNotFoundError` (the library
  does not create intermediate directories).

These are OS-level filesystem errors (`OSError` subclasses), not
`DataURIError`, so callers can distinguish I/O problems from URI problems.

---

## 11. Model used

**`anthropic/claude-sonnet-4.6`** (via OpenRouter)

Claude Sonnet 4.6 was chosen for this lab because:

- **Specification fidelity.** The lab centres on a detailed `CONTRACT.md` with
  precise rules (exact lowercase spellings, non-canonical Base64 bit patterns,
  one-newline-only stripping). Sonnet 4.6 reliably maps dense written
  requirements into code without drifting or over-generalising.

- **Test-first reasoning.** Writing `test_cli.py` before `cli.py` required
  predicting subtle failure modes (double newlines catching `rstrip()` abuse,
  CRLF vs LF on Windows, the URI file size vs decoded-bytes size distinction)
  and expressing each as a precisely scoped assertion. The model handled this
  planning-then-implementation pattern well in a single context window.

- **Standard-library discipline.** The implementation had to use only
  `argparse`, `hashlib`, `json`, `pathlib`, and `sys` on top of the existing
  `src` package. The model respected this constraint throughout and did not
  introduce external dependencies.

- **Cost-to-quality balance.** Sonnet 4.6 delivers near-Opus reasoning quality
  for coding and specification-following tasks at a significantly lower cost
  per token, making it appropriate for iterative lab work where many
  back-and-forth turns are expected.
