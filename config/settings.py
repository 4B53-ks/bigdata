import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class StudyArea:
    district: str = "Dharwad"
    state: str = "Karnataka"
    country: str = "India"
    # The boundary loader should replace this bounding box with the authoritative
    # district boundary before analytical grids are generated.
    west: float = 74.7000
    south: float = 15.0000
    east: float = 75.5000
    north: float = 15.7500

    def validate(self) -> None:
        if not (-180 <= self.west < self.east <= 180):
            raise ValueError("Study area longitude bounds are invalid")
        if not (-90 <= self.south < self.north <= 90):
            raise ValueError("Study area latitude bounds are invalid")


@dataclass(frozen=True)
class Settings:
    project_root: Path
    hdfs_uri: str
    study_area: StudyArea
    spark_master: str
    grid_cell_size_meters: int = 1000
    log_level: str = "INFO"
    hdfs_enabled: bool = False

    def validate(self) -> None:
        self.study_area.validate()
        if self.grid_cell_size_meters <= 0:
            raise ValueError("Grid cell size must be positive")
        if not self.hdfs_uri:
            raise ValueError("HDFS URI cannot be empty")
        if self.log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("Log level must be a standard Python logging level")


def _env_int(
    environment: Mapping[str, str],
    name: str,
    default: int,
) -> int:
    value = environment.get(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


def _env_float(
    environment: Mapping[str, str],
    name: str,
    default: float,
) -> float:
    value = environment.get(name)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be numeric") from exc


def load_settings(environment: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if environment is None else environment
    study_area = StudyArea(
        district=env.get("NEARME_DISTRICT", "Dharwad"),
        state=env.get("NEARME_STATE", "Karnataka"),
        country=env.get("NEARME_COUNTRY", "India"),
        west=_env_float(env, "NEARME_WEST", 74.7000),
        south=_env_float(env, "NEARME_SOUTH", 15.0000),
        east=_env_float(env, "NEARME_EAST", 75.5000),
        north=_env_float(env, "NEARME_NORTH", 15.7500),
    )
    hdfs_uri = env.get("NEARME_HDFS_URI", "").strip()
    if not hdfs_uri:
        hdfs_uri = "hdfs://localhost:19000"

    settings = Settings(
        project_root=PROJECT_ROOT,
        hdfs_uri=hdfs_uri,
        study_area=study_area,
        spark_master=env.get("NEARME_SPARK_MASTER", "local[*]"),
        grid_cell_size_meters=_env_int(
            env,
            "NEARME_GRID_CELL_SIZE_METERS",
            1000,
        ),
        log_level=env.get("NEARME_LOG_LEVEL", "INFO").upper(),
        hdfs_enabled=env.get("NEARME_HDFS_ENABLED", "false").lower()
        in {"1", "true", "yes"},
    )
    settings.validate()
    return settings
