#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${ROOT_DIR}/.venv/bin/python"
TEST_TARGET="${ROOT_DIR}/backend/tests"
export PYTHONPATH="${ROOT_DIR}/backend${PYTHONPATH:+:${PYTHONPATH}}"
export DATABASE_URL="${DATABASE_URL:-sqlite+aiosqlite:///:memory:}"
export REDIS_URL="${REDIS_URL:-redis://localhost:6379/0}"
export CHROMA_HOST="${CHROMA_HOST:-localhost}"
export CHROMA_PORT="${CHROMA_PORT:-8000}"
export OLLAMA_HOST="${OLLAMA_HOST:-http://localhost:11434}"

if [[ ! -x "${PYTHON_BIN}" ]]; then
  echo "Missing virtual environment at .venv."
  echo "Create it with: python3 -m venv .venv && .venv/bin/python -m pip install pytest"
  exit 1
fi

cd "${ROOT_DIR}"

exec "${PYTHON_BIN}" -m pytest "${TEST_TARGET}" "$@"
