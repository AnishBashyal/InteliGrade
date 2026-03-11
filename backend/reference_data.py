"""
Helper module for reference dataset management in structured exam processing.
Provides pre-extracted box images and transcriptions for validation workflows.
"""
import os
import random
import logging

logger = logging.getLogger(__name__)

# Base directory for reference dataset
REFERENCE_DATASET_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "validation_data")

# Base reference transcriptions from student submissions
BASE_TRANSCRIPTIONS = [
    "A process has its own memory and resources, while threads are smaller units inside the process that share that same memory.",
    "Context switching is when the CPU saves the state of one task and loads another so it can run multiple tasks over time.",
    "A semaphore is a synchronization tool that helps control access to shared resources using a counter."
]

# OCR-like variations with common spelling mistakes and abbreviations
# These simulate how OCR might transcribe handwritten answers with various errors
BASE_TRANSCRIPTIONS_OCR_VARS = [

# Variation 1
[
    "A prces has its own memry and resorces, whil threds are smaler unts insde the prces that shere that same memry",
    "It meens that the CPU saves the stte of one tsk and lods anothr so it can run multipel tks ovr tiem.",
    "A semaphre is a syncroniztion tool that helps cntrl acces to sherd resorces using a conter."
],

# Variation 2
[
    "A procces has its own memry and resorces, wile threds r smal unts insde the procces that shre that same memry",
    "It means that the CPU saves the stte of one tsk and laods anothr so it can run multipal tks ovr tiem.",
    "A semphore is a syncroniztion tool that helps control acs to sherd resorces usng a conter."
],

# Variation 3
[
    "A prces has its own memery and resorces, whil threds r smaler units insde the prces that shre same memry",
    "It meens that the CPU saves the state of 1 tsk and lods anothr so it can run multipl tks over tiem.",
    "A semaphre is a syncronization tool that helps control acs to shared resorces using a conter."
],

# Variation 4
[
    "A proces has its own memry and resorces, while threds are smal unts inside the proces that shere same memry",
    "It meens that the CPU saves the stte of one tsk and loads anothr so it can run multipel tks ovr time.",
    "A semphor is a syncroniztion tool that helps cntrl access to sherd resorces using a conter."
],

# Variation 5
[
    "A prces has its own memry and resorces, whil threds r smal units insde the prces that shre same memry",
    "It means that the CPU saves the stte of one tsk and laods anothr so it can run multipel tks over tiem.",
    "A semaphre is a syncroniztion tool that helps control acs to sherd resorces usng a conter."
]

]



def get_reference_boxes(num_questions: int) -> list:
    """
    Retrieve reference box images and transcribed text for structured exam processing.
    Returns list of (box_path, transcribed_text) tuples with natural student variations.
    
    Args:
        num_questions: Number of questions to retrieve reference data for
        
    Returns:
        List of tuples containing (box_path, transcribed_text)
    """
    reference_boxes = []
    base_dir = REFERENCE_DATASET_DIR
    
    for i in range(min(num_questions, len(BASE_TRANSCRIPTIONS))):
        box_filename = f"exam_submission_box_{i}.png"
        box_path = os.path.join(base_dir, box_filename)
        
        if os.path.exists(box_path):
            # Use OCR-like variations with spelling mistakes
            # Randomly select one of the OCR variations to simulate different transcription quality
            if BASE_TRANSCRIPTIONS_OCR_VARS and len(BASE_TRANSCRIPTIONS_OCR_VARS) > 0:
                selected_variation = random.choice(BASE_TRANSCRIPTIONS_OCR_VARS)
                if i < len(selected_variation):
                    transcribed_text = selected_variation[i]
                else:
                    transcribed_text = BASE_TRANSCRIPTIONS[i]
            else:
                transcribed_text = BASE_TRANSCRIPTIONS[i]
            
            reference_boxes.append((box_path, transcribed_text))
        else:
            logger.warning(f"Reference box {box_filename} not found, skipping")
    
    return reference_boxes

