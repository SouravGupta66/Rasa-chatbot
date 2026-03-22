from flask import Flask, request, jsonify, send_from_directory, abort
from flask_cors import CORS
import os
import requests
import pymysql
from werkzeug.security import generate_password_hash, check_password_hash
import json
import subprocess
import main_file
import createhash_of_image
from datetime import datetime
import json_file_merge
import delete_all_chunk
import merge_old_new_json as mon
import supporting_functions

app = Flask(__name__)
CORS(app, supports_credentials=True)


#serving the
@app.route("/static/web/chatBox.html")
def serve_chatbox():
    return send_from_directory("static/web", "chatBox.html")

# Database configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'rimon1610',  # Change with DB password
    'database': 'chatbot_db',
    'cursorclass': pymysql.cursors.DictCursor
}

# Database connection helper******
def get_db_connection():
    return pymysql.connect(**db_config)




# Path to your NLU JSON file
NLU_FILE_PATH = "old_new_output_marger/old_json/old_.json"

@app.route("/nlu", methods=["GET"])
def get_nlu():
    """
    Endpoint to return the NLU JSON data
    """
    if not os.path.exists(NLU_FILE_PATH):
        return jsonify({"error": "NLU file not found"}), 404
    
    try:
        with open(NLU_FILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return jsonify(data["nlu"]["intents"])  # send as JSON response
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/domain", methods=["GET"])
def get_domain():
    """
    Endpoint to return the DOMAIN JSON data
    """
    if not os.path.exists(NLU_FILE_PATH):
        return jsonify({"error": "NLU file not found"}), 404
    
    try:
        with open(NLU_FILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return jsonify(data["domain"]["responses"])  # send as JSON response
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def train_rasa_bot():
    # Train model
    subprocess.run(["rasa", "train"], check=True)

    # Remove old models, keep only 5 latest
    supporting_functions.remove_old_model()

def upload_new_model_of_rasa_bot():

    # Reload last model that is latest 
    latest_model = get_latest_model()
    if latest_model:
        response = requests.put("http://localhost:5005/model", json={"model_file": latest_model})
        print("Model reload response:", response.status_code)
        return response
    


# saving new data 

FILE_PATH = "old_new_output_marger/old_json/old_.json"

@app.route('/save', methods=['POST'])
def save_intents_responses():
    try:
        # Load existing JSON file
        if os.path.exists(FILE_PATH):
            with open(FILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {"nlu": {"intents": []}, "domain": {"responses": {}}}

        # Get incoming data
        req_data = request.get_json()
        intents = req_data.get("intents", [])
        responses = req_data.get("responses", {})

        # Update JSON structure
        data["nlu"]["intents"] = intents
        data["domain"]["responses"] = responses

        # Save updated file
        with open(FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        main_file.update_nlu_and_response_save()

        #train
        train_rasa_bot()

        #upload new model to the user 
        upload_new_model_of_rasa_bot()

        return jsonify({"message": "Data saved successfully"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# User registration
@app.route('/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')

    if not all([username, email, password]):
        return jsonify({"error": "Missing required fields"}), 400

    password_hash = password 

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
                (username, email, password_hash)
            )
            conn.commit()
        return jsonify({"message": "User created successfully"}), 201
    except pymysql.Error as err:
        return jsonify({"error": str(err)}), 400
    finally:
        if 'conn' in locals():
            conn.close()

# User login
@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')

    if not all([username, password]):
        return jsonify({"error": "Missing username or password"}), 400

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, username, password_hash FROM users WHERE username = %s",
                (username,)
            )
            user = cursor.fetchone()

        if user and user['password_hash'] == password:
            # No session, so just return success message and user info if you want
            return jsonify({"message": "Login successful", "user": {"id": user['id'], "username": user['username']}}), 200
        else:
            return jsonify({"error": "Invalid credentials"}), 401
    except pymysql.Error as err:
        return jsonify({"error": str(err)}), 500
    finally:
        if 'conn' in locals():
            conn.close()

# Save conversation (user_id must be passed in request now, since no session)
@app.route('/save-conversation', methods=['POST'])
def save_conversation():
    data = request.json
    user_id = data.get('user_id')
    conversation_data = data.get('conversation')


    if not user_id or not conversation_data:
        return jsonify({"error": "Missing user_id or conversation data"}), 400

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO conversations (user_id, conversation_data) VALUES (%s, %s)",
                (user_id, json.dumps(conversation_data))
            )
            conn.commit()
        
        return jsonify({"message": "Conversation saved successfully"}), 201
    except pymysql.Error as err:
        return jsonify({"error": str(err)}), 500
    finally:
        if 'conn' in locals():
            conn.close()

# Save conversation (user_id must be passed in request now, since no session)
@app.route('/save-conversation-trainer', methods=['POST'])
def save_conversation_trainer():
    data = request.json
    trainer_id = data.get('trainer_id')
    conversation_data = data.get('conversation')
    # print(trainer_id, conversation_data)



    if not trainer_id or not conversation_data:
        return jsonify({"error": "Missing trainer_id or conversation data"}), 400

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO trainer_conversations (trainer_id, conversation_data) VALUES (%s, %s)",
                (trainer_id, json.dumps(conversation_data))
            )
            conn.commit()
        
        return jsonify({"message": "Conversation saved successfully"}), 201
    except pymysql.Error as err:
        print(err)
        return jsonify({"error": str(err)}), 500
    finally:
        if 'conn' in locals():
            conn.close()

# Load conversations (user_id must be passed as query param or header)
@app.route('/get-conversations', methods=['GET'])
def get_conversations():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({"error": "Missing user_id"}), 400

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, conversation_data, created_at, updated_at FROM conversations WHERE user_id = %s ORDER BY id",
                (user_id,)
            )
            conversations = cursor.fetchall()
        # print(conversations) #uncomment for testing

        return jsonify({"conversations": conversations}), 200
    except pymysql.Error as err:
        return jsonify({"error": str(err)}), 500
    finally:
        if 'conn' in locals():
            conn.close()


# Load conversations (user_id must be passed as query param or header)
@app.route('/get-conversations-trainer', methods=['GET'])
def get_conversations_trainer():
    trainer_id = request.args.get('trainer_id')
    if not trainer_id:
        return jsonify({"error": "Missing trainer_id"}), 400

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, conversation_data, created_at, updated_at FROM trainer_conversations WHERE trainer_id = %s ORDER BY id",
                (trainer_id,)
            )
            conversations = cursor.fetchall()
        # print(conversations) #uncomment for testing

        return jsonify({"conversations": conversations}), 200
    except pymysql.Error as err:
        return jsonify({"error": str(err)}), 500
    finally:
        if 'conn' in locals():
            conn.close()

def get_confidence(message: str) -> float:
    response = requests.post(
        "http://localhost:5005/model/parse", 
        json={"text": message}
    )
    data = response.json()
    return data["intent"]["confidence"]



# Chat endpoint that proxies message to Rasa server
@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_message = data.get("message", "")
    print(user_message)
    if not user_message:
        return jsonify({"error": "No message provided"}), 400


    confidence_level= get_confidence(user_message)
    print(confidence_level)

    if confidence_level <= 0.5:
        print(" confidence is inserted")
        conn = get_db_connection()
        cursor = conn.cursor()
        sql = "INSERT INTO messages (confidence, message) VALUES (%s, %s)"
        cursor.execute(sql, (confidence_level, user_message))
        conn.commit()
        cursor.close()
        conn.close()


    try:
        rasa_response = requests.post(
            'http://localhost:5005/webhooks/rest/webhook',
            json={"sender": "user", "message": user_message}
        )
        rasa_response.raise_for_status()
        rasa_data = rasa_response.json()
        return jsonify({"responses": rasa_data})
    except requests.exceptions.RequestException as e:
        return jsonify({"error": "Failed to contact Rasa server", "details": str(e)}), 500


#conversation with admin 

# Chat endpoint that proxies message to Rasa server
@app.route('/chat-admin', methods=['POST'])
def chat_admin():
    data = request.json
    user_message = data.get("message", "")
    print(user_message)
    if not user_message:
        return jsonify({"error": "No message provided"}), 400
    try:

        # # Run your main pipeline
        main_file.run_full_pipeline(user_message)
        print("Successfully did the job of generating yaml files")

    # Train model
        train_rasa_bot()


    except Exception as e:

        print(f"Error occurred: {e}")
        print("backing up new model..........")
        
        try: 
            main_file.error_backup_to_old_version()
            print("Backup was successfull....")
        
        except Exception as e:
            print(f"Backup also failed.Please check the data and domain file of rasa...ERROR:{e}")
        

    finally:
        print("Finally loading the latest model ")

        # Reload last model that is latest 
        response= upload_new_model_of_rasa_bot()
        print("Model reload response:", response.status_code)
        
        return jsonify({
        "responses": [
            {"text": "Trained with new data, and the model is also updated"}
        ]
        }), 200



#------- get latest model -------------

def get_latest_model(models_dir="models"):
    """
    Returns the path to the most recent Rasa model in the given directory.
    """
    if not os.path.exists(models_dir):
        raise FileNotFoundError(f"Models directory '{models_dir}' not found.")

    # List all .tar.gz model files
    model_files = [f for f in os.listdir(models_dir) if f.endswith(".tar.gz")]
    
    if not model_files:
        raise FileNotFoundError("No Rasa model files found in the models directory.")

    # Sort by modification time (newest first)
    model_files.sort(key=lambda f: os.path.getmtime(os.path.join(models_dir, f)), reverse=True)

    # Return full path of the latest model
    latest_model = os.path.join(models_dir, model_files[0])
    return latest_model


# Upload PDF endpoint
@app.route('/upload-pdf', methods=['POST'])
def upload_pdf():

    try:
        UPLOAD_FOLDER = './uploads'
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)

        if 'file' not in request.files:
            raise ValueError("No file part in request")

        file = request.files['file']
        if file.filename == '':
            raise ValueError("No selected file")

        file_path = os.path.normpath(os.path.join(UPLOAD_FOLDER, file.filename))
        file.save(file_path)
        print(f"File saved at: {file_path}")

        raw_text = main_file.extract_text(file_path)
        print(raw_text)

        # # Run your main pipeline
        main_file.run_full_pipeline(raw_text)
        print("Successfully did the job of generating yaml files")

    # Train model
        subprocess.run(["rasa", "train"], check=True)


    except Exception as e:
        print(f"Error occurred: {e}")
        print("backing up new model..........")
        
        try: 
            main_file.error_backup_to_old_version()
            print("Backup was successfull....")
        
        except Exception as e:
            print(f"Backup also failed.Please check the data and domain file of rasa...ERROR:{e}")
        

    finally:
        print("Finally loading the latest model ")

        # Reload last model that is latest 
        response= upload_new_model_of_rasa_bot()
        print("Model reload response:", response.status_code)
        
        return jsonify({
        "responses": [
            {"text": "Trained with new data, and the model is also updated"}
        ]
        }), 200


# Upload image endpoint
@app.route('/image', methods=['POST'])
def upload_image():

    try:

        if 'file' not in request.files:
            raise ValueError("No file part in request")

        file = request.files['file']
        if file.filename == '':
            raise ValueError("No selected file")

        # Save the uploaded image
        image_path = os.path.join('./images', file.filename)
        file.save(image_path)
        print(f"Image saved at: {image_path}")

        # Generate perceptual hash
        image_hash = createhash_of_image.get_image_phash(image_path)
        print(f"Generated image hash: {image_hash}")

        # product id is file.filename
        product_id = file.filename
        # Save image details to database
        conn = get_db_connection()
        createhash_of_image.save_image_to_db(product_id, image_path, image_hash, conn)
        print("Image details saved to database.")

    except Exception as e:
        print(f"Error occurred: {e}")

    # Backup logic here
        try:
            # run_backup_procedure in case of error
            main_file.error_backup_to_old_version()
            subprocess.run(["rasa", "train"], check=True)
            print("Backup completed successfully")
        except Exception as backup_error:
            print(f"Backup also failed: {backup_error}")


    finally:

        # Reload last model that is latest 
        print("Finally loading the latest model ")

        # Reload last model that is latest 
        response= upload_new_model_of_rasa_bot()
        print("Model reload response:", response.status_code)
        
        return jsonify({
        "responses": [
            {"text": "Trained with new data, and the model is also updated"}
        ]
        }), 200


# sending learned documents info

DOCUMENT_FOLDER = 'learned_document'

def get_files_info():
    files_info = []
    for filename in os.listdir(DOCUMENT_FOLDER):
        file_path = os.path.join(DOCUMENT_FOLDER, filename)
        if os.path.isfile(file_path):
            stat = os.stat(file_path)
            file_info = {
                "id": stat.st_ino,  # inode as unique ID on Unix-like OS
                "name": filename,
                "url": f"/download/{filename}",  # You need to implement /download endpoint or static serving
                "uploaded": datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d"),  # Creation date
                "size": f"{stat.st_size / (1024*1024):.2f} MB",  # Size in MB
            }
            files_info.append(file_info)
    return files_info

@app.route('/api/files', methods=['GET'])
def list_files():
    files = get_files_info()
    return jsonify(files)


@app.route('/download/<path:filename>', methods=['GET'])
def download_file(filename):
    # Security: prevent path traversal attacks
    if '..' in filename or filename.startswith('/'):
        abort(400)
    try:
        return send_from_directory(DOCUMENT_FOLDER, filename, as_attachment=True)
    except FileNotFoundError:
        abort(404)

def generate_qa_list(intents):
    qa_list = []
    for intent in intents:
        questions = intent.get("questions", [])
        response = intent.get("response", "")
        for q in questions:
            qa_list.append(f"Question: {q} Response: {response}")
    return qa_list


prompt = """You are a RASA chatbot training data(intents, stories, rules) and response generator. Here several or single set of question and answers are provided. 
generate **10 to 15 different user expressions, consider misspelling, grammertical mistake of quesion** (different ways to say the same question).
Then generate a **story** for these questions intent and response.
  In this JSON(DO NOT ADD ```json at the beginning and ``` at the end.) format:
   {
     "story": "story name",
     "steps": [
       {"intent": "intent_name"},
       {"action": "utter_intent_name"},
       { "intent": "aske_about_dhakauniversity"},
       {"action": "utter_details_of_dhaka_university"}
     ]
   }

6. Also generate a **rule** for each intent that has a simple one-turn response in this JSON format:
   {
     "rule": "rule name",
     "steps": [
       {"intent": "intent_name"},
       {"action": "utter_intent_name"}
     ]
   }

⚠️ Requirements:
- you do not need to consider intent greet , bye. you just focus on the current chunk and it's info; 
- Every response must be named `utter_<intent_name>`.
- The entire output must be returned in valid JSON with the following structure:
- If you got a chunk written in bangla. create intent,response and other thing in bangla. 
- Each rule must have exactly one user intent and one bot action—no multiple or ambiguous actions.
- Each story must be a full dialogue with user intents and matching bot actions.
- Rules and stories must not contradict—if a rule predicts a response for an intent, stories with that intent must have the same response.
RESPONSE FORMATE:
{
  "nlu": {
    "intents": [
      {
        "name": "intent_name",
        "examples": [
          "example 1",
          "example 2"
        ]
      }
    ]
  },
  "domain": {
    "responses": {
      "utter_intent_name": [
        {"text": "Bot response based on the document"}
      ]
    }
  },
  "stories": [
    {
      "story": "story name",
      "steps": [
        {"intent": "intent_name"},
        {"action": "utter_intent_name"}
      ]
    }
  ],
  "rules": [
    {
      "rule": "rule name",
      "steps": [
        {"intent": "intent_name"},
        {"action": "utter_intent_name"}
      ]
    }
  ]
}

question and answerset:

"""
@app.route('/api/train-bot', methods=['POST'])
def train_bot():
    # Logic to train the bot with new data
    new_question_and_response = request.json

    

    if not new_question_and_response:
        return jsonify({"error": "No message provided"}), 400
    try:
        print(new_question_and_response)

        main_file.custom_call(new_question_and_response, prompt)
        print("Successfully did the job of generating yaml files")

    # merge all json file given by LLM
        json_file_merge.merge_chunked_json_responses()
    
    # delete all chunk 
        delete_all_chunk.deleteAll("./old_new_output_marger/output_from_gemeini_json/")
    
    # keeping a copy of old working json file
        main_file.backup_old_json()

    
    # ==== merging old and new json file
        merged_data = mon.merge_gemini_outputs(
            ".//old_new_output_marger//old_json//old_.json",
            ".//old_new_output_marger//new_json/merged_response.json"
        )

        # it will do rest of the job

        main_file.update_nlu_and_response(merged_data)

        #train

        train_rasa_bot()

    except Exception as e:

        print(f"Error occurred: {e}")
        print("backing up new model..........")
        
        try: 
            main_file.error_backup_to_old_version()
            print("Backup was successfull....")
        
        except Exception as e:
            print(f"Backup also failed.Please check the data and domain file of rasa...ERROR:{e}")
        

    finally:
        print("it will run always")
        # Reload last model that is latest 
        response= upload_new_model_of_rasa_bot()
        print("Model reload response:", response.status_code)
        return jsonify({
        "responses": [
            {"text": "Trained with new data, and the model is also updated"}
        ]
        }), 200

#status****************

# Check bot health (Rasa runs on 5005 by default)
def check_bot_status():
    try:
        r = requests.get("http://localhost:5005/health")  # Rasa health API
        if r.status_code == 200:
            return "ok"
        else:
            return "error"
    except:
        return "offline"

# Dummy
def check_training_status():
    return "idle"  # change logic if you connect to Rasa training

# Dummy
def check_error_status():
    return "no-error"

# Dummy
def check_token_status():
    return "token-ok"

@app.route("/status")
def status():
    bot_status = check_bot_status()
    training_status = check_training_status()
    error_status = check_error_status()
    token_status = check_token_status()

    return jsonify({
        "bot": bot_status,
        "training": training_status,
        "error": error_status,
        "token": token_status
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
