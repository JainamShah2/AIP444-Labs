"""
Tests for encode_file, encode_bytes, EXTENSION_TO_MIME, and MAX_MEDIA_BYTES.

Fixture files in tests/fixtures/ are opened read-only.
Every generated or written file uses the pytest tmp_path fixture.
"""
import base64
import pathlib
import re

import pytest

from src import (
    encode_file,
    encode_bytes,
    DataURIError,
    MediaType,
    MediaCategory,
    EXTENSION_TO_MIME,
    MAX_MEDIA_BYTES,
)

# ---------------------------------------------------------------------------
# Shared read-only fixture data (computed once at import time)
# ---------------------------------------------------------------------------
FIXTURES = pathlib.Path(__file__).parent / "fixtures"
PNG_PATH = FIXTURES / "test.png"
SVG_PATH = FIXTURES / "test.svg"
BIN_PATH = FIXTURES / "bytes.bin"   # unsupported extension

PNG_BYTES = PNG_PATH.read_bytes()   # 70 bytes
SVG_BYTES = SVG_PATH.read_bytes()   # 133 bytes

PNG_B64 = base64.b64encode(PNG_BYTES).decode()
SVG_B64 = base64.b64encode(SVG_BYTES).decode()


# ===========================================================================
# Group 10 – EXTENSION_TO_MIME mapping and MAX_MEDIA_BYTES constant
# ===========================================================================
class TestExtensionToMime:
    """EXTENSION_TO_MIME must have exactly 11 entries, no leading dots,
    covering all 10 supported MIME types."""

    # The full expected mapping (11 extensions, 10 distinct MIME types)
    EXPECTED: dict[str, MediaType] = {
        "jpg":  MediaType.JPEG,
        "jpeg": MediaType.JPEG,
        "png":  MediaType.PNG,
        "gif":  MediaType.GIF,
        "webp": MediaType.WEBP,
        "svg":  MediaType.SVG,
        "mp3":  MediaType.MP3,
        "wav":  MediaType.WAV,
        "ogg":  MediaType.OGG,
        "mp4":  MediaType.MP4,
        "webm": MediaType.WEBM,
    }

    def test_exactly_eleven_entries(self):
        assert len(EXTENSION_TO_MIME) == 11

    def test_no_leading_dot_on_any_key(self):
        for key in EXTENSION_TO_MIME:
            assert not key.startswith("."), f"key has unexpected leading dot: {key!r}"

    def test_all_expected_extensions_present(self):
        for ext in self.EXPECTED:
            assert ext in EXTENSION_TO_MIME, f"missing extension: {ext!r}"

    @pytest.mark.parametrize("ext,expected_mime", [
        ("jpg",  MediaType.JPEG),
        ("jpeg", MediaType.JPEG),
        ("png",  MediaType.PNG),
        ("gif",  MediaType.GIF),
        ("webp", MediaType.WEBP),
        ("svg",  MediaType.SVG),
        ("mp3",  MediaType.MP3),
        ("wav",  MediaType.WAV),
        ("ogg",  MediaType.OGG),
        ("mp4",  MediaType.MP4),
        ("webm", MediaType.WEBM),
    ])
    def test_extension_value(self, ext, expected_mime):
        assert EXTENSION_TO_MIME[ext] == expected_mime

    def test_jpg_and_jpeg_map_to_same_mime(self):
        assert EXTENSION_TO_MIME["jpg"] == EXTENSION_TO_MIME["jpeg"] == MediaType.JPEG

    def test_unsupported_bin_absent(self):
        assert "bin" not in EXTENSION_TO_MIME

    def test_unsupported_txt_absent(self):
        assert "txt" not in EXTENSION_TO_MIME


class TestMaxMediaBytes:
    def test_value_is_one_mib(self):
        assert MAX_MEDIA_BYTES == 1_048_576


# ===========================================================================
# Group 7 – encode_file: valid inputs
# ===========================================================================
class TestEncodeFileDataURIFields:
    """encode_file must return a DataURI object with correct fields."""

    def test_png_media_type(self):
        result = encode_file(PNG_PATH)
        assert result.media_type == "image/png"

    def test_png_base64_field(self):
        result = encode_file(PNG_PATH)
        assert result.base64 == PNG_B64

    def test_png_raw_field(self):
        result = encode_file(PNG_PATH)
        assert result.raw == f"data:image/png;base64,{PNG_B64}"

    def test_png_byte_length(self):
        result = encode_file(PNG_PATH)
        assert result.byte_length == len(PNG_BYTES)   # 70

    def test_png_category_is_image(self):
        result = encode_file(PNG_PATH)
        assert result.category == MediaCategory.IMAGE

    def test_svg_media_type(self):
        result = encode_file(SVG_PATH)
        assert result.media_type == "image/svg+xml"

    def test_svg_base64_field(self):
        result = encode_file(SVG_PATH)
        assert result.base64 == SVG_B64

    def test_svg_raw_field(self):
        result = encode_file(SVG_PATH)
        assert result.raw == f"data:image/svg+xml;base64,{SVG_B64}"

    def test_svg_byte_length(self):
        result = encode_file(SVG_PATH)
        assert result.byte_length == len(SVG_BYTES)   # 133

    def test_raw_is_data_colon_mime_semicolon_base64_comma_payload(self):
        result = encode_file(PNG_PATH)
        assert result.raw == f"data:{result.media_type};base64,{result.base64}"

    def test_byte_length_matches_decoded_base64(self):
        result = encode_file(PNG_PATH)
        assert result.byte_length == len(base64.b64decode(result.base64))

    def test_base64_field_uses_standard_alphabet(self):
        # Verify that + and / (not the URL-safe substitutes - and _) are used.
        # bytes([0xfb, 0xef, 0xbe]) encodes to '++++' in standard Base64
        # and to '----' in URL-safe Base64, so this definitively exercises
        # character value 62 (+).
        # bytes([0xff]) encodes to '/w==' in standard and '_w==' in URL-safe,
        # definitively exercising character value 63 (/).
        plus_result  = encode_bytes(bytes([0xfb, 0xef, 0xbe]), "image/png")
        slash_result = encode_bytes(bytes([0xff]), "image/png")
        assert "+" in plus_result.base64,  "standard Base64 must use '+', not '-'"
        assert "/" in slash_result.base64, "standard Base64 must use '/', not '_'"
        assert "-" not in plus_result.base64
        assert "_" not in slash_result.base64
        # The PNG fixture must also contain only standard-alphabet characters.
        assert re.fullmatch(r"[A-Za-z0-9+/]+=*", encode_file(PNG_PATH).base64)


class TestEncodeFileExtensions:
    """encode_file must derive MIME from the file's final extension,
    case-insensitively.  Content is irrelevant."""

    def test_jpg_extension(self, tmp_path):
        p = tmp_path / "photo.jpg"
        p.write_bytes(PNG_BYTES)
        assert encode_file(p).media_type == "image/jpeg"

    def test_jpeg_extension(self, tmp_path):
        p = tmp_path / "photo.jpeg"
        p.write_bytes(PNG_BYTES)
        assert encode_file(p).media_type == "image/jpeg"

    def test_jpg_and_jpeg_produce_same_mime(self, tmp_path):
        jpg  = tmp_path / "a.jpg";  jpg.write_bytes(PNG_BYTES)
        jpeg = tmp_path / "b.jpeg"; jpeg.write_bytes(PNG_BYTES)
        assert encode_file(jpg).media_type == encode_file(jpeg).media_type

    def test_uppercase_extension(self, tmp_path):
        p = tmp_path / "photo.PNG"
        p.write_bytes(PNG_BYTES)
        assert encode_file(p).media_type == "image/png"

    def test_mixed_case_extension(self, tmp_path):
        p = tmp_path / "photo.Svg"
        p.write_bytes(SVG_BYTES)
        assert encode_file(p).media_type == "image/svg+xml"

    @pytest.mark.parametrize("ext,expected_mime", [
        ("jpg",  "image/jpeg"),
        ("jpeg", "image/jpeg"),
        ("png",  "image/png"),
        ("gif",  "image/gif"),
        ("webp", "image/webp"),
        ("svg",  "image/svg+xml"),
        ("mp3",  "audio/mpeg"),
        ("wav",  "audio/wav"),
        ("ogg",  "audio/ogg"),
        ("mp4",  "video/mp4"),
        ("webm", "video/webm"),
    ])
    def test_all_supported_extensions(self, tmp_path, ext, expected_mime):
        p = tmp_path / f"file.{ext}"
        p.write_bytes(PNG_BYTES)   # content does not affect MIME detection
        result = encode_file(p)
        assert result.media_type == expected_mime

    def test_path_with_spaces(self, tmp_path):
        p = tmp_path / "my photo file.png"
        p.write_bytes(PNG_BYTES)
        result = encode_file(p)
        assert result.media_type == "image/png"
        assert result.byte_length == len(PNG_BYTES)

    def test_path_as_string(self, tmp_path):
        p = tmp_path / "photo.png"
        p.write_bytes(PNG_BYTES)
        result = encode_file(str(p))
        assert result.media_type == "image/png"

    def test_multi_dot_name_uses_final_extension(self, tmp_path):
        # Path("my.photo.v2.JPEG").suffix == ".JPEG" → stripped+lowered → "jpeg"
        p = tmp_path / "my.photo.v2.JPEG"
        p.write_bytes(PNG_BYTES)
        assert encode_file(p).media_type == "image/jpeg"

    def test_unsupported_final_extension_in_multi_dot_name_raises(self, tmp_path):
        # Path("photo.png.bak").suffix == ".bak" — not in EXTENSION_TO_MIME
        p = tmp_path / "photo.png.bak"
        p.write_bytes(PNG_BYTES)
        with pytest.raises(DataURIError):
            encode_file(p)


class TestEncodeFileSizeLimits:
    def test_exactly_one_mib_is_accepted(self, tmp_path):
        p = tmp_path / "exact.png"
        p.write_bytes(b"\x00" * MAX_MEDIA_BYTES)
        result = encode_file(p)
        assert result.byte_length == MAX_MEDIA_BYTES

    def test_one_byte_file_is_accepted(self, tmp_path):
        p = tmp_path / "tiny.png"
        p.write_bytes(b"\x00")
        result = encode_file(p)
        assert result.byte_length == 1

    def test_one_byte_over_limit_raises(self, tmp_path):
        p = tmp_path / "toobig.png"
        p.write_bytes(b"\x00" * (MAX_MEDIA_BYTES + 1))
        with pytest.raises(DataURIError):
            encode_file(p)


class TestEncodeFileErrors:
    """encode_file must raise DataURIError for content/extension problems
    and preserve filesystem errors for I/O problems."""

    def test_unsupported_extension_raises_data_uri_error(self):
        with pytest.raises(DataURIError):
            encode_file(BIN_PATH)   # .bin is not in EXTENSION_TO_MIME

    def test_no_extension_raises_data_uri_error(self, tmp_path):
        p = tmp_path / "noext"
        p.write_bytes(PNG_BYTES)
        with pytest.raises(DataURIError):
            encode_file(p)

    def test_empty_file_raises_data_uri_error(self, tmp_path):
        p = tmp_path / "empty.png"
        p.write_bytes(b"")
        with pytest.raises(DataURIError):
            encode_file(p)

    def test_missing_file_raises_filesystem_error_not_data_uri_error(self, tmp_path):
        p = tmp_path / "ghost.png"
        with pytest.raises(OSError) as exc_info:
            encode_file(p)
        assert not isinstance(exc_info.value, DataURIError)


# ===========================================================================
# Group 11 – encode_file: binary fidelity with CRLF and non-ASCII bytes
# ===========================================================================
class TestEncodeFileBinaryPreservation:
    """encode_file must read in binary mode so that every byte — including
    Windows CRLF (\r\n) sequences and non-ASCII UTF-8 code units — survives
    the encode → decode round-trip unchanged."""

    def test_crlf_and_non_ascii_utf8_bytes_preserved(self, tmp_path):
        # \xc3\xa9 is the two-byte UTF-8 encoding of 'é'.
        # Text-mode reading would silently convert \r\n → \n on Windows.
        payload = b"<svg>\r\n\xc3\xa9\r\n</svg>"
        p = tmp_path / "crlf.svg"
        p.write_bytes(payload)
        result = encode_file(p)
        assert result.byte_length == len(payload)
        assert base64.b64decode(result.base64) == payload


# ===========================================================================
# Group 8 – encode_bytes: valid inputs and errors
# ===========================================================================
class TestEncodeBytesValid:
    """encode_bytes must return a DataURI with correctly computed fields."""

    def test_media_type_field(self):
        result = encode_bytes(PNG_BYTES, "image/png")
        assert result.media_type == "image/png"

    def test_base64_field(self):
        result = encode_bytes(PNG_BYTES, "image/png")
        assert result.base64 == PNG_B64

    def test_raw_field(self):
        result = encode_bytes(PNG_BYTES, "image/png")
        assert result.raw == f"data:image/png;base64,{PNG_B64}"

    def test_byte_length_field(self):
        result = encode_bytes(PNG_BYTES, "image/png")
        assert result.byte_length == len(PNG_BYTES)   # 70

    def test_svg_mime_type(self):
        result = encode_bytes(SVG_BYTES, "image/svg+xml")
        assert result.media_type == "image/svg+xml"
        assert result.byte_length == len(SVG_BYTES)   # 133

    def test_exactly_one_mib_is_accepted(self):
        data = b"\x00" * MAX_MEDIA_BYTES
        result = encode_bytes(data, "image/png")
        assert result.byte_length == MAX_MEDIA_BYTES

    def test_raw_matches_constructed_uri(self):
        result = encode_bytes(PNG_BYTES, "image/png")
        assert result.raw == f"data:{result.media_type};base64,{result.base64}"

    def test_byte_length_matches_decoded_base64(self):
        result = encode_bytes(PNG_BYTES, "image/png")
        assert result.byte_length == len(base64.b64decode(result.base64))

    def test_one_byte_payload_is_accepted(self):
        # Minimum valid payload: a single byte must round-trip exactly.
        result = encode_bytes(b"\x00", "image/png")
        assert result.byte_length == 1
        assert base64.b64decode(result.base64) == b"\x00"


class TestEncodeBytesErrors:
    def test_empty_bytes_raises(self):
        with pytest.raises(DataURIError):
            encode_bytes(b"", "image/png")

    def test_one_byte_over_limit_raises(self):
        with pytest.raises(DataURIError):
            encode_bytes(b"\x00" * (MAX_MEDIA_BYTES + 1), "image/png")

    def test_unsupported_mime_raises(self):
        with pytest.raises(DataURIError):
            encode_bytes(PNG_BYTES, "application/octet-stream")

    def test_uppercase_mime_raises(self):
        with pytest.raises(DataURIError):
            encode_bytes(PNG_BYTES, "IMAGE/PNG")

    def test_unknown_mime_raises(self):
        with pytest.raises(DataURIError):
            encode_bytes(PNG_BYTES, "not/a-real-type")
