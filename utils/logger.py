import logging
from rich.logging import RichHandler


def setup_logger(name: str = __name__):
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    handler = RichHandler(rich_tracebacks=True, markup=True)
    handler.setFormatter(logging.Formatter("%(message)s", datefmt="[%X]"))
    logger.addHandler(handler)
    return logger


log = setup_logger("ChemProfiler")