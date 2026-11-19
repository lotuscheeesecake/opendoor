"""Unattended generation queue for ONE model. Safe to rerun: skips cached answers and refuses to start twice.

Stage order (so partial data is always balanced): P0 on the core subset (both languages), P1 on the core
subset, then P0 on the remaining intents. Repair and structured-intent stages are separate scripts.
Usage: python scripts/generate_all.py <model-name-from-configs/models.yaml>
"""
import os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
STAGES = [("P0", "core"), ("P1", "core"), ("P0", "rest")]


def alive(pid: int) -> bool:
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    return f'"{pid}"' in out


def main():
    model = sys.argv[1]
    lock = ROOT / "results" / "logs" / f"gen_{model}.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    if lock.exists():
        try:
            if alive(int(lock.read_text().strip())):
                print(f"{model}: already running (pid {lock.read_text().strip()}), not starting a second copy")
                return
        except ValueError:
            pass
    lock.write_text(str(os.getpid()))
    try:
        for prompt, subset in STAGES:
            print(f"[{time.strftime('%F %T')}] {model}: stage {prompt}/{subset}", flush=True)
            subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / "run_models.py"), "--models", model,
                            "--prompts", prompt, "--subset", subset], cwd=ROOT, check=False)
        print(f"[{time.strftime('%F %T')}] {model}: all stages finished", flush=True)
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
