#!/usr/bin/env bash
# Run by the factory workflow (.github/workflows/factory.yml) before Claude starts.
set -euo pipefail
uv sync --python 3.12 --group web --group dev
