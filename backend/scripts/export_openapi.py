"""Print the OpenAPI contract (sorted keys). Usage: uv run python -m scripts.export_openapi"""

from __future__ import annotations

import json
import sys

from app.main import app


def render() -> str:
    return json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    sys.stdout.write(render())
