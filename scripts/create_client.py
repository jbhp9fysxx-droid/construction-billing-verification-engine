from pathlib import Path


def normalize_name(name: str) -> str:
    return name.strip().lower().replace(" ", "_")


def main():
    print("\n========== NEW CLIENT SETUP ==========")

    client_name = input("Enter Client Name: ").strip()
    industry = input("Enter Industry [pwd]: ").strip().lower() or "pwd"

    client_id = normalize_name(client_name)

    base_dir = Path("runtime/clients")
    client_dir = base_dir / client_id / industry
    projects_dir = client_dir / "projects"

    if projects_dir.exists():
        print(f"\nClient already exists: {client_id}")
        print(f"Path: {projects_dir}")
        return

    projects_dir.mkdir(parents=True, exist_ok=True)

    print("\nClient created successfully")
    print(f"Client ID : {client_id}")
    print(f"Industry  : {industry}")
    print(f"Path      : {projects_dir}")


if __name__ == "__main__":
    main()