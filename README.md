# Gatito Avatar - Chat Interactivo con TinyLlama

Avatar interactivo de gatito con diseño ASCII que utiliza tinyllama a través de llama.cpp para responder al usuario.

## Requisitos

- Python 3.8+
- llama.cpp instalado
- Modelo tinyllama descargado

## Instalación

1. **Clonar/crear el proyecto:**
   ```bash
   cd gatito
   ```

2. **Instalar dependencias:**
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Configurar rutas (opcional):**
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
   python backend/main.py
   ```

5. **Abrir en navegador:**
   ```
   http://localhost:8000
   ```

## Estructura del Proyecto

```
gatito/
├── backend/
│   ├── main.py           # Servidor Flask + WebSocket
│   ├── llm_client.py     # Cliente para llama.cpp
│   └── requirements.txt
├── frontend/
│   ├── index.html        # Interfaz web
│   └── static/
│       ├── style.css     # Estilos del gatito
│       └── app.js        # Lógica del chat
├── config/
│   └── settings.py       # Configuración
├── setup.sh              # Detección de rutas
└── start.sh              # Script de inicio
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
| `SERVER_HOST` | Host del servidor | `0.0.0.0` |
| `SERVER_PORT` | Puerto del servidor | `8000` |
| `FLASK_DEBUG` | Modo debug de Flask (`1`/`0`) | `0` |

## Uso

1. Abrir `http://localhost:8000`
2. Escribir mensaje en el input
3. Ver respuesta del gatito en tiempo real
4. El avatar ASCII cambia según estado:
   - **Idle**: Esperando input
   - **Thinking**: Procesando respuesta
   - **Happy**: Respuesta enviada
   - **Sleepy**: Desconectado/Error

## Características

- Avatar ASCII animado con 4 estados
- Comunicación en tiempo real via WebSocket
- Historial de conversación con contexto
- Personalidad de gatito juguetón
- Responsive design
- Manejo de errores con mensajes amigables

## Troubleshooting

### "No encuentro mi cerebro de gatito"
- Verifica que llama.cpp esté instalado
- Configura `LLAMA_CPP_PATH`

### Timeout
- tinyllama puede tardar en generar respuestas
- Ajusta `LLAMA_TIMEOUT` (segundos) en el entorno

### Puerto en uso
- Cambia el puerto: `SERVER_PORT=8001 ./start.sh`
