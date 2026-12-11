from enum import Enum
from pydantic import BaseModel, Field, field_validator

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