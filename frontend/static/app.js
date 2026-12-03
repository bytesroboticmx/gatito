class GatitoChat {
    constructor() {
        this.ws = null;
        this.isConnected = false;
        this.isBusy = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 3000;
        this.reconnectTimer = null;
        this.maxMessageLength = 2000; // debe coincidir con MAX_MESSAGE_LENGTH del backend
        this.sessionId = this.getOrCreateSessionId();

        this.messagesContainer = document.getElementById('messages');
        this.messageInput = document.getElementById('message-input');
        this.sendBtn = document.getElementById('send-btn');
        this.clearBtn = document.getElementById('clear-btn');
        this.avatar = document.getElementById('avatar');
        this.statusText = document.getElementById('status-text');

        this.catArt = {
            idle: `   /\\_/\\\x20\x20
   ( o.o )\x20
    > ^ <  `,
            thinking: `   /\\_/\\\x20\x20
   ( -.- )\x20
     | |\x20\x20\x20
    THINKING...`,
            happy: `   /\\_/\\\x20\x20
   ( ^.^ )\x20
    > w <\x20\x20
    ✨ MEOW ✨`,
            sleepy: `   /\\_/\\\x20\x20
   ( -.- )\x20
    > z z\x20\x20
    *zzz*`
        };

        this.init();
    }

    getOrCreateSessionId() {
        const valid = (id) => typeof id === 'string' && /^[A-Za-z0-9_-]{1,64}$/.test(id);
        try {
            let id = localStorage.getItem('gatito-session-id');
            if (!valid(id)) {
                id = (window.crypto && typeof crypto.randomUUID === 'function')
                    ? crypto.randomUUID().replace(/-/g, '')
                    : `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
                localStorage.setItem('gatito-session-id', id);
            }
            return id;
        } catch (error) {
            return `session-${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
        }
    }

    saveSessionId(id) {
        this.sessionId = id;
        try {
            localStorage.setItem('gatito-session-id', id);
        } catch (error) {
            console.warn('No se pudo guardar el id de sesión:', error);
        }
    }

    init() {
        this.setBusy(true);
        this.connect();
        this.setupEventListeners();
    }

    connect() {
        if (this.reconnectTimer) {
            clearTimeout(this.reconnectTimer);
            this.reconnectTimer = null;
        }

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
                this.setBusy(false);
            };

            this.ws.onmessage = (event) => {
                let data;
                try {
                    data = JSON.parse(event.data);
                } catch (error) {
                    console.error('Respuesta inválida del servidor:', error);
                    this.addErrorMessage('respuesta inválida del servidor');
                    return;
                }
                this.handleMessage(data);
            };

            this.ws.onclose = (event) => {
                console.log('Disconnected from Gatito:', event.reason);
                this.isConnected = false;
                this.setBusy(false);
                this.updateAvatar('sleepy', 'Desconectado');

                if (this.reconnectAttempts < this.maxReconnectAttempts) {
                    this.reconnectAttempts++;
                    this.addSystemMessage(`Reconectando... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
                    this.reconnectTimer = setTimeout(() => {
                        this.reconnectTimer = null;
                        this.connect();
                    }, this.reconnectDelay);
                } else {
                    this.addErrorMessage('No se pudo conectar con Gatito después de varios intentos');
                }
            };

            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.updateAvatar('sleepy', 'Error de conexión');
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
                this.updateAvatar('idle', this.isConnected ? 'Esperando...' : 'Desconectado');
            }
        });
    }

    sendMessage() {
        const message = this.messageInput.value.trim();

        if (!message || !this.isConnected || this.isBusy) {
            return;
        }

        if (message.length > this.maxMessageLength) {
            this.addErrorMessage(`el mensaje es muy largo (máx. ${this.maxMessageLength} caracteres)`);
            return;
        }

        this.addUserMessage(message);
        this.ws.send(JSON.stringify({ message, session_id: this.sessionId }));

        this.messageInput.value = '';
        this.setBusy(true);
        this.updateAvatar('thinking', 'Gatito está pensando...');
    }

    clearChat() {
        if (!this.isConnected || this.isBusy) {
            return;
        }

        this.messagesContainer.innerHTML = '';
        this.addSystemMessage('Chat limpiado');
        this.updateAvatar('happy', '¡Listo!');
        this.ws.send(JSON.stringify({ action: 'clear', session_id: this.sessionId }));
    }

    handleMessage(data) {
        switch (data.type) {
            case 'session':
                this.saveSessionId(data.session_id);
                break;

            case 'system':
                this.addSystemMessage(data.content);
                break;

            case 'status':
                if (data.status === 'thinking') {
                    this.updateAvatar('thinking', data.content);
                }
                break;

            case 'message':
                this.addAssistantMessage(data.content);
                this.updateAvatar('happy', 'Miaw~');
                this.setBusy(false);
                break;

            case 'error':
                this.addErrorMessage(data.content);
                this.updateAvatar('sleepy', 'Error');
                this.setBusy(false);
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

    setBusy(busy) {
        this.isBusy = busy;
        const disabled = busy || !this.isConnected;
        this.sendBtn.disabled = disabled;
        this.messageInput.disabled = disabled;
        this.clearBtn.disabled = disabled;
        if (!disabled) {
            this.messageInput.focus();
        }
    }

    scrollToBottom() {
        this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.gatitoChat = new GatitoChat();
});
