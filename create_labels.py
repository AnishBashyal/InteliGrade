import os
import csv
import glob

def create_labels_from_boxes(boxes_dir, prompts_file, output_csv):
    """
    Automatically creates a CSV file mapping extracted box images to their correct text labels.

    Args:
        boxes_dir (str): The directory containing the cropped box images.
        prompts_file (str): A text file with the correct labels, one per line.
        output_csv (str): The path for the output CSV file.
    """
    # Read the ground truth prompts from the text file
    try:
        with open(prompts_file, 'r') as f:
            prompts = [line.strip() for line in f.readlines()]
        print(f"Loaded {len(prompts)} prompts from '{prompts_file}'.")
    except FileNotFoundError:
        print(f"Error: Prompts file not found at '{prompts_file}'.")
        return

    # Get a sorted list of all box image files
    box_images = sorted(glob.glob(os.path.join(boxes_dir, '*.png')))
    if not box_images:
        print(f"No box images found in '{boxes_dir}'.")
        return

    print(f"Found {len(box_images)} box images to label.")
    
    # Create the label mappings
    labels_data = []
    num_prompts = len(prompts)
    for i, image_path in enumerate(box_images):
        filename = os.path.basename(image_path)
        # Match the box index (box_0, box_1, etc.) to the prompt index
        prompt_index = i % num_prompts
        label = prompts[prompt_index]
        labels_data.append([filename, label])

    # Write the labels to a CSV file
    try:
        with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['filename', 'label'])
            writer.writerows(labels_data)
        print(f"\n Successfully created labels file at '{output_csv}'.")
    except IOError:
        print(f"Error: Could not write to CSV file at '{output_csv}'.")

if __name__ == '__main__':
    OUTPUT_BOXES_DIR = 'output_boxes'
    PROMPTS_FILE = 'prompts.txt'
    LABELS_CSV = 'labels.csv'

    create_labels_from_boxes(OUTPUT_BOXES_DIR, PROMPTS_FILE, LABELS_CSV)
