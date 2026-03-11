import cv2
import numpy as np
import os
import csv
import random

def augment_image(image):
    """Applies a set of random transformations to an image."""
    h, w = image.shape[:2]
    
    # 1. Rotation
    angle = random.uniform(-5, 5)
    M_rot = cv2.getRotationMatrix2D((w/2, h/2), angle, 1)
    image = cv2.warpAffine(image, M_rot, (w, h), borderValue=(255,255,255))
    
    # 2. Scaling
    scale = random.uniform(0.95, 1.05)
    M_scale = cv2.getRotationMatrix2D((w/2, h/2), 0, scale)
    image = cv2.warpAffine(image, M_scale, (w, h), borderValue=(255,255,255))

    # 3. Adding Noise
    noise = np.random.randint(0, 15, (h, w, 3), dtype='uint8')
    image = cv2.add(image, noise)

    return image

def augment_data(boxes_dir, labels_csv, output_dir, augmentations_per_image=5):
    """
    Creates augmented training data from an initial set of labeled images.

    Args:
        boxes_dir (str): Directory with the original cropped box images.
        labels_csv (str): The CSV file with labels for the original images.
        output_dir (str): Directory to save the augmented images and new labels file.
        augmentations_per_image (int): Number of augmented versions to create for each original image.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Read the original labels
    try:
        with open(labels_csv, 'r') as f:
            reader = csv.reader(f)
            header = next(reader)
            original_data = list(reader)
    except FileNotFoundError:
        print(f"Error: Labels file not found at '{labels_csv}'.")
        return

    print("--- Starting Data Augmentation ---")
    new_training_data = []

    for filename, label in original_data:
        # 1. Add the original image to the new training set
        original_image_path = os.path.join(boxes_dir, filename)
        image = cv2.imread(original_image_path)
        if image is None:
            print(f"Warning: Could not read {original_image_path}, skipping.")
            continue
        
        new_filename = f"original_{filename}"
        cv2.imwrite(os.path.join(output_dir, new_filename), image)
        new_training_data.append([new_filename, label])

        # 2. Create and add augmented versions
        for i in range(augmentations_per_image):
            augmented_image = augment_image(image)
            aug_filename = f"aug_{i}_{filename}"
            cv2.imwrite(os.path.join(output_dir, aug_filename), augmented_image)
            new_training_data.append([aug_filename, label])
    
    print(f"Generated {len(new_training_data) - len(original_data)} new augmented images.")

    # Write the complete training labels to a new CSV
    output_csv_path = os.path.join(output_dir, 'training_labels.csv')
    with open(output_csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(new_training_data)

    print(f"\n Augmentation complete. Final dataset saved in '{output_dir}'.")


if __name__ == '__main__':
    OUTPUT_BOXES_DIR = 'output_boxes'
    LABELS_CSV = 'labels.csv'
    TRAINING_DATA_DIR = 'training_data'

    augment_data(OUTPUT_BOXES_DIR, LABELS_CSV, TRAINING_DATA_DIR)
