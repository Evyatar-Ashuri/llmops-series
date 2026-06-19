let currentSessionId = null;

const newSessionBtn = document.getElementById("new-session-btn");
const currentSessionIdEl = document.getElementById("current-session-id");
const sessionStatusEl = document.getElementById("session-status");
const uploadForm = document.getElementById("upload-form");
const fileInput = document.getElementById("file-input");
const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");
const chatOutput = document.getElementById("chat-output");

function setSession(sessionId) {
  currentSessionId = sessionId;
  currentSessionIdEl.textContent = sessionId ?? "None";
}

function setStatus(message) {
  sessionStatusEl.textContent = message;
}

async function createSession() {
  setStatus("Creating new session...");

  const response = await fetch("/sessions", {
    method: "POST",
    credentials: "include",
    headers: {
      "Accept": "application/json",
    },
  });

  if (!response.ok) {
    throw new Error(`Failed to create session: ${response.status}`);
  }

  const data = await response.json();
  setSession(data.id);
  setStatus("New session created successfully.");
  return data;
}

newSessionBtn?.addEventListener("click", async () => {
  try {
    await createSession();
  } catch (error) {
    console.error(error);
    setStatus("Failed to create session.");
  }
});

uploadForm?.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (!currentSessionId) {
    setStatus("Please create a new session first.");
    return;
  }

  const file = fileInput?.files?.[0];
  if (!file) {
    setStatus("Please select a file.");
    return;
  }

  const formData = new FormData();
  formData.append("files", file);
  formData.append("session_id", currentSessionId);

  try {
    const response = await fetch("/upload", {
      method: "POST",
      credentials: "include",
      body: formData,
    });

    if (!response.ok) {
      throw new Error(`Upload failed: ${response.status}`);
    }

    const data = await response.json();
    console.log("Upload response:", data);
    setStatus("File uploaded successfully.");
  } catch (error) {
    console.error(error);
    setStatus("Upload failed.");
  }
});

chatForm?.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (!currentSessionId) {
    setStatus("Please create a new session first.");
    return;
  }

  const message = messageInput.value.trim();
  if (!message) {
    setStatus("Please enter a message.");
    return;
  }

  try {
    const response = await fetch("/chat", {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        "Accept": "application/json",
      },
      body: JSON.stringify({
        session_id: currentSessionId,
        message: message,
      }),
    });

    if (!response.ok) {
      throw new Error(`Chat failed: ${response.status}`);
    }

    const data = await response.json();
    chatOutput.innerHTML += `
      <div class="chat-message user"><strong>You:</strong> ${message}</div>
      <div class="chat-message assistant"><strong>Assistant:</strong> ${data.answer}</div>
    `;
    messageInput.value = "";
    setStatus("Message sent successfully.");
  } catch (error) {
    console.error(error);
    setStatus("Chat request failed.");
  }
});