from pathlib import Path
import re
import shutil


def find_ra_file(inbound_dir: Path) -> Path:
    csv_files = list(inbound_dir.glob("*.csv"))

    if not csv_files:
        raise SystemExit(f"No RA bill CSV found in inbound folder: {inbound_dir}")

    if len(csv_files) > 1:
        raise SystemExit(
            f"Multiple CSV files found in inbound folder: {inbound_dir}. "
            "Keep only one RA bill file for this run."
        )

    return csv_files[0]


def extract_run_id_from_filename(filename: str):
    """
    Expected format:
        RA_03_2026_03.csv

    Meaning:
        RA bill no = 03
        year = 2026
        month = 03
        run_id = 2026-03_ra_bill
    """

    pattern = r"^RA_(\d{2})_(\d{4})_(\d{2})\.csv$"
    match = re.match(pattern, filename)

    if not match:
        raise SystemExit(
            f"Invalid RA filename: {filename}. "
            "Expected format: RA_03_2026_03.csv"
        )

    ra_no = match.group(1)
    year = match.group(2)
    month = match.group(3)

    if int(month) < 1 or int(month) > 12:
        raise SystemExit(f"Invalid month in filename: {month}")

    run_id = f"{year}-{month}_ra_bill"

    return run_id, ra_no, year, month


def get_versioned_run_dir(runs_dir: Path, base_run_id: str) -> tuple[Path, str]:
    """
    Creates versioned run folder.

    First submission:
        2026-03_ra_bill

    Resubmissions:
        2026-03_ra_bill_v2
        2026-03_ra_bill_v3
    """

    run_dir = runs_dir / base_run_id

    if not run_dir.exists():
        return run_dir, base_run_id

    version = 2
    while True:
        versioned_run_id = f"{base_run_id}_v{version}"
        versioned_run_dir = runs_dir / versioned_run_id

        if not versioned_run_dir.exists():
            return versioned_run_dir, versioned_run_id

        version += 1


def prepare_ra_run(project_dir: str) -> dict:
    project_path = Path(project_dir)

    inbound_dir = project_path / "inbound"
    runs_dir = project_path / "runs"
    archive_dir = project_path / "archive"

    inbound_dir.mkdir(parents=True, exist_ok=True)
    runs_dir.mkdir(parents=True, exist_ok=True)
    archive_dir.mkdir(parents=True, exist_ok=True)

    inbound_ra_file = find_ra_file(inbound_dir)

    base_run_id, ra_no, year, month = extract_run_id_from_filename(inbound_ra_file.name)

    # Use fixed monthly run folder.
    # Resubmissions overwrite latest run output, while archive keeps version history.
    run_id = base_run_id
    run_dir = runs_dir / run_id

    src_dir = run_dir / "src_files"
    output_dir = run_dir / "output"
    logs_dir = run_dir / "logs"
    archive_run_dir = archive_dir / base_run_id

    src_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    archive_run_dir.mkdir(parents=True, exist_ok=True)

    run_ra_file = src_dir / inbound_ra_file.name
    shutil.copy2(inbound_ra_file, run_ra_file)

    return {
        "run_id": run_id,
        "base_run_id": base_run_id,
        "ra_no": ra_no,
        "year": year,
        "month": month,
        "inbound_ra_file": str(inbound_ra_file),
        "run_ra_file": str(run_ra_file),
        "run_dir": str(run_dir),
        "src_dir": str(src_dir),
        "output_dir": str(output_dir),
        "logs_dir": str(logs_dir),
        "archive_dir": str(archive_run_dir),
    }


def archive_processed_ra_file(inbound_ra_file: str, archive_dir: str) -> str:
    src = Path(inbound_ra_file)
    dest_dir = Path(archive_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    if not src.exists():
        raise SystemExit(f"Cannot archive. Source file not found: {src}")

    dest = dest_dir / src.name

    # If same archive file already exists, create versioned filename
    if dest.exists():
        stem = src.stem
        suffix = src.suffix

        version = 2
        while True:
            versioned_dest = dest_dir / f"{stem}_v{version}{suffix}"
            if not versioned_dest.exists():
                dest = versioned_dest
                break
            version += 1

    shutil.move(str(src), str(dest))
    return str(dest)