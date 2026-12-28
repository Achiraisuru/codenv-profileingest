import logging
import sys

from src.core.config import settings

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s"


def setup_logging() -> None:
    logging.basicConfig(
        level=settings.log_level, format=LOG_FORMAT, stream=sys.stdout, force=True
    )
