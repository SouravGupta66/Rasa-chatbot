
document.addEventListener('DOMContentLoaded', function () {
  // ---------- Config ----------
  // No trailing slash here to avoid //path issues
  const API_BASE_URL = "http://127.0.0.1:8080";
  // const API_BASE_URL = "http://163.47.144.69:8080";
  


  // ---------- State ----------
  let attachments = [];
  let isBotTyping = false;

  let trainer_id = localStorage.getItem('trainer_id') || "T1";

  // ---------- Elements ----------
  const chatBox = document.getElementById('chat-box');
  const chatForm = document.getElementById('chat-form');
  const userInput = document.getElementById('user-input');
  const imageButton = document.getElementById('image-button');
  const imageInput = document.getElementById('image-input');
  const fileButton = document.getElementById('file-button');
  const fileInput = document.getElementById('file-input');
  const attachmentPreview = document.getElementById('attachment-preview');
  const thumbsUpBtn = document.getElementById('thumbs-up-btn');
  const sendButton = document.getElementById('send-button'); // kept for parity

  // ---------- Boot ----------
  window.addEventListener("load", () => {
    loadConversations(trainer_id);
  });

  // ---------- Upload helper ----------
  async function uploadFile(file, endpoint) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('trainer_id', trainer_id);

    // Ensure single slash between base and endpoint
    const cleanEndpoint = endpoint.replace(/^\/+/, '');
    const url = `${API_BASE_URL}/${cleanEndpoint}`;

    try {
      const response = await fetch(url, { method: 'POST', body: formData });
      if (!response.ok) {
        const msg = await safeReadText(response);
        
        console.log("message",msg)
        throw new Error(`Upload failed ${response.status}: ${msg}`);
      }
      // Be flexible about server payload shape
      const data = await response.json();
      return {
        ok: true,
        raw: data,
        url: data.url || data.file_url || data.path || null,
        id: data.id || data.file_id || null,
        name: data.name || file.name
      };
    } catch (err) {
      console.error(`Error uploading to ${url}:`, err);
      return { ok: false, error: err.message };
    }
  }

  async function safeReadText(res) {
    try { return await res.text(); } catch { return ''; }
  }

  // ---------- Persistence ----------
  async function saveMessageToBackend(sender, message, trainerId) {
    if (!sender || !message || !trainerId) {
      console.error('sender, message, and trainerId are all required');
      return;
    }

    const conversation = {
      messages: [{ text: message, sender }]
    };

    try {
      const res = await fetch(`${API_BASE_URL}/save-conversation-trainer`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ trainer_id: trainerId, conversation })
      });
      if (!res.ok) {
        const errorText = await safeReadText(res);
        throw new Error(errorText || 'Failed to save message');
      }
      const data = await res.json();
      console.log('Message saved successfully:', data.message);
    } catch (error) {
      console.error('Error saving message:', error.message);
    }
  }

  // ---------- Load history ----------
  async function loadConversations(trainerId) {
    if (!trainerId) {
      console.error("Trainer ID is required to load conversations");
      return;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/get-conversations-trainer?trainer_id=${trainerId}`);
      if (!response.ok) throw new Error(`Failed to fetch conversations: ${response.status}`);

      const data = await response.json();

      if (!data.conversations || data.conversations.length === 0) {
        console.log("No conversations found for this user.");
        return;
      }

      if (Array.isArray(data.conversations)) {
        data.conversations.forEach(conversation => {
          try {
            const conversationObj = JSON.parse(conversation.conversation_data);
            if (conversationObj.messages && Array.isArray(conversationObj.messages)) {
              conversationObj.messages.forEach(msg => {
                const isUser = (msg.sender === 'user');
                appendMessage(msg.text, isUser);
              });
            }
          } catch (err) {
            console.error("Failed to parse conversation_data:", err);
          }
        });
      }
    } catch (error) {
      hideTypingIndicator();
      console.error('Error:', error);
      appendMessage("Sorry, I encountered an error processing your request.", false);
      saveMessageToBackend('bot', "Sorry, I encountered an error processing your request.", trainerId);
    }
  }

  // ---------- UI helpers ----------
  function appendMessage(content, isUser, isImage = false) {
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('message', isUser ? 'user-message' : 'bot-message');

    const bubbleDiv = document.createElement('div');
    bubbleDiv.classList.add('message-bubble');

    if (isImage) {
      const img = document.createElement('img');
      img.src = content;
      img.classList.add('image-message');
      bubbleDiv.appendChild(img);
    } else {
      bubbleDiv.textContent = content;
    }

    const timeDiv = document.createElement('div');
    timeDiv.classList.add('message-time');
    const now = new Date();
    timeDiv.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    messageDiv.appendChild(bubbleDiv);
    messageDiv.appendChild(timeDiv);

    chatBox.appendChild(messageDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
  }

  function showTypingIndicator() {
    if (isBotTyping) return;
    isBotTyping = true;

    const typingDiv = document.createElement('div');
    typingDiv.classList.add('message', 'bot-message');

    const bubbleDiv = document.createElement('div');
    bubbleDiv.classList.add('typing-indicator');
    bubbleDiv.innerHTML = `
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
    `;
    typingDiv.appendChild(bubbleDiv);
    typingDiv.id = 'typing-indicator';

    chatBox.appendChild(typingDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
  }

  function hideTypingIndicator() {
    isBotTyping = false;
    const indicator = document.getElementById('typing-indicator');
    if (indicator) indicator.remove();
  }

  // ---------- Buttons to open pickers ----------
  imageButton.addEventListener('click', function (e) {
    console.log('Image button clicked');
    // Ensure this is a user gesture; preventDefault is fine on the button
    // e.preventDefault();
    if (imageInput) imageInput.click();
  });

  fileButton.addEventListener('click', function (e) {
    if (fileInput) fileInput.click();
  });

  // ---------- Picker change handlers ----------
  imageInput.addEventListener('change', async function (e) {
    // Do NOT call preventDefault on change; some browsers get finicky
    const files = e.target.files;
    if (files && files.length > 0) {
      await handleFiles(files, 'image');
      // Allow selecting same file again later
      imageInput.value = '';
    }
  });

  fileInput.addEventListener('change', async function (e) {
    const files = e.target.files;
    if (files && files.length > 0) {
      await handleFiles(files, 'file');
      fileInput.value = '';
    }
  });

  // ---------- Process selected files ----------
  async function handleFiles(files, type) {
    // Sequentially process to keep order and avoid racing UI updates
    for (const file of Array.from(files)) {
      const attachment = {
        type,
        file,
        preview: null,
        serverUrl: null,
        serverMeta: null,
        error: null,
      };

      // Optimistic preview for images
      if (type === 'image') {
        // original FileReader preview behavior
        const reader = new FileReader();
        const previewPromise = new Promise((resolve) => {
          reader.onload = function (ev) {
            attachment.preview = ev.target.result;
            resolve();
          };
        });
        reader.readAsDataURL(file);
        await previewPromise;
      }

      // Show in the UI immediately (image preview or filename)
      attachments.push(attachment);
      updateAttachmentPreview();

      // Upload to server
      const endpoint = (type === 'image') ? 'image' : 'upload-pdf';
      const result = await uploadFile(file, endpoint);

      if (!result.ok) {
        attachment.error = result.error || 'Upload failed';
      } else {
        attachment.serverUrl = result.url;
        attachment.serverMeta = result.raw || {};
      }

      // Refresh UI (to reflect success/error)
      updateAttachmentPreview();
    }
  }

  // ---------- Attachment preview ----------
  function updateAttachmentPreview() {
    attachmentPreview.innerHTML = '';

    attachments.forEach((attachment, index) => {
      const item = document.createElement('div');
      item.classList.add('attachment-item');

      if (attachment.type === 'image' && attachment.preview) {
        const img = document.createElement('img');
        img.src = attachment.preview;
        img.alt = attachment.file?.name || 'image';
        item.appendChild(img);
      } else {
        const fileIcon = document.createElement('div');
        fileIcon.classList.add('file-icon');

        const icon = document.createElement('i');
        icon.classList.add('fas', 'fa-file-alt');

        const fileName = document.createElement('div');
        fileName.classList.add('file-name');
        fileName.textContent = attachment.file?.name || 'file';

        fileIcon.appendChild(icon);
        fileIcon.appendChild(fileName);
        item.appendChild(fileIcon);
      }

      // Status line (uploaded / error / uploading)
      const status = document.createElement('div');
      status.classList.add('file-status');
      if (attachment.error) {
        status.textContent = `Upload error: ${attachment.error}`;
        status.style.color = 'red';
      } else if (attachment.serverUrl) {
        status.textContent = 'Uploaded';
      } else {
        status.textContent = 'Uploading...';
      }
      item.appendChild(status);

      // Remove button
      const removeBtn = document.createElement('button');
      removeBtn.classList.add('remove-attachment');
      removeBtn.setAttribute('type', 'button');
      removeBtn.innerHTML = '×';
      removeBtn.addEventListener('click', function (e) {
        e.preventDefault();
        e.stopPropagation();
        attachments.splice(index, 1);
        updateAttachmentPreview();
      });

      item.appendChild(removeBtn);
      attachmentPreview.appendChild(item);
    });
  }

  // ---------- Thumbs up ----------
  thumbsUpBtn.addEventListener('click', function (e) {
    e.preventDefault();
    appendMessage('👍', true);
    console.log('Thumbs up sent');
    this.classList.add('active');
    setTimeout(() => this.classList.remove('active'), 300);
  });
  localStorage.setItem('bot_status', 'idle');
  // ---------- Chat submit ----------
  chatForm.addEventListener('submit', async function (e) {
    e.preventDefault();
    localStorage.setItem("bot_status", "training");
    const message = (userInput.value || '').trim();

    if (!message && attachments.length === 0) return;

    if (message) {
      appendMessage(message, true);
      // save user message 

      saveMessageToBackend('user', message, trainer_id);
          // Bot response
    showTypingIndicator();
    try {
      const res = await fetch(`${API_BASE_URL}/chat-admin`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, trainer_id })
      });
      if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);

      const data = await res.json();
      alert(JSON.stringify(data, null, 2));
      hideTypingIndicator();

      if (data.responses && Array.isArray(data.responses)) {
        if (data.responses.length > 0) {
          data.responses.forEach(r => {
            if (r.text) {
              saveMessageToBackend('bot', r.text, trainer_id);
              appendMessage(r.text, false);
            }
            if (r.image) {
              appendMessage(r.image, false, true);
            }
          });
        } else {
          const fallback = "I don't have an answer to that question. If you want I can find the answer.";
          appendMessage(fallback, false);
          saveMessageToBackend('bot', `${fallback} if yes, type: find answer`, trainer_id);
        }
      } else {
        const msg = "I received your message but didn't get a proper response.";
        appendMessage(msg, false);
        saveMessageToBackend('bot', msg, trainer_id);
      }
    } catch (error) {
      hideTypingIndicator();
      console.error('Error:', error);
      const msg = "Sorry, the training might encounter an ERROR!";
      appendMessage(msg, false);
      saveMessageToBackend('bot', msg, trainer_id);
    }
    }

    // Show attachments in chat stream
    if (attachments.length > 0) {
      attachments.forEach(att => {
        if (att.type === 'image') {
          appendMessage(att.preview, true, true);
        } else {
          appendMessage(att.file?.name || 'file', true);
          

           saveMessageToBackend('user', att.file.name, trainer_id);
        }
      });
      console.log('Attachments to send:', attachments);
    }

    // Prepare payload for backend chat (send server URLs if available)
    const attachmentPayload = attachments.map(att => ({
      type: att.type,
      name: att.file?.name || null,
      url: att.serverUrl || null,
      meta: att.serverMeta || null,
      // fallback base64 for images if upload failed but you still want to send something
      preview: att.serverUrl ? null : (att.type === 'image' ? att.preview : null)
    }));

    // Clear UI inputs
    userInput.value = '';
    attachments = [];
    updateAttachmentPreview();


  });

  // ---------- Welcome ----------
  setTimeout(() => {
    appendMessage("Hello! I'm a smart bot. you can train me by providing data in pdf, docs, txt formate.", false);
  }, 500);

});

