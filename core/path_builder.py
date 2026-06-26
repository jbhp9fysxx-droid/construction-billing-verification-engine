from pathlib import Path


def build_pwd_paths(project_dir: str, run_info: dict, config_param: dict) -> dict:
    """
    Builds all required file paths for a PWD validation run.

    Inputs:
        project_dir: selected project directory
        run_info: returned from prepare_ra_run()
        config_param: pipeline config

    Returns:
        dictionary of resolved file paths
    """

    project_path = Path(project_dir)
    files_cfg = config_param["files"]

    master_data_dir = project_path / "master_data"

    paths = {
        "project_dir": str(project_path),
        "master_data_dir": str(master_data_dir),

        "run_id": run_info["run_id"],
        "run_dir": run_info["run_dir"],
        "src_dir": run_info["src_dir"],
        "output_dir": run_info["output_dir"],
        "logs_dir": run_info["logs_dir"],

        "boq_file": str(master_data_dir / files_cfg["boq_file"]),
        "ledger_file": str(master_data_dir / files_cfg["ledger_file"]),

        # RA file comes from intake module now
        "ra_file": run_info["run_ra_file"],

        "target_file": str(Path(run_info["output_dir"]) / files_cfg["target_file"]),
        "exception_file": str(Path(run_info["output_dir"]) / files_cfg["exception_file"]),

        "inbound_ra_file": run_info["inbound_ra_file"],
        "archive_dir": run_info["archive_dir"]
    }

    return paths