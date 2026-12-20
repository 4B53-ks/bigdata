import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    import streamlit as st
except ImportError:
    print(
        "Streamlit is not installed. Install dashboard dependencies "
        "from requirements.txt."
    )
    raise


st.set_page_config(
    page_title="NearMe Index",
    page_icon="N",
    layout="wide",
)

processed_path = PROJECT_ROOT / "output" / "grid_accessibility.csv"
recommendations_path = PROJECT_ROOT / "output" / "facility_recommendations.csv"
clusters_path = PROJECT_ROOT / "output" / "grid_clusters.csv"
facilities_path = PROJECT_ROOT / "data" / "staging" / "facilities_cleaned.csv"

st.title("NearMe Index")
st.caption("A simple view of essential-service access in the study area")

if not processed_path.is_file():
    st.error(
        "The grid results were not found. Run the Spark pipeline and export "
        "the processed data before opening this dashboard."
    )
    st.stop()

grid = pd.read_csv(processed_path)


def distance_for_display(value):
    if pd.isna(value) or float(value) >= 9999:
        return "No facility found in the analysis"
    return f"{float(value):.1f} km"


def access_label(score):
    if score >= 70:
        return "Good"
    if score >= 40:
        return "Moderate"
    if score > 0:
        return "Low"
    return "Very low"


grid["Access level"] = grid["accessibility_score"].apply(access_label)
grid["Hospital"] = grid["hospital_distance_km"].apply(distance_for_display)
grid["School"] = grid["school_distance_km"].apply(distance_for_display)
grid["Bank"] = grid["bank_distance_km"].apply(distance_for_display)

estimated_population = grid["population"].sum()
underserved_count = int(grid["underserved"].fillna(0).sum())

st.subheader("At a glance")
metric_columns = st.columns(4)
metric_columns[0].metric("Grid areas", f"{len(grid):,}")
metric_columns[1].metric("Estimated population", f"{estimated_population:,.0f}")
metric_columns[2].metric("Areas needing attention", f"{underserved_count:,}")
metric_columns[3].metric(
    "Average access score",
    f"{grid['accessibility_score'].mean():.1f}",
)

st.caption(
    "Population figures are estimated and district-level totals distributed "
    "across grid cells; they are not cell-accurate Census population."
)

page = st.sidebar.radio(
    "Choose a view",
    ["Summary", "Area map", "Areas needing attention", "Recommendations"],
)

if page == "Summary":
    st.subheader("How accessible is the study area?")

    access_counts = grid["Access level"].value_counts().reindex(
        ["Good", "Moderate", "Low", "Very low"], fill_value=0
    )
    st.bar_chart(access_counts)

    category_columns = st.columns(3)
    for column, category in zip(
        category_columns,
        ("hospital_distance_km", "school_distance_km", "bank_distance_km"),
    ):
        known = grid.loc[grid[category] < 9999, category]
        known_count = len(known)
        column.metric(
            category.replace("_distance_km", "").title(),
            f"{known.mean():.1f} km average" if known_count else "No nearby facility",
            help="Average distance for grid areas with a facility found in the analysis.",
        )

    st.subheader("Read the results")
    st.write(
        f"{underserved_count:,} of {len(grid):,} grid areas are marked as "
        "needing attention because at least one required travel distance is "
        "more than the project threshold."
    )
    st.info(
        "A 9,999 km distance means the current analysis did not find a facility "
        "of that category in the searched nearby buckets."
    )

elif page == "Area map":
    st.subheader("Where are the grid areas and facilities?")

    map_type = st.radio(
        "Show",
        ["Grid areas needing attention", "Facilities", "Both"],
        horizontal=True,
    )

    if map_type in ("Grid areas needing attention", "Both"):
        map_grid = grid[grid["underserved"] == 1].copy()
        if len(map_grid) > 1000:
            map_grid = map_grid.sort_values(
                "accessibility_score",
                ascending=True,
            ).head(1000)
        st.caption("Grid areas needing attention")
        st.map(
            map_grid.rename(
                columns={
                    "grid_latitude": "lat",
                    "grid_longitude": "lon",
                }
            )[["lat", "lon"]]
        )

    if map_type in ("Facilities", "Both") and facilities_path.is_file():
        facilities = pd.read_csv(facilities_path)
        facilities = facilities[
            facilities["latitude"].notna() & facilities["longitude"].notna()
        ]
        st.caption("Facility locations")
        st.map(
            facilities.rename(columns={"latitude": "lat", "longitude": "lon"})[
                ["lat", "lon"]
            ]
        )
    elif map_type in ("Facilities", "Both"):
        st.warning("Facility source CSV was not found.")

elif page == "Areas needing attention":
    st.subheader("Areas with the lowest access")

    worst = grid.sort_values("accessibility_score").head(25).copy()
    worst["Access level"] = worst["accessibility_score"].apply(access_label)
    worst["Hospital"] = worst["hospital_distance_km"].apply(distance_for_display)
    worst["School"] = worst["school_distance_km"].apply(distance_for_display)
    worst["Bank"] = worst["bank_distance_km"].apply(distance_for_display)

    display = worst[
        [
            "grid_id",
            "Access level",
            "Hospital",
            "School",
            "Bank",
            "population",
        ]
    ].rename(
        columns={
            "grid_id": "Area",
            "population": "Estimated population",
        }
    )
    st.dataframe(display, use_container_width=True, hide_index=True)

    st.caption(
        "The 25 areas shown have the lowest project access score in the "
        "available pipeline output."
    )

else:
    st.subheader("Suggested locations")
    if recommendations_path.is_file():
        recommendations = pd.read_csv(recommendations_path)
        recommendations = recommendations.rename(
            columns={
                "rank": "Priority",
                "grid_id": "Area",
                "latitude": "Latitude",
                "longitude": "Longitude",
                "population_covered": "Population within suggested coverage",
            }
        )
        st.dataframe(
            recommendations[
                [
                    "Priority",
                    "Area",
                    "Latitude",
                    "Longitude",
                    "Population within suggested coverage",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        st.subheader("Suggested locations map")
        st.map(
            recommendations.rename(
                columns={
                    "Latitude": "lat",
                    "Longitude": "lon",
                }
            )[["lat", "lon"]]
        )
    else:
        st.info("Facility recommendations have not been generated.")

with st.expander("How should I read this dashboard?"):
    st.write(
        "- Grid areas are 1 km study cells, with a working/bounding-area "
        "approximation rather than an authoritative boundary-clipped GIS grid.\n"
        "- The access score and underserved threshold come from the Spark pipeline.\n"
        "- 9,999 km is an internal sentinel for 'not found', not a real travel distance.\n"
        "- Local pipeline results and this dashboard should not be described as "
        "verified HDFS, Hive or multi-node cluster output."
    )
