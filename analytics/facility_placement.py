import argparse
from pathlib import Path

import pandas as pd


def recommend_facilities(
    input_csv: Path,
    output_csv: Path,
    count: int = 10,
    coverage_radius_km: float = 5.0,
) -> pd.DataFrame:
    frame = pd.read_csv(input_csv)
    candidates = frame[
        (frame["underserved"].fillna(0) == 1)
        | (
            frame[
                ["hospital_distance_km", "school_distance_km", "bank_distance_km"]
            ].max(axis=1)
            > coverage_radius_km
        )
    ].copy()
    candidates = candidates.sort_values(
        ["population", "combined_distance"]
        if "combined_distance" in candidates
        else ["population"],
        ascending=False,
    )

    selected = []
    covered_grid_ids = set()
    for _, candidate in candidates.iterrows():
        newly_covered = 0
        lat_distance = 111.32
        lon_distance = 111.32
        for _, grid in frame.iterrows():
            if grid["grid_id"] in covered_grid_ids:
                continue
            lat_km = abs(grid["grid_latitude"] - candidate["grid_latitude"]) * lat_distance
            lon_km = abs(grid["grid_longitude"] - candidate["grid_longitude"]) * lon_distance
            if (lat_km**2 + lon_km**2) ** 0.5 <= coverage_radius_km:
                newly_covered += grid["population"]
        if newly_covered <= 0:
            continue
        selected.append(
            {
                "rank": len(selected) + 1,
                "grid_id": candidate["grid_id"],
                "latitude": candidate["grid_latitude"],
                "longitude": candidate["grid_longitude"],
                "population_covered": newly_covered,
            }
        )
        covered_grid_ids.update(
            grid["grid_id"]
            for _, grid in frame.iterrows()
            if (
                (
                    (abs(grid["grid_latitude"] - candidate["grid_latitude"]) * lat_distance) ** 2
                    + (
                        abs(grid["grid_longitude"] - candidate["grid_longitude"]) * lon_distance
                    )
                    ** 2
                )
                ** 0.5
                <= coverage_radius_km
            )
        )
        if len(selected) >= count:
            break

    recommendations = pd.DataFrame(selected)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    recommendations.to_csv(output_csv, index=False)
    return recommendations


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=10)
    args = parser.parse_args()
    print(recommend_facilities(args.input, args.output, args.count).to_string(index=False))
