#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="$SCRIPT_DIR/.env"
BACKEND="${SETUP_BACKEND:-auto}"   # auto | ollama | llama.cpp

echo "=== Gatito Avatar - Setup ==="
echo ""

echo "Buscando Ollama..."
OLLAMA_BIN="$(command -v ollama || true)"
OLLAMA_MODEL_FOUND=""
if [ -n "$OLLAMA_BIN" ]; then
    echo "✓ Encontrado: $OLLAMA_BIN"
    if MODELS="$(ollama list 2>/dev/null)"; then
        OLLAMA_MODEL_FOUND="$(printf '%s\n' "$MODELS" | awk 'NR>1 && $1 ~ /^tinyllama(:|$)/ {print $1; exit}')"
        if [ -n "$OLLAMA_MODEL_FOUND" ]; then
            echo "✓ Modelo Ollama: $OLLAMA_MODEL_FOUND"
        else
            echo "✗ Ollama no tiene 'tinyllama'"
            echo "  Descárgalo con: ollama pull tinyllama"
        fi
    else
        echo "✗ Ollama no responde. Inicia el servicio con: ollama serve"
    fi
else
    echo "✗ Ollama no encontrado (backend opcional)"
fi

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
fi

echo ""
echo "Buscando modelo tinyllama (GGUF)..."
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
    echo "✗ Modelo GGUF no encontrado"
fi

CHOSEN=""
case "$BACKEND" in
    ollama)
        if [ -n "$OLLAMA_BIN" ] && [ -n "$OLLAMA_MODEL_FOUND" ]; then
            CHOSEN="ollama"
        else
            echo "✗ Pediste ollama pero no está listo: instala Ollama, ejecuta 'ollama pull tinyllama' y 'ollama serve'."
        fi
        ;;
    llama.cpp)
        if [ -n "$FOUND_LLAMA" ] && [ -n "$FOUND_MODEL" ]; then
            CHOSEN="llama.cpp"
        else
            echo "✗ Pediste llama.cpp pero faltan llama-cli o el modelo GGUF."
        fi
        ;;
    *)
        if [ -n "$OLLAMA_BIN" ] && [ -n "$OLLAMA_MODEL_FOUND" ]; then
            CHOSEN="ollama"
        elif [ -n "$FOUND_LLAMA" ] && [ -n "$FOUND_MODEL" ]; then
            CHOSEN="llama.cpp"
        fi
        ;;
esac

echo ""
if [ -n "$CHOSEN" ]; then
    TMP_ENV="$(mktemp)"
    if [ -f "$ENV_FILE" ]; then
        grep -v -E '^(LLM_BACKEND|OLLAMA_MODEL|OLLAMA_HOST|LLAMA_CPP_PATH|MODEL_PATH)=' "$ENV_FILE" > "$TMP_ENV" || true
    fi

    if [ "$CHOSEN" = "ollama" ]; then
        echo 'LLM_BACKEND="ollama"' >> "$TMP_ENV"
        echo 'OLLAMA_MODEL="tinyllama"' >> "$TMP_ENV"
        echo 'OLLAMA_HOST="http://127.0.0.1:11434"' >> "$TMP_ENV"
    else
        echo 'LLM_BACKEND="llama.cpp"' >> "$TMP_ENV"
        echo "LLAMA_CPP_PATH=\"$FOUND_LLAMA\"" >> "$TMP_ENV"
        echo "MODEL_PATH=\"$FOUND_MODEL\"" >> "$TMP_ENV"
    fi
    mv "$TMP_ENV" "$ENV_FILE"

    echo "=== Configuración detectada ==="
    echo ""
    echo "Backend seleccionado: $CHOSEN"
    echo "Guardado en $ENV_FILE (start.sh lo carga automáticamente):"
    if [ "$CHOSEN" = "ollama" ]; then
        echo "  LLM_BACKEND=ollama"
        echo "  OLLAMA_MODEL=tinyllama"
        echo "  OLLAMA_HOST=http://127.0.0.1:11434"
    else
        echo "  LLM_BACKEND=llama.cpp"
        echo "  LLAMA_CPP_PATH=$FOUND_LLAMA"
        echo "  MODEL_PATH=$FOUND_MODEL"
    fi
    echo ""
    echo "Luego inicia el servidor:"
    echo "  ./start.sh"
else
    echo "=== Configuración incompleta ==="
    echo "Configura uno de estos dos backends:"
    echo "  Ollama:    ollama pull tinyllama && ollama serve"
    echo "  llama.cpp: instala llama-cli y descarga un tinyllama en GGUF"
fi

echo ""
echo "Para usar Ollama:"
echo "  curl -fsSL https://ollama.com/install.sh | sh"
echo "  ollama pull tinyllama"
echo "  ollama serve"
echo ""
echo "Para usar llama.cpp:"
echo "  git clone https://github.com/ggerganov/llama.cpp"
echo "  cd llama.cpp && make"
echo ""
echo "Para forzar un backend: SETUP_BACKEND=ollama ./setup.sh  (o llama.cpp)"
echo "Para descargar el modelo GGUF:"
echo "  wget https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/resolve/main/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf"
