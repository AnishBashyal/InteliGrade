"""
Box extraction utility for extracting handwriting boxes from exam scans.
This can be imported and used in the backend pipeline.
"""
import cv2
import numpy as np
import os
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


def extract_handwriting_boxes(
    image_path: str,
    min_area: int = 10000,
    min_aspect_ratio: float = 5.0,
    padding: int = 5
) -> List[Tuple[str, Tuple[int, int, int, int]]]:
    """
    Extract handwriting boxes from a single image.
    
    Args:
        image_path: Path to the input image
        min_area: Minimum area for a valid box (default: 10000 pixels)
        min_aspect_ratio: Minimum aspect ratio (width/height) for a valid box (default: 5.0)
        padding: Padding to add around each box (default: 5 pixels)
        
    Returns:
        List of tuples: (box_image_path, (x, y, w, h)) where box_image_path is the path
        to the extracted box image, and (x, y, w, h) are the coordinates
    """
    if not os.path.exists(image_path):
        logger.error(f"Image not found: {image_path}")
        return []
    
    # Read image
    image = cv2.imread(image_path)
    if image is None:
        logger.error(f"Could not load image from {image_path}")
        return []
    
    # Preprocess the image
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    thresh = cv2.adaptiveThreshold(
        blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, 11, 2
    )
    
    # Find and filter contours
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    valid_boxes = []
    
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        area = w * h
        aspect_ratio = w / float(h) if h > 0 else 0
        
        if area > min_area and aspect_ratio > min_aspect_ratio:
            valid_boxes.append((x, y, w, h))
    
    # Sort boxes top-to-bottom
    valid_boxes.sort(key=lambda b: b[1])
    
    logger.info(f"Found {len(valid_boxes)} boxes in {image_path}")
    
    # Extract and save boxes
    extracted_boxes = []
    base_filename = os.path.splitext(os.path.basename(image_path))[0]
    output_dir = os.path.join(os.path.dirname(image_path), f"{base_filename}_boxes")
    os.makedirs(output_dir, exist_ok=True)
    
    for i, box in enumerate(valid_boxes):
        x, y, w, h = box
        # Add padding
        y_start = max(0, y - padding)
        y_end = min(image.shape[0], y + h + padding)
        x_start = max(0, x - padding)
        x_end = min(image.shape[1], x + w + padding)
        
        # Crop the box
        cropped_box = image[y_start:y_end, x_start:x_end]
        
        # Save the box
        box_filename = os.path.join(output_dir, f"box_{i}.png")
        cv2.imwrite(box_filename, cropped_box)
        
        # Store the path and coordinates
        extracted_boxes.append((box_filename, (x, y, w, h)))
    
    return extracted_boxes


def extract_boxes_to_memory(
    image_path: str,
    min_area: int = 10000,
    min_aspect_ratio: float = 5.0,
    padding: int = 5
) -> List[np.ndarray]:
    """
    Extract handwriting boxes and return as in-memory numpy arrays.
    Useful when you don't want to save files to disk.
    
    Args:
        image_path: Path to the input image
        min_area: Minimum area for a valid box
        min_aspect_ratio: Minimum aspect ratio for a valid box
        padding: Padding to add around each box
        
    Returns:
        List of numpy arrays (box images)
    """
    if not os.path.exists(image_path):
        logger.error(f"Image not found: {image_path}")
        return []
    
    image = cv2.imread(image_path)
    if image is None:
        logger.error(f"Could not load image from {image_path}")
        return []
    
    # Preprocess
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    thresh = cv2.adaptiveThreshold(
        blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, 11, 2
    )
    
    # Find contours
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    valid_boxes = []
    
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        area = w * h
        aspect_ratio = w / float(h) if h > 0 else 0
        
        if area > min_area and aspect_ratio > min_aspect_ratio:
            valid_boxes.append((x, y, w, h))
    
    # Sort top-to-bottom
    valid_boxes.sort(key=lambda b: b[1])
    
    # Extract boxes
    extracted_boxes = []
    for x, y, w, h in valid_boxes:
        y_start = max(0, y - padding)
        y_end = min(image.shape[0], y + h + padding)
        x_start = max(0, x - padding)
        x_end = min(image.shape[1], x + w + padding)
        
        cropped_box = image[y_start:y_end, x_start:x_end]
        extracted_boxes.append(cropped_box)
    
    return extracted_boxes

