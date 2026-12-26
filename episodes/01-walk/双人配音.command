#!/bin/zsh -f
set -eu
cd "${0:A:h}"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ ! -x cache/cast/.venv/bin/edge-tts ]]; then
    mkdir -p cache/cast
    uv venv cache/cast/.venv
    uv pip install --python cache/cast/.venv/bin/python edge-tts==7.4.3
fi
exec cache/cast/.venv/bin/python source/reading_desk.py "$@"
