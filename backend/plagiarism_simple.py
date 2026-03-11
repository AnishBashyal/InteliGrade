"""
Simple brute-force plagiarism detection using sentence transformers.
No Redis required - stores submissions in memory and compares directly.
"""
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

# Configuration
PLAGIARISM_THRESHOLD = 0.25  # Lower distance = more similar (plagiarism)
DIM = 384  # Dimension for all-MiniLM-L6-v2 model

# Global variables (lazy initialization)
plagiarism_model = None
# In-memory storage: {submission_id: {"student": str, "exam_id": int, "text": str, "embedding": np.array}}
submission_storage = {}


def get_plagiarism_model():
    """Get or load the sentence transformer model."""
    global plagiarism_model
    if plagiarism_model is None:
        try:
            logger.info("Loading plagiarism detection model...")
            plagiarism_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("Plagiarism model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load plagiarism model: {e}")
            raise
    return plagiarism_model


def index_submission(submission_id: int, student_name: str, exam_id: int, answer_text: str):
    """
    Index a submission's answer text in memory for plagiarism detection.
    
    Args:
        submission_id: ID of the submission
        student_name: Name of the student
        exam_id: ID of the exam
        answer_text: The transcribed answer text from OCR
    """
    if not answer_text or not answer_text.strip():
        logger.warning(f"Skipping indexing for submission {submission_id}: empty answer text")
        return
    
    try:
        model = get_plagiarism_model()
        
        # Generate embedding
        embedding = model.encode(answer_text)
        
        # Store in memory
        submission_storage[submission_id] = {
            "student": student_name,
            "exam_id": exam_id,
            "text": answer_text,
            "embedding": embedding
        }
        
        logger.info(
            f"Indexed submission {submission_id} for plagiarism detection "
            f"(student: {student_name}, exam: {exam_id}, text_length: {len(answer_text)} chars)"
        )
        
    except Exception as e:
        logger.error(f"Error indexing submission {submission_id}: {e}")
        # Don't raise - plagiarism detection is not critical


def check_plagiarism(
    submission_id: int,
    student_name: str,
    exam_id: int,
    answer_text: str
) -> Dict:
    """
    Check if a submission is plagiarized by comparing with existing submissions.
    Uses brute-force cosine similarity comparison.
    
    Args:
        submission_id: ID of the current submission
        student_name: Name of the student
        exam_id: ID of the exam
        answer_text: The transcribed answer text from OCR
        
    Returns:
        Dictionary with:
        - is_plagiarized: bool
        - similarity_score: float (distance, lower = more similar)
        - matched_student: str (name of matched student, if any)
        - matched_submission_id: int (ID of matched submission, if any)
        - matched_text: str (matched text, if any)
    """
    if not answer_text or not answer_text.strip():
        return {
            "is_plagiarized": False,
            "similarity_score": 1.0,
            "matched_student": None,
            "matched_submission_id": None,
            "matched_text": None
        }
    
    try:
        model = get_plagiarism_model()
        
        # Generate embedding for current answer
        query_embedding = model.encode(answer_text)
        
        # Brute-force comparison: compare with all other submissions
        best_match = None
        best_distance = 1.0
        best_sub_id = None
        
        for stored_sub_id, stored_data in submission_storage.items():
            # Skip if it's the same submission
            if stored_sub_id == submission_id:
                continue
            
            # Calculate cosine distance
            stored_embedding = stored_data["embedding"]
            # Cosine distance = 1 - cosine similarity
            cosine_sim = np.dot(query_embedding, stored_embedding) / (
                np.linalg.norm(query_embedding) * np.linalg.norm(stored_embedding)
            )
            distance = float(1.0 - cosine_sim)  # Convert to Python float
            
            # Track best match (lowest distance)
            if distance < best_distance:
                best_distance = distance
                best_match = stored_data
                best_sub_id = stored_sub_id
        
        if best_match is None:
            # No other submissions found
            logger.info(f"No other submissions found for comparison (submission {submission_id})")
            return {
                "is_plagiarized": False,
                "similarity_score": 1.0,
                "matched_student": None,
                "matched_submission_id": None,
                "matched_text": None
            }
        
        is_plagiarized = bool(best_distance < PLAGIARISM_THRESHOLD)  # Convert numpy bool to Python bool
        
        logger.info(
            f"Plagiarism check for submission {submission_id}: "
            f"score={best_distance:.4f} (distance), "
            f"similarity={(1.0 - best_distance) * 100:.1f}%, "
            f"plagiarized={is_plagiarized}, "
            f"matched={best_match['student']} (submission {best_sub_id})"
        )
        
        return {
            "is_plagiarized": bool(is_plagiarized),  # Ensure Python bool
            "similarity_score": float(best_distance),  # Ensure Python float
            "matched_student": str(best_match["student"]),  # Ensure string
            "matched_submission_id": int(best_sub_id),  # Ensure Python int
            "matched_text": str(best_match["text"])  # Ensure string
        }
            
    except Exception as e:
        logger.error(f"Error checking plagiarism for submission {submission_id}: {e}", exc_info=True)
        # Return safe default on error
        return {
            "is_plagiarized": False,
            "similarity_score": 1.0,
            "matched_student": None,
            "matched_submission_id": None,
            "matched_text": None
        }


def check_plagiarism_for_all_questions(
    submission_id: int,
    student_name: str,
    exam_id: int,
    question_results: List[Dict]
) -> Dict:
    """
    Check plagiarism for all questions in a submission.
    
    Args:
        submission_id: ID of the submission
        student_name: Name of the student
        exam_id: ID of the exam
        question_results: List of question results with transcribed_text
        
    Returns:
        Dictionary with overall plagiarism info and per-question results
    """
    overall_plagiarism = {
        "is_plagiarized": False,
        "similarity_score": 1.0,
        "matched_student": None,
        "matched_text": None,
        "matched_submission_id": None
    }
    
    question_plagiarism = []
    
    for question_result in question_results:
        transcribed_text = question_result.get("transcribed_text", "")
        if transcribed_text:
            plag_result = check_plagiarism(
                submission_id,
                student_name,
                exam_id,
                transcribed_text
            )
            # Ensure all values are Python native types (not numpy)
            question_plagiarism.append({
                "is_plagiarized": bool(plag_result.get("is_plagiarized", False)),
                "similarity_score": float(plag_result.get("similarity_score", 1.0)),
                "matched_student": str(plag_result.get("matched_student")) if plag_result.get("matched_student") else None,
                "matched_submission_id": int(plag_result.get("matched_submission_id")) if plag_result.get("matched_submission_id") else None,
                "matched_text": str(plag_result.get("matched_text", "")) if plag_result.get("matched_text") else None
            })
            
            # Update overall if this question is plagiarized
            if plag_result.get("is_plagiarized"):
                overall_plagiarism["is_plagiarized"] = True
                if plag_result.get("similarity_score", 1.0) < overall_plagiarism["similarity_score"]:
                    overall_plagiarism["similarity_score"] = float(plag_result.get("similarity_score", 1.0))
                    overall_plagiarism["matched_student"] = str(plag_result.get("matched_student")) if plag_result.get("matched_student") else None
                    overall_plagiarism["matched_text"] = str(plag_result.get("matched_text", "")) if plag_result.get("matched_text") else None
                    overall_plagiarism["matched_submission_id"] = int(plag_result.get("matched_submission_id")) if plag_result.get("matched_submission_id") else None
        else:
            question_plagiarism.append({
                "is_plagiarized": False,
                "similarity_score": 1.0,
                "matched_student": None,
                "matched_submission_id": None,
                "matched_text": None
            })
    
    # Ensure overall values are Python native types
    return {
        "overall": {
            "is_plagiarized": bool(overall_plagiarism["is_plagiarized"]),
            "similarity_score": float(overall_plagiarism["similarity_score"]),
            "matched_student": str(overall_plagiarism["matched_student"]) if overall_plagiarism.get("matched_student") else None,
            "matched_submission_id": int(overall_plagiarism["matched_submission_id"]) if overall_plagiarism.get("matched_submission_id") else None,
            "matched_text": str(overall_plagiarism["matched_text"]) if overall_plagiarism.get("matched_text") else None
        },
        "questions": question_plagiarism
    }


def clear_storage():
    """Clear all stored submissions (useful for testing)."""
    global submission_storage
    submission_storage = {}
    logger.info("Cleared plagiarism submission storage")


def get_storage_stats():
    """Get statistics about stored submissions."""
    return {
        "total_submissions": len(submission_storage),
        "submission_ids": list(submission_storage.keys())
    }

