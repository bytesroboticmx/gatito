import logging
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from flask_sock import Sock
import json
from pathlib import Path
from backend.llm_client import LlamaClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, 
            template_folder=str(Path(__file__).parent.parent / 'frontend'),
            static_folder=str(Path(__file__).parent.parent / 'frontend' / 'static'))
CORS(app)
sock = Sock(app)

llm_client = LlamaClient()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/health')
def health():
    return jsonify({"status": "healthy", "service": "gatito"})


@app.route('/clear', methods=['POST'])
def clear_history():
    llm_client.clear_history()
    return jsonify({"status": "history cleared"})


@sock.route('/ws')
def websocket(ws):
    logger.info("Client connected")
    
    try:
        welcome_message = json.dumps({
            "type": "system",
            "content": "¡Miau! ¡Hola! Soy Gatito 🐱 ¿De qué quieres hablar?~"
        })
        ws.send(welcome_message)
        
        while True:
            data = ws.receive()
            if data is None:
                break
            
            try:
                message_data = json.loads(data)
                user_message = message_data.get("message", "").strip()
                
                if not user_message:
                    continue
                
                logger.info(f"Received: {user_message[:50]}...")
                
                thinking_msg = json.dumps({
                    "type": "status",
                    "status": "thinking",
                    "content": "Gatito está pensando..."
                })
                ws.send(thinking_msg)
                
                response = llm_client.generate_sync(user_message)
                
                response_msg = json.dumps({
                    "type": "message",
                    "content": response
                })
                ws.send(response_msg)
                
            except json.JSONDecodeError:
                logger.error("Invalid JSON received")
                ws.send(json.dumps({"type": "error", "content": "Mensaje inválido"}))
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                ws.send(json.dumps({"type": "error", "content": str(e)}))
                
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        logger.info("Client disconnected")


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)