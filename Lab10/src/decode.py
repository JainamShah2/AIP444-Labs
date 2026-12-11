from pathlib import Path
from .types import DataURI


def parse_data_uri(uri: str) -> DataURI:
    """Parse the exact URI form specified in CONTRACT.md.

    Validate canonical Base64, supported MIME type, and decoded size.
    Return consistent components, including the decoded byte count.
    Raise DataURIError for invalid input.
    """
    raise NotImplementedError


def decode_to_bytes(uri: str) -> bytes:
    """Decode a valid Data URI to bytes.

    Raise DataURIError if the URI is invalid.
    """
    raise NotImplementedError


def decode_to_file(uri: str, output_path: str | Path) -> None:
    """Validate and decode, then exclusively create the output file.

    Never overwrite an existing file.
    Do not infer MIME type from output_path.
    Do not create missing parent directories.
    Raise DataURIError if invalid; preserve filesystem errors otherwise.
    """
    raise NotImplementedError