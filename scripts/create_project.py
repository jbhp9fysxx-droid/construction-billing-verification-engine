from pathlib import Path


def normalize_name(name: str) -> str:
    return name.strip().lower().replace(" ", "_")


def list_clients(base_dir: Path):
    if not base_dir.exists():
        return []

    clients = []
    for client_dir in base_dir.iterdir():
        if client_dir.is_dir():
            clients.append(client_dir.name)

    return sorted(clients)


def main():
    print("\n========== NEW PROJECT SETUP ==========")

    base_dir = Path("runtime/clients")
    clients = list_clients(base_dir)

    if not clients:
        print("No clients found. Please run create_client.py first.")
        return

    print("\nAvailable Clients:")
    for idx, client in enumerate(clients, start=1):
        print(f"{idx}. {client}")

    choice = input("\nChoose Client Number: ").strip()

    if not choice.isdigit() or int(choice) < 1 or int(choice) > len(clients):
        print("Invalid client selection.")
        return

    client_id = clients[int(choice) - 1]

    industry = input("Enter Industry [pwd]: ").strip().lower() or "pwd"
    project_name = input("Enter Project Name: ").strip()
    project_id = normalize_name(project_name)

    project_dir = base_dir / client_id / industry / "projects" / project_id

    if project_dir.exists():
        print(f"\nProject already exists: {project_id}")
        print(f"Path: {project_dir}")
        return

    inbound_dir = project_dir / "inbound"
    archive_dir = project_dir / "archive"
    master_data_dir = project_dir / "master_data"
    runs_dir = project_dir / "runs"

    inbound_dir.mkdir(parents=True, exist_ok=True)
    archive_dir.mkdir(parents=True, exist_ok=True)
    master_data_dir.mkdir(parents=True, exist_ok=True)
    runs_dir.mkdir(parents=True, exist_ok=True)

    ledger_file = master_data_dir / "cumulative_ledger.csv"
    ledger_file.write_text(
        "project_id,item_code,month,qty_this_month,cumulative_after_month,ra_bill_no\n"
    )

    print("\nProject created successfully")
    print(f"Client ID  : {client_id}")
    print(f"Industry   : {industry}")
    print(f"Project ID : {project_id}")
    print(f"Path       : {project_dir}")
    print("\nNext steps:")
    print(f"1. Place BOQ file in: {master_data_dir}")
    print("   Expected name: boq_master_current.csv")
    print(f"2. Place monthly RA bill in: {inbound_dir}")


if __name__ == "__main__":
    main()