import logging
from pathlib import Path


logger=logging.getLogger(__name__)

def fil_reader(src_fil_dir):
    logger.debug("reading source files from local file system")

    if not Path(src_fil_dir).exists():
        logger.error(f"File not found: {src_fil_dir}")
        return None

    with open(src_fil_dir, 'r') as file:
        for record in file:
            yield record