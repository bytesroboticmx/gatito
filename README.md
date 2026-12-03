# Gatito Avatar - Chat Interactivo con TinyLlama

Avatar interactivo de gatito con diseño ASCII que utiliza tinyllama a través de llama.cpp para responder al usuario.

## Requisitos

- Python 3.10+
- llama.cpp instalado (`llama-cli`)
- Modelo TinyLlama descargado (formato GGUF)

## Instalación

1. **Entrar al proyecto:**
   ```bash
   cd gatito
   ```

2. **Instalar dependencias:**
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Detectar llama-cli y el modelo (recomendado):**
   ```bash
   ./setup.sh
   ```
   Guarda las rutas encontradas en `.env` (ignorado por Git). `start.sh` lo carga automáticamente.
   También puedes configurar las variables manualmente:
   ```bash
   export LLAMA_CPP_PATH="/ruta/a/llama-cli"
   export MODEL_PATH="/ruta/a/tinyllama-model.gguf"
   ```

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

   `start.sh` valida la configuración antes de arrancar y se detiene con un mensaje claro si falta `llama-cli` o el modelo. Puedes comprobar el estado en `http://localhost:8000/health`.

## Estructura del Proyecto

```
gatito/
├── backend/
│   ├── main.py           # Servidor Flask + WebSocket, sesiones y rate limit
│   ├── llm_client.py     # Cliente para llama.cpp (prompt ChatML)
│   └── requirements.txt
├── frontend/
│   ├── index.html        # Interfaz web
│   └── static/
│       ├── style.css     # Estilos del gatito
│       └── app.js        # Lógica del chat
├── config/
│   └── settings.py       # Configuración y validación de rutas
├── tests/
│   └── test_llm_client.py
├── setup.sh              # Detección de rutas y escritura de .env
├── start.sh              # Script de inicio
└── .env                  # Rutas detectadas (generado, no versionado)
```

## Variables de Entorno

| Variable | Descripción | Valor por Defecto |
|----------|-------------|-------------------|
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
- Historial por sesión (sobrevive a reconexiones) con contexto ChatML
- Límites de mensaje, intervalo mínimo y número de sesiones
- Personalidad de gatito juguetón
- Diseño responsive
- Manejo de errores con mensajes amigables (sin exponer excepciones al cliente)

## Seguridad

El servidor escucha en `127.0.0.1` por defecto. Si necesitas exponerlo en la red, hazlo de forma explícita y consciente:

```bash
SERVER_HOST=0.0.0.0 ./start.sh
```

No hay autenticación: cualquiera que pueda alcanzar el puerto puede enviar mensajes y lanzar procesos de llama.cpp. Limítalo a redes de confianza o colócalo detrás de un proxy con autenticación.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Troubleshooting

### "No encuentro mi cerebro de gatito"
- Verifica que llama.cpp esté instalado
- Configura `LLAMA_CPP_PATH` o ejecuta `./setup.sh`

### "Configuración incompleta" al iniciar
- Revisa las rutas que imprime `start.sh`
- Comprueba que `MODEL_PATH` apunta a un archivo `.gguf` existente

### Timeout
- tinyllama puede tardar en generar respuestas
- Ajusta `LLAMA_TIMEOUT` (segundos) en el entorno

### Respuestas con tokens raros (`<|im_start|>`)
- Algunas versiones de llama-cli aplican su propia plantilla de chat. Prueba `LLAMA_EXTRA_ARGS="-no-cnv"` o usa un build que respete el prompt ChatML literal.

### Puerto en uso
- Cambia el puerto: `SERVER_PORT=8001 ./start.sh`
