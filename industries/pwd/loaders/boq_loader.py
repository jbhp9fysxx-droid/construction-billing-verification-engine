import logging
from core.reader import fil_reader
from core.schema_validations import validate_header_columns

logger = logging.getLogger(__name__)


def load_boq_lookup(boq_file_path, expected_columns, allow_extra_columns):
    """
    Loads BOQ CSV and returns three dictionaries:

    1. boq_rate_lookup
       key   = (project_id, item_code)
       value = contract_rate

    2. boq_qty_lookup
       key   = (project_id, item_code)
       value = approved_qty

    3. boq_desc_lookup
       key   = (project_id, item_code)
       value = item_desc
    """

    boq_rate_lookup = {}
    boq_qty_lookup = {}
    boq_desc_lookup = {}

    boq_header_prcsd = False
    boq_data_rows = 0

    boq_record_stream = fil_reader(boq_file_path)

    for record in boq_record_stream:
        fields = record.strip().split(",")

        if fields == [""]:
            continue

        if boq_header_prcsd == False:
            invalid_header_flag, reject_reasons, boq_col_index = validate_header_columns(
                fields,
                expected_columns,
                allow_extra_columns
            )

            if invalid_header_flag == 1:
                logger.error("Invalid BOQ header columns received.")
                for r in reject_reasons:
                    logger.error(r)
                raise SystemExit("BOQ header validation failed.")

            boq_header_prcsd = True
            continue

        boq_data_rows += 1

        project_id = fields[boq_col_index["project_id"]].strip()
        item_code = fields[boq_col_index["item_code"]].strip()
        item_desc = fields[boq_col_index["item_desc"]].strip()

        try:
            contract_rate = float(fields[boq_col_index["contract_rate"]].strip())
        except ValueError:
            logger.error(f"Invalid contract_rate in BOQ for item_code={item_code}")
            continue

        try:
            approved_qty = float(fields[boq_col_index["approved_qty"]].strip())
        except ValueError:
            logger.error(f"Invalid approved_qty in BOQ for item_code={item_code}")
            continue

        key = (project_id, item_code)

        boq_rate_lookup[key] = contract_rate
        boq_qty_lookup[key] = approved_qty
        boq_desc_lookup[key] = item_desc

    if boq_header_prcsd == False:
        raise SystemExit("BOQ file is empty or missing header.")

    if boq_data_rows == 0:
        raise SystemExit("BOQ file has header but no data rows.")

    logger.info(f"BOQ loaded successfully. Total items: {boq_data_rows}")

    return boq_rate_lookup, boq_qty_lookup, boq_desc_lookup