# Rasa Chatbot Management System

A web-based chatbot management system built with Rasa and Flask. Upload documents to automatically generate training data and manage conversations.

## Features

- Document upload and processing (PDF, DOCX, TXT)
- Automatic NLU training data generation
- Web chat interface
- User authentication and conversation storage
- Real-time model training and deployment

## Quick Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set up database

- Create MySQL database `chatbot_db`
- Update credentials in `app.py`

### 3. Run the application

```bash
# Start Rasa server
rasa run --enable-api

# Start Flask app (in new terminal)
python app.py
```

### 4. Open browser

- Main app: `http://localhost:5000`
- Chat interface: `http://localhost:5000/static/web/chatBox.html`

## Requirements

- Python 3.10+
- MySQL
- Rasa

## Usage

1. Register/Login as user
2. Upload documents to generate chatbot training data
3. Chat with the bot through the web interface
4. View and manage conversations

## API Endpoints

| Method | Endpoint    | Description         |
|--------|-------------|---------------------|
| POST   | /register   | User registration   |
| POST   | /login      | User login          |
| POST   | /save       | Save training data  |
| GET    | /nlu        | Get intents         |
| GET    | /domain     | Get responses       |

## Project Structure

```
├── app.py              # Main Flask application
├── main_file.py        # Document processing
├── actions/            # Rasa custom actions
├── data/               # Training data
├── static/web/         # Web interface
└── models/             # Trained models
```
