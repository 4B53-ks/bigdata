import logging
import os
import subprocess
from pathlib import Path


class HDFSManager:
    def __init__(self, hdfs_uri: str, hadoop_home: str | None = None):
        self.hdfs_uri = hdfs_uri.rstrip("/")
        self.hadoop_home = hadoop_home or os.environ.get("HADOOP_HOME")
        if self.hadoop_home:
            self.hdfs_command = str(Path(self.hadoop_home) / "bin" / "hdfs.cmd")
        else:
            self.hdfs_command = "hdfs"

    def _run(self, arguments: list[str], logger: logging.Logger | None = None):
        command = [self.hdfs_command, "dfs", *arguments]
        if str(command[0]).lower().endswith(".cmd"):
            command = ["cmd", "/c", *command]
        result = subprocess.run(command, capture_output=True, text=True)
        output = "\n".join(part for part in (result.stdout, result.stderr) if part)
        if result.returncode != 0:
            if logger:
                logger.error("HDFS command failed: %s", output)
            raise RuntimeError(output)
        return output.strip()

    def exists(self, path: str) -> bool:
        try:
            self._run(["-test", "-e", f"{self.hdfs_uri}{path}"])
            return True
        except RuntimeError:
            return False

    def mkdir(self, path: str) -> str:
        return self._run(["-mkdir", "-p", f"{self.hdfs_uri}{path}"])

    def upload(self, local_path: str, remote_path: str) -> str:
        if not Path(local_path).is_file():
            raise FileNotFoundError(local_path)
        return self._run(["-put", "-f", str(local_path), f"{self.hdfs_uri}{remote_path}"])

    def download(self, remote_path: str, local_path: str) -> str:
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)
        return self._run(["-get", "-f", f"{self.hdfs_uri}{remote_path}", str(local_path)])

    def list(self, path: str) -> str:
        return self._run(["-ls", "-R", f"{self.hdfs_uri}{path}"])
