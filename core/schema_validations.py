import logging

logger= logging.getLogger(__name__)

def validate_header_columns(header_fields, expected_columns, allow_extra_columns=True):
    """
    Order-insensitive header validation.
    Returns: (invalid_flag, reasons_list, column_index_map)
    """
    reasons = []

    # Normalize
    received = [h.strip().lower() for h in header_fields if h is not None]
    expected = [c.strip().lower() for c in expected_columns]

    received_set = set(received)
    expected_set = set(expected)

    missing = sorted(list(expected_set - received_set))
    extra = sorted(list(received_set - expected_set))

    if missing:
        reasons.append(f"Missing required columns: {missing}")
        return 1, reasons, {}

    if (not allow_extra_columns) and extra:
        reasons.append(f"Unexpected extra columns: {extra}")
        return 1, reasons, {}

    # Build column index map so I can pick fields by name 
    col_index = {col: received.index(col) for col in expected}

    # Optionally add warning (not rejection)
    if extra:
        reasons.append(f"Extra columns present (ignored): {extra}")

    return 0, reasons, col_index