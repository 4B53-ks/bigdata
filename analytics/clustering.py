import argparse
from pathlib import Path

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler


def cluster_grid_cells(input_csv: Path, output_csv: Path, k: int = 3) -> dict:
    frame = pd.read_csv(input_csv)
    features = [
        "hospital_distance_km",
        "school_distance_km",
        "bank_distance_km",
        "population",
    ]
    missing = [column for column in features if column not in frame.columns]
    if missing:
        raise ValueError(f"Missing clustering columns: {', '.join(missing)}")
    values = frame[features].fillna(9999).clip(upper=9999)
    if len(values) < k:
        raise ValueError("Not enough grid rows for requested cluster count")
    scaled = StandardScaler().fit_transform(values)
    model = KMeans(n_clusters=k, random_state=42, n_init=10)
    assignments = model.fit_predict(scaled)
    frame["cluster"] = assignments
    frame["combined_distance"] = frame[
        ["hospital_distance_km", "school_distance_km", "bank_distance_km"]
    ].mean(axis=1)
    score = silhouette_score(scaled, assignments) if k > 1 and len(values) > k else None
    labels = {}
    for cluster in range(k):
        subset = frame[frame["cluster"] == cluster]
        labels[cluster] = (
            "High need"
            if subset["underserved"].fillna(0).mean() >= 0.5
            else "Moderate need"
            if subset["combined_distance"].mean() > 5
            else "Good access"
        )
    frame["cluster_label"] = frame["cluster"].map(labels)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_csv, index=False)
    return {
        "rows": len(frame),
        "clusters": k,
        "silhouette": None if score is None else float(score),
        "labels": labels,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--clusters", type=int, default=3)
    args = parser.parse_args()
    print(cluster_grid_cells(args.input, args.output, args.clusters))
