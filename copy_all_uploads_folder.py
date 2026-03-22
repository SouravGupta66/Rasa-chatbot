import os
import shutil

# def copy_folder_contents(src_folder, dst_folder):
#     """
#     Copy all contents (files + subfolders) from src_folder to dst_folder.
#     Creates dst_folder if it does not exist.
#     """
#     # Ensure the destination folder exists
#     os.makedirs(dst_folder, exist_ok=True)

#     # Get the single file in the source folder
#     file_name = os.listdir(src_folder)[0]
#     src_path = os.path.join(src_folder, file_name)
#     dst_path = os.path.join(dst_folder, file_name)

#     # If a file with the same name exists, rename the new file
#     if os.path.exists(dst_path):
#         name, ext = os.path.splitext(file_name)
#         counter = 1
#         while True:
#             new_name = f"{name}_{counter}{ext}"
#             new_dst_path = os.path.join(dst_folder, new_name)
#             if not os.path.exists(new_dst_path):
#                 dst_path = new_dst_path
#                 break
#             counter += 1

#     # Copy the file
#     shutil.copy2(src_path, dst_path)
#     print(f"File copied to: {dst_path}")
#     print(f"Copied contents from '{src_folder}' to '{dst_folder}'.")

def copy_folder_contents(src_folder, dest_folder):
    # make sure destination exists
    os.makedirs(dest_folder, exist_ok=True)

    if not os.path.exists(src_folder) or not os.listdir(src_folder):
        print(f" No files found in {src_folder}. Nothing copied.")
        return

    for filename in os.listdir(src_folder):
        src_path = os.path.join(src_folder, filename)
        dest_path = os.path.join(dest_folder, filename)

        if os.path.isfile(src_path):
            shutil.copy2(src_path, dest_path)
        elif os.path.isdir(src_path):
            shutil.copytree(src_path, dest_path, dirs_exist_ok=True)

    print(f" Copied files from {src_folder} to {dest_folder}")

#  uncomment to test usage:

# copy_folder_contents("./uploads", "./learned_document")
