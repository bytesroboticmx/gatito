# Gatito Avatar - Chat Interactivo con TinyLlama

Avatar interactivo de gatito con diseño ASCII que utiliza TinyLlama para responder al usuario. Soporta dos backends: **Ollama** (recomendado, `tinyllama`) y **llama.cpp** (`llama-cli` + GGUF).

**Versión actual: 1.2** — ver [Cambios recientes](#cambios-recientes-v12).

## Requisitos

- Python 3.10+
- Uno de estos backends:
  - **Ollama** con el modelo `tinyllama` (`ollama pull tinyllama`) y el servicio en marcha (`ollama serve`)
  - **llama.cpp** con `llama-cli` y un modelo TinyLlama en GGUF

## Instalación

1. **Entrar al proyecto:**
   ```bash
   cd gatito
   ```

2. **Instalar dependencias:**
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Detectar el backend disponible (recomendado):**
   ```bash
   ./setup.sh
   ```
   Si Ollama tiene `tinyllama`, configura `LLM_BACKEND=ollama`. Si no, busca `llama-cli` y el GGUF. Guarda la configuración en `.env` (ignorado por Git) y `start.sh` lo carga automáticamente. Para forzar un backend:
   ```bash
   SETUP_BACKEND=ollama ./setup.sh
   SETUP_BACKEND=llama.cpp ./setup.sh
   ```
   Configuración manual equivalente:
   ```bash
   # Ollama
   export LLM_BACKEND=ollama OLLAMA_MODEL=tinyllama OLLAMA_HOST=http://127.0.0.1:11434
   # llama.cpp
   export LLM_BACKEND=llama.cpp LLAMA_CPP_PATH=/ruta/a/llama-cli MODEL_PATH=/ruta/a/tinyllama.gguf
   ```

   > Si existe `.env`, `start.sh` lo carga y sus valores prevalecen sobre las variables exportadas. Para cambiar de backend de forma permanente, edita `.env` o vuelve a ejecutar `setup.sh` con `SETUP_BACKEND`.

4. **Ejecutar el servidor:**
   ```bash
   ./start.sh
   ```

   O manualmente:
   ```bash
   PYTHONPATH=. python backend/main.py
   ```

5. **Abrir en navegador:**
   ```
   http://localhost:8000
   ```

   `start.sh` valida la configuración antes de arrancar y se detiene con un mensaje claro si falta el backend elegido. `GET /health` devuelve `backend`, `model_ready` y los `problems` detectados.

## Estructura del Proyecto

```
gatito/
├── backend/
│   ├── main.py           # Servidor Flask + WebSocket, sesiones y rate limit
│   ├── llm_client.py     # BaseClient, LlamaClient y OllamaClient
│   └── requirements.txt
├── frontend/
│   ├── index.html        # Interfaz web
│   └── static/
│       ├── style.css     # Estilos del gatito
│       └── app.js        # Lógica del chat
├── config/
│   └── settings.py       # Configuración y validación de rutas
├── tests/
│   ├── test_llm_client.py
│   └── test_ollama_client.py
├── setup.sh              # Detecta Ollama/llama.cpp y escribe .env
├── start.sh              # Script de inicio
├── clases_gatito.png     # Diagrama de clases del proyecto
└── .env                  # Config detectada (generado, no versionado)
```

## Variables de Entorno

| Variable | Descripción | Valor por Defecto |
|----------|-------------|-------------------|
| `LLM_BACKEND` | `ollama` o `llama.cpp` | `llama.cpp` |
| `OLLAMA_MODEL` | Modelo de Ollama usado por Gatito | `tinyllama` |
| `OLLAMA_HOST` | URL del daemon de Ollama | `http://127.0.0.1:11434` |
| `OLLAMA_TIMEOUT` | Timeout (s) para `/api/chat` | `120` |
| `OLLAMA_KEEP_ALIVE` | Tiempo que Ollama mantiene el modelo cargado | `5m` |
| `LLAMA_CPP_PATH` | Ruta a ejecutable llama-cli | `/usr/local/bin/llama-cli` |
| `MODEL_PATH` | Ruta al modelo tinyllama | `/root/models/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf` |
| `TEMPERATURE` | Temperatura de generación | `0.7` |
| `MAX_TOKENS` | Máximo tokens por respuesta | `256` |
| `CONTEXT_WINDOW` | Tamaño del contexto | `4096` |
| `MAX_HISTORY_TURNS` | Turnos de historial usados como contexto | `10` |
| `LLAMA_TIMEOUT` | Timeout (s) para generación del modelo | `60` |
| `MAX_MESSAGE_LENGTH` | Caracteres máximos por mensaje | `2000` |
| `MIN_MESSAGE_INTERVAL` | Segundos mínimos entre mensajes por sesión | `0.5` |
| `MAX_SESSIONS` | Sesiones simultáneas (se descarta la menos usada) | `50` |
| `SESSION_TTL` | Segundos de inactividad antes de descartar una sesión | `3600` |
| `LLAMA_EXTRA_ARGS` | Argumentos extra para llama-cli (p. ej. `-no-cnv`) | vacío |
| `SERVER_HOST` | Host del servidor (sólo local por defecto) | `127.0.0.1` |
| `SERVER_PORT` | Puerto del servidor | `8000` |
| `FLASK_DEBUG` | Modo debug de Flask (`1`/`0`) | `0` |

Los valores numéricos inválidos se ignoran con un aviso y se usa el valor por defecto.

## Uso

1. Abrir `http://localhost:8000`
2. Escribir mensaje en el input
3. Ver respuesta del gatito en tiempo real
4. El avatar ASCII cambia según estado:
   - **Idle**: Esperando input
   - **Thinking**: Procesando respuesta
   - **Happy**: Respuesta enviada
   - **Sleepy**: Desconectado/Error
5. El botón *Limpiar* borra el chat y el historial de esa sesión. Se deshabilita mientras Gatito está pensando para evitar respuestas fuera de orden.

## Características

- Avatar ASCII animado con 4 estados
- Comunicación en tiempo real via WebSocket
- Historial por sesión (sobrevive a reconexiones) con contexto ChatML / mensajes de Ollama
- Dos backends intercambiables con la misma interfaz (`BaseClient`)
- Límites de mensaje, intervalo mínimo y número de sesiones
- Personalidad de gatito juguetón
- Diseño responsive
- Manejo de errores con mensajes amigables (sin exponer excepciones al cliente)

## Seguridad

El servidor escucha en `127.0.0.1` por defecto. Si necesitas exponerlo en la red, hazlo de forma explícita y consciente:

```bash
SERVER_HOST=0.0.0.0 ./start.sh
```

No hay autenticación: cualquiera que pueda alcanzar el puerto puede enviar mensajes y consumir el modelo (Ollama o llama.cpp). Limítalo a redes de confianza o colócalo detrás de un proxy con autenticación.

## Cambios recientes (v1.2)

- **Ollama como backend preferido:** `setup.sh` detecta `ollama` y `tinyllama`, y guarda `LLM_BACKEND=ollama`, `OLLAMA_MODEL=tinyllama` y `OLLAMA_HOST` en `.env`.
- **Backend intercambiable:** `BaseClient`, `LlamaClient` y `OllamaClient` comparten interfaz; `create_client()` elige según `LLM_BACKEND` sin tocar el servidor.
- **Sesiones persistentes:** `session_id` en `localStorage` y `SessionManager` con límite, TTL y rate limit; el historial sobrevive reconexiones.
- **Prompt y respuesta:** ChatML para llama.cpp, historial como mensajes para Ollama y limpieza de tokens sin truncar texto válido.
- **Robustez:** validación del backend en `check_runtime()` y `/health`, errores amigables (sin excepciones al cliente), cierre limpio del WebSocket y límites de mensaje e intervalo.
- **Herramientas:** 14 tests unitarios y diagrama de clases `clases_gatito.png`.

## Tests

```bash
python -m unittest discover -s tests -v
```

Los tests de Ollama simulan las respuestas HTTP, así que no necesitan el daemon en marcha (14 pruebas en total).

## Troubleshooting

### "No tengo el modelo tinyllama" (Ollama)
- Ejecuta `ollama pull tinyllama`
- Comprueba que aparece en `ollama list`
- Si el daemon no responde: `ollama serve`

### "No encuentro mi cerebro de gatito"
- Verifica que llama.cpp esté instalado
- Configura `LLAMA_CPP_PATH` y `MODEL_PATH`, o ejecuta `./setup.sh`
- Para cambiar de backend: edita `.env` o ejecuta `SETUP_BACKEND=ollama ./setup.sh`

### "Configuración incompleta" al iniciar
- Revisa qué backend y rutas imprime `start.sh`
- Con Ollama: modelo presente y servicio en marcha
- Con llama.cpp: `MODEL_PATH` debe apuntar a un `.gguf` existente

### Timeout
- TinyLlama puede tardar en generar respuestas
- Ajusta `OLLAMA_TIMEOUT` (Ollama) o `LLAMA_TIMEOUT` (llama.cpp) en segundos

### Respuestas con tokens raros (`<|im_start|>`)
- Algunas versiones de llama-cli aplican su propia plantilla de chat. Prueba `LLAMA_EXTRA_ARGS="-no-cnv"` o usa un build que respete el prompt ChatML literal.

### Puerto en uso
- Cambia el puerto: `SERVER_PORT=8001 ./start.sh`
