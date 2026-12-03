#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="$SCRIPT_DIR/.env"

echo "=== Gatito Avatar - Setup ==="
echo ""

echo "Buscando llama-cli..."
LLAMA_PATHS=(
    "/usr/local/bin/llama-cli"
    "/usr/bin/llama-cli"
    "$HOME/.local/bin/llama-cli"
    "$HOME/llama.cpp/build/bin/llama-cli"
    "$(find /usr -name 'llama-cli' 2>/dev/null | head -1)"
    "$(find /opt -name 'llama-cli' 2>/dev/null | head -1)"
    "$(find "$HOME" -name 'llama-cli' 2>/dev/null | head -1)"
)

FOUND_LLAMA=""
for path in "${LLAMA_PATHS[@]}"; do
    if [ -f "$path" ] && [ -x "$path" ]; then
        FOUND_LLAMA="$path"
        echo "✓ Encontrado: $path"
        break
    fi
done

if [ -z "$FOUND_LLAMA" ]; then
    echo "✗ llama-cli no encontrado"
    echo ""
    echo "Por favor, especifica la ruta manualmente:"
    echo "  export LLAMA_CPP_PATH=/ruta/a/llama-cli"
fi

echo ""
echo "Buscando modelo tinyllama..."
MODEL_PATHS=(
    "/root/models/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf"
    "$HOME/models/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf"
    "$(find /root -name '*tinyllama*.gguf' 2>/dev/null | head -1)"
    "$(find "$HOME" -name '*tinyllama*.gguf' 2>/dev/null | head -1)"
    "$(find /opt -name '*tinyllama*.gguf' 2>/dev/null | head -1)"
)

FOUND_MODEL=""
for path in "${MODEL_PATHS[@]}"; do
    if [ -f "$path" ]; then
        FOUND_MODEL="$path"
        echo "✓ Encontrado: $path"
        break
    fi
done

if [ -z "$FOUND_MODEL" ]; then
    echo "✗ Modelo tinyllama no encontrado"
    echo ""
    echo "Por favor, descarga el modelo y especifica la ruta:"
    echo "  export MODEL_PATH=/ruta/a/tinyllama-model.gguf"
    echo ""
    echo "Puedes descargar el modelo desde:"
    echo "  https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF"
fi

echo ""
if [ -n "$FOUND_LLAMA" ] && [ -n "$FOUND_MODEL" ]; then
    TMP_ENV="$(mktemp)"
    if [ -f "$ENV_FILE" ]; then
        grep -v -E '^(LLAMA_CPP_PATH|MODEL_PATH)=' "$ENV_FILE" > "$TMP_ENV" || true
    fi
    echo "LLAMA_CPP_PATH=\"$FOUND_LLAMA\"" >> "$TMP_ENV"
    echo "MODEL_PATH=\"$FOUND_MODEL\"" >> "$TMP_ENV"
    mv "$TMP_ENV" "$ENV_FILE"

    echo "=== Configuración detectada ==="
    echo ""
    echo "Guardado en $ENV_FILE (start.sh lo carga automáticamente):"
    echo "  LLAMA_CPP_PATH=$FOUND_LLAMA"
    echo "  MODEL_PATH=$FOUND_MODEL"
    echo ""
    echo "Luego inicia el servidor:"
    echo "  ./start.sh"
else
    echo "=== Configuración incompleta ==="
    echo "Instala llama.cpp y descarga el modelo tinyllama para continuar."
fi

echo ""
echo "Para instalar llama.cpp:"
echo "  git clone https://github.com/ggerganov/llama.cpp"
echo "  cd llama.cpp && make"
echo ""
echo "Para descargar el modelo:"
echo "  wget https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/resolve/main/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf"
