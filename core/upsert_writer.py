import csv
from pathlib import Path


def upsert_csv_rows(target_file_path, header, incoming_rows, key_columns, col_index):
    """
    Upserts incoming rows into target CSV.

    Existing rows with same key are replaced.
    Existing rows with different key are kept.
    New rows are inserted.
    """

    target_path = Path(target_file_path)
    existing_rows = []

    if target_path.exists() and target_path.stat().st_size > 0:
        with open(target_path, "r", newline="") as file:
            reader = csv.reader(file)
            existing_header = next(reader, None)

            for row in reader:
                if row:
                    existing_rows.append(row)

    def get_key(row):
        return tuple(row[col_index[col]].strip() for col in key_columns)

    merged = {}

    # Load existing rows first
    for row in existing_rows:
        merged[get_key(row)] = row

    # Incoming rows replace existing rows
    for row in incoming_rows:
        merged[get_key(row)] = row

    with open(target_path, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(merged.values())