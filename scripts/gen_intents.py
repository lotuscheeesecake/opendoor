"""Generate the tiered host-scenario intents into bench/intents/."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from opendoor.gateway import generate_t3  # noqa: E402
from opendoor.generate import generate  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="bench/intents")
    ap.add_argument("--t1", type=int, default=60)
    ap.add_argument("--t2", type=int, default=90)
    ap.add_argument("--t3", type=int, default=50)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    intents = generate(args.t1, args.t2) + generate_t3(args.t3)
    for it in intents:
        it.save(out / f"{it.id}.yaml")
    print(f"wrote {len(intents)} intents to {out}")


if __name__ == "__main__":
    main()
