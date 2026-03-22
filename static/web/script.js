    document.addEventListener('DOMContentLoaded', function(){
        window.addEventListener("load", () => {
        user_id=localStorage.getItem('user_id');
        loadConversations('1');
        });

      const chatBox = document.getElementById('chat-box');
      const chatForm = document.getElementById('chat-form');
      const userInput = document.getElementById('user-input');
      const imageButton = document.getElementById('image-button');
      const imageInput = document.getElementById('image-input');
      const fileButton = document.getElementById('file-button');
      const fileInput = document.getElementById('file-input');
      const attachmentPreview = document.getElementById('attachment-preview');
      const thumbsUpBtn = document.getElementById('thumbs-up-btn');
      const sendButton = document.getElementById('send-button');

      // const API_BASE_URL = "http://192.168.254.100:8080";
      const API_BASE_URL = "http://127.0.0.1:8080";
      //  const API_BASE_URL = "http://10.10.122.56:8080";
      // const API_BASE_URL = "http://163.47.144.69:8080";
      let attachments = [];
      let isBotTyping = false;
      user_id= "1";
      userId="1234"
        //save to the database 
      async function saveMessageToBackend(sender, message, userId) {
        if (!sender || !message || !userId) {
          console.error('sender, message, and userId are all required');
          return;
        }

        const conversation = {
          messages: [
            {
              text: message,
              sender: sender
            }
          ]
        };
        console.log(conversation)

        try {
          const response = await fetch(`${API_BASE_URL}/save-conversation`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json'
            },
            body: JSON.stringify({
              user_id: userId,
              conversation: conversation
            })
          });

          if (!response.ok) {
            const errorData = await response.json();
            console.log("****")
            throw new Error(errorData.error || 'Failed to save message');
          }

          const data = await response.json();
          console.log('Message saved successfully:', data.message);
        } catch (error) {
          console.error('Error saving message:', error.message);
        }
      }
      // get data from database
      async function loadConversations(userId) {
        if (!userId) {
          console.error("User ID is required to load conversations");
          return;
        }

        try {
          const response = await fetch(`${API_BASE_URL}/get-conversations?user_id=${encodeURIComponent(userId)}`);
          if (!response.ok) {
            throw new Error(`Failed to fetch conversations: ${response.status}`);
          }

          const data = await response.json();

          if (!data.conversations || data.conversations.length === 0) {
            console.log("Welcome, To ADN.");
            return;
          }

          if (Array.isArray(data.conversations)) {
            data.conversations.forEach(conversation => {
              try {
                // Parse JSON stored in DB
                const conversationObj = JSON.parse(conversation.conversation_data);

                if (conversationObj.messages && Array.isArray(conversationObj.messages)) {
                  conversationObj.messages.forEach(msg => {
                    const isUser = (msg.sender === 'user');
                    console.log("calling appendMessage");
                    appendMessage(msg.text, isUser);
                  });
                }
              } catch (err) {
                console.error("Failed to parse conversation_data:", err);
              }
            });
          }
        } catch (error) {
          hideTypingIndicator?.();

          console.error('Error:', error);

          appendMessage("Sorry, I encountered an error can't load old conversation.", false);


          saveMessageToBackend('bot', "Sorry, I encountered an error can't load old conversation.", userId);
        }
      }


      // Append a new message to the chat
      function appendMessage(content, isUser, isImage = false) {

        const messageDiv = document.createElement('div');
        messageDiv.classList.add('message');
        messageDiv.classList.add(isUser ? 'user-message' : 'bot-message');
        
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

      // Show typing indicator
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

      // Hide typing indicator
      function hideTypingIndicator() {
        isBotTyping = false;
        const indicator = document.getElementById('typing-indicator');
        if (indicator) {
          indicator.remove();
        }
      }

      // Handle image selection
      imageButton.addEventListener('click', function() {
        imageInput.click();
      });

      imageInput.addEventListener('change', function(e) {
        if (e.target.files.length > 0) {
          handleFiles(e.target.files, 'image');
          imageInput.value = '';
        }
      });

      // Handle file selection
      fileButton.addEventListener('click', function() {
        fileInput.click();
      });

      fileInput.addEventListener('change', function(e) {
        if (e.target.files.length > 0) {
          handleFiles(e.target.files, 'file');
          fileInput.value = '';
        }
      });

      // Process selected files
      function handleFiles(files, type) {
        Array.from(files).forEach(file => {
          const attachment = {
            type: type,
            file: file,
            preview: type === 'image' ? null : null
          };
          
          if (type === 'image') {
            const reader = new FileReader();
            reader.onload = function(event) {
              attachment.preview = event.target.result;
              attachments.push(attachment);
              updateAttachmentPreview();
            };
            reader.readAsDataURL(file);
          } else {
            attachments.push(attachment);
            updateAttachmentPreview();
          }
        });
      }

      // Update the attachment preview area
      function updateAttachmentPreview() {
        attachmentPreview.innerHTML = '';
        
        attachments.forEach((attachment, index) => {
          const attachmentItem = document.createElement('div');
          attachmentItem.classList.add('attachment-item');
          
          if (attachment.type === 'image' && attachment.preview) {
            const img = document.createElement('img');
            img.src = attachment.preview;
            attachmentItem.appendChild(img);
          } else {
            const fileIcon = document.createElement('div');
            fileIcon.classList.add('file-icon');
            
            const icon = document.createElement('i');
            icon.classList.add('fas', 'fa-file-alt');
            
            const fileName = document.createElement('div');
            fileName.classList.add('file-name');
            fileName.textContent = attachment.file.name;
            
            fileIcon.appendChild(icon);
            fileIcon.appendChild(fileName);
            attachmentItem.appendChild(fileIcon);
          }
          
          const removeBtn = document.createElement('button');
          removeBtn.classList.add('remove-attachment');
          removeBtn.innerHTML = '×';
          removeBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            attachments.splice(index, 1);
            updateAttachmentPreview();
          });
          
          attachmentItem.appendChild(removeBtn);
          attachmentPreview.appendChild(attachmentItem);
        });
      }

      // Handle thumbs up button
      thumbsUpBtn.addEventListener('click', function() {
        appendMessage('👍', true);
        // Here you would typically send the thumbs up to your backend
        console.log('Thumbs up sent');
        
        // Add visual feedback
        this.classList.add('active');
        setTimeout(() => {
          this.classList.remove('active');
        }, 300);
      });

      // Handle form submission
      chatForm.addEventListener('submit',async function(e){
        e.preventDefault();
        const message = userInput.value.trim();
        userInput.value = '';
        if (message || attachments.length > 0) {
          if (message) {
            appendMessage(message, true);
            user_id="1";
            //saveMessageToBackend('user', message, user_id);
            // Simulate bot response
          showTypingIndicator();
          try {
            const response = await fetch(`${API_BASE_URL}/chat`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message })
             });
            console.log(response)
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);


              const data = await response.json();
            hideTypingIndicator();

            if (data.responses && Array.isArray(data.responses)) {
              if (data.responses.length > 0) {
                data.responses.forEach(response => {
                  if (response.text) {
                    saveMessageToBackend('bot', response.text, user_id);
                    appendMessage(response.text, false);
                  }
                });
              } else {
                appendMessage("I don't have a answer to that question.", false);
                saveMessageToBackend('bot', "I don't have a answer to that question.", user_id);
              }
            } else {
              appendMessage("I received your message but didn't get a proper response.", false);
              saveMessageToBackend('bot', "I received your message but didn't get a proper response.", user_id);
            }
          } catch (error) {
            hideTypingIndicator();
            console.error('Error:', error);
            appendMessage("Sorry, I encountered an error processing your request.", false);
            saveMessageToBackend('bot', "Sorry, I encountered an error processing your request.", user_id);
          }
          }
          
          if (attachments.length > 0) {
            attachments.forEach(attachment => {
              if (attachment.type === 'image') {
                appendMessage(attachment.preview, true, true);
              } else {
                appendMessage(`${attachment.file.name}`, true);
              }
            });
            
            // Here you would typically send the attachments to your backend
            console.log('Attachments to send:', attachments);
          }
          
          // Clear inputs
          userInput.value = '';
          attachments = [];
          updateAttachmentPreview();
          

          }
        });

      
    });