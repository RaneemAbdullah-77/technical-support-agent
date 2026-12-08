
const messagesContainer = document.getElementById("messages");
const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");
const connectionStatus = document.getElementById("connection-status");

let socket;
let currentAssistantMessage = null;
let isWaiting = false;

function connectWebSocket() {
    socket = new WebSocket("ws://127.0.0.1:8000/ws/chat");

    socket.onopen = () => {
        connectionStatus.textContent = "Connected";
        connectionStatus.style.color = "#4ade80";
        sendButton.disabled = false;
    };

    socket.onmessage = (event) => {
        const data = JSON.parse(event.data);

        switch (data.type) {
            case "sources":
                currentAssistantMessage = createAssistantMessage();
                displaySources(currentAssistantMessage, data.sources || []);
                break;

            case "token":
                if (!currentAssistantMessage) {
                    currentAssistantMessage = createAssistantMessage();
                }

                appendToken(currentAssistantMessage, data.content);
                break;

            case "done":
                currentAssistantMessage = null;
                isWaiting = false;
                sendButton.disabled = socket.readyState !== WebSocket.OPEN;
                messageInput.disabled = false;
                messageInput.focus();
                break;

            case "error":
                addMessage(data.content, "bot");
                currentAssistantMessage = null;
                isWaiting = false;
                sendButton.disabled = socket.readyState !== WebSocket.OPEN;
                messageInput.disabled = false;
                break;

            case "message":
                addMessage(data.content, "bot");
                break;
        }
    };

    socket.onclose = () => {
        connectionStatus.textContent = "Disconnected";
        connectionStatus.style.color = "#f87171";
        sendButton.disabled = true;
        messageInput.disabled = true;
        isWaiting = false;
    };

    socket.onerror = () => {
        connectionStatus.textContent = "Connection error";
    };
}

function addMessage(content, sender) {
    const message = document.createElement("div");
    message.className = `message ${sender}`;
    message.textContent = content;

    messagesContainer.appendChild(message);
    scrollToBottom();

    return message;
}

function createAssistantMessage() {
    const message = document.createElement("div");
    message.className = "message bot";

    const content = document.createElement("div");
    content.className = "assistant-content";

    const sources = document.createElement("div");
    sources.className = "assistant-sources";

    message.appendChild(content);
    message.appendChild(sources);

    messagesContainer.appendChild(message);
    scrollToBottom();

    return { message, content, sources };
}

function appendToken(assistant, token) {
    assistant.content.appendChild(document.createTextNode(token));
    scrollToBottom();
}

function displaySources(assistant, sources) {
    if (!sources.length) {
        return;
    }

    const heading = document.createElement("div");
    heading.className = "sources-heading";
    heading.textContent = "Sources:";

    assistant.sources.appendChild(heading);

    const list = document.createElement("ul");

    sources.forEach((source) => {
        const item = document.createElement("li");
        item.textContent = source.title || source.source || "Unknown source";
        list.appendChild(item);
    });

    assistant.sources.appendChild(list);
}

function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

chatForm.addEventListener("submit", (event) => {
    event.preventDefault();

    const message = messageInput.value.trim();

    if (
        !message ||
        isWaiting ||
        !socket ||
        socket.readyState !== WebSocket.OPEN
    ) {
        return;
    }

    addMessage(message, "user");

    isWaiting = true;
    sendButton.disabled = true;
    messageInput.disabled = true;

    socket.send(JSON.stringify({ message }));

    messageInput.value = "";
});

sendButton.disabled = true;
connectWebSocket();
