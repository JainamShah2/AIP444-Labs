import base64 as _base64
import binascii
from enum import Enum
from pydantic import BaseModel, Field, field_validator, model_validator

MAX_MEDIA_BYTES = 1_048_576


class DataURIError(ValueError):
    """Invalid media data or an unsupported media type/extension."""


class MediaType(str, Enum):
    """All MIME types supported by this library."""

    # Python 3.12+ changed str+Enum formatting so that f"{member}" returns
    # "ClassName.NAME" rather than the string value.  Restore the pre-3.12
    # behaviour so that f"{MediaType.PNG}" == "image/png" everywhere,
    # including inside f-strings used in tests and in DataURI.raw.
    def __str__(self) -> str:          # type: ignore[override]
        return self.value

    def __format__(self, format_spec: str) -> str:   # type: ignore[override]
        return self.value.__format__(format_spec)

    PNG = "image/png"
    JPEG = "image/jpeg"
    GIF = "image/gif"
    WEBP = "image/webp"
    SVG = "image/svg+xml"
    MP3 = "audio/mpeg"
    WAV = "audio/wav"
    OGG = "audio/ogg"
    MP4 = "video/mp4"
    WEBM = "video/webm"


class MediaCategory(str, Enum):
    """The three supported media categories."""
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"


class DataURI(BaseModel):
    """Structural validation for a parsed Data URI."""
    media_type: MediaType
    category: MediaCategory
    base64: str = Field(min_length=1)
    raw: str
    byte_length: int = Field(
        strict=True,
        ge=1,
        le=MAX_MEDIA_BYTES,
    )

    @field_validator("raw")
    @classmethod
    def raw_starts_with_data(cls, value: str) -> str:
        if not value.startswith("data:"):
            raise ValueError("raw must start with 'data:'")
        return value

    @model_validator(mode="after")
    def check_cross_field_consistency(self) -> "DataURI":
        """Enforce that all fields are mutually consistent.

        Runs after every individual field validator; raises ValueError
        (Pydantic wraps it in ValidationError) if any invariant is broken.
        Guards against direct construction with mismatched fields — the public
        API (encode_*, parse_data_uri) always produces consistent objects.
        """
        # (1) category must match the MIME-type prefix.
        # get_category is defined at module level after this class; name
        # resolution happens at call time so it is always available.
        expected_category = get_category(self.media_type)
        if self.category != expected_category:
            raise ValueError(
                f"category {self.category.value!r} is inconsistent with "
                f"media_type {self.media_type.value!r}"
            )

        # (2) raw must equal the canonical URI form for these components.
        expected_raw = f"data:{self.media_type.value};base64,{self.base64}"
        if self.raw != expected_raw:
            raise ValueError(
                "raw does not match canonical form "
                "'data:<media_type>;base64,<base64>'"
            )

        # (3) byte_length must equal the actual decoded byte count.
        try:
            actual_len = len(_base64.b64decode(self.base64, validate=True))
        except binascii.Error:
            raise ValueError("base64 field is not valid standard Base64")
        if actual_len != self.byte_length:
            raise ValueError(
                f"byte_length {self.byte_length} does not match "
                f"actual decoded length {actual_len}"
            )

        return self


EXTENSION_TO_MIME: dict[str, MediaType] = {
    "png": MediaType.PNG,
    "jpg": MediaType.JPEG,
    "jpeg": MediaType.JPEG,
    "gif": MediaType.GIF,
    "webp": MediaType.WEBP,
    "svg": MediaType.SVG,
    "mp3": MediaType.MP3,
    "wav": MediaType.WAV,
    "ogg": MediaType.OGG,
    "mp4": MediaType.MP4,
    "webm": MediaType.WEBM,
}


def get_category(mime_type: MediaType) -> MediaCategory:
    """Extract the category from a supported MIME type."""
    return MediaCategory(mime_type.value.split("/")[0])