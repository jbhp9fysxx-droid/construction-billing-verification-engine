import logging
from core.reader import fil_reader
from core.schema_validations import validate_header_columns

logger = logging.getLogger(__name__)


def load_cumulative_ledger(
    ledger_file_path: str,
    expected_columns: list[str],
    allow_extra_columns: bool = True
):
    """
    Loads cumulative ledger CSV and returns:
        ledger_empty_flag,
        month_entry_lookup,
        latest_cumulative_lookup

    month_entry_lookup[(project_id, item_code, month)] = {
        "qty_this_month": float,
        "cumulative_after_month": float,
        "ra_bill_no": str
    }

    latest_cumulative_lookup[(project_id, item_code)] = {
        "latest_month": str,
        "latest_cumulative": float
    }
    """

    ledger_empty_flag = 1
    month_entry_lookup = {}
    latest_cumulative_lookup = {}

    header_seen = False
    data_rows = 0

    ledger_stream = fil_reader(ledger_file_path)

    for record in ledger_stream:
        fields = record.strip().split(',')

        if fields == [""]:
            continue

        # Header row
        if not header_seen:
            invalid_header_flag, reject_reasons, col_index = validate_header_columns(
                fields,
                expected_columns,
                allow_extra_columns
            )

            if invalid_header_flag == 1:
                logger.error("Invalid cumulative ledger header columns received.")
                for reason in reject_reasons:
                    logger.error(reason)
                raise SystemExit("Cumulative ledger header validation failed.")

            header_seen = True
            continue

        # Data rows
        data_rows += 1
        ledger_empty_flag = 0

        try:
            project_id = fields[col_index["project_id"]].strip()
            item_code = fields[col_index["item_code"]].strip()
            month = fields[col_index["month"]].strip()
            qty_this_month = float(fields[col_index["qty_this_month"]].strip())
            cumulative_after_month = float(fields[col_index["cumulative_after_month"]].strip())
            ra_bill_no = fields[col_index["ra_bill_no"]].strip()
        except (ValueError, KeyError, IndexError) as e:
            logger.error(f"Skipping malformed ledger row: {fields} | Error: {e}")
            continue

        # Lookup 1: exact month entry
        month_entry_lookup[(project_id, item_code, month)] = {
            "qty_this_month": qty_this_month,
            "cumulative_after_month": cumulative_after_month,
            "ra_bill_no": ra_bill_no
        }

        # Lookup 2: latest cumulative per item
        key = (project_id, item_code)

        if key not in latest_cumulative_lookup:
            latest_cumulative_lookup[key] = {
                "latest_month": month,
                "latest_cumulative": cumulative_after_month
            }
        else:
            # Safe because month is YYYY-MM, lexical compare works
            if month > latest_cumulative_lookup[key]["latest_month"]:
                latest_cumulative_lookup[key] = {
                    "latest_month": month,
                    "latest_cumulative": cumulative_after_month
                }

    if not header_seen:
        raise SystemExit("Cumulative ledger file is empty or missing header.")

    if data_rows == 0:
        logger.info("Cumulative ledger has header only. Treating as first-month / empty ledger.")
        return 1, {}, {}

    logger.info(f"Cumulative ledger loaded successfully. Total rows: {data_rows}")
    return ledger_empty_flag, month_entry_lookup, latest_cumulative_lookup