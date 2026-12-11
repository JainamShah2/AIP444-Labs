import base64
from pathlib import Path

from .types import (
    DataURI,
    DataURIError,
    MediaType,
    EXTENSION_TO_MIME,
    MAX_MEDIA_BYTES,
    get_category,
)

# Exact set of MIME type strings accepted by encode_bytes.
# Keys are the .value strings from the MediaType enum ("image/png", etc.)
_VALID_MIME: dict[str, MediaType] = {mt.value: mt for mt in MediaType}


def encode_bytes(data: bytes, mime_type: str) -> DataURI:
    """Encode raw bytes using a supported MIME type.

    Raise DataURIError for unsupported MIME types, empty data,
    or content larger than MAX_MEDIA_BYTES.
    """
    # Validate MIME type (exact, case-sensitive match against enum values).
    if mime_type not in _VALID_MIME:
        raise DataURIError(f"Unsupported or invalid MIME type: {mime_type!r}")
    mt = _VALID_MIME[mime_type]

    # Validate byte length.
    byte_len = len(data)
    if byte_len < 1:
        raise DataURIError("Data must not be empty")
    if byte_len > MAX_MEDIA_BYTES:
        raise DataURIError(
            f"Data is {byte_len} bytes; maximum is {MAX_MEDIA_BYTES}"
        )

    # Encode using the standard (non-URL-safe) Base64 alphabet; b64encode
    # never inserts line breaks, so the output is always a single clean line.
    b64 = base64.b64encode(data).decode()  # ASCII only, safe str conversion
    raw = f"data:{mt.value};base64,{b64}"

    return DataURI(
        media_type=mt,
        category=get_category(mt),
        base64=b64,
        raw=raw,
        byte_length=byte_len,
    )


def encode_file(file_path: str | Path) -> DataURI:
    """Read a file and return a DataURI.

    Infer MIME type from the final extension, case-insensitively.
    Raise DataURIError for unsupported extensions, empty files,
    or content larger than MAX_MEDIA_BYTES.
    Preserve ordinary filesystem errors.
    """
    path = Path(file_path)

    # Derive extension: strip leading dot, normalise to lowercase.
    # Path("noext").suffix == "", so lstrip gives "" which is not in the map.
    ext = path.suffix.lstrip(".").lower()
    if not ext or ext not in EXTENSION_TO_MIME:
        raise DataURIError(
            f"Unsupported or missing file extension: {path.suffix!r}"
        )
    mt = EXTENSION_TO_MIME[ext]

    # Fast rejection: check the declared file size before reading into memory.
    # This avoids allocating a multi-GiB buffer only to discard it.
    # stat() raises OSError for missing/unreadable paths; that propagates
    # unchanged as a filesystem error, consistent with the contract.
    # The post-read check below remains authoritative: if the file grows
    # between stat() and read_bytes() the size limit is still enforced.
    file_stat = path.stat()
    if file_stat.st_size > MAX_MEDIA_BYTES:
        raise DataURIError(
            f"File is {file_stat.st_size} bytes; maximum is {MAX_MEDIA_BYTES}"
        )

    # Read the file in binary mode; let any OSError propagate unmodified.
    data = path.read_bytes()

    # Validate byte length.
    byte_len = len(data)
    if byte_len < 1:
        raise DataURIError(f"File is empty: {path}")
    if byte_len > MAX_MEDIA_BYTES:
        raise DataURIError(
            f"File is {byte_len} bytes; maximum is {MAX_MEDIA_BYTES}"
        )

    b64 = base64.b64encode(data).decode()
    raw = f"data:{mt.value};base64,{b64}"

    return DataURI(
        media_type=mt,
        category=get_category(mt),
        base64=b64,
        raw=raw,
        byte_length=byte_len,
    )
