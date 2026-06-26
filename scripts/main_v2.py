from pathlib import Path
import sys

from core.config_loader import load_config
from core.logging_factory import get_module_logger
from core.project_selector import select_project
from core.path_builder import build_pwd_paths
from core.file_validations import validate_filename
from core.reader import fil_reader
from core.schema_validations import validate_header_columns
from core.writer import create_excp_def, writer_exception
from core.upsert_writer import upsert_csv_rows

from industries.pwd.loaders.ra_file_intake import prepare_ra_run, archive_processed_ra_file
from industries.pwd.loaders.boq_loader import load_boq_lookup
from industries.pwd.loaders.cumulative_ledger_loader import load_cumulative_ledger
from industries.pwd.validators.pwd_row_validator import validate_pwd_row
from industries.pwd.updaters.cumulative_ledger_updater import update_cumulative_ledger
from industries.pwd.reporting.verification_report import write_verification_report


def initialize_pipeline():
    print("\n========== PWD BILL VALIDATION STARTED ==========")

    curr_dir = Path.cwd().resolve()
    config_file = str(curr_dir / "config" / "pipeline_config_pwd_v0.json")

    config_check, config_param = load_config(config_file)

    if config_check == 1:
        print("✗ Invalid config file. Pipeline terminated.")
        sys.exit()

    project_dir = select_project(
        config_param["runtime"]["base_dir"],
        config_param["runtime"]["industry"]
    )

    run_info = prepare_ra_run(project_dir)

    paths = build_pwd_paths(
        project_dir,
        run_info,
        config_param
    )

    logger = get_module_logger(
        __name__,
        config_param,
        log_file_path=paths["logs_dir"]
    )

    print("✓ Config loaded")
    print(f"✓ Selected project : {Path(project_dir).name}")
    print(f"✓ Run prepared     : {paths['run_id']}")
    print(f"✓ RA copied to     : {paths['ra_file']}")

    return config_param, logger, paths


def load_reference_data(config_param, paths):
    allowed_ext = config_param["file_validation"]["allowed_extensions"]

    src_reject_flag, src_reject_reason = validate_filename(
        paths["boq_file"],
        paths["ra_file"],
        paths["ledger_file"],
        allowed_ext
    )

    if src_reject_flag == 1:
        print("✗ File validation failed")
        for reason in src_reject_reason:
            print(f"  - {reason}")
        sys.exit()

    print("✓ File validation passed")

    allow_extra_columns = config_param["schema"]["allow_extra_columns"]

    boq_rate_lookup, boq_qty_lookup,boq_desc_lookup = load_boq_lookup(
        paths["boq_file"],
        config_param["schema"]["boq_expected_columns"],
        allow_extra_columns
    )

    print(f"✓ BOQ loaded       : {len(boq_rate_lookup)} items")

    ledger_expected_columns = [
        "project_id",
        "item_code",
        "month",
        "qty_this_month",
        "cumulative_after_month",
        "ra_bill_no"
    ]

    ledger_empty_flag, month_entry_lookup, latest_cumulative_lookup = load_cumulative_ledger(
        paths["ledger_file"],
        ledger_expected_columns,
        allow_extra_columns
    )

    print(
        f"✓ Ledger loaded    : empty={ledger_empty_flag}, "
        f"month_entries={len(month_entry_lookup)}, "
        f"latest_items={len(latest_cumulative_lookup)}"
    )

    return {
        "boq_rate_lookup": boq_rate_lookup,
        "boq_qty_lookup": boq_qty_lookup,
        "boq_desc_lookup": boq_desc_lookup,
        "ledger_empty_flag": ledger_empty_flag,
        "month_entry_lookup": month_entry_lookup,
        "latest_cumulative_lookup": latest_cumulative_lookup
    }

def get_latest_ledger_month(month_entry_lookup):
    """
    Returns the latest month available in the cumulative ledger.

    Example:
        Ledger months: 2026-02, 2026-03, 2026-05
        Returns: 2026-05
    """

    ledger_months = []

    for ledger_key in month_entry_lookup.keys():
        project_id, item_code, month = ledger_key
        ledger_months.append(month)

    if not ledger_months:
        return None

    return max(ledger_months)


def process_ra_bill(config_param, paths, lookups):
    metrics_summary = {
    "rows_loaded": 0,
    "rows_rejected": 0,
    "invalid_row_str": 0,
    "arith_fail": 0,
    "missing_item_fail": 0,
    "rate_fail": 0,
    "qty_fail": 0,
    "total_records": 0,
    "ledger_updates": [],

    # New reporting fields
    "valid_rows": [],
    "findings": [],
    "warnings": [],

    # Populated from the RA file
    "ra_bill_no": "",
    "billing_month": ""
    }
    
    ra_expected_columns = config_param["schema"]["ra_expected_columns"]
    allow_extra_columns = config_param["schema"]["allow_extra_columns"]

    header_processed = False
    ra_col_index = None

    ra_record_stream = fil_reader(paths["ra_file"])

    for ra_record in ra_record_stream:
        ra_fields = ra_record.strip().split(",")

        if ra_fields == [""]:
            continue

        if not header_processed:
            invalid_header_flag, reject_reasons, ra_col_index = validate_header_columns(
                ra_fields,
                ra_expected_columns,
                allow_extra_columns
            )

            if invalid_header_flag == 1:
                print("✗ Invalid RA header")
                for reason in reject_reasons:
                    print(f"  - {reason}")
                sys.exit()

            exception_header = ra_fields.copy()
            exception_header.append("reject_reason")


            create_excp_def(paths["exception_file"], exception_header)

            print("✓ RA header validation passed")
            header_processed = True
            continue

        metrics_summary["total_records"] += 1
        row_no = metrics_summary["total_records"]
        
        if not metrics_summary["ra_bill_no"]:
            metrics_summary["ra_bill_no"] = ra_fields[ra_col_index["ra_bill_no"]].strip()

        if not metrics_summary["billing_month"]:
            bill_period_end_date = ra_fields[ra_col_index["bill_period_end_date"]].strip()
            metrics_summary["billing_month"] = bill_period_end_date[:7]
        
        # --------------------------------------------------
        # Backdated Submission Warning
        # --------------------------------------------------
        # This is not a rejection. It only flags that the
        # incoming RA bill month is older than the latest
        # month already present in the cumulative ledger.
        # --------------------------------------------------

        latest_ledger_month = get_latest_ledger_month(
            lookups["month_entry_lookup"]
        )

        incoming_month = metrics_summary["billing_month"]

        if latest_ledger_month and incoming_month < latest_ledger_month:
            warning_already_added = any(
                warning.get("finding") == "BACKDATED_SUBMISSION"
                for warning in metrics_summary["warnings"]
            )

            if not warning_already_added:
                warning_meta = config_param["severity_classification"]["BACKDATED_SUBMISSION"]

                incoming_year, incoming_month_no = incoming_month.split("-")
                latest_year, latest_month_no = latest_ledger_month.split("-")

                gap_months = (
                    (int(latest_year) - int(incoming_year)) * 12
                    + (int(latest_month_no) - int(incoming_month_no))
                )

                metrics_summary["warnings"].append(
                    {
                        "finding": "BACKDATED_SUBMISSION",
                        "severity": warning_meta["severity"],
                        "title": warning_meta["title"],
                        "details": (
                            f"Incoming Month: {incoming_month}, "
                            f"Latest Processed Month: {latest_ledger_month}, "
                            f"Gap: {gap_months} month(s)"
                        )
                    }
                )

        if len(ra_fields) < len(ra_expected_columns):
            metrics_summary["invalid_row_str"] += 1
            metrics_summary["rows_rejected"] += 1

            reject_reason = ["Invalid row structure - missing required column values"]
            writer_exception(paths["exception_file"], ra_fields, reject_reason)

            print(f"✗ Row {row_no} rejected : {' | '.join(reject_reason)}")
            continue

        is_valid, reject_reasons, row_metrics, ledger_row_data,row_findings = validate_pwd_row(
            ra_fields,
            ra_col_index,
            lookups["boq_rate_lookup"],
            lookups["boq_qty_lookup"],
            lookups["boq_desc_lookup"],
            lookups["ledger_empty_flag"],
            lookups["month_entry_lookup"],
            lookups["latest_cumulative_lookup"],
            config_param["tolerance"],
            config_param["severity_classification"],
            row_no
        )
        
        metrics_summary["findings"].extend(row_findings)

        metrics_summary["arith_fail"] += row_metrics["arith_fail"]
        metrics_summary["missing_item_fail"] += row_metrics["missing_item_fail"]
        metrics_summary["rate_fail"] += row_metrics["rate_fail"]
        metrics_summary["qty_fail"] += row_metrics["qty_fail"]

        if row_metrics["invalid_numeric"] == 1:
            metrics_summary["invalid_row_str"] += 1

        if not is_valid:
            metrics_summary["rows_rejected"] += 1
            writer_exception(paths["exception_file"], ra_fields, reject_reasons)
            print(f"✗ Row {row_no} rejected : {' | '.join(reject_reasons)}")
        else:
            metrics_summary["rows_loaded"] += 1
            metrics_summary["valid_rows"].append(ra_fields)
            metrics_summary["ledger_updates"].append(ledger_row_data)
            print(f"✓ Row {row_no} accepted")

    if not header_processed:
        print("✗ RA file is empty or missing header. Pipeline terminated.")
        sys.exit()

    if metrics_summary["total_records"] == 0:
        print("✗ RA file has header but no data rows. Pipeline terminated.")
        sys.exit()
    
    if metrics_summary["valid_rows"]:
        upsert_csv_rows(
        paths["target_file"],
        header=ra_expected_columns,
        incoming_rows=metrics_summary["valid_rows"],
        key_columns=["project_id", "item_code"],
        col_index=ra_col_index
        )
    
    print(f"✓ Target upsert completed : {paths['target_file']}")

    return metrics_summary


def finalize_pipeline(config_param, paths, metrics_summary):
    ledger_updates = metrics_summary["ledger_updates"]

    if ledger_updates:
        print(f"✓ Updating ledger with {len(ledger_updates)} rows")
        update_cumulative_ledger(paths["ledger_file"], ledger_updates)
    else:
        print("No valid rows found. Ledger not updated.")

    archived_file = archive_processed_ra_file(
        paths["inbound_ra_file"],
        paths["archive_dir"]
    )

    print(f"✓ Archived inbound file: {archived_file}")
    
    report_file = write_verification_report(
    paths,
    config_param,
    metrics_summary)

    print(f"✓ Verification report : {report_file}")


def print_summary(metrics_summary):
    print("\n========== RUN SUMMARY ==========")
    print(f"Records Processed : {metrics_summary['total_records']}")
    print(f"Rows Loaded       : {metrics_summary['rows_loaded']}")
    print(f"Rows Rejected     : {metrics_summary['rows_rejected']}")
    print(f"Arithmetic Fail   : {metrics_summary['arith_fail']}")
    print(f"Missing BOQ Item  : {metrics_summary['missing_item_fail']}")
    print(f"Rate Fail         : {metrics_summary['rate_fail']}")
    print(f"Qty Fail          : {metrics_summary['qty_fail']}")
    print(f"Invalid Numeric   : {metrics_summary['invalid_row_str']}")
    print("=================================\n")


def main():
    config_param, logger, paths = initialize_pipeline()

    lookups = load_reference_data(config_param, paths)

    metrics_summary = process_ra_bill(
        config_param,
        paths,
        lookups
    )

    finalize_pipeline(config_param,paths,metrics_summary)

    print_summary(metrics_summary)

    logger.info("PWD bill validation completed successfully")


if __name__ == "__main__":
    main()