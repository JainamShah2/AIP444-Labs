"""Command-line interface for the Data URI library.

Usage
-----
  python -m src.cli encode <media-file>
  python -m src.cli inspect <data-uri-file>
  python -m src.cli --help

The module deliberately delegates all encoding, MIME-type resolution, Base64
validation, and size-limit enforcement to the public library API (src).
"""

import argparse
import hashlib
import json
import pathlib
import sys

from . import DataURIError, decode_to_bytes, encode_file, parse_data_uri


# ---------------------------------------------------------------------------
# Custom parser: exit 1 (not argparse's default of 2) on argument errors,
# with the usage + error message always written to stderr.
# ---------------------------------------------------------------------------

class _Parser(argparse.ArgumentParser):
    """ArgumentParser subclass that maps all argument errors to exit code 1."""

    def error(self, message: str) -> None:  # type: ignore[override]
        self.print_usage(sys.stderr)
        sys.stderr.write(f"{self.prog}: error: {message}\n")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------

def _cmd_encode(file_path: str) -> int:
    """Read a media file and print its Data URI + trailing newline to stdout."""
    try:
        uri_obj = encode_file(file_path)
    except (DataURIError, OSError) as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 1
    print(uri_obj.raw)
    return 0


def _cmd_inspect(file_path: str) -> int:
    """Read a UTF-8 Data URI file and print a JSON summary + trailing newline."""
    # --- 1. Read in binary mode to detect encoding problems explicitly ---
    try:
        raw_bytes = pathlib.Path(file_path).read_bytes()
    except OSError as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 1

    # --- 2. Reject files that are not valid UTF-8 ---
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        sys.stderr.write(f"Error: file contains invalid UTF-8: {exc}\n")
        return 1

    # --- 3. Strip *only* a single optional trailing \r\n or \n ---
    # Deliberately avoid strip() / rstrip() to catch double-newlines, leading
    # whitespace, and trailing spaces — all of which must be treated as errors.
    if text.endswith("\r\n"):
        text = text[:-2]
    elif text.endswith("\n"):
        text = text[:-1]

    # --- 4. Parse and decode (enforces size limit and all URI validation) ---
    try:
        uri_obj = parse_data_uri(text)
        decoded_bytes = decode_to_bytes(text)
    except DataURIError as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 1

    # --- 5. Emit the JSON object ---
    # sha256 is computed from the decoded media bytes, not the URI/base64 text.
    sha256_hex = hashlib.sha256(decoded_bytes).hexdigest()
    output = {
        "mediaType":  uri_obj.media_type.value,
        "category":   uri_obj.category.value,
        "byteLength": uri_obj.byte_length,
        "sha256":     sha256_hex,
    }
    print(json.dumps(output))
    return 0


# ---------------------------------------------------------------------------
# Parser construction
# ---------------------------------------------------------------------------

def _build_parser() -> _Parser:
    parser = _Parser(
        prog="python -m src.cli",
        description=(
            "Encode media files as Data URIs, or inspect existing Data URI files."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    enc = sub.add_parser(
        "encode",
        help="Read a media file and print its Data URI to stdout.",
    )
    enc.add_argument(
        "file",
        help="Path to the media file to encode.",
    )

    ins = sub.add_parser(
        "inspect",
        help="Read a UTF-8 file containing a Data URI and print JSON to stdout.",
    )
    ins.add_argument(
        "file",
        help="Path to the UTF-8 file containing the Data URI.",
    )

    return parser


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> int:
    """Parse arguments and dispatch to the appropriate subcommand."""
    parser = _build_parser()
    args = parser.parse_args()
    if args.command == "encode":
        return _cmd_encode(args.file)
    return _cmd_inspect(args.file)   # required=True guarantees one of the two


if __name__ == "__main__":
    sys.exit(main())
