from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import pymupdf


_OCR_TEXT_THRESHOLD = 1000


class PDFExtractionError(Exception):
    """Raised when a PDF cannot be read or its text cannot be extracted."""


@lru_cache(maxsize=1)
def _get_ocr_engine():
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        raise PDFExtractionError(
            "Image-based PDFs require pymupdf and rapidocr-onnxruntime."
        ) from None
    return RapidOCR()


def _extract_ocr_text(path: str | Path) -> str:
    try:
        import cv2
        import numpy as np
    except ImportError:
        raise PDFExtractionError(
            "Image-based PDFs require pymupdf, rapidocr-onnxruntime, "
            "and their dependencies."
        ) from None

    try:
        engine = _get_ocr_engine()
        page_text: list[str] = []
        with pymupdf.open(str(path)) as document:
            for page in document:
                pixmap = page.get_pixmap(
                    matrix=pymupdf.Matrix(2, 2),
                    alpha=False,
                )
                image = cv2.imdecode(
                    np.frombuffer(pixmap.tobytes("png"), dtype=np.uint8),
                    cv2.IMREAD_COLOR,
                )
                if image is None:
                    continue
                result, _ = engine(image)
                if result:
                    page_text.append(
                        "\n".join(
                            line[1]
                            for line in result
                            if len(line) > 1 and isinstance(line[1], str)
                        )
                    )
        text = "\n".join(page_text).strip()
        if not text:
            raise PDFExtractionError(
                "OCR found no readable text in the PDF."
            )
        return text
    except PDFExtractionError:
        raise
    except (
        OSError,
        RuntimeError,
        ValueError,
        cv2.error,
        pymupdf.FileDataError,
    ):
        raise PDFExtractionError(
            "Unable to render or OCR the PDF."
        ) from None


def extract_pdf_text(path: str | Path) -> str:
    """Extract native PDF text or OCR pages when native text is sparse.

    The exception message intentionally omits the path and document contents.
    """
    try:
        with pymupdf.open(str(path)) as document:
            text = "\n".join(page.get_text() for page in document)
    except (OSError, RuntimeError, ValueError, pymupdf.FileDataError):
        text = ""

    if len(text.strip()) < _OCR_TEXT_THRESHOLD:
        return _extract_ocr_text(path)
    return text


def sha256_file(path: str | Path) -> str:
    """Return the lowercase SHA-256 hex digest of a file's contents."""
    digest = sha256()
    with Path(path).open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
