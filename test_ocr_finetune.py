import os
import torch
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
from PIL import Image
import pandas as pd
import jiwer # Used for CER calculation

def compute_single_cer(prediction, label):
    """Calculates Character Error Rate (CER) for a single prediction."""
    try:
        # Check if the model predicted nothing (empty string)
        if not prediction and label:
            return 1.0 
        
        # Calculate CER
        return jiwer.cer(label, prediction)
    except Exception:
        # Assign maximum error if an exception occurs
        return 1.0 

def test_ocr_model(model_dir: str, data_dir: str, labels_csv: str):
    """
    Loads the fine-tuned TrOCR model and runs predictions on all images
    in the validation directory, reporting the overall Character Error Rate (CER).
    """
    if not os.path.exists(model_dir):
        print(f"Error: Model directory not found at '{model_dir}'.")
        print("Please ensure the 'trocr-finetuned-model' folder is in your project root.")
        return

    if not os.path.exists(os.path.join(data_dir, labels_csv)):
        print(f"Error: Labels file not found at '{os.path.join(data_dir, labels_csv)}'.")
        return

    print("--- Loading Fine-Tuned TrOCR Model ---")
    try:
        # Load the model and processor from the saved directory
        processor = TrOCRProcessor.from_pretrained(model_dir)
        model = VisionEncoderDecoderModel.from_pretrained(model_dir)
    except Exception as e:
        print(f"Error loading model from {model_dir}. Please check your download.")
        print(f"Details: {e}")
        return

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()

    labels_df = pd.read_csv(os.path.join(data_dir, labels_csv))
    all_cers = []
    
    print(f"--- Running Inference on {len(labels_df)} Validation Samples ---")

    for index, row in labels_df.iterrows():
        filename = str(row['filename'])
        true_label = str(row['label'])
        image_path = os.path.join(data_dir, filename)

        if not os.path.exists(image_path):
            print(f"Warning: Image file missing for {filename}. Skipping.")
            continue

        try:
            image = Image.open(image_path).convert("RGB")
            
            # --- Inference Step ---
            pixel_values = processor(images=image, return_tensors="pt").pixel_values.to(device)
            generated_ids = model.generate(pixel_values)
            
            # Decode the generated IDs into text
            predicted_text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
            
            # Calculate CER
            cer = compute_single_cer(predicted_text, true_label)
            all_cers.append(cer)

            print(f"File: {filename:<30} | True: {true_label:<25} | Pred: {predicted_text:<25} | CER: {cer:.4f}")

        except Exception as e:
            print(f"Error processing {filename}: {e}. Assigning CER=1.0.")
            all_cers.append(1.0)
            continue
    
    # --- Final Result ---
    if all_cers:
        avg_cer = sum(all_cers) / len(all_cers)
        accuracy = sum(1 for c in all_cers if c == 0.0) / len(all_cers)
        
        print("\n--- FINAL VALIDATION RESULTS ---")
        print(f"Total Samples Tested: {len(all_cers)}")
        print(f"Average Character Error Rate (CER): {avg_cer:.4f}")
        print(f"Word Accuracy (Perfect Match): {accuracy:.2%}")
    else:
        print("\nNo samples were successfully processed.")


if __name__ == '__main__':
    MODEL_DIRECTORY = 'trocr-finetuned-model'
    VALIDATION_DATA_DIR = 'validation_data' # Folder containing the test images
    VALIDATION_LABELS_FILE = 'validation_labels.csv' # CSV with filenames and true labels
    
    test_ocr_model(MODEL_DIRECTORY, VALIDATION_DATA_DIR, VALIDATION_LABELS_FILE)
