import csv
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


def update_cumulative_ledger(ledger_file_path, ledger_updates):
    """
    Updates cumulative ledger after successful RA validation.

    Handles:
    - first month insert
    - new month append
    - same month resubmission overwrite
    - recomputes cumulative_after_month
    """

    if not ledger_updates:
        logger.info("No ledger updates to apply.")
        return

    existing_rows = []

    with open(ledger_file_path, "r", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames

        if not fieldnames:
            raise SystemExit("Cumulative ledger is missing header.")

        for row in reader:
            existing_rows.append(row)

    update_lookup = {}
    for upd in ledger_updates:
        key = (upd["project_id"], upd["item_code"], upd["month"])
        update_lookup[key] = upd

    merged_rows = []
    seen_keys = set()

    for row in existing_rows:
        key = (row["project_id"], row["item_code"], row["month"])

        if key in update_lookup:
            upd = update_lookup[key]
            merged_rows.append({
                "project_id": upd["project_id"],
                "item_code": upd["item_code"],
                "month": upd["month"],
                "qty_this_month": str(upd["qty_this_month"]),
                "cumulative_after_month": "0",
                "ra_bill_no": upd["ra_bill_no"]
            })
            seen_keys.add(key)
        else:
            merged_rows.append(row)
            seen_keys.add(key)

    for key, upd in update_lookup.items():
        if key not in seen_keys:
            merged_rows.append({
                "project_id": upd["project_id"],
                "item_code": upd["item_code"],
                "month": upd["month"],
                "qty_this_month": str(upd["qty_this_month"]),
                "cumulative_after_month": "0",
                "ra_bill_no": upd["ra_bill_no"]
            })

    merged_rows.sort(key=lambda r: (r["project_id"], r["item_code"], r["month"]))

    running_totals = defaultdict(float)

    for row in merged_rows:
        key = (row["project_id"], row["item_code"])
        qty = float(row["qty_this_month"])
        running_totals[key] += qty
        row["cumulative_after_month"] = str(running_totals[key])

    with open(ledger_file_path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(merged_rows)

    logger.info(f"Cumulative ledger updated successfully. Updates applied: {len(ledger_updates)}")