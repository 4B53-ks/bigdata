import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def run(command: list[str]) -> tuple[int, str]:
    try:
        if command and str(command[0]).lower().endswith((".cmd", ".bat")):
            process_command = ["cmd", "/c", *command]
        else:
            process_command = command
        result = subprocess.run(
            process_command,
            capture_output=True,
            text=True,
            check=False,
        )
        output = "\n".join(part for part in (result.stdout, result.stderr) if part)
        return result.returncode, output.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, str(exc)


def command_location(name: str) -> str | None:
    return shutil.which(name)


def required_command(name: str) -> bool:
    location = command_location(name)
    if name == "hive" and not location:
        hive_home = os.environ.get("HIVE_HOME")
        candidates = [
            Path(hive_home) / "bin" / "hive",
            Path(hive_home) / "bin" / "hive.cmd",
            Path(hive_home).parent / "hive-cli.cmd",
        ]
        location = next((str(path) for path in candidates if path.is_file()), None)
    print(f"[{'OK' if location else 'FAIL'}] {name}: {location or 'not found on PATH'}")
    return location is not None


def print_version(label: str, command: list[str]) -> bool:
    code, output = run(command)
    first_line = next((line for line in output.splitlines() if line.strip()), "no output")
    print(f"[{'OK' if code == 0 else 'FAIL'}] {label}: {first_line}")
    return code == 0


def check_hdfs(fs_default: str | None) -> bool:
    hadoop_home = os.environ.get("HADOOP_HOME")
    hdfs = str(Path(hadoop_home) / "bin" / "hdfs.cmd") if hadoop_home else "hdfs"
    code, output = run([hdfs, "dfs", "-ls", "/"])
    endpoint_error = any(
        marker.lower() in output.lower()
        for marker in ("endpoint configuration is wrong", "unsethostnameorport")
    )
    if code == 0 and not endpoint_error:
        print("[OK] HDFS: reachable")
        return True

    print("[FAIL] HDFS: not reachable")
    print(output or "No HDFS output was returned.")
    if fs_default and "0.0.0.0" in fs_default:
        print(
            "[WARN] fs.defaultFS uses 0.0.0.0. "
            "Verify the active NameNode address; the client endpoint should be reachable."
        )
    return False


def read_fs_default(hadoop_conf_dir: str | None) -> str | None:
    if not hadoop_conf_dir:
        return None
    core_site = Path(hadoop_conf_dir) / "core-site.xml"
    if not core_site.is_file():
        return None
    try:
        root = ET.parse(core_site).getroot()
        for prop in root.findall("property"):
            name = prop.find("name")
            value = prop.find("value")
            if name is not None and name.text == "fs.defaultFS" and value is not None:
                return value.text
    except (ET.ParseError, OSError):
        return None
    return None


def main() -> int:
    print("NearMe Index - Phase 1 environment verification")
    print(f"Python: {sys.version.split()[0]}")

    failures = 0
    for variable in ("JAVA_HOME", "SPARK_HOME", "HADOOP_HOME", "HIVE_HOME"):
        value = os.environ.get(variable)
        print(f"[{'OK' if value else 'FAIL'}] {variable}: {value or 'not set'}")
        if not value:
            failures += 1

    for command in ("java", "spark-submit", "hadoop", "hive"):
        if not required_command(command):
            failures += 1

    if not print_version("Java", ["java", "-version"]):
        failures += 1
    spark_submit = command_location("spark-submit") or "spark-submit"
    if not print_version("Spark", [spark_submit, "--version"]):
        failures += 1

    code, pyspark_output = run(
        [sys.executable, "-c", "import pyspark; print(pyspark.__version__)"]
    )
    print(
        f"[{'OK' if code == 0 else 'FAIL'}] PySpark: "
        f"{pyspark_output or 'not importable'}"
    )
    if code != 0:
        failures += 1

    hadoop_conf_dir = os.environ.get("HADOOP_CONF_DIR")
    fs_default = read_fs_default(hadoop_conf_dir)
    print(f"[INFO] HADOOP_CONF_DIR: {hadoop_conf_dir or 'not set'}")
    print(f"[INFO] fs.defaultFS: {fs_default or 'not found'}")
    if not check_hdfs(fs_default):
        failures += 1

    print("Phase 1 verification complete.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
