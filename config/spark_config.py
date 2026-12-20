from pyspark import SparkConf

from config.settings import Settings


def build_spark_conf(settings: Settings) -> SparkConf:
    conf = SparkConf()
    conf.setMaster(settings.spark_master)
    conf.setAppName("NearMe Index")
    conf.set("spark.sql.adaptive.enabled", "true")
    conf.set("spark.sql.adaptive.coalescePartitions.enabled", "true")
    conf.set("spark.sql.shuffle.partitions", "8")
    conf.set("spark.ui.showConsoleProgress", "false")
    if settings.hdfs_enabled:
        conf.set("spark.hadoop.fs.defaultFS", settings.hdfs_uri)
    else:
        conf.set("spark.hadoop.fs.defaultFS", "file:///")
    return conf
