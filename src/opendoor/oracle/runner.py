"""Host side of the oracle: start the container, stream jobs to harness.py, collect results."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Iterable, Iterator

IMAGE = os.environ.get("OPENDOOR_IMAGE", "opendoor-oracle")   # override to test a rebuilt image
HARNESS = Path(__file__).with_name("harness.py")


class Oracle:
    """A long-lived privileged container (no network of its own; it builds namespaces inside)."""

    def __init__(self, name: str | None = None, image: str = IMAGE):
        self.name = name or f"opendoor-oracle-{os.getpid()}"   # unique per process: runs can overlap
        self.image = image

    def __enter__(self):
        subprocess.run(["docker", "rm", "-f", self.name], capture_output=True)
        subprocess.run(["docker", "run", "-d", "--rm", "--privileged", "--network", "none",
                        "--name", self.name, self.image], check=True, capture_output=True)
        # always run the current harness, without rebuilding the image
        subprocess.run(["docker", "cp", str(HARNESS), f"{self.name}:/oracle/harness.py"], check=True,
                       capture_output=True)
        return self

    def __exit__(self, *exc):
        subprocess.run(["docker", "rm", "-f", self.name], capture_output=True)

    def run(self, jobs: Iterable[dict]) -> Iterator[dict]:
        """Yield one result per job, in order, as the harness finishes them."""
        proc = subprocess.Popen(["docker", "exec", "-i", self.name, "python", "/oracle/harness.py"],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, encoding="utf-8", bufsize=1)
        jobs = list(jobs)

        def feed():
            for j in jobs:
                proc.stdin.write(json.dumps(j) + "\n")
            proc.stdin.close()

        import threading
        t = threading.Thread(target=feed, daemon=True)
        t.start()
        for line in proc.stdout:
            if line.strip():
                yield json.loads(line)
        proc.wait()
        if proc.returncode != 0:
            raise RuntimeError(f"harness exited {proc.returncode}: {proc.stderr.read()[-2000:]}")


def make_job(job_id: str, intent, script: str, probes: list[dict]) -> dict:
    from ..topology import topology_for
    return {"job_id": job_id, "topology": topology_for(intent), "script": script, "probes": probes}
