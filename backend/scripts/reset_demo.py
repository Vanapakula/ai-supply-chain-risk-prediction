"""Reset the demo database deterministically.

Usage: uv run python -m scripts.reset_demo [--no-train]
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from app.config import get_settings
from app.db import get_session_factory
from app.services.demo import reset_demo


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-train", action="store_true", help="seed only; skip training/scoring")
    args = parser.parse_args()
    session = get_session_factory()()
    try:
        result = reset_demo(session, get_settings(), actor="cli", train=not args.no_train)
        session.commit()
    finally:
        session.close()
    print(json.dumps(asdict(result), indent=2))


if __name__ == "__main__":
    main()
