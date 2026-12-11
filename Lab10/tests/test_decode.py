"""
Tests for parse_data_uri, decode_to_bytes, decode_to_file, get_category,
and end-to-end round-trip fidelity.

Fixture files in tests/fixtures/ are opened read-only.
Every generated or written file uses the pytest tmp_path fixture.
"""
import base64
import pathlib

import pytest

from src import (
    parse_data_uri,
    decode_to_bytes,
    decode_to_file,
    encode_file,
    encode_bytes,
    DataURIError,
    MediaType,
    MediaCategory,
    MAX_MEDIA_BYTES,
    get_category,
)

# ---------------------------------------------------------------------------
# Shared read-only fixture data (computed once at import time)
# ---------------------------------------------------------------------------
FIXTURES = pathlib.Path(__file__).parent / "fixtures"
PNG_PATH = FIXTURES / "test.png"
SVG_PATH = FIXTURES / "test.svg"

PNG_BYTES = PNG_PATH.read_bytes()   # 70 bytes
SVG_BYTES = SVG_PATH.read_bytes()   # 133 bytes; contains UTF-8 emoji

PNG_B64 = base64.b64encode(PNG_BYTES).decode()
SVG_B64 = base64.b64encode(SVG_BYTES).decode()

PNG_URI = f"data:image/png;base64,{PNG_B64}"
SVG_URI = f"data:image/svg+xml;base64,{SVG_B64}"


# ===========================================================================
# Group 10 – get_category
# ===========================================================================
class TestGetCategory:
    @pytest.mark.parametrize("media_type", [
        MediaType.JPEG,
        MediaType.PNG,
        MediaType.GIF,
        MediaType.WEBP,
        MediaType.SVG,
    ])
    def test_image_types_return_image_category(self, media_type):
        assert get_category(media_type) == MediaCategory.IMAGE

    @pytest.mark.parametrize("media_type", [
        MediaType.MP3,
        MediaType.WAV,
        MediaType.OGG,
    ])
    def test_audio_types_return_audio_category(self, media_type):
        assert get_category(media_type) == MediaCategory.AUDIO

    @pytest.mark.parametrize("media_type", [
        MediaType.MP4,
        MediaType.WEBM,
    ])
    def test_video_types_return_video_category(self, media_type):
        assert get_category(media_type) == MediaCategory.VIDEO

    def test_audio_category_differs_from_image(self):
        assert get_category(MediaType.MP3) != MediaCategory.IMAGE

    def test_video_category_differs_from_image(self):
        assert get_category(MediaType.MP4) != MediaCategory.IMAGE

    def test_audio_and_video_categories_differ(self):
        assert get_category(MediaType.MP3) != get_category(MediaType.MP4)


# ===========================================================================
# Group 1 & 4 – parse_data_uri: valid URIs and DataURI object fields
# ===========================================================================
class TestParseDataURIValidFields:
    """parse_data_uri must return a DataURI with correct field values."""

    def test_png_media_type(self):
        result = parse_data_uri(PNG_URI)
        assert result.media_type == "image/png"

    def test_png_base64_field(self):
        result = parse_data_uri(PNG_URI)
        assert result.base64 == PNG_B64

    def test_png_raw_field(self):
        result = parse_data_uri(PNG_URI)
        assert result.raw == PNG_URI

    def test_png_byte_length(self):
        result = parse_data_uri(PNG_URI)
        assert result.byte_length == len(PNG_BYTES)   # 70

    def test_png_category_is_image(self):
        result = parse_data_uri(PNG_URI)
        assert result.category == MediaCategory.IMAGE

    def test_svg_media_type(self):
        result = parse_data_uri(SVG_URI)
        assert result.media_type == "image/svg+xml"

    def test_svg_byte_length(self):
        result = parse_data_uri(SVG_URI)
        assert result.byte_length == len(SVG_BYTES)   # 133

    def test_raw_equals_data_colon_mime_semicolon_base64_comma_payload(self):
        result = parse_data_uri(PNG_URI)
        assert result.raw == f"data:{result.media_type};base64,{result.base64}"

    def test_byte_length_matches_decoded_base64(self):
        result = parse_data_uri(PNG_URI)
        assert result.byte_length == len(base64.b64decode(result.base64))

    def test_one_byte_uri_accepted(self):
        uri = f"data:image/png;base64,{base64.b64encode(b'\x00').decode()}"
        result = parse_data_uri(uri)
        assert result.byte_length == 1

    def test_exactly_one_mib_uri_accepted(self):
        b64 = base64.b64encode(b"\x00" * MAX_MEDIA_BYTES).decode()
        uri = f"data:image/png;base64,{b64}"
        result = parse_data_uri(uri)
        assert result.byte_length == MAX_MEDIA_BYTES

    def test_no_padding_payload_is_accepted(self):
        # b"abc" encodes to exactly 4 Base64 characters with no padding needed.
        # "YWJj" must be accepted and round-trip to b"abc".
        result = parse_data_uri("data:image/png;base64,YWJj")
        assert result.byte_length == 3
        assert base64.b64decode(result.base64) == b"abc"


# ===========================================================================
# Group 1 – parse_data_uri: URI structure errors
# ===========================================================================
class TestParseDataURIStructureErrors:
    def test_empty_string_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri("")

    def test_missing_data_scheme_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(f"image/png;base64,{PNG_B64}")

    def test_non_base64_form_no_semicolon_base64_raises(self):
        # plain-text data URI (no ;base64 segment)
        with pytest.raises(DataURIError):
            parse_data_uri("data:image/png,hello")

    def test_uppercase_base64_marker_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(f"data:image/png;BASE64,{PNG_B64}")

    def test_mixed_case_base64_marker_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(f"data:image/png;Base64,{PNG_B64}")

    def test_extra_mime_parameter_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(f"data:image/png;charset=utf-8;base64,{PNG_B64}")

    def test_omitted_mime_type_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(f"data:;base64,{PNG_B64}")

    def test_unsupported_mime_type_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(f"data:application/octet-stream;base64,{PNG_B64}")

    def test_uppercase_mime_type_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(f"data:IMAGE/PNG;base64,{PNG_B64}")

    def test_mixed_case_mime_type_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(f"data:Image/Png;base64,{PNG_B64}")


# ===========================================================================
# Group 2 – parse_data_uri: Base64 canonicality errors
# ===========================================================================
class TestParseDataURIBase64Errors:
    def _uri(self, payload: str) -> str:
        return f"data:image/png;base64,{payload}"

    def test_space_in_payload_raises(self):
        broken = PNG_B64[:10] + " " + PNG_B64[10:]
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri(broken))

    def test_newline_in_payload_raises(self):
        broken = PNG_B64[:10] + "\n" + PNG_B64[10:]
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri(broken))

    def test_url_safe_minus_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("iVBO-w0K"))

    def test_url_safe_underscore_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("iVBO_w0K"))

    def test_non_alphabet_char_exclamation_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("iVBO!w0K"))

    def test_excess_padding_raises(self):
        # 'AA==' is valid but 'AA====' has excess '='
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("AA===="))

    def test_length_1_mod_4_raises(self):
        # A single char can never represent complete bytes
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("A"))

    def test_length_2_mod_4_no_padding_raises(self):
        # 'AA' needs trailing '==' to be canonical
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("AA"))

    def test_length_3_mod_4_no_padding_raises(self):
        # 'AAA' needs trailing '=' to be canonical
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("AAA"))

    def test_noncanonical_padding_bits_1byte(self):
        # b'\xff' encodes canonically as '/w==' (lower 4 bits of 'w' are 0000).
        # '/x==' has 'x' (lower 4 bits = 0001) — non-canonical padding bits.
        # NOTE: Python's base64.b64decode silently accepts this; the library must not.
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("/x=="))

    def test_noncanonical_padding_bits_2bytes(self):
        # b'\xff\xff' encodes canonically as '//8=' (lower 2 bits of '8' are 00).
        # '//9=' has '9' (lower 2 bits = 01) — non-canonical padding bits.
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("//9="))

    def test_noncanonical_padding_bits_yr_raises(self):
        # b"a" (0x61) encodes canonically as "YQ==".
        # "YR==" has 'R' (value 17, lower 4 bits = 0001 ≠ 0000) in place of 'Q'.
        # Python's b64decode silently accepts it; this library must not.
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("YR=="))

    def test_missing_padding_yq_raises(self):
        # "YQ" encodes one byte but omits the required "==" padding suffix.
        with pytest.raises(DataURIError):
            parse_data_uri(self._uri("YQ"))

    def test_canonical_payload_re_encodes_identically(self):
        # Decoding and re-encoding must reproduce the original payload exactly.
        result = parse_data_uri(PNG_URI)
        reencoded = base64.b64encode(base64.b64decode(result.base64)).decode()
        assert reencoded == result.base64


# ===========================================================================
# Group 3 – parse_data_uri: size limit errors
# ===========================================================================
class TestParseDataURISizeLimits:
    def test_empty_payload_raises(self):
        with pytest.raises(DataURIError):
            parse_data_uri("data:image/png;base64,")

    def test_one_byte_over_limit_raises(self):
        b64 = base64.b64encode(b"\x00" * (MAX_MEDIA_BYTES + 1)).decode()
        with pytest.raises(DataURIError):
            parse_data_uri(f"data:image/png;base64,{b64}")


# ===========================================================================
# Group 5 – decode_to_bytes
# ===========================================================================
class TestDecodeToBytes:
    def test_png_fixture_bytes_exact(self):
        assert decode_to_bytes(PNG_URI) == PNG_BYTES

    def test_svg_fixture_bytes_exact_non_ascii_preserved(self):
        # SVG contains UTF-8-encoded emoji; bytes must survive unchanged.
        assert decode_to_bytes(SVG_URI) == SVG_BYTES

    def test_invalid_uri_raises(self):
        with pytest.raises(DataURIError):
            decode_to_bytes("data:image/png,not_base64")

    def test_bad_base64_raises(self):
        with pytest.raises(DataURIError):
            decode_to_bytes("data:image/png;base64,!!!!")

    def test_unsupported_mime_raises(self):
        b64 = base64.b64encode(PNG_BYTES).decode()
        with pytest.raises(DataURIError):
            decode_to_bytes(f"data:application/octet-stream;base64,{b64}")

    def test_crlf_and_non_ascii_utf8_bytes_preserved(self):
        # \xc3\xa9 is the two-byte UTF-8 encoding of 'é'.
        # Both the CRLF sequences and the high bytes must survive decode
        # completely unchanged.
        payload = b"<svg>\r\n\xc3\xa9\r\n</svg>"
        b64 = base64.b64encode(payload).decode()
        uri = f"data:image/svg+xml;base64,{b64}"
        assert decode_to_bytes(uri) == payload


# ===========================================================================
# Group 6 – decode_to_file
# ===========================================================================
class TestDecodeToFile:
    def test_creates_file_with_correct_png_bytes(self, tmp_path):
        out = tmp_path / "out.png"
        decode_to_file(PNG_URI, out)
        assert out.read_bytes() == PNG_BYTES

    def test_accepts_string_path(self, tmp_path):
        out = tmp_path / "out.png"
        decode_to_file(PNG_URI, str(out))
        assert out.read_bytes() == PNG_BYTES

    def test_svg_non_ascii_bytes_preserved(self, tmp_path):
        out = tmp_path / "out.svg"
        decode_to_file(SVG_URI, out)
        assert out.read_bytes() == SVG_BYTES

    def test_path_with_spaces(self, tmp_path):
        out = tmp_path / "my output file.png"
        decode_to_file(PNG_URI, out)
        assert out.read_bytes() == PNG_BYTES

    def test_existing_file_raises_filesystem_error(self, tmp_path):
        out = tmp_path / "existing.png"
        out.write_bytes(b"original content")
        with pytest.raises(OSError) as exc_info:
            decode_to_file(PNG_URI, out)
        # Must be a filesystem error, not a DataURIError
        assert not isinstance(exc_info.value, DataURIError)

    def test_existing_file_original_bytes_unchanged(self, tmp_path):
        out = tmp_path / "existing.png"
        sentinel = b"original content -- must not change"
        out.write_bytes(sentinel)
        try:
            decode_to_file(PNG_URI, out)
        except OSError:
            pass
        # Regardless of the error raised, the original bytes must be intact
        assert out.read_bytes() == sentinel

    def test_missing_parent_directory_raises_filesystem_error(self, tmp_path):
        out = tmp_path / "nosuchdir" / "out.png"
        with pytest.raises(OSError) as exc_info:
            decode_to_file(PNG_URI, out)
        assert not isinstance(exc_info.value, DataURIError)

    def test_missing_parent_raises_file_not_found_error(self, tmp_path):
        # FileNotFoundError is the specific OSError subclass that open(..., "xb")
        # raises when a parent directory does not exist.  Asserting the precise
        # type confirms the OS error is preserved as-is, not wrapped or replaced.
        out = tmp_path / "no_such_dir" / "out.png"
        with pytest.raises(FileNotFoundError):
            decode_to_file(PNG_URI, out)

    def test_invalid_uri_raises_data_uri_error(self, tmp_path):
        out = tmp_path / "out.png"
        with pytest.raises(DataURIError):
            decode_to_file("data:image/png,not_base64", out)

    def test_invalid_uri_does_not_create_file(self, tmp_path):
        # Validation must happen before any file is created.
        out = tmp_path / "out.png"
        try:
            decode_to_file("data:image/png,not_base64", out)
        except DataURIError:
            pass
        assert not out.exists()

    def test_output_extension_does_not_affect_content(self, tmp_path):
        # Decode a PNG URI into a .jpg-named file — bytes must be unchanged.
        out = tmp_path / "photo.jpg"
        decode_to_file(PNG_URI, out)
        assert out.read_bytes() == PNG_BYTES


# ===========================================================================
# Group 9 – end-to-end round-trip fidelity
# ===========================================================================
class TestRoundTrip:
    def test_encode_file_then_decode_to_bytes_png(self):
        result = encode_file(PNG_PATH)
        assert decode_to_bytes(result.raw) == PNG_BYTES

    def test_encode_file_then_decode_to_bytes_svg(self):
        # Exercises non-ASCII (UTF-8 emoji) byte preservation.
        result = encode_file(SVG_PATH)
        assert decode_to_bytes(result.raw) == SVG_BYTES

    def test_encode_bytes_then_decode_to_bytes(self):
        result = encode_bytes(PNG_BYTES, "image/png")
        assert decode_to_bytes(result.raw) == PNG_BYTES

    def test_encode_file_then_decode_to_file(self, tmp_path):
        out = tmp_path / "round_trip.png"
        result = encode_file(PNG_PATH)
        decode_to_file(result.raw, out)
        assert out.read_bytes() == PNG_BYTES

    def test_encode_file_then_parse_byte_length_matches(self):
        result  = encode_file(PNG_PATH)
        parsed  = parse_data_uri(result.raw)
        assert parsed.byte_length == result.byte_length

    def test_encode_file_raw_is_parseable(self):
        result = encode_file(PNG_PATH)
        parsed = parse_data_uri(result.raw)
        assert parsed.media_type == result.media_type
        assert parsed.base64     == result.base64
        assert parsed.byte_length == result.byte_length

    def test_no_content_sniffing_png_bytes_in_jpg_file(self, tmp_path):
        # Extension drives MIME type; content is never inspected.
        p = tmp_path / "photo.jpg"
        p.write_bytes(PNG_BYTES)
        result = encode_file(p)
        assert result.media_type == "image/jpeg"          # extension wins
        assert decode_to_bytes(result.raw) == PNG_BYTES   # bytes pass through intact

    def test_svg_non_ascii_round_trip(self):
        result = encode_file(SVG_PATH)
        assert decode_to_bytes(result.raw) == SVG_BYTES
