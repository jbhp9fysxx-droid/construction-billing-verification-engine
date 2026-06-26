import logging

logger = logging.getLogger(__name__)


def _build_finding(rule_code, row_number, item_code, item_desc, details, severity_config):
    rule_meta = severity_config.get(rule_code, {})

    return {
        "row_number": row_number,
        "item_code": item_code,
        "description": item_desc,
        "severity": rule_meta.get("severity", "Minor"),
        "finding": rule_code,
        "title": rule_meta.get("title", rule_code),
        "details": details
    }

def _format_amount(value):
    """
    Formats amount values consistently for verification findings.
    """

    return f"{value:,.2f}"


def _format_qty(value):
    """
    Formats quantity values cleanly.

    Example:
        500.0 -> 500
        310.5 -> 310.50
    """

    if float(value).is_integer():
        return f"{int(value):,}"

    return f"{value:,.2f}"

def validate_pwd_row(
    ra_fields,
    ra_col_index,
    boq_rate_lookup,
    boq_qty_lookup,
    boq_desc_lookup,
    ledger_empty_flag,
    month_entry_lookup,
    latest_cumulative_lookup,
    tolerance_config,
    severity_config,
    row_number
):
    reject_reasons = []
    findings = []

    metrics = {
        "arith_fail": 0,
        "missing_item_fail": 0,
        "rate_fail": 0,
        "qty_fail": 0,
        "invalid_numeric": 0
    }

    try:
        project_id = ra_fields[ra_col_index["project_id"]].strip()
        ra_bill_no = ra_fields[ra_col_index["ra_bill_no"]].strip()
        bill_period_end_date = ra_fields[ra_col_index["bill_period_end_date"]].strip()
        item_code = ra_fields[ra_col_index["item_code"]].strip()

        claimed_qty = float(ra_fields[ra_col_index["claimed_qty"]].strip())
        claimed_rate = float(ra_fields[ra_col_index["claimed_rate"]].strip())
        claimed_amount = float(ra_fields[ra_col_index["claimed_amount"]].strip())

        month = bill_period_end_date[:7]

    except (ValueError, KeyError, IndexError):
        metrics["invalid_numeric"] = 1
        reject_reasons.append("INVALID_NUMERIC_VALUE")

        findings.append(
            _build_finding(
                "INVALID_NUMERIC_VALUE",
                row_number,
                "",
                "",
                "One or more required numeric fields could not be parsed.",
                severity_config
            )
        )

        return False, reject_reasons, metrics, None, findings

    item_desc = boq_desc_lookup.get((project_id, item_code), "")

    expected_amount = claimed_qty * claimed_rate

    if abs(claimed_amount - expected_amount) > tolerance_config["amount_tolerance"]:
        metrics["arith_fail"] = 1
        reject_reasons.append("ARITHMETIC_MISMATCH")

        findings.append(
            _build_finding(
                "ARITHMETIC_MISMATCH",
                row_number,
                item_code,
                item_desc,
                (
                    f"Expected Amount: {_format_amount(expected_amount)}, "
                    f"Claimed Amount: {_format_amount(claimed_amount)}"
                ),
                severity_config
            )
        )

    boq_key = (project_id, item_code)

    if boq_key not in boq_rate_lookup or boq_key not in boq_qty_lookup:
        metrics["missing_item_fail"] = 1
        reject_reasons.append("ITEM_NOT_IN_BOQ")

        findings.append(
            _build_finding(
                "ITEM_NOT_IN_BOQ",
                row_number,
                item_code,
                item_desc,
                f"project_id={project_id}, item_code={item_code}",
                severity_config
            )
        )

    else:
        boq_rate = boq_rate_lookup[boq_key]
        boq_qty = boq_qty_lookup[boq_key]

        if abs(claimed_rate - boq_rate) > tolerance_config["rate_tolerance"]:
            metrics["rate_fail"] = 1
            reject_reasons.append("RATE_MISMATCH")

            findings.append(
                _build_finding(
                    "RATE_MISMATCH",
                    row_number,
                    item_code,
                    item_desc,
                    (
                        f"Approved Rate: {_format_amount(boq_rate)}, "
                        f"Claimed Rate: {_format_amount(claimed_rate)}"
                    ),
                    severity_config
                )
            )

        existing_total_qty = 0.0

        for ledger_key, ledger_row in month_entry_lookup.items():
            ledger_project_id, ledger_item_code, ledger_month = ledger_key

            if ledger_project_id == project_id and ledger_item_code == item_code:
                if ledger_month != month:
                    try:
                        existing_total_qty += float(ledger_row["qty_this_month"])
                    except ValueError:
                        metrics["invalid_numeric"] = 1
                        reject_reasons.append("INVALID_NUMERIC_VALUE_IN_LEDGER")

                        findings.append(
                            _build_finding(
                                "INVALID_NUMERIC_VALUE_IN_LEDGER",
                                row_number,
                                item_code,
                                item_desc,
                                f"Invalid qty_this_month found in ledger for project_id={project_id}, item_code={item_code}",
                                severity_config
                            )
                        )

                        return False, reject_reasons, metrics, None, findings

        total_after_upsert = existing_total_qty + claimed_qty

        if total_after_upsert > boq_qty:
            metrics["qty_fail"] = 1
            reject_reasons.append("BOQ_QTY_EXCEEDED")

            findings.append(
                _build_finding(
                    "BOQ_QTY_EXCEEDED",
                    row_number,
                    item_code,
                    item_desc,
                    (
                        f"Approved Qty: {_format_qty(boq_qty)}, "
                        f"Previously Claimed Qty: {_format_qty(existing_total_qty)}, "
                        f"Incoming Claimed Qty: {_format_qty(claimed_qty)}, "
                        f"Total Claimed Qty: {_format_qty(total_after_upsert)}"
                    ),
                    severity_config
                )
            )

    if reject_reasons:
        return False, reject_reasons, metrics, None, findings

    ledger_row_data = {
        "project_id": project_id,
        "item_code": item_code,
        "month": month,
        "qty_this_month": claimed_qty,
        "cumulative_after_month": total_after_upsert,
        "ra_bill_no": ra_bill_no
    }

    return True, [], metrics, ledger_row_data, findings