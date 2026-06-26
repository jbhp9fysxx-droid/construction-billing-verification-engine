from pathlib import Path
import logging

logger = logging.getLogger(__name__)

def validate_filename(boq_file_dir, ra_file_dir, ledger_file_dir, allowed_file_ext):

    src_reject_reason = []

    boq_path = Path(boq_file_dir)
    ra_path = Path(ra_file_dir)
    ledger_path = Path(ledger_file_dir)

    paths = [boq_path, ra_path, ledger_path]

    for p in paths:

        filename = p.name
        logger.debug(f"{filename} validation initiated....")

        # check file exists
        if not p.exists():
            msg = f"{filename} does not exist at path {p}"
            logger.error(msg)
            src_reject_reason.append(msg)
            continue

        # check extension
        if p.suffix.lower() not in [ext.lower() for ext in allowed_file_ext]:
            msg = f"{filename} has invalid file extension: expected one of {allowed_file_ext}, received {p.suffix}"
            logger.error(msg)
            src_reject_reason.append(msg)

    if src_reject_reason:
        logger.error("File validations failed")
        return 1, src_reject_reason

    logger.info("File validations successful")
    return 0, []