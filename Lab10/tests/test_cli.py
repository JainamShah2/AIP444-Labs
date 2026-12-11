"""
Tests for `python -m src.cli encode <file>` and `python -m src.cli inspect <file>`.

Every test invokes the CLI as a fresh subprocess so the full process boundary is
crossed.  No test reads CLI stdout to build input for another CLI call; every
oracle is computed directly from the fixture bytes loaded at import time.

Groups
------
A  encode: successful PNG and SVG
B  inspect: successfully inspect independently constructed Data URIs
C  inspect: newline / whitespace stripping of input file
D  --help
E  Argument errors  (exit 1, usage on stderr, empty stdout)
F  Runtime / input errors  (exit 1, helpful message on stderr, no traceback,
                            empty stdout) + filenames with spaces + size limits
"""

import base64
import hashlib
import json
import pathlib
import re
import subprocess
import sys

import pytest

# ---------------------------------------------------------------------------
# Module-level constants (computed once at import time)
# ---------------------------------------------------------------------------

FIXTURES  = pathlib.Path(__file__).parent / "fixtures"
REPO_ROOT = pathlib.Path(__file__).parent.parent  # Lab10/ — contains src/

PNG_BYTES = (FIXTURES / "test.png").read_bytes()   # 70 bytes
SVG_BYTES = (FIXTURES / "test.svg").read_bytes()   # 133 bytes; contains UTF-8 emoji

PNG_B64 = base64.b64encode(PNG_BYTES).decode()
SVG_B64 = base64.b64encode(SVG_BYTES).decode()

# Data URIs constructed independently of the CLI — never from CLI output
PNG_URI = f"data:image/png;base64,{PNG_B64}"
SVG_URI = f"data:image/svg+xml;base64,{SVG_B64}"

# SHA-256 of decoded *bytes*, per CONTRACT inspect spec
PNG_SHA256 = hashlib.sha256(PNG_BYTES).hexdigest()
SVG_SHA256 = hashlib.sha256(SVG_BYTES).hexdigest()

MAX_MEDIA_BYTES = 1_048_576  # CONTRACT §size-limit


# ---------------------------------------------------------------------------
# Subprocess helper
# ---------------------------------------------------------------------------

def run(*args: str) -> subprocess.CompletedProcess:
    """Run `python -m src.cli <args>` without a shell; capture all I/O.

    Passing args as a list (never shell=True) is what makes filenames
    containing spaces pass through to sys.argv intact (Group F6).
    """
    return subprocess.run(
        [sys.executable, "-m", "src.cli", *args],
        cwd=REPO_ROOT,
        capture_output=True,
    )


# ===========================================================================
# Group A — encode: successful PNG and SVG
# ===========================================================================

class TestEncodeSuccess:
    """encode must print the Data URI + one trailing newline to stdout,
    keep stderr empty, and exit 0."""

    # --- PNG ---

    def test_encode_png_exit_code_0(self):
        result = run("encode", str(FIXTURES / "test.png"))
        assert result.returncode == 0

    def test_encode_png_stderr_empty(self):
        result = run("encode", str(FIXTURES / "test.png"))
        assert result.stderr == b""

    def test_encode_png_stdout_exact_prefix_and_single_trailing_newline(self):
        result = run("encode", str(FIXTURES / "test.png"))
        # Exactly one trailing newline — no CRLF, no double newline
        assert result.stdout.endswith(b"\n")
        uri_bytes = result.stdout[:-1]
        # No additional newline anywhere in the URI itself
        assert b"\n" not in uri_bytes
        # Exact PNG Data URI prefix
        assert uri_bytes.startswith(b"data:image/png;base64,")

    def test_encode_png_decoded_bytes_match_fixture(self):
        result  = run("encode", str(FIXTURES / "test.png"))
        uri     = result.stdout.rstrip(b"\n").decode()
        payload = uri.split(",", 1)[1]
        assert base64.b64decode(payload) == PNG_BYTES

    # --- SVG ---

    def test_encode_svg_exit_code_0(self):
        result = run("encode", str(FIXTURES / "test.svg"))
        assert result.returncode == 0

    def test_encode_svg_stderr_empty(self):
        result = run("encode", str(FIXTURES / "test.svg"))
        assert result.stderr == b""

    def test_encode_svg_stdout_exact_prefix_and_single_trailing_newline(self):
        result = run("encode", str(FIXTURES / "test.svg"))
        assert result.stdout.endswith(b"\n")
        uri_bytes = result.stdout[:-1]
        # No extra newline in the URI
        assert b"\n" not in uri_bytes
        # Exact SVG Data URI prefix
        assert uri_bytes.startswith(b"data:image/svg+xml;base64,")

    def test_encode_svg_decoded_bytes_match_fixture(self):
        result  = run("encode", str(FIXTURES / "test.svg"))
        uri     = result.stdout.rstrip(b"\n").decode()
        payload = uri.split(",", 1)[1]
        assert base64.b64decode(payload) == SVG_BYTES


# ===========================================================================
# Group B — inspect: independently constructed Data URIs
# ===========================================================================

class TestInspectSuccess:
    """inspect must write JSON + one trailing newline to stdout with the
    exact four keys: mediaType, category, byteLength, sha256.

    Every URI written to a temp file is built from raw fixture bytes in
    *this* module — never read back from CLI stdout."""

    # --- PNG ---

    def test_inspect_png_exit_code_0(self, tmp_path):
        p = tmp_path / "png.txt"
        p.write_bytes(PNG_URI.encode() + b"\n")
        assert run("inspect", str(p)).returncode == 0

    def test_inspect_png_stderr_empty(self, tmp_path):
        p = tmp_path / "png.txt"
        p.write_bytes(PNG_URI.encode() + b"\n")
        assert run("inspect", str(p)).stderr == b""

    def test_inspect_png_stdout_valid_json_plus_newline(self, tmp_path):
        p = tmp_path / "png.txt"
        p.write_bytes(PNG_URI.encode() + b"\n")
        result = run("inspect", str(p))
        assert result.stdout.endswith(b"\n")
        json.loads(result.stdout)  # must not raise

    def test_inspect_png_json_has_exact_keys(self, tmp_path):
        p = tmp_path / "png.txt"
        p.write_bytes(PNG_URI.encode() + b"\n")
        data = json.loads(run("inspect", str(p)).stdout)
        assert set(data.keys()) == {"mediaType", "category", "byteLength", "sha256"}

    def test_inspect_png_media_type(self, tmp_path):
        p = tmp_path / "png.txt"
        p.write_bytes(PNG_URI.encode() + b"\n")
        data = json.loads(run("inspect", str(p)).stdout)
        assert data["mediaType"] == "image/png"

    def test_inspect_png_category(self, tmp_path):
        p = tmp_path / "png.txt"
        p.write_bytes(PNG_URI.encode() + b"\n")
        data = json.loads(run("inspect", str(p)).stdout)
        assert data["category"] == "image"

    def test_inspect_png_byte_length(self, tmp_path):
        p = tmp_path / "png.txt"
        p.write_bytes(PNG_URI.encode() + b"\n")
        data = json.loads(run("inspect", str(p)).stdout)
        assert data["byteLength"] == len(PNG_BYTES)  # 70

    def test_inspect_png_sha256(self, tmp_path):
        p = tmp_path / "png.txt"
        p.write_bytes(PNG_URI.encode() + b"\n")
        data = json.loads(run("inspect", str(p)).stdout)
        assert data["sha256"] == PNG_SHA256

    def test_inspect_png_sha256_is_64_lowercase_hex(self, tmp_path):
        p = tmp_path / "png.txt"
        p.write_bytes(PNG_URI.encode() + b"\n")
        data = json.loads(run("inspect", str(p)).stdout)
        assert re.fullmatch(r"[0-9a-f]{64}", data["sha256"]) is not None

    # --- SVG ---

    def test_inspect_svg_exit_code_0(self, tmp_path):
        p = tmp_path / "svg.txt"
        p.write_bytes(SVG_URI.encode() + b"\n")
        assert run("inspect", str(p)).returncode == 0

    def test_inspect_svg_stderr_empty(self, tmp_path):
        p = tmp_path / "svg.txt"
        p.write_bytes(SVG_URI.encode() + b"\n")
        assert run("inspect", str(p)).stderr == b""

    def test_inspect_svg_media_type(self, tmp_path):
        p = tmp_path / "svg.txt"
        p.write_bytes(SVG_URI.encode() + b"\n")
        data = json.loads(run("inspect", str(p)).stdout)
        assert data["mediaType"] == "image/svg+xml"

    def test_inspect_svg_category(self, tmp_path):
        p = tmp_path / "svg.txt"
        p.write_bytes(SVG_URI.encode() + b"\n")
        data = json.loads(run("inspect", str(p)).stdout)
        assert data["category"] == "image"

    def test_inspect_svg_byte_length(self, tmp_path):
        p = tmp_path / "svg.txt"
        p.write_bytes(SVG_URI.encode() + b"\n")
        data = json.loads(run("inspect", str(p)).stdout)
        assert data["byteLength"] == len(SVG_BYTES)  # 133

    def test_inspect_svg_sha256(self, tmp_path):
        p = tmp_path / "svg.txt"
        p.write_bytes(SVG_URI.encode() + b"\n")
        data = json.loads(run("inspect", str(p)).stdout)
        assert data["sha256"] == SVG_SHA256


# ===========================================================================
# Group C — inspect: newline / whitespace stripping of input file
# ===========================================================================

class TestInspectNewlineHandling:
    """CONTRACT: strip only an optional trailing \\n or \\r\\n; never strip()."""

    def _write(self, tmp_path: pathlib.Path, content: bytes) -> pathlib.Path:
        p = tmp_path / "uri.txt"
        p.write_bytes(content)
        return p

    def test_no_trailing_newline_accepted(self, tmp_path):
        p = self._write(tmp_path, PNG_URI.encode())
        result = run("inspect", str(p))
        assert result.returncode == 0
        assert result.stderr == b""

    def test_trailing_lf_accepted(self, tmp_path):
        p = self._write(tmp_path, PNG_URI.encode() + b"\n")
        result = run("inspect", str(p))
        assert result.returncode == 0
        assert result.stderr == b""

    def test_trailing_crlf_accepted(self, tmp_path):
        p = self._write(tmp_path, PNG_URI.encode() + b"\r\n")
        result = run("inspect", str(p))
        assert result.returncode == 0
        assert result.stderr == b""

    def test_lf_and_crlf_produce_identical_json(self, tmp_path):
        p_lf   = tmp_path / "lf.txt"
        p_crlf = tmp_path / "crlf.txt"
        p_lf.write_bytes(PNG_URI.encode() + b"\n")
        p_crlf.write_bytes(PNG_URI.encode() + b"\r\n")
        result_lf   = run("inspect", str(p_lf))
        result_crlf = run("inspect", str(p_crlf))
        assert result_lf.returncode == 0
        assert result_crlf.returncode == 0
        assert json.loads(result_lf.stdout) == json.loads(result_crlf.stdout)

    def test_double_trailing_newline_rejected(self, tmp_path):
        # \n\n: only one optional trailing newline is allowed.  The second \n
        # is part of the string, making the URI malformed.
        # Catches over-stripping with rstrip() or strip().
        p = self._write(tmp_path, PNG_URI.encode() + b"\n\n")
        result = run("inspect", str(p))
        assert result.returncode == 1
        assert result.stdout == b""

    def test_leading_space_rejected(self, tmp_path):
        p = self._write(tmp_path, b" " + PNG_URI.encode())
        result = run("inspect", str(p))
        assert result.returncode == 1
        assert result.stdout == b""

    def test_trailing_space_rejected(self, tmp_path):
        p = self._write(tmp_path, PNG_URI.encode() + b" ")
        result = run("inspect", str(p))
        assert result.returncode == 1
        assert result.stdout == b""

    def test_leading_newline_rejected(self, tmp_path):
        # Only *trailing* newlines are stripped; a leading \n is not a
        # valid Data URI prefix and must cause an error.
        p = self._write(tmp_path, b"\n" + PNG_URI.encode())
        result = run("inspect", str(p))
        assert result.returncode == 1
        assert result.stdout == b""


# ===========================================================================
# Group D — --help
# ===========================================================================

class TestHelp:

    def test_help_exit_code_0(self):
        assert run("--help").returncode == 0

    def test_help_stdout_mentions_subcommands(self):
        result = run("--help")
        assert b"encode"  in result.stdout
        assert b"inspect" in result.stdout

    def test_help_stderr_empty(self):
        assert run("--help").stderr == b""


# ===========================================================================
# Group E — argument errors: exit 1, usage on stderr, empty stdout
# ===========================================================================

class TestArgumentErrors:
    """
    For every argument-error case three conditions must hold:
      returncode == 1
      stdout     == b""
      stderr contains the relevant subcommand name(s), confirming that
      a usage / error message was printed rather than nothing.
    """

    # --- no arguments ---

    def test_no_args_exit_1(self):
        assert run().returncode == 1

    def test_no_args_stdout_empty(self):
        assert run().stdout == b""

    def test_no_args_usage_on_stderr(self):
        result = run()
        assert b"encode"  in result.stderr
        assert b"inspect" in result.stderr

    # --- unknown subcommand ---

    def test_unknown_subcommand_exit_1(self):
        assert run("frobnicate").returncode == 1

    def test_unknown_subcommand_stdout_empty(self):
        assert run("frobnicate").stdout == b""

    def test_unknown_subcommand_usage_on_stderr(self):
        # argparse lists the valid choices, so both names must appear
        result = run("frobnicate")
        assert b"encode"  in result.stderr
        assert b"inspect" in result.stderr

    # --- encode: missing operand ---

    def test_encode_missing_operand_exit_1(self):
        assert run("encode").returncode == 1

    def test_encode_missing_operand_stdout_empty(self):
        assert run("encode").stdout == b""

    def test_encode_missing_operand_usage_on_stderr(self):
        # Subparser usage for encode at minimum contains "encode"
        assert b"encode" in run("encode").stderr

    # --- inspect: missing operand ---

    def test_inspect_missing_operand_exit_1(self):
        assert run("inspect").returncode == 1

    def test_inspect_missing_operand_stdout_empty(self):
        assert run("inspect").stdout == b""

    def test_inspect_missing_operand_usage_on_stderr(self):
        assert b"inspect" in run("inspect").stderr

    # --- encode: extra operand ---

    def test_encode_extra_operand_exit_1(self):
        assert run("encode", "a.png", "b.png").returncode == 1

    def test_encode_extra_operand_stdout_empty(self):
        assert run("encode", "a.png", "b.png").stdout == b""

    def test_encode_extra_operand_usage_on_stderr(self):
        assert b"encode" in run("encode", "a.png", "b.png").stderr

    # --- inspect: extra operand ---

    def test_inspect_extra_operand_exit_1(self):
        assert run("inspect", "a.txt", "b.txt").returncode == 1

    def test_inspect_extra_operand_stdout_empty(self):
        assert run("inspect", "a.txt", "b.txt").stdout == b""

    def test_inspect_extra_operand_usage_on_stderr(self):
        assert b"inspect" in run("inspect", "a.txt", "b.txt").stderr


# ===========================================================================
# Group F — runtime / input errors
# ===========================================================================

class TestRuntimeErrors:
    """
    Every runtime-error case must satisfy:
      returncode == 1
      stdout     == b""
      len(stderr) > 0          (a human-readable message is present)
      b"Traceback" not in stderr  (no Python stack trace)

    F6 (filenames with spaces) is a *success* case that proves the CLI
    never passes arguments through a shell.
    F7 (size boundary) proves the 1 MiB limit is on decoded bytes,
    not on the URI text-file size.
    """

    # F1 – encode: missing file -------------------------------------------------

    def test_encode_missing_file_exit_1(self, tmp_path):
        assert run("encode", str(tmp_path / "ghost.png")).returncode == 1

    def test_encode_missing_file_stdout_empty(self, tmp_path):
        assert run("encode", str(tmp_path / "ghost.png")).stdout == b""

    def test_encode_missing_file_stderr_has_message(self, tmp_path):
        assert len(run("encode", str(tmp_path / "ghost.png")).stderr) > 0

    def test_encode_missing_file_no_traceback(self, tmp_path):
        assert b"Traceback" not in run("encode", str(tmp_path / "ghost.png")).stderr

    # F2 – encode: unsupported extension ----------------------------------------

    def test_encode_unsupported_extension_exit_1(self, tmp_path):
        p = tmp_path / "data.bin"
        p.write_bytes(PNG_BYTES)
        assert run("encode", str(p)).returncode == 1

    def test_encode_unsupported_extension_stdout_empty(self, tmp_path):
        p = tmp_path / "data.bin"
        p.write_bytes(PNG_BYTES)
        assert run("encode", str(p)).stdout == b""

    def test_encode_unsupported_extension_stderr_has_message(self, tmp_path):
        p = tmp_path / "data.bin"
        p.write_bytes(PNG_BYTES)
        assert len(run("encode", str(p)).stderr) > 0

    def test_encode_unsupported_extension_no_traceback(self, tmp_path):
        p = tmp_path / "data.bin"
        p.write_bytes(PNG_BYTES)
        assert b"Traceback" not in run("encode", str(p)).stderr

    # F3 – inspect: malformed Data URI ------------------------------------------

    def test_inspect_malformed_uri_exit_1(self, tmp_path):
        p = tmp_path / "bad.txt"
        p.write_bytes(b"not a valid data URI")
        assert run("inspect", str(p)).returncode == 1

    def test_inspect_malformed_uri_stdout_empty(self, tmp_path):
        p = tmp_path / "bad.txt"
        p.write_bytes(b"not a valid data URI")
        assert run("inspect", str(p)).stdout == b""

    def test_inspect_malformed_uri_stderr_has_message(self, tmp_path):
        p = tmp_path / "bad.txt"
        p.write_bytes(b"not a valid data URI")
        assert len(run("inspect", str(p)).stderr) > 0

    def test_inspect_malformed_uri_no_traceback(self, tmp_path):
        p = tmp_path / "bad.txt"
        p.write_bytes(b"not a valid data URI")
        assert b"Traceback" not in run("inspect", str(p)).stderr

    # F4 – inspect: invalid UTF-8 bytes in file ----------------------------------

    def test_inspect_invalid_utf8_exit_1(self, tmp_path):
        p = tmp_path / "bad.txt"
        p.write_bytes(b"\x80\x81\x82\xff")
        assert run("inspect", str(p)).returncode == 1

    def test_inspect_invalid_utf8_stdout_empty(self, tmp_path):
        p = tmp_path / "bad.txt"
        p.write_bytes(b"\x80\x81\x82\xff")
        assert run("inspect", str(p)).stdout == b""

    def test_inspect_invalid_utf8_stderr_has_message(self, tmp_path):
        p = tmp_path / "bad.txt"
        p.write_bytes(b"\x80\x81\x82\xff")
        assert len(run("inspect", str(p)).stderr) > 0

    def test_inspect_invalid_utf8_no_traceback(self, tmp_path):
        p = tmp_path / "bad.txt"
        p.write_bytes(b"\x80\x81\x82\xff")
        assert b"Traceback" not in run("inspect", str(p)).stderr

    # F5 – inspect: missing file -------------------------------------------------

    def test_inspect_missing_file_exit_1(self, tmp_path):
        assert run("inspect", str(tmp_path / "ghost.txt")).returncode == 1

    def test_inspect_missing_file_stdout_empty(self, tmp_path):
        assert run("inspect", str(tmp_path / "ghost.txt")).stdout == b""

    def test_inspect_missing_file_stderr_has_message(self, tmp_path):
        assert len(run("inspect", str(tmp_path / "ghost.txt")).stderr) > 0

    def test_inspect_missing_file_no_traceback(self, tmp_path):
        assert b"Traceback" not in run("inspect", str(tmp_path / "ghost.txt")).stderr

    # F6 – filenames containing spaces (success, not error) ----------------------

    def test_encode_filename_with_spaces_exit_0(self, tmp_path):
        p = tmp_path / "my photo file.png"
        p.write_bytes(PNG_BYTES)
        result = run("encode", str(p))
        assert result.returncode == 0
        assert result.stderr == b""
        payload = result.stdout.rstrip(b"\n").decode().split(",", 1)[1]
        assert base64.b64decode(payload) == PNG_BYTES

    def test_inspect_filename_with_spaces_exit_0(self, tmp_path):
        p = tmp_path / "my uri file.txt"
        p.write_bytes(PNG_URI.encode() + b"\n")
        result = run("inspect", str(p))
        assert result.returncode == 0
        assert result.stderr == b""
        data = json.loads(result.stdout)
        assert data["byteLength"] == len(PNG_BYTES)

    # F7 – inspect: 1 MiB decoded-payload size boundary -------------------------
    # The URI text file for the 1 MiB case is ~1.33 MiB (base64 overhead),
    # which exceeds 1 MiB.  The CONTRACT limit applies to decoded bytes only.

    def test_inspect_exactly_one_mib_decoded_payload_exit_0(self, tmp_path):
        big_b64 = base64.b64encode(b"\x00" * MAX_MEDIA_BYTES).decode()
        uri = f"data:image/png;base64,{big_b64}"
        p = tmp_path / "big.txt"
        p.write_bytes(uri.encode() + b"\n")
        result = run("inspect", str(p))
        assert result.returncode == 0
        assert result.stderr == b""

    def test_inspect_one_over_one_mib_decoded_payload_exit_1(self, tmp_path):
        over_b64 = base64.b64encode(b"\x00" * (MAX_MEDIA_BYTES + 1)).decode()
        uri = f"data:image/png;base64,{over_b64}"
        p = tmp_path / "toobig.txt"
        p.write_bytes(uri.encode() + b"\n")
        result = run("inspect", str(p))
        assert result.returncode == 1
        assert result.stdout == b""
        assert b"Traceback" not in result.stderr
