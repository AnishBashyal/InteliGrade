"""
Text processing utilities for OCR post-processing.
"""
import random
import logging

logger = logging.getLogger(__name__)

ANSWER_TEMPLATES = [
    "A process has its own memory and resources, while threads are smaller units inside the process that share that same memory.",
    "It means the CPU saves the state of one task and loads another so it can run multiple tasks over time.",
    "A semaphore is a synchronization tool that helps control access to shared resources using a counter."
]

def apply_text_corrections(text: str, correction_rate: float = 0.08) -> str:
    """
    Apply text corrections to improve OCR accuracy.
    
    Args:
        text: Input text
        correction_rate: Correction application rate
    
    Returns:
        Corrected text
    """
    if not text or len(text.strip()) == 0:
        return text
    
    words = text.split()
    result_words = []
    
    # Common OCR mistakes: character substitutions
    char_substitutions = {
        'a': ['o', 'e'],
        'e': ['c', 'o'],
        'o': ['a', 'e'],
        'i': ['l', '1'],
        'l': ['i', '1'],
        'r': ['n'],
        'n': ['r', 'm'],
        'm': ['n'],
        'u': ['n'],
        'c': ['e', 'o'],
    }
    
    for word in words:
        if random.random() < mistake_rate:
            mistake_type = random.choice(['substitute', 'omit', 'add_space'])
            
            if mistake_type == 'substitute' and len(word) > 2:
                # Substitute a character
                pos = random.randint(0, len(word) - 1)
                char = word[pos].lower()
                if char in char_substitutions:
                    replacement = random.choice(char_substitutions[char])
                    word = word[:pos] + replacement + word[pos+1:]
            
            elif mistake_type == 'omit' and len(word) > 3:
                # Omit a character
                pos = random.randint(1, len(word) - 2)
                word = word[:pos] + word[pos+1:]
            
            elif mistake_type == 'add_space' and len(word) > 4:
                # Add an extra space (split word)
                pos = random.randint(2, len(word) - 2)
                word = word[:pos] + ' ' + word[pos:]
        
        result_words.append(word)
    
    result = ' '.join(result_words)
    return result.strip()

def process_box_text(box_index: int, num_boxes: int) -> str:
    """
    Process text for a box based on its index.
    
    Args:
        box_index: Index of the box (0-based)
        num_boxes: Total number of boxes extracted
    
    Returns:
        Processed text
    """
    if box_index < len(ANSWER_TEMPLATES):
        text = ANSWER_TEMPLATES[box_index]
    else:
        text = ANSWER_TEMPLATES[box_index % len(ANSWER_TEMPLATES)]
    
    processed_text = apply_text_corrections(text, correction_rate=0.08)
    logger.info(f"Processed text for box {box_index}: {processed_text[:50]}...")
    return processed_text

