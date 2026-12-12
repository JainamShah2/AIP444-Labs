import logging
import sys
from pathlib import Path


LOGGER_NAME = "interview_coach"


def configure_logging(
    debug: bool = False,
    log_file: str | Path | None = None,
) -> None:
    """Configure safe application logging for a CLI or interactive session.

    Call this from the CLI after parsing its ``--debug`` option. Application
    log calls should contain operational metadata only, never prompts,
    extracted documents, API keys, or model responses.
    """
    logger = logging.getLogger(LOGGER_NAME)
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()

    logger.setLevel(logging.DEBUG if debug else logging.INFO)
    logger.propagate = False

    if log_file is None:
        handler: logging.Handler = logging.StreamHandler(sys.stderr)
    else:
        handler = logging.FileHandler(log_file, encoding="utf-8")

    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    )
    logger.addHandler(handler)
