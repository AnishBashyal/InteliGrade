import cv2
import numpy as np
import os
import glob

def extract_handwriting_boxes_from_scans(input_dir, output_dir):
    """
    Finds and extracts rectangular handwriting boxes from all images in a directory.

    Args:
        input_dir (str): The path to the directory containing scanned images.
        output_dir (str): The directory where cropped box images will be saved.
    """
    # Create the output directory if it doesn't exist
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Find all image files in the input directory
    image_paths = glob.glob(os.path.join(input_dir, '*.png')) 
    
    if not image_paths:
        print(f"No images found in '{input_dir}'.")
        return

    print("--- Starting Box Extraction ---")
    for image_path in image_paths:
        base_filename = os.path.splitext(os.path.basename(image_path))[0]
        image = cv2.imread(image_path)
        if image is None:
            print(f"Warning: Could not load image from {image_path}, skipping.")
            continue

        # Preprocess the image
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        thresh = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                       cv2.THRESH_BINARY_INV, 11, 2)

        # Find and filter contours
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        valid_boxes = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            area = w * h
            aspect_ratio = w / float(h)

            if area > 10000 and aspect_ratio > 5.0:
                valid_boxes.append((x, y, w, h))
        
        # Sort boxes top-to-bottom
        valid_boxes.sort(key=lambda b: b[1])

        print(f"Found {len(valid_boxes)} boxes in {image_path}.")

        # Crop and save each box
        for i, box in enumerate(valid_boxes):
            x, y, w, h = box
            padding = 5
            y_start = max(0, y - padding)
            y_end = min(image.shape[0], y + h + padding)
            x_start = max(0, x - padding)
            x_end = min(image.shape[1], x + w + padding)
            
            cropped_box = image[y_start:y_end, x_start:x_end]
            
            output_filename = os.path.join(output_dir, f"{base_filename}_box_{i}.png")
            cv2.imwrite(output_filename, cropped_box)
    
    print(f"\n Box extraction complete. All boxes saved to '{output_dir}'.")

if __name__ == '__main__':
    # INPUT_SCAN_DIR = 'input_scans'
    # OUTPUT_BOXES_DIR = 'output_boxes'
    INPUT_SCAN_DIR = 'validation_input_scan'
    OUTPUT_BOXES_DIR = 'validation_data'
    if not os.path.exists(INPUT_SCAN_DIR):
        os.makedirs(INPUT_SCAN_DIR)
        print(f"Created '{INPUT_SCAN_DIR}' directory. Please add scanned images there and run again.")
    else:
        extract_handwriting_boxes_from_scans(INPUT_SCAN_DIR, OUTPUT_BOXES_DIR)
