from pathlib import Path

import pytest
from pyspark import SparkConf

from config.settings import load_settings
from config.spark_config import build_spark_conf
from config.logging_config import configure_logging


def test_default_settings():
    settings = load_settings({})

    assert settings.study_area.district == "Dharwad"
    assert settings.study_area.state == "Karnataka"
    assert settings.spark_master == "local[*]"
    assert settings.grid_cell_size_meters == 1000
    assert settings.project_root == Path(__file__).resolve().parents[1]


def test_environment_overrides():
    settings = load_settings(
        {
            "NEARME_DISTRICT": "Test District",
            "NEARME_SPARK_MASTER": "local[2]",
            "NEARME_HDFS_URI": "hdfs://namenode.example:19000",
            "NEARME_GRID_CELL_SIZE_METERS": "500",
        }
    )

    assert settings.study_area.district == "Test District"
    assert settings.spark_master == "local[2]"
    assert settings.hdfs_uri == "hdfs://namenode.example:19000"
    assert settings.grid_cell_size_meters == 500


def test_invalid_bounds_are_rejected():
    with pytest.raises(ValueError):
        load_settings({"NEARME_WEST": "76", "NEARME_EAST": "75"})


def test_spark_conf():
    settings = load_settings(
        {
            "NEARME_HDFS_URI": "hdfs://namenode.example:19000",
            "NEARME_HDFS_ENABLED": "true",
        }
    )
    conf = build_spark_conf(settings)

    assert isinstance(conf, SparkConf)
    assert conf.get("spark.master") == "local[*]"
    assert conf.get("spark.app.name") == "NearMe Index"
    assert conf.get("spark.sql.adaptive.enabled") == "true"
    assert (
        conf.get("spark.hadoop.fs.defaultFS")
        == "hdfs://namenode.example:19000"
    )


def test_logging_configuration(tmp_path):
    settings = load_settings({"NEARME_LOG_LEVEL": "DEBUG"})
    settings = settings.__class__(
        project_root=tmp_path,
        hdfs_uri=settings.hdfs_uri,
        study_area=settings.study_area,
        spark_master=settings.spark_master,
        grid_cell_size_meters=settings.grid_cell_size_meters,
        log_level=settings.log_level,
    )

    logger = configure_logging(settings)
    assert logger.level == 10
    assert (tmp_path / "logs").is_dir()
