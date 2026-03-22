import pypdf
import nltk
from sentence_transformers import SentenceTransformer
import numpy as np
import re
import os
# import upload_vector_Data_in_pinecone as upload_vector
from dotenv import load_dotenv
import sending_to_gemini as send_message_to_llm #ok
import yaml
import json_file_merge  #ok
import converting_into_yaml_file   as make_yaml #ok
import merge_old_new_json as mon  #ok
import json
import delete_all_chunk
import copy_all_uploads_folder as copy
import save_in_data
from docx import Document
from PyPDF2 import PdfReader


load_dotenv()  # Load environment variables from .env file





def extract_text(file_path: str) -> str:
    """
    Extract all text from Word (.docx), PDF (.pdf), and Text (.txt) files.
    Returns a single string containing the text.
    """
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()

    text = ""

    try:
        if ext == ".txt":
            # Read plain text file
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()

        elif ext == ".docx":
            # Read Word file
            doc = Document(file_path)
            text = "\n".join([para.text for para in doc.paragraphs])

        elif ext == ".pdf":
            # Read PDF file
            reader = PdfReader(file_path)
            pages = []
            for page in reader.pages:
                pages.append(page.extract_text() or "")
            text = "\n".join(pages)

        else:
            raise ValueError(f"Unsupported file format: {ext}")

    except Exception as e:
        print(f"Error reading {file_path}: {e}")

    return text.strip()

# --- Extract Text ---
def extract_text_from_pdf(pdf_path):
    print(f"Reading text from {pdf_path}...")
    pdf_reader = pypdf.PdfReader(pdf_path)
    full_text = ""
    for page in pdf_reader.pages:
        text = page.extract_text()
        if text:
            # Clean up text a bit
            full_text += re.sub(r'\s*\n\s*', ' ', text).strip()
    print("-> Done. length "+str(len(full_text)))
    return full_text

# Split into Sentences 


def smart_split_text_into_sentences(text):
    print("Splitting text into sentences (no colon split)...")

    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        print("-> 'punkt' model not found. Downloading...")
        nltk.download('punkt', download_dir='/home/adn/nltk_data')



        # Debug: Try loading punkt explicitly
    try:
        nltk.data.load('tokenizers/punkt/english.pickle')
        print("-> Successfully loaded 'punkt/english.pickle'")
    except Exception as e:
        print("Error loading 'punkt/english.pickle':", e)





    # Clean up line breaks after links (e.g., "https://... \n" → "https://... ")
    text = re.sub(r'(https?://[^\s]+)\n', r'\1 ', text)

    # Normalize multiple line breaks to a space
    text = re.sub(r'\n+', ' ', text)

    # Fix missing space after period (e.g., "end.Here" → "end. Here")
    text = re.sub(r'(?<=[a-z])\.(?=[A-Z])', '. ', text)

    # Initial sentence split using NLTK
    rough_sentences = nltk.sent_tokenize(text)

    # Further clean bullets or numbered lists only (avoid splitting on ':')
    final_sentences = []
    for s in rough_sentences:
        # Don't split on colon
        # Split only on bullet points and numbered lists
        parts = re.split(r'[\u2022•\-–—]+\s+|\n|\r|\d+\.\s+', s)
        for part in parts:
            part = part.strip()
            if part and len(part) > 1:
                final_sentences.append(part)

    print(f"-> Found {len(final_sentences)} refined sentences.")
    return final_sentences


# --- Function to load data into the database
# def load_in_database(vector_data_to_upload, index_name, dimension, metric='cosine'):

#     print("----- Uploading vectors to Pinecone...")
    
#     # Initialize Pinecone
#     pinecone_client = upload_vector.initialize_pinecone()
    
#     # Create or get the index
#     index = upload_vector.create_pinecone_index(pinecone_client, index_name, dimension)
    
#     # Upload vectors in batches
#     batch_size = 100  # You can adjust this based on your needs
#     upload_vector.upload_vectors(index, vector_data_to_upload, batch_size)


# --- Create Semantic Chunks ---
def create_semantic_chunks(sentences, model, similarity_threshold):
    print("STEP 3: Creating intelligent semantic chunks...")
    
    if not sentences:
        print("-> No sentences to chunk.")
        return []
    
    # Create vector embeddings for every sentence
    print("-> Converting sentences to vectors of meaning...")
    embeddings = model.encode(sentences, show_progress_bar=True)

    # load_in_database(vectors_to_upload, "fentence-dhaka-pdf", dimension)
    # This list will hold our final chunks
    chunks = []
    
    # Start with the first sentence as the beginning of our first chunk
    current_chunk_sentences = [sentences[0]]
    j=1
    print("-> Finding topic breaks based on sentence similarity...")
    for i in range(len(sentences) - 1):
        # Get the vector for the current sentence and the next one
        emb1 = embeddings[i]
        emb2 = embeddings[i+1]
        
        
        # Calculate how similar they are (cosine similarity)
        similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
        
        # If the sentences are similar enough, add the next one to our current chunk
        if similarity > similarity_threshold:
            current_chunk_sentences.append(sentences[i+1])
        # If they are not similar, the topic has changed!
        else:
            # Finalize the current chunk by joining its sentences together
            dictionary_of_chunk={}
            dictionary_of_chunk["index"]= j
            j=j+1
            dictionary_of_chunk["chunk"]= " ".join(current_chunk_sentences)
            chunks.append(dictionary_of_chunk)
            current_chunk_sentences = []  # Reset for the next chunk
            # Start a brand new chunk with the next sentence
            current_chunk_sentences = [sentences[i+1]]
            
    # the very last chunk!
    if current_chunk_sentences:
        dictionary_of_chunk={}
        dictionary_of_chunk["index"]= j
        dictionary_of_chunk["chunk"]= " ".join(current_chunk_sentences)
        chunks.append(dictionary_of_chunk)
    # Print how many chunks we created
    print(f"-> Successfully created {len(chunks)} chunks.")
    with open("final_chunks_ok.txt", "w",encoding="utf-8") as file:
        for i, chunk in enumerate(chunks):
            file.write(f"--- CHUNK {i+1} ---\n")
            file.write(str(chunk) + "\n")
    
    return chunks




#new my work
def backup_old_json():
    backup_path= ".//old_new_output_marger//backup_of_old_json//backup_old_.json"
    old_file_path= ".//old_new_output_marger//old_json//old_.json"
    with open(old_file_path,'r',encoding='utf-8') as f:
        old_json = json.load(f)
    with open(backup_path,'w',encoding='utf-8') as f:
        json.dump(old_json, f, indent=2, ensure_ascii=False)

def create_paragraphs(strings, max_words=1000):
    """
    Combines strings into paragraphs of up to max_words.
    
    Args:
        strings (list of str): List of strings to combine.
        max_words (int): Maximum words per paragraph.
    
    Returns:
        list of str: List of paragraphs.
    """
    paragraphs = []
    current_paragraph = []
    current_count = 0
    
    for text in strings:
        words = text.split()
        if current_count + len(words) > max_words:
            # Current paragraph is full, save it
            paragraphs.append(" ".join(current_paragraph))
            current_paragraph = words
            current_count = len(words)
        else:
            current_paragraph.extend(words)
            current_count += len(words)
    
    # Add last paragraph if it has content
    if current_paragraph:
        paragraphs.append(" ".join(current_paragraph))
    
    return paragraphs

# ===================================================================
# --- THIS IS WHERE EVERYTHING RUNS---
# ===================================================================


def run_full_pipeline(raw_text):
    # # --- Configuration ---
    # folder = "./uploads/"             # Path to PDF file
    # MODEL_NAME = 'all-MiniLM-L6-v2'     # AI model
    # # MODEL_NAME = 'BAAI/bge-large-en-v1.5'     # optional AI model

    # # This is "sensitivity" knob. Lower value = more chunks.
    # SIMILARITY_THRESHOLD = 0.5
    
    # #---------Getting new uploaded file for reading ---
    # files= os.listdir(folder)

    # if not files:
    #     return
    # print(files[0])
    # # Get full path to the first file
    # file_path = os.path.join(folder, files[0])
    # #  Get the raw text
    # #raw_text = extract_text_from_pdf(file_path)

    # raw_text = extract_text(file_path)
    
    # Split into sentences
    # sentences = smart_split_text_into_sentences(raw_text)

    # #  Load the AI Model
    # print("-> Loading the AI model (this may take a moment on first run)...")
    # ai_model = SentenceTransformer(MODEL_NAME)

    #  Create the chunks
    # final_chunks = create_semantic_chunks(sentences, ai_model, SIMILARITY_THRESHOLD)
    print(' *************************** final chunk done *******************')
    
    final_sentences = smart_split_text_into_sentences(raw_text)

    final_chunks = create_paragraphs(final_sentences)
    print("-> Successfully created chunks from the text.")

    #uncomment to print the chunks
    # print(final_chunks)
    
    #send Message to LLM
    print(final_chunks)
    send_message_to_llm.sending_chunks_to_gemini(final_chunks)
    print("working *****************")

    # add all chunck 
    json_file_merge.merge_chunked_json_responses()

    # Deleting all chuncks 
    delete_all_chunk.deleteAll("./old_new_output_marger/output_from_gemeini_json/")

    #keeping a copy of old working json file
    backup_old_json()

    # ==== merging old and new json file
    merged_data = mon.merge_gemini_outputs(
        ".//old_new_output_marger//old_json//old_.json",
        ".//old_new_output_marger//new_json/merged_response.json"
    )

    # save in old_.json file
    with open(".//old_new_output_marger//old_json//old_.json", "w", encoding="utf-8") as f:
        json.dump(merged_data, f, indent=2, ensure_ascii=False)

    print("Merged new_ into merged_response.json")

    # convert into yaml file and save into data folder and domain folder
    with open(".//old_new_output_marger//old_json//old_.json", "r", encoding="utf-8") as f:
        old_json_file_data = json.load(f)
        make_yaml.generate_final_rasa_yamls(old_json_file_data)

    print("EVERYTHING IS DONE CURRECTLY CHECK DATA_TEST FOLDER< THANK YOU")

    # copyint uploaded document to a new folder 
    copy.copy_folder_contents("./uploads", "./learned_document")

    # cleaning uploads folder 
    delete_all_chunk.deleteAll("./uploads/")
    delete_all_chunk.deleteAll("./data/")

    # delete_all_chunk.deleteAll("./")

    #updating the data/ folder and domain.yaml
    save_in_data.move()

def custom_call(text, prompt):
    text = f"[{text}]"
    print(text)
    send_message_to_llm.send_text_to_gemini(text, prompt)

# ************************ BackUP function *********************

def error_backup_to_old_version():
    
    backup_path= ".//old_new_output_marger//backup_of_old_json//backup_old_.json"
    old_file_path= ".//old_new_output_marger//old_json//old_.json"
    with open(backup_path,'r',encoding='utf-8') as f:
        backup_json = json.load(f)
    with open(old_file_path,'w',encoding='utf-8') as f:
        json.dump(backup_json, f, indent=2, ensure_ascii=False)

    #generate Yaml file 
    with open(old_file_path, "r", encoding="utf-8") as f:
        old_json_file_data = json.load(f)
        make_yaml.generate_final_rasa_yamls(old_json_file_data)    

    # cleaning uploads folder 
    delete_all_chunk.deleteAll("./uploads/")
    delete_all_chunk.deleteAll("./data/")

    #move yaml files in place
    save_in_data.move()

def update_nlu_and_response(merged_data):

        # save in old_.json file
    with open(".//old_new_output_marger//old_json//old_.json", "w", encoding="utf-8") as f:
        json.dump(merged_data, f, indent=2, ensure_ascii=False)

    print("Merged new_ into old_.json")

# converting into YAML
    with open(".//old_new_output_marger//old_json//old_.json", "r", encoding="utf-8") as f:
        old_json_file_data = json.load(f)
        make_yaml.generate_final_rasa_yamls(old_json_file_data)
    
    print("EVERYTHING IS DONE CURRECTLY CHECK DATA_TEST FOLDER< THANK YOU")

    # cleaning uploads folder 
    delete_all_chunk.deleteAll("./uploads/")
    delete_all_chunk.deleteAll("./data/")
    # delete_all_chunk.deleteAll("./")

    #move yaml files in place
    save_in_data.move()


def update_nlu_and_response_save():

# converting into YAML
    with open(".//old_new_output_marger//old_json//old_.json", "r", encoding="utf-8") as f:
        old_json_file_data = json.load(f)
        make_yaml.generate_final_rasa_yamls(old_json_file_data)
    
    print("EVERYTHING IS DONE CURRECTLY CHECK DATA_TEST FOLDER< THANK YOU")

    # cleaning uploads folder 
    delete_all_chunk.deleteAll("./uploads/")
    delete_all_chunk.deleteAll("./data/")
    # delete_all_chunk.deleteAll("./")

    #move yaml files in place
    save_in_data.move()