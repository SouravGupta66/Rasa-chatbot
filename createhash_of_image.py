from PIL import Image
import imagehash
import pymysql
import os
import json



# Database configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Rimon161@0',  # Change with DB password
    'database': 'chatbot_db',
    'cursorclass': pymysql.cursors.DictCursor
}

# Database connection
def get_db_connection():
    return pymysql.connect(**db_config)

def get_image_phash(image_path):
    image = Image.open(image_path)
    hash_value = imagehash.phash(image)
    print(hash_value)
    return str(hash_value)  # Convert to string for storing in DB



#saving image path, project id, hasa in the database 

def save_image_to_db(product_id, image_path, image_hash, conn):
    with open(image_path, 'rb') as f:
        binary_data = f.read()

    cursor = conn.cursor()
    sql = """INSERT INTO product_images (product_id, image_data, image_hash)
             VALUES (%s, %s, %s)"""
    cursor.execute(sql, (product_id, binary_data, image_hash))
    conn.commit()
    cursor.close()



def find_best_match_product_id(image_path, conn):
    new_image = Image.open(image_path)
    new_hash = imagehash.phash(new_image)
    print(new_hash)
    
    cursor = conn.cursor()
    cursor.execute("SELECT product_id, image_hash FROM product_images")
    min_dist = None
    best_product_id = None
    
    for row in cursor.fetchall():
        product_id = row['product_id']
        hash_str = row['image_hash']
        
        db_hash = imagehash.hex_to_hash(hash_str)
        dist = new_hash - db_hash  # Hamming distance
        
        if (min_dist is None) or (dist < min_dist):
            min_dist = dist
            best_product_id = product_id
            
    return best_product_id

def list_images_in_folder(folder_path = 'image/' ):
    # List all file paths inside the folder
    files = []
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        if os.path.isfile(file_path):
            files.append(file_path)
    return files

# # Calling function 
# images= list_images_in_folder()

# product_id= "double13"

# conn=get_db_connection()

# # for image in images:
# #     image_hash= get_image_phash(image)

# #     save_image_to_db(product_id, image, image_hash, conn)
# #     print("alhamdulillah")


# best_product_id = find_best_match_product_id('search.jpg', conn)
# print("Best match Product ID:", best_product_id)

# conn.close()