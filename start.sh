#!/bin/bash

echo "=== Gatito Avatar - Startup ==="
echo ""

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"

echo "Verificando dependencias Python..."
python -c "import flask; import flask_cors; import flask_sock; print('✓ Dependencias OK')" || {
    echo "Instalando dependencias..."
    pip install --no-cache-dir -q -r backend/requirements.txt
}

if [ ! -f "$LLAMA_CPP_PATH" ] || [ ! -f "$MODEL_PATH" ]; then
    echo ""
    echo "⚠️  Configuración de rutas:"
    echo "   LLAMA_CPP_PATH: ${LLAMA_CPP_PATH:-no configurado}"
    echo "   MODEL_PATH: ${MODEL_PATH:-no configurado}"
    echo ""
    echo "Ejecuta ./setup.sh para detectar automáticamente las rutas"
    echo "o configura las variables de entorno antes de iniciar."
    echo ""
fi

PORT="${SERVER_PORT:-8000}"

echo ""
echo "🚀 Iniciando servidor Gatito..."
echo "   Abre tu navegador en: http://localhost:${PORT}"
echo ""

python backend/main.py