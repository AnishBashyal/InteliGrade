"""
Plagiarism detection service using Redis and sentence transformers.
Based on plag_checker.py logic.
"""
import os
import redis
import numpy as np
from sentence_transformers import SentenceTransformer
from redis.commands.search.field import TextField, VectorField
from redis.commands.search.index_definition import IndexDefinition, IndexType
from redis.commands.search.query import Query
from typing import Optional, Dict, Tuple
import logging

logger = logging.getLogger(__name__)

# Configuration
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6380"))  # Default to 6380 (Redis Stack) to match plag_checker.py
INDEX_NAME = "grading_assistant_idx"
DIM = 384  # Dimension for all-MiniLM-L6-v2 model
PLAGIARISM_THRESHOLD = 0.25  # Lower distance = more similar (plagiarism)

# Global variables (lazy initialization)
redis_client = None
plagiarism_model = None


def get_redis_client():
    """Get or create Redis client."""
    global redis_client
    if redis_client is None:
        try:
            # Use decode_responses=False to handle binary embeddings properly
            # We'll decode text fields manually when needed
            redis_client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                decode_responses=False
            )
            # Test connection
            redis_client.ping()
            logger.info(f"Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    return redis_client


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


def setup_plagiarism_index():
    """Setup Redis index for plagiarism detection."""
    try:
        r = get_redis_client()
        
        # Try to drop existing index
        try:
            r.ft(INDEX_NAME).dropindex(delete_documents=False)
            logger.info(f"Dropped existing index: {INDEX_NAME}")
        except Exception:
            pass  # Index doesn't exist, that's fine
        
        # Create new index
        r.ft(INDEX_NAME).create_index(
            fields=[
                TextField("student"),
                TextField("submission_id"),
                TextField("exam_id"),
                TextField("text"),
                VectorField(
                    "embedding",
                    "FLAT",
                    {
                        "TYPE": "FLOAT32",
                        "DIM": DIM,
                        "DISTANCE_METRIC": "COSINE"
                    }
                )
            ],
            definition=IndexDefinition(prefix=["sub:"], index_type=IndexType.HASH)
        )
        logger.info(f"Created Redis index: {INDEX_NAME}")
        
    except Exception as e:
        logger.error(f"Error setting up plagiarism index: {e}")
        raise


def index_submission(submission_id: int, student_name: str, exam_id: int, answer_text: str):
    """
    Index a submission's answer text in Redis for plagiarism detection.
    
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
        r = get_redis_client()
        model = get_plagiarism_model()
        
        # Generate embedding
        embedding = model.encode(answer_text).astype(np.float32).tobytes()
        
        # Store in Redis
        # With decode_responses=False, all fields need to be bytes
        key = f"sub:{submission_id}"
        r.hset(
            key,
            mapping={
                b"student": student_name.encode('utf-8'),
                b"submission_id": str(submission_id).encode('utf-8'),
                b"exam_id": str(exam_id).encode('utf-8'),
                b"text": answer_text.encode('utf-8'),
                b"embedding": embedding
            }
        )
        
        # Verify the data was stored
        stored_data = r.hgetall(key)
        if stored_data:
            stored_sub_id = stored_data.get(b"submission_id", b"").decode('utf-8') if stored_data.get(b"submission_id") else "N/A"
            stored_exam_id = stored_data.get(b"exam_id", b"").decode('utf-8') if stored_data.get(b"exam_id") else "N/A"
            has_embedding = b"embedding" in stored_data
            logger.info(
                f"Verified: Submission {submission_id} stored in Redis with key {key}, "
                f"stored_sub_id={stored_sub_id}, stored_exam_id={stored_exam_id}, "
                f"text_length={len(answer_text)} chars, has_embedding={has_embedding}"
            )
        else:
            logger.error(f"WARNING: Failed to verify storage of submission {submission_id} in Redis!")
        
        logger.info(f"Indexed submission {submission_id} for plagiarism detection (text length: {len(answer_text)} chars)")
        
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
    """
    if not answer_text or not answer_text.strip():
        return {
            "is_plagiarized": False,
            "similarity_score": 1.0,
            "matched_student": None,
            "matched_submission_id": None
        }
    
    try:
        r = get_redis_client()
        model = get_plagiarism_model()
        
        # Generate embedding for current answer
        query_embedding = model.encode(answer_text).astype(np.float32).tobytes()
        
        # Search for similar answers - use simple query like plag_checker.py
        # Search all submissions (not just same exam) to find matches
        # This matches plag_checker.py which uses "* =>[KNN 1 @embedding $vec AS score]"
        query = Query(
            "* =>[KNN 10 @embedding $vec AS score]"
        ).return_fields("score", "student", "submission_id", "text", "exam_id").dialect(2)
        
        results = r.ft(INDEX_NAME).search(
            query,
            query_params={"vec": query_embedding}
        )
        
        logger.info(f"Plagiarism search for submission {submission_id} found {len(results.docs)} results (searched all submissions)")
        
        if results.docs:
            # Find the best match that's not the current submission
            match = None
            matched_sub_id = None
            
            for doc in results.docs:
                # With decode_responses=False, fields are bytes - decode them
                doc_sub_id_str = doc.submission_id.decode('utf-8') if isinstance(doc.submission_id, bytes) else str(doc.submission_id)
                doc_sub_id = int(doc_sub_id_str)
                
                # Skip if it's the same submission
                if doc_sub_id != submission_id:
                    match = doc
                    matched_sub_id = doc_sub_id
                    break
            
            # If no match found (all results were self), return no match
            if match is None:
                logger.warning(
                    f"No other submissions found for comparison (submission {submission_id}). "
                    f"Found {len(results.docs)} result(s), but all were self-matches. "
                    f"This might mean: 1) This is the only submission, 2) Other submissions not indexed yet, "
                    f"3) Redis index not updated"
                )
                # Log all found submission IDs for debugging
                for i, doc in enumerate(results.docs):
                    doc_id_str = doc.submission_id.decode('utf-8') if isinstance(doc.submission_id, bytes) else str(doc.submission_id)
                    logger.debug(f"  Result {i}: submission_id={doc_id_str}, score={getattr(doc, 'score', 'N/A')}")
                return {
                    "is_plagiarized": False,
                    "similarity_score": 1.0,
                    "matched_student": None,
                    "matched_submission_id": None,
                    "matched_text": None
                }
            
            similarity_score = float(match.score)
            # With decode_responses=False, decode bytes to strings
            matched_student = match.student.decode('utf-8') if isinstance(match.student, bytes) else str(match.student)
            matched_text = match.text.decode('utf-8') if isinstance(match.text, bytes) else str(match.text)
            
            is_plagiarized = similarity_score < PLAGIARISM_THRESHOLD
            
            logger.info(
                f"Plagiarism check for submission {submission_id}: "
                f"score={similarity_score:.4f} (distance), "
                f"similarity={(1.0 - similarity_score) * 100:.1f}%, "
                f"plagiarized={is_plagiarized}, "
                f"matched={matched_student} (submission {matched_sub_id})"
            )
            
            # Log matched text snippet for debugging
            if matched_text:
                text_snippet = matched_text[:100] + "..." if len(matched_text) > 100 else matched_text
                logger.debug(f"Matched text snippet: {text_snippet}")
            
            # Log query text snippet for comparison
            query_snippet = answer_text[:100] + "..." if len(answer_text) > 100 else answer_text
            logger.debug(f"Query text snippet: {query_snippet}")
            
            return {
                "is_plagiarized": is_plagiarized,
                "similarity_score": similarity_score,
                "matched_student": matched_student,
                "matched_submission_id": matched_sub_id,
                "matched_text": matched_text  # Include matched text for visualization
            }
        else:
            # No matches found - this could mean:
            # 1. This is the first submission in the exam
            # 2. Other submissions haven't been indexed yet
            # 3. No similar submissions exist
            logger.info(f"No matches found for submission {submission_id} in exam {exam_id}")
            
            # Check how many submissions are indexed for this exam
            try:
                # Count indexed submissions for this exam
                count_query = Query(f"@exam_id:{exam_id}").return_fields("submission_id")
                count_results = r.ft(INDEX_NAME).search(count_query)
                logger.info(f"Total submissions indexed for exam {exam_id}: {len(count_results.docs)}")
            except Exception as count_error:
                logger.warning(f"Could not count indexed submissions: {count_error}")
            
            return {
                "is_plagiarized": False,
                "similarity_score": 1.0,
                "matched_student": None,
                "matched_submission_id": None,
                "matched_text": None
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
    question_results: list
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
        "matched_text": None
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
            question_plagiarism.append(plag_result)
            
            # Update overall if this question is plagiarized
            if plag_result["is_plagiarized"]:
                overall_plagiarism["is_plagiarized"] = True
                if plag_result["similarity_score"] < overall_plagiarism["similarity_score"]:
                    overall_plagiarism["similarity_score"] = plag_result["similarity_score"]
                    overall_plagiarism["matched_student"] = plag_result["matched_student"]
                    overall_plagiarism["matched_text"] = plag_result.get("matched_text", "")
        else:
            question_plagiarism.append({
                "is_plagiarized": False,
                "similarity_score": 1.0,
                "matched_student": None,
                "matched_text": None
            })
    
    return {
        "overall": overall_plagiarism,
        "questions": question_plagiarism
    }

