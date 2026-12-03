#!/bin/bash

echo "=== Gatito Avatar - Startup ==="
echo ""

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"

# setup.sh guarda aquí las rutas detectadas; las variables del entorno tienen prioridad.
if [ -f .env ]; then
    set -a
    . ./.env
    set +a
fi

PYTHON_BIN="${PYTHON:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    PYTHON_BIN="python"
fi

echo "Verificando dependencias Python..."
"$PYTHON_BIN" -c "import flask; import flask_cors; import flask_sock; import simple_websocket" || {
    echo "Instalando dependencias..."
    "$PYTHON_BIN" -m pip install --no-cache-dir -q -r backend/requirements.txt || {
        echo "✗ No se pudieron instalar las dependencias. Revisa tu entorno Python."
        exit 1
    }
}

echo "Verificando llama.cpp y el modelo..."
"$PYTHON_BIN" - <<'PY' || exit 1
import sys
from config.settings import check_runtime

ready, problems = check_runtime()
if not ready:
    print("✗ Configuración incompleta:", file=sys.stderr)
    for problem in problems:
        print(f"  - {problem}", file=sys.stderr)
    print("Ejecuta ./setup.sh o configura LLAMA_CPP_PATH y MODEL_PATH", file=sys.stderr)
    sys.exit(1)
print("✓ Modelo y llama-cli listos")
PY

PORT="$("$PYTHON_BIN" -c 'from config.settings import SERVER_PORT; print(SERVER_PORT)')"
HOST="$("$PYTHON_BIN" -c 'from config.settings import SERVER_HOST; print(SERVER_HOST)')"

echo ""
echo "🚀 Iniciando servidor Gatito..."
echo "   Abre tu navegador en: http://${HOST}:${PORT}"
echo ""

exec "$PYTHON_BIN" backend/main.py
