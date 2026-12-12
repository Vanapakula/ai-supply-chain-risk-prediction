"""Load a dataset pack in place of the synthetic seed, then train and score.

Usage (from backend/):
    uv run python -m scripts.load_dataset ../datasets/<pack>           # load + train + score
    uv run python -m scripts.load_dataset ../datasets/<pack> --check   # validate only
    uv run python -m scripts.load_dataset ../datasets/<pack> --no-train  # load only

A pack with any validation error is rejected whole (nothing is written).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.config import get_settings
from app.db import get_session_factory
from app.ml.train import train_and_register
from app.services.dataset import PackError, effective_settings, load_pack, validate_pack
from app.services.scoring import rescore_all
from app.services.signals import service as signals


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", help="path to the dataset pack folder")
    parser.add_argument("--check", action="store_true", help="validate only")
    parser.add_argument("--no-train", action="store_true", help="load without training/scoring")
    args = parser.parse_args()
    pack_dir = Path(args.pack).resolve()
    if not pack_dir.is_dir():
        print(f"not a folder: {pack_dir}", file=sys.stderr)
        return 2
    try:
        if args.check:
            pack = validate_pack(pack_dir)
            print(
                json.dumps({"valid": True, "name": pack.manifest.name, **pack.counts()}, indent=2)
            )
            return 0
        session = get_session_factory()()
        try:
            pack = load_pack(session, pack_dir)
            signals.reset_state()
            result: dict[str, object] = {"loaded": pack.manifest.name, **pack.counts()}
            if not args.no_train:
                settings = effective_settings(session, get_settings())
                train = train_and_register(session, settings)
                summary = rescore_all(session, settings, actor="cli")
                result.update(
                    model_version=train.version,
                    champion=train.champion,
                    test_pr_auc=train.report["models"]["champion_calibrated"]["pr_auc"],
                    alerts_created=summary.alerts_created,
                    as_of_date=settings.demo_as_of_date.isoformat(),
                )
            session.commit()
        finally:
            session.close()
        print(json.dumps(result, indent=2))
        return 0
    except PackError as exc:
        print(f"REJECTED: {exc}", file=sys.stderr)
        for line in exc.errors:
            print(f"  - {line}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
