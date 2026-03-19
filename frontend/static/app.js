class GatitoChat {
    constructor() {
        this.ws = null;
        this.isConnected = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 3000;
        
        this.messagesContainer = document.getElementById('messages');
        this.messageInput = document.getElementById('message-input');
        this.sendBtn = document.getElementById('send-btn');
        this.clearBtn = document.getElementById('clear-btn');
        this.avatar = document.getElementById('avatar');
        this.statusText = document.getElementById('status-text');
        
        this.catArt = {
            idle: `   /\\_/\\  
  ( o.o ) 
   > ^ <  `,
            thinking: `   /\\_/\\  
  ( -.- ) 
    | |   
   THINKING...`,
            happy: `   /\\_/\\  
  ( ^.^ ) 
   > w <  
   ✨ MEOW ✨`,
            sleepy: `   /\\_/\\  
  ( -.- ) 
   > z z  
   *zzz*`
        };
        
        this.init();
    }
    
    init() {
        this.connect();
        this.setupEventListeners();
    }
    
    connect() {
        const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${wsProtocol}//${window.location.host}/ws`;
        
        this.updateAvatar('idle', 'Conectando con Gatito...');
        
        try {
            this.ws = new WebSocket(wsUrl);
            
            this.ws.onopen = () => {
                console.log('Connected to Gatito!');
                this.isConnected = true;
                this.reconnectAttempts = 0;
                this.updateAvatar('happy', '¡Conectado!');
                this.addSystemMessage('Conectado con Gatito');
            };
            
            this.ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                this.handleMessage(data);
            };
            
            this.ws.onclose = (event) => {
                console.log('Disconnected from Gatito:', event.reason);
                this.isConnected = false;
                this.updateAvatar('sleepy', 'Desconectado');
                
                if (this.reconnectAttempts < this.maxReconnectAttempts) {
                    this.reconnectAttempts++;
                    this.addSystemMessage(`Reconectando... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
                    setTimeout(() => this.connect(), this.reconnectDelay);
                } else {
                    this.addErrorMessage('No se pudo conectar con Gatito después de varios intentos');
                }
            };
            
            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.addErrorMessage('Error de conexión');
            };
            
        } catch (error) {
            console.error('Failed to create WebSocket:', error);
            this.addErrorMessage('Error al crear conexión');
        }
    }
    
    setupEventListeners() {
        this.sendBtn.addEventListener('click', () => this.sendMessage());
        
        this.messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        this.clearBtn.addEventListener('click', () => this.clearChat());
        
        this.messageInput.addEventListener('input', () => {
            if (this.messageInput.value.trim()) {
                this.updateAvatar('idle', 'Escribiendo...');
            } else {
                this.updateAvatar('idle', 'Esperando...');
            }
        });
    }
    
    sendMessage() {
        const message = this.messageInput.value.trim();
        
        if (!message || !this.isConnected) {
            return;
        }
        
        this.addUserMessage(message);
        
        this.ws.send(JSON.stringify({ message }));
        
        this.messageInput.value = '';
        this.sendBtn.disabled = true;
        this.messageInput.disabled = true;
        
        this.updateAvatar('thinking', 'Gatito está pensando...');
    }
    
    clearChat() {
        this.messagesContainer.innerHTML = '';
        this.addSystemMessage('Chat limpiado');
        
        fetch('/clear', { method: 'POST' })
            .then(() => console.log('History cleared'))
            .catch(err => console.error('Error clearing history:', err));
    }
    
    handleMessage(data) {
        switch (data.type) {
            case 'system':
                this.addSystemMessage(data.content);
                this.updateAvatar('happy', '¡Listo!');
                this.enableInput();
                break;
                
            case 'status':
                if (data.status === 'thinking') {
                    this.updateAvatar('thinking', data.content);
                }
                break;
                
            case 'message':
                this.addAssistantMessage(data.content);
                this.updateAvatar('happy', 'Miaw~');
                this.enableInput();
                break;
                
            case 'error':
                this.addErrorMessage(data.content);
                this.updateAvatar('sleepy', 'Error');
                this.enableInput();
                break;
        }
    }
    
    addSystemMessage(text) {
        const msgDiv = document.createElement('div');
        msgDiv.className = 'message system';
        msgDiv.textContent = text;
        this.messagesContainer.appendChild(msgDiv);
        this.scrollToBottom();
    }
    
    addUserMessage(text) {
        const msgDiv = document.createElement('div');
        msgDiv.className = 'message user';
        msgDiv.textContent = text;
        this.messagesContainer.appendChild(msgDiv);
        this.scrollToBottom();
    }
    
    addAssistantMessage(text) {
        const msgDiv = document.createElement('div');
        msgDiv.className = 'message assistant';
        msgDiv.textContent = text;
        this.messagesContainer.appendChild(msgDiv);
        this.scrollToBottom();
    }
    
    addErrorMessage(text) {
        const msgDiv = document.createElement('div');
        msgDiv.className = 'message error';
        msgDiv.textContent = `Error: ${text}`;
        this.messagesContainer.appendChild(msgDiv);
        this.scrollToBottom();
    }
    
    updateAvatar(state, statusText) {
        const art = this.catArt[state] || this.catArt.idle;
        this.avatar.querySelector('.cat-art').className = `cat-art ${state}`;
        this.avatar.querySelector('pre').textContent = art;
        this.avatar.className = `avatar-ascii ${state}`;
        this.statusText.textContent = statusText;
    }
    
    enableInput() {
        this.sendBtn.disabled = false;
        this.messageInput.disabled = false;
        this.messageInput.focus();
    }
    
    scrollToBottom() {
        this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.gatitoChat = new GatitoChat();
});