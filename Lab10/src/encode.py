from pathlib import Path
from .types import DataURI


def encode_file(file_path: str | Path) -> DataURI:
    """Read a file and return a DataURI.

    Infer MIME type from the final extension, case-insensitively.
    Raise DataURIError for unsupported extensions, empty files,
    or content larger than MAX_MEDIA_BYTES.
    Preserve ordinary filesystem errors.
    """
    raise NotImplementedError


def encode_bytes(data: bytes, mime_type: str) -> DataURI:
    """Encode raw bytes using a supported MIME type.

    Raise DataURIError for unsupported MIME types, empty data,
    or content larger than MAX_MEDIA_BYTES.
    """
    raise NotImplementedError