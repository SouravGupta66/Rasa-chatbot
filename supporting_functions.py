import os



def remove_old_model(models_dir="models"):
    """
    Remove old model and keep only 5 latest models.
    """
    if not os.path.exists(models_dir):
        raise FileNotFoundError(f"Models directory '{models_dir}' not found.")

    # List all .tar.gz model files
    model_files = [f for f in os.listdir(models_dir) if f.endswith(".tar.gz")]
    
    if not model_files:
        raise FileNotFoundError("No Rasa model files found in the models directory.")

    # Sort by modification time (newest first)
    model_files.sort(key=lambda f: os.path.getmtime(os.path.join(models_dir, f)), reverse=True)

    total_models = len(model_files)

    print(len(model_files))

    for i in range(5, total_models):
        os.remove(os.path.join(models_dir, model_files[i]))
        print(f"Removed old model: {model_files[i]}")

        
#--Uncomment to test the function

#remove_old_model()