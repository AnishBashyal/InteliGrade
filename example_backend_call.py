"""
Example of how a backend can call the grading API.
This shows different ways to send images to the API.
"""
import requests
from pathlib import Path

# API endpoint
API_URL = "http://localhost:8000/grade"

# Example 1: Send image file from disk
def grade_with_file(image_path: str, question: str):
    """Send an image file from the filesystem."""
    with open(image_path, 'rb') as image_file:
        files = {
            'image': (Path(image_path).name, image_file, 'image/png')
        }
        data = {
            'question': question
        }
        
        response = requests.post(API_URL, files=files, data=data)
        return response.json()


# Example 2: Send image from bytes (if you have image in memory)
def grade_with_bytes(image_bytes: bytes, question: str, filename: str = "submission.png"):
    """Send image from bytes (e.g., from database, uploaded to your server, etc.)."""
    files = {
        'image': (filename, image_bytes, 'image/png')
    }
    data = {
        'question': question
    }
    
    response = requests.post(API_URL, files=files, data=data)
    return response.json()


# Example 3: Using requests with explicit Content-Type
def grade_with_explicit_content_type(image_path: str, question: str):
    """Send with explicit content type."""
    with open(image_path, 'rb') as image_file:
        files = {
            'image': (Path(image_path).name, image_file, 'image/png')
        }
        data = {
            'question': question
        }
        
        headers = {}
        response = requests.post(API_URL, files=files, data=data, headers=headers)
        return response.json()


if __name__ == "__main__":
    # Test example
    test_image = "validation_data/test_box_0.jpg"  # Use an actual image path
    test_question = "What is the difference between a process and a thread?"
    
    try:
        result = grade_with_file(test_image, test_question)
        print("Result:")
        print(f"Transcribed: {result['transcribed_text']}")
        print(f"Feedback: {result['feedback']}")
        print(f"Score: {result['score']}")
    except Exception as e:
        print(f"Error: {e}")

