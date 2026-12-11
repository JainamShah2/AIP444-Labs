import base64
import binascii
import re
from pathlib import Path

from .types import (
    DataURI,
    DataURIError,
    MediaType,
    MAX_MEDIA_BYTES,
    get_category,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_DATA_PREFIX = "data:"
_B64_SEP = ";base64,"

# Map every supported MIME string to its MediaType enum member (built once).
_VALID_MIME: dict[str, MediaType] = {mt.value: mt for mt in MediaType}

# Strict canonical standard-Base64 regex.
#
# Rules enforced:
#   • Alphabet: [A-Za-z0-9+/] only  — rejects '-', '_', whitespace, '!', …
#   • Structure: groups of 4, with the final group being one of:
#       {2}== → 1 decoded byte  (the two '=' padding chars are mandatory)
#       {3}=  → 2 decoded bytes (one '=' padding char is mandatory)
#       {4}   → 3 decoded bytes (no padding)
#   • Empty string: does NOT match (the tail group is mandatory)
#   • Length % 4 == 1: impossible to satisfy any tail alternative
#
# Non-canonical padding BITS (e.g. '/x==' instead of '/w==') are NOT caught
# here; they are caught by the decode-and-re-encode round-trip below.
_B64_RE = re.compile(
    r"(?:[A-Za-z0-9+/]{4})*"
    r"(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=|[A-Za-z0-9+/]{4})"
)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _validate_b64(b64_str: str) -> bytes:
    """Validate canonical standard Base64 and return decoded bytes.

    Raises DataURIError if the string is structurally invalid, contains
    non-alphabet characters, has incorrect padding, or carries non-canonical
    padding bits.
    """
    # Layer 1: alphabet + structural padding check via regex.
    if not _B64_RE.fullmatch(b64_str):
        raise DataURIError(
            "Base64 payload is invalid: contains illegal characters or "
            "incorrect padding"
        )

    # Layer 2: decode, then re-encode and compare.
    # base64.b64decode silently accepts non-canonical padding bits; re-encoding
    # the decoded bytes and comparing against the original exposes them.
    # Wrap binascii.Error so that every Base64 failure surfaces as DataURIError,
    # as the contract requires.  In practice the regex catches all structural
    # problems first, but this makes each layer independently correct.
    try:
        decoded = base64.b64decode(b64_str)
    except binascii.Error as exc:
        raise DataURIError("Base64 payload could not be decoded") from exc
    if base64.b64encode(decoded).decode() != b64_str:
        raise DataURIError(
            "Base64 payload has non-canonical padding bits"
        )

    return decoded


# ---------------------------------------------------------------------------
# Internal parse helper
# ---------------------------------------------------------------------------

def _parse_data_uri_impl(uri: str) -> tuple[DataURI, bytes]:
    """Core implementation shared by parse_data_uri and decode_to_bytes.

    Validates the URI and decodes the Base64 payload in a single pass.
    Returns both the DataURI object and the decoded bytes so that
    decode_to_bytes can return them without a redundant second b64decode call.
    """
    # 1. Must start with "data:".
    if not uri.startswith(_DATA_PREFIX):
        raise DataURIError("Data URI must start with 'data:'")

    body = uri[len(_DATA_PREFIX):]

    # 2. Must contain exactly the ";base64," marker (case-sensitive).
    #    split(sep, 1) gives one element when sep is absent; two when present.
    if _B64_SEP not in body:
        raise DataURIError(
            "Data URI must contain ';base64,' (lowercase, no extra parameters)"
        )

    mime_str, b64_str = body.split(_B64_SEP, 1)

    # 3. MIME type must be one of the exact supported strings (case-sensitive).
    if mime_str not in _VALID_MIME:
        raise DataURIError(
            f"Unsupported or invalid MIME type: {mime_str!r}"
        )
    mt = _VALID_MIME[mime_str]

    # 4. Base64 payload: strict canonical validation + decode.
    decoded = _validate_b64(b64_str)

    # 5. Decoded byte length must be in [1, MAX_MEDIA_BYTES].
    # The regex guarantees at least 1 decoded byte (the minimum tail group
    # "AA==" decodes to exactly 1 byte), so only the upper bound is checked.
    byte_len = len(decoded)
    if byte_len > MAX_MEDIA_BYTES:
        raise DataURIError(
            f"Decoded data is {byte_len} bytes; maximum is {MAX_MEDIA_BYTES}"
        )

    obj = DataURI(
        media_type=mt,
        category=get_category(mt),
        base64=b64_str,
        raw=uri,
        byte_length=byte_len,
    )
    return obj, decoded


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_data_uri(uri: str) -> DataURI:
    """Parse the exact URI form specified in CONTRACT.md.

    Validate canonical Base64, supported MIME type, and decoded size.
    Return consistent components, including the decoded byte count.
    Raise DataURIError for invalid input.
    """
    return _parse_data_uri_impl(uri)[0]


def decode_to_bytes(uri: str) -> bytes:
    """Decode a valid Data URI to bytes.

    Raise DataURIError if the URI is invalid.
    """
    # _parse_data_uri_impl validates the URI and decodes the payload in one
    # pass; the bytes are returned directly instead of decoding a second time.
    _, decoded = _parse_data_uri_impl(uri)
    return decoded


def decode_to_file(uri: str, output_path: str | Path) -> None:
    """Validate and decode, then exclusively create the output file.

    Never overwrite an existing file.
    Do not infer MIME type from output_path.
    Do not create missing parent directories.
    Raise DataURIError if invalid; preserve filesystem errors otherwise.
    """
    # Validate the URI *before* touching the filesystem.  If this raises
    # DataURIError the function exits here and no file is created.
    decoded = decode_to_bytes(uri)

    # 'xb': exclusive create + binary write.
    #   • FileExistsError  (OSError) if the file already exists — never overwrites.
    #   • FileNotFoundError (OSError) if the parent directory is missing.
    # Both are subclasses of OSError, not DataURIError, so they propagate as-is.
    path = Path(output_path)
    with open(path, "xb") as fh:
        fh.write(decoded)
