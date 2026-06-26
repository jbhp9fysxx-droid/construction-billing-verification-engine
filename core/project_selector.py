from pathlib import Path


def select_project(base_dir: str, industry: str = "pwd") -> str:
    """
    Lets user select client and project from existing runtime folder structure.
    Returns selected project directory path as string.
    """

    clients_dir = Path(base_dir)

    if not clients_dir.exists():
        raise SystemExit(f"Clients directory not found: {clients_dir}")

    clients = sorted([p for p in clients_dir.iterdir() if p.is_dir()])

    if not clients:
        raise SystemExit("No clients found. Please run create_client.py first.")

    print("\nAvailable Clients:")
    for idx, client in enumerate(clients, start=1):
        print(f"{idx}. {client.name}")

    client_choice = input("\nChoose Client Number: ").strip()

    if not client_choice.isdigit() or int(client_choice) < 1 or int(client_choice) > len(clients):
        raise SystemExit("Invalid client selection.")

    selected_client = clients[int(client_choice) - 1]

    projects_dir = selected_client / industry / "projects"

    if not projects_dir.exists():
        raise SystemExit(f"No projects folder found for client: {selected_client.name}")

    projects = sorted([p for p in projects_dir.iterdir() if p.is_dir()])

    if not projects:
        raise SystemExit("No projects found. Please run create_project.py first.")

    print("\nAvailable Projects:")
    for idx, project in enumerate(projects, start=1):
        print(f"{idx}. {project.name}")

    project_choice = input("\nChoose Project Number: ").strip()

    if not project_choice.isdigit() or int(project_choice) < 1 or int(project_choice) > len(projects):
        raise SystemExit("Invalid project selection.")

    selected_project = projects[int(project_choice) - 1]

    print(f"\nSelected Project: {selected_project.name}")
    return str(selected_project)