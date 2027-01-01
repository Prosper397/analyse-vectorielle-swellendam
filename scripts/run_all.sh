#!/usr/bin/env bash
# Exécute toute la chaîne (Linux, macOS, Git Bash sous Windows).
# QGIS_PYTHON : interpréteur Python de QGIS, si la détection échoue.
#   QGIS_PYTHON=/d/QGIS/bin/python-qgis-ltr.bat bash scripts/run_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1

if [ -z "${QGIS_PYTHON:-}" ]; then
  for c in python-qgis-ltr.bat python-qgis.bat \
           /Applications/QGIS*.app/Contents/MacOS/bin/python3 python3; do
    if command -v "$c" >/dev/null 2>&1; then QGIS_PYTHON="$c"; break; fi
  done
fi
if [ "$(uname)" = Linux ]; then export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}"; fi
if [ -z "${QGIS_PYTHON:-}" ] || ! "$QGIS_PYTHON" -c "import qgis.core, yaml"; then
  echo "ARRÊT : Python de QGIS introuvable. Définissez QGIS_PYTHON (voir README)." >&2
  exit 1
fi

for s in pipeline_swellendam finalize fix; do
  echo "== $s.py"
  "$QGIS_PYTHON" "scripts/$s.py"
done
echo "TERMINÉ"
