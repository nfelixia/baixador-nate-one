#!/bin/bash
# Gera docs/Tutorial-da-Mari.pdf a partir de tutorial.html (Windows com Edge, no Git Bash)
D="$(cd "$(dirname "$0")" && pwd -W)"
"/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless=new --no-first-run --user-data-dir="$(cygpath -m "${TMPDIR:-/tmp}")/edge-pdf" --allow-file-access-from-files --no-pdf-header-footer --print-to-pdf="$D/Tutorial-da-Mari.pdf" "file:///$D/tutorial.html"
