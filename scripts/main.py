from core.logging_factory import get_module_logger
from core.config_loader import load_config
from core.path_builder import build_pwd_paths
from core.file_validations import validate_filename
from core.reader import fil_reader
from core.schema_validations import validate_header_columns
from core.project_selector import select_project
from industries.pwd.loaders.ra_file_intake import prepare_ra_run
from core.writer import create_excp_def, create_tgt_def, writer_exception, writer_target
from industries.pwd.validators.pwd_row_validator import validate_pwd_row
from industries.pwd.loaders.boq_loader import load_boq_lookup
from industries.pwd.loaders.cumulative_ledger_loader import load_cumulative_ledger
from industries.pwd.updaters.cumulative_ledger_updater import update_cumulative_ledger
from pathlib import Path
import sys


def main():
    print("\n========== PWD BILL VALIDATION STARTED ==========")

    curr_dir = Path.cwd().resolve()
    config_fil_dir = str(curr_dir) + "/config/pipeline_config_pwd_v0.json"
    config_check, config_param = load_config(config_fil_dir)

    if config_check == 1:
        print("✗ Invalid config file: Pipeline terminated")
        sys.exit()
    else:
        paths = build_pwd_paths(config_param)
        logger = get_module_logger(__name__, config_param, log_file_path=paths["logs_dir"])
        logger.info("Config file is valid and parameters loaded successfully")
        print("✓ Config loaded successfully")

    # project_dir = select_project(
    # config_param["runtime"]["base_dir"],
    # config_param["runtime"]["industry"]
    # )
    
    # run_info = prepare_ra_run(project_dir)

    # paths = build_pwd_paths(
    #     project_dir,
    #     run_info,
    #     config_param
    # )
    
    storage_type = config_param["storage"]["type"]
    exp_file_ext = config_param["file_validation"]["allowed_extensions"]

    if storage_type != "local":
        logger.error(f"Unsupported storage type: {storage_type}")
        print(f"✗ Unsupported storage type: {storage_type}")
        sys.exit()

    # Build dynamic paths
    boq_file_dir = paths["boq_file"]
    ra_file_dir = paths["ra_file"]
    ledger_file_path = paths["ledger_file"]
    tgt_file_dir = paths["target_file"]
    excp_file_dir = paths["exception_file"]
    log_file_dir = paths["log_file"]

    print(f"BOQ File       : {boq_file_dir}")
    print(f"RA File        : {ra_file_dir}")
    print(f"Ledger File    : {ledger_file_path}")
    print(f"Target File    : {tgt_file_dir}")
    print(f"Exception File : {excp_file_dir}")
    print(f"Log File : {log_file_dir}")

    # File validation
    src_reject_flag, src_reject_reason = validate_filename(
        boq_file_dir,
        ra_file_dir,
        ledger_file_path,
        exp_file_ext
    )

    if src_reject_flag == 1:
        print("✗ File validation failed")
        for src_rej_reason in src_reject_reason:
            logger.error(src_rej_reason)
            print(f"  - {src_rej_reason}")
        sys.exit()

    print("✓ File validation passed")

    # Counters
    rows_loaded = 0
    rows_rejected = 0
    invalid_row_str = 0
    arith_fail = 0
    missing_item_fail = 0
    rate_fail = 0
    qty_fail = 0
    total_records = 0

    ledger_updates = []

    boq_expected_columns = config_param["schema"]["boq_expected_columns"]
    ra_expected_columns = config_param["schema"]["ra_expected_columns"]
    allow_extra_columns = config_param["schema"]["allow_extra_columns"]

    header_prcsd_flag = False

    # Load BOQ
    boq_rate_lookup, boq_qty_lookup = load_boq_lookup(
        boq_file_dir,
        boq_expected_columns,
        allow_extra_columns
    )

    print(f"✓ BOQ loaded : {len(boq_rate_lookup)} items")

    # Load cumulative ledger
    ledger_expected_columns = [
        "project_id",
        "item_code",
        "month",
        "qty_this_month",
        "cumulative_after_month",
        "ra_bill_no"
    ]

    ledger_empty_flag, month_entry_lookup, latest_cumulative_lookup = load_cumulative_ledger(
        ledger_file_path,
        ledger_expected_columns,
        allow_extra_columns
    )

    print(
        f"✓ Ledger loaded | "
        f"empty={ledger_empty_flag} | "
        f"month_entries={len(month_entry_lookup)} | "
        f"latest_items={len(latest_cumulative_lookup)}"
    )

    # Process RA file
    ra_record_stream = fil_reader(ra_file_dir)

    for ra_record in ra_record_stream:
        ra_recieved_fields = ra_record.strip().split(',')

        if ra_recieved_fields == [""]:
            continue

        # Header row
        if not header_prcsd_flag:
            invalid_header_flag, h_reject_reason, ra_col_index = validate_header_columns(
                ra_recieved_fields,
                ra_expected_columns,
                allow_extra_columns
            )

            if invalid_header_flag == 1:
                print("✗ Invalid RA header columns")
                for r in h_reject_reason:
                    logger.error(r)
                    print(f"  - {r}")
                sys.exit()

            tgt_header_fields = ra_recieved_fields.copy()
            excp_header_fields = ra_recieved_fields.copy()
            excp_header_fields.append("reject_reason")

            create_excp_def(excp_file_dir, excp_header_fields)
            create_tgt_def(tgt_file_dir, tgt_header_fields)

            print("✓ RA header validation passed")
            header_prcsd_flag = True
            continue

        # Data rows
        total_records += 1

        if len(ra_recieved_fields) < len(ra_expected_columns):
            invalid_row_str += 1
            rows_rejected += 1
            reject_reason = ["Invalid row structure - missing required column values"]
            writer_exception(excp_file_dir, ra_recieved_fields, reject_reason)
            print(f"✗ Row {total_records} rejected : {' | '.join(reject_reason)}")
            continue

        is_valid, reject_reasons, metrics, ledger_row_data = validate_pwd_row(
            ra_recieved_fields,
            ra_col_index,
            boq_rate_lookup,
            boq_qty_lookup,
            ledger_empty_flag,
            month_entry_lookup,
            latest_cumulative_lookup,
            config_param["tolerance"]
        )

        arith_fail += metrics["arith_fail"]
        missing_item_fail += metrics["missing_item_fail"]
        rate_fail += metrics["rate_fail"]
        qty_fail += metrics["qty_fail"]

        if metrics["invalid_numeric"] == 1:
            invalid_row_str += 1

        if not is_valid:
            rows_rejected += 1
            writer_exception(excp_file_dir, ra_recieved_fields, reject_reasons)
            print(f"✗ Row {total_records} rejected : {' | '.join(reject_reasons)}")
        else:
            rows_loaded += 1
            writer_target(tgt_file_dir, ra_recieved_fields)
            ledger_updates.append(ledger_row_data)
            print(f"✓ Row {total_records} accepted")

    if not header_prcsd_flag:
        print("✗ RA file is empty or missing header. Pipeline terminated.")
        sys.exit()

    if total_records == 0:
        print("✗ File exists but contains no data rows. Pipeline terminated.")
        sys.exit()

    if ledger_updates:
        print(f"✓ Updating ledger with {len(ledger_updates)} rows")
        update_cumulative_ledger(ledger_file_path, ledger_updates)
    else:
        print("No valid rows found. Ledger not updated.")

    logger.info("-" * 100)
    logger.info("ETL Summary")
    logger.info(f"Total number of records processed: {total_records}")
    logger.info(f"Total number of rows loaded: {rows_loaded}")
    logger.info(f"Total number of rows rejected: {rows_rejected}")

    print("\n========== RUN SUMMARY ==========")
    print(f"Records Processed : {total_records}")
    print(f"Rows Loaded       : {rows_loaded}")
    print(f"Rows Rejected     : {rows_rejected}")
    print(f"Arithmetic Fail   : {arith_fail}")
    print(f"Missing BOQ Item  : {missing_item_fail}")
    print(f"Rate Fail         : {rate_fail}")
    print(f"Qty Fail          : {qty_fail}")
    print(f"Invalid Numeric   : {invalid_row_str}")
    print("=================================\n")


if __name__ == "__main__":
    main()