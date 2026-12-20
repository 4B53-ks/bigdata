import csv
from pathlib import Path


REQUIRED_COLUMNS = {
    "district",
    "population",
    "source",
    "year",
}


def load_district_population_csv(path: Path) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Population CSV not found: {path}")

    rows = []
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(
                f"Population CSV is missing columns: {', '.join(sorted(missing))}"
            )
        for line_number, row in enumerate(reader, start=2):
            district = (row.get("district") or "").strip()
            population_text = (row.get("population") or "").strip()
            source = (row.get("source") or "").strip()
            year = (row.get("year") or "").strip()
            if not district or not population_text or not source or not year:
                raise ValueError(
                    f"Population CSV line {line_number} contains a required empty value"
                )
            try:
                population = int(population_text)
                year_number = int(year)
            except ValueError as exc:
                raise ValueError(
                    f"Population CSV line {line_number} has a non-integer numeric value"
                ) from exc
            if population < 0 or year_number < 0:
                raise ValueError(
                    f"Population CSV line {line_number} has a negative numeric value"
                )
            rows.append(
                {
                    "district": district,
                    "population": population,
                    "source": source,
                    "year": year_number,
                }
            )
    if not rows:
        raise ValueError("Population CSV contains no data rows")
    return rows
