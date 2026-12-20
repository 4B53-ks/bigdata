from pathlib import Path

from ingestion.census_loader import load_district_population_csv


def clean_district_population(source: Path, destination: Path) -> list[dict]:
    rows = load_district_population_csv(source)
    seen_districts = set()
    for row in rows:
        district = row["district"].casefold()
        if district in seen_districts:
            raise ValueError(f"Duplicate district population row: {row['district']}")
        seen_districts.add(district)

    destination.parent.mkdir(parents=True, exist_ok=True)
    import csv

    fields = ["district", "population", "source", "year"]
    with destination.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return rows
