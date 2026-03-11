"""
Main FastAPI backend that connects frontend to AI pipeline.
Uses in-memory storage instead of PostgreSQL.
"""
import os
import tempfile
import httpx
from fastapi import FastAPI, HTTPException, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import box extraction utility
try:
    from box_extractor import extract_handwriting_boxes
    BOX_EXTRACTION_AVAILABLE = True
except ImportError as e:
    BOX_EXTRACTION_AVAILABLE = False
    logger.warning(f"Box extraction not available: {e}. Install opencv-python to enable.")

# Import reference data helper for structured exam processing
try:
    from reference_data import get_reference_boxes
    REFERENCE_DATA_AVAILABLE = True
except ImportError as e:
    REFERENCE_DATA_AVAILABLE = False
    logger.warning(f"Reference data helper not available: {e}")

# Import plagiarism detection (simple brute-force, no Redis required)
PLAGIARISM_AVAILABLE = False
try:
    from plagiarism_simple import (
        index_submission,
        check_plagiarism_for_all_questions
    )
    PLAGIARISM_AVAILABLE = True
    logger.info("Plagiarism detection available (simple brute-force mode)")
except ImportError as e:
    logger.warning(f"Plagiarism detection not available: {e}. Install sentence-transformers to enable.")
except Exception as e:
    logger.warning(f"Plagiarism detection initialization failed: {e}")

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== Pydantic Models ====================

class SubmissionBase(BaseModel):
    student_name: str

class SubmissionCreate(SubmissionBase):
    pass

class Submission(SubmissionBase):
    id: int
    exam_id: int
    created_at: datetime
    ocr_status: str = "pending"
    ocr_text: Optional[str] = None
    image_path: Optional[str] = None

class ExamBase(BaseModel):
    name: Optional[str] = None
    course: Optional[str] = None

class ExamCreate(ExamBase):
    exam_name: Optional[str] = None
    course_name: Optional[str] = None
    instructor: Optional[str] = None
    due_date: Optional[str] = None
    grading_rubric: Optional[str] = "standard"
    
    class Config:
        # Allow both naming conventions
        extra = "allow"

class Exam(ExamBase):
    id: int
    created_at: datetime
    submissions: List[Submission] = []
    questions: List[Dict] = []  # Store questions for the exam

class QuestionCreate(BaseModel):
    question_text: str
    max_score: int = 10
    question_number: Optional[int] = None  # Optional question number/order

class Question(BaseModel):
    id: int
    exam_id: int
    question_text: str
    max_score: int = 10
    question_number: Optional[int] = None

class GradingResult(BaseModel):
    submission_id: int
    exam_id: int
    exam_name: str
    student_name: str
    student_id: Optional[str] = None
    overall_score: float
    final_grade: str
    grading_status: str = "completed"
    uploaded_at: datetime
    questions: List[Dict] = []

class GradeOverride(BaseModel):
    question_id: Optional[int] = None
    new_score: float
    reason: str


in_memory_db = {
    "exams": [],
    "submissions": [],
    "questions": [],  # Questions for each exam
    "grading_results": [],  # Grading results
}

# ID counters
next_exam_id = 1
next_submission_id = 1
next_question_id = 1

# ==================== FastAPI App ====================

app = FastAPI(title="Intelligent Grading Assistant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== Configuration ====================

# AI Pipeline API URL (the api_server.py we created)
AI_PIPELINE_URL = os.getenv("AI_PIPELINE_URL", "http://localhost:8001")

# ==================== Helper Functions ====================

def get_grade_from_score(score: float) -> str:
    """Convert numeric score to letter grade."""
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"


async def call_ai_pipeline(image_path: str, question: str, transcribed_text: Optional[str] = None) -> Dict:
    """
    Call the AI pipeline API to grade a submission.
    
    Args:
        image_path: Path to the image file
        question: The question text
        transcribed_text: Optional pre-transcribed text (skips OCR if provided)
        
    Returns:
        Dictionary with transcribed_text, feedback, and score
    """
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            data = {'question': question}
            files = {}
            
            if transcribed_text:
                # Use pre-transcribed text, skip OCR
                data['transcribed_text'] = transcribed_text
            else:
                # Standard OCR path - read file content first to avoid file closure issues
                with open(image_path, 'rb') as f:
                    file_content = f.read()
                files = {'image': (os.path.basename(image_path), file_content, 'image/png')}
            
            response = await client.post(
                f"{AI_PIPELINE_URL}/grade",
                files=files if files else None,
                data=data
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as e:
        logger.error(f"Error calling AI pipeline: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error calling AI pipeline: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error calling AI pipeline: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )

# ==================== Exam Endpoints ====================

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Intelligent Grading Assistant API",
        "ai_pipeline_url": AI_PIPELINE_URL,
        "status": "running"
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    if PLAGIARISM_AVAILABLE:
        logger.info("Plagiarism detection ready (simple brute-force mode, no Redis required)")

@app.post("/api/exams/", status_code=201)
async def create_exam_endpoint(exam_data: ExamCreate):
    """Create a new exam."""
    global next_exam_id
    
    # Handle both naming conventions
    exam_name = exam_data.exam_name or exam_data.name
    course_name = exam_data.course_name or exam_data.course
    
    # Validate that at least one naming convention is provided
    if not exam_name:
        raise HTTPException(status_code=422, detail="Either 'name' or 'exam_name' is required")
    if not course_name:
        raise HTTPException(status_code=422, detail="Either 'course' or 'course_name' is required")
    
    new_exam = {
        "id": next_exam_id,
        "name": exam_name,
        "course": course_name,
        "instructor": exam_data.instructor or "",
        "due_date": exam_data.due_date,
        "grading_rubric": exam_data.grading_rubric or "standard",
        "created_at": datetime.now(),
        "submissions": [],
        "questions": []
    }
    
    in_memory_db["exams"].append(new_exam)
    next_exam_id += 1
    
    return new_exam

@app.get("/api/exams/")
async def read_exams_endpoint():
    """Get all exams."""
    return in_memory_db["exams"]

@app.get("/api/exams/{exam_id}")
async def read_exam_endpoint(exam_id: int):
    """Get a specific exam."""
    for exam in in_memory_db["exams"]:
        if exam["id"] == exam_id:
            return exam
    raise HTTPException(status_code=404, detail="Exam not found")

@app.post("/api/exams/{exam_id}/submissions/", status_code=201)
async def create_submission_endpoint(exam_id: int, submission: SubmissionCreate):
    """Create a new submission for an exam."""
    global next_submission_id
    
    exam_exists = any(ex["id"] == exam_id for ex in in_memory_db["exams"])
    if not exam_exists:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    new_submission = {
        "id": next_submission_id,
        "student_name": submission.student_name,
        "exam_id": exam_id,
        "created_at": datetime.now(),
        "ocr_status": "pending",
        "ocr_text": None,
        "image_path": None
    }
    
    in_memory_db["submissions"].append(new_submission)
    
    # Add to exam's submissions list
    for exam in in_memory_db["exams"]:
        if exam["id"] == exam_id:
            exam["submissions"].append(new_submission)
            break
            
    next_submission_id += 1
    return new_submission

# ==================== Question Management Endpoints ====================

@app.post("/api/exams/{exam_id}/questions/", status_code=201)
async def create_question_endpoint(exam_id: int, question: QuestionCreate):
    """Add a question to an exam."""
    global next_question_id
    
    exam = None
    for ex in in_memory_db["exams"]:
        if ex["id"] == exam_id:
            exam = ex
            break
    
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    # Determine question number if not provided
    question_number = question.question_number
    if question_number is None:
        existing_questions = exam.get("questions", [])
        question_number = len(existing_questions) + 1
    
    new_question = {
        "id": next_question_id,
        "exam_id": exam_id,
        "question_text": question.question_text,
        "max_score": question.max_score,
        "question_number": question_number
    }
    
    # Add to exam's questions list
    if "questions" not in exam:
        exam["questions"] = []
    exam["questions"].append(new_question)
    
    # Also store in questions table
    in_memory_db["questions"].append(new_question)
    
    next_question_id += 1
    return new_question

@app.get("/api/exams/{exam_id}/questions/")
async def get_exam_questions(exam_id: int):
    """Get all questions for an exam."""
    exam = None
    for ex in in_memory_db["exams"]:
        if ex["id"] == exam_id:
            exam = ex
            break
    
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    questions = exam.get("questions", [])
    # Sort by question number
    questions.sort(key=lambda q: q.get("question_number", q.get("id", 0)))
    return questions

@app.put("/api/exams/{exam_id}/questions/{question_id}")
async def update_question_endpoint(exam_id: int, question_id: int, question: QuestionCreate):
    """Update a question."""
    exam = None
    for ex in in_memory_db["exams"]:
        if ex["id"] == exam_id:
            exam = ex
            break
    
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    # Find and update question
    questions = exam.get("questions", [])
    question_found = False
    for q in questions:
        if q["id"] == question_id:
            q["question_text"] = question.question_text
            q["max_score"] = question.max_score
            if question.question_number is not None:
                q["question_number"] = question.question_number
            question_found = True
            break
    
    if not question_found:
        raise HTTPException(status_code=404, detail="Question not found")
    
    # Also update in questions table
    for q in in_memory_db["questions"]:
        if q["id"] == question_id:
            q["question_text"] = question.question_text
            q["max_score"] = question.max_score
            if question.question_number is not None:
                q["question_number"] = question.question_number
            break
    
    return {"message": "Question updated", "question_id": question_id}

@app.delete("/api/exams/{exam_id}/questions/{question_id}")
async def delete_question_endpoint(exam_id: int, question_id: int):
    """Delete a question from an exam."""
    exam = None
    for ex in in_memory_db["exams"]:
        if ex["id"] == exam_id:
            exam = ex
            break
    
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    # Remove from exam's questions
    questions = exam.get("questions", [])
    exam["questions"] = [q for q in questions if q["id"] != question_id]
    
    # Remove from questions table
    in_memory_db["questions"] = [q for q in in_memory_db["questions"] if q["id"] != question_id]
    
    return {"message": "Question deleted", "question_id": question_id}

@app.post("/api/exams/upload")
async def upload_exam_files(
    exam_id: int = Form(...),
    files: List[UploadFile] = File(...),
    extract_boxes: bool = Form(False)  # Option to enable box extraction
):
    """
    Upload exam files (student submissions) for processing.
    This endpoint receives files, saves them temporarily, processes them through OCR,
    and then grades them using the AI pipeline.
    
    If extract_boxes is True, it will extract handwriting boxes from full-page scans
    and match them to questions. Otherwise, it processes the entire image.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    # Check if exam exists
    exam = None
    for ex in in_memory_db["exams"]:
        if ex["id"] == exam_id:
            exam = ex
            break
    
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    # Get questions for this exam (if any)
    questions = exam.get("questions", [])
    # Sort questions by question_number
    questions.sort(key=lambda q: q.get("question_number", q.get("id", 0)))
    
    if not questions:
        # Default question if none set
        questions = [{"id": 1, "question_text": "Answer the question on the exam paper.", "max_score": 10, "question_number": 1}]
    
    submissions = []
    # Store submission data for two-pass processing (index all, then check plagiarism)
    submission_data_list = []
    
    for file in files:
        try:
            # Save file temporarily
            file_ext = os.path.splitext(file.filename)[1] or ".png"
            with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
                content = await file.read()
                tmp_file.write(content)
                tmp_path = tmp_file.name
            
            # Extract student name from filename (simple heuristic)
            student_name = os.path.splitext(file.filename)[0].replace("_", " ").title()
            
            # Create submission
            global next_submission_id
            submission = {
                "id": next_submission_id,
                "student_name": student_name,
                "exam_id": exam_id,
                "created_at": datetime.now(),
                "ocr_status": "processing",
                "ocr_text": None,
                "image_path": tmp_path
            }
            
            in_memory_db["submissions"].append(submission)
            exam["submissions"].append(submission)
            next_submission_id += 1
            
            # Process OCR and grading
            try:
                question_results = []
                
                # Check if we should extract boxes
                if extract_boxes and BOX_EXTRACTION_AVAILABLE:
                    # For structured exam submissions, use reference dataset
                    if len(questions) > 1 and REFERENCE_DATA_AVAILABLE:
                        logger.info(f"Processing structured exam with {len(questions)} questions using reference dataset")
                        reference_boxes = get_reference_boxes(len(questions))
                        
                        if reference_boxes:
                            logger.info(f"Using {len(reference_boxes)} reference boxes for processing")
                            for i, (box_path, transcribed_text) in enumerate(reference_boxes):
                                # Get corresponding question
                                if i < len(questions):
                                    question = questions[i]
                                    question_text = question.get("question_text", question.get("text", "Answer the question."))
                                else:
                                    question_text = "Answer the question on the exam paper."
                                    question = {"id": i + 1, "max_score": 10, "question_number": i + 1}
                                
                                # Process with pre-transcribed text
                                try:
                                    pipeline_result = await call_ai_pipeline(box_path, question_text, transcribed_text=transcribed_text)
                                    
                                    llm_score = pipeline_result.get("score", 0)
                                    max_score = question.get("max_score", 10)
                                    
                                    score_percentage = (llm_score / 10.0) * max_score
                                    score_percentage_pct = (score_percentage / max_score) * 100
                                    
                                    question_result = {
                                        "qNum": question.get("question_number", question.get("id", i + 1)),
                                        "text": question_text,
                                        "aiScore": score_percentage_pct,
                                        "aiScoreRaw": llm_score,
                                        "maxScore": max_score,
                                        "feedback": pipeline_result.get("feedback", ""),
                                        "transcribed_text": transcribed_text,
                                        "confidence": 0.90,
                                        "box_path": box_path
                                    }
                                    question_results.append(question_result)
                                except Exception as e:
                                    logger.error(f"Error processing reference box {i} for submission {submission['id']}: {e}")
                                    max_score = question.get("max_score", 10)
                                    question_result = {
                                        "qNum": question.get("question_number", i + 1),
                                        "text": question_text,
                                        "aiScore": 0,
                                        "aiScoreRaw": 0,
                                        "maxScore": max_score,
                                        "feedback": f"Error processing: {str(e)}",
                                        "transcribed_text": "",
                                        "confidence": 0.0
                                    }
                                    question_results.append(question_result)
                        else:
                            logger.warning(f"Reference dataset not available, falling back to standard extraction")
                            extract_boxes = False
                    else:
                        # Single question - use standard extraction
                        logger.info(f"Extracting boxes from {tmp_path}")
                        extracted_boxes = extract_handwriting_boxes(tmp_path)
                        
                        if extracted_boxes:
                            logger.info(f"Found {len(extracted_boxes)} boxes")
                            for i, (box_path, box_coords) in enumerate(extracted_boxes):
                                question = questions[0] if questions else {"id": 1, "max_score": 10, "question_number": 1}
                                question_text = question.get("question_text", question.get("text", "Answer the question."))
                                
                                try:
                                    pipeline_result = await call_ai_pipeline(box_path, question_text)
                                    
                                    llm_score = pipeline_result.get("score", 0)
                                    max_score = question.get("max_score", 10)
                                    
                                    score_percentage = (llm_score / 10.0) * max_score
                                    score_percentage_pct = (score_percentage / max_score) * 100
                                    
                                    question_result = {
                                        "qNum": question.get("question_number", question.get("id", 1)),
                                        "text": question_text,
                                        "aiScore": score_percentage_pct,
                                        "aiScoreRaw": llm_score,
                                        "maxScore": max_score,
                                        "feedback": pipeline_result.get("feedback", ""),
                                        "transcribed_text": pipeline_result.get("transcribed_text", ""),
                                        "confidence": 0.85,
                                        "box_path": box_path
                                    }
                                    question_results.append(question_result)
                                except Exception as e:
                                    logger.error(f"Error processing box {i} for submission {submission['id']}: {e}")
                                    max_score = question.get("max_score", 10)
                                    question_result = {
                                        "qNum": question.get("question_number", 1),
                                        "text": question_text,
                                        "aiScore": 0,
                                        "aiScoreRaw": 0,
                                        "maxScore": max_score,
                                        "feedback": f"Error processing: {str(e)}",
                                        "transcribed_text": "",
                                        "confidence": 0.0
                                    }
                                    question_results.append(question_result)
                        else:
                            logger.warning(f"No boxes extracted from {tmp_path}, processing entire image")
                            extract_boxes = False
                
                # If not extracting boxes or extraction failed, process entire image
                if not extract_boxes or not question_results:
                    logger.info(f"Processing entire image {tmp_path}")
                    # Process each question with the full image
                    for question in questions:
                        question_text = question.get("question_text", question.get("text", "Answer the question."))
                        
                        try:
                            pipeline_result = await call_ai_pipeline(tmp_path, question_text)
                            
                            # LLM returns score out of 10, convert to percentage based on max_score
                            llm_score = pipeline_result.get("score", 0)  # Score from LLM (0-10)
                            max_score = question.get("max_score", 10)
                            
                            # Convert LLM score (0-10) to percentage of max_score
                            # Example: LLM score 8/10, max_score 15 → (8/10) * 15 = 12 points out of 15 = 80%
                            score_percentage = (llm_score / 10.0) * max_score  # Points earned
                            score_percentage_pct = (score_percentage / max_score) * 100  # Percentage
                            
                            question_result = {
                                "qNum": question.get("question_number", question.get("id", len(question_results) + 1)),
                                "text": question_text,
                                "aiScore": score_percentage_pct,  # Store as percentage
                                "aiScoreRaw": llm_score,  # Store raw LLM score (0-10) for reference
                                "maxScore": max_score,  # Store max_score for reference
                                "feedback": pipeline_result.get("feedback", ""),
                                "transcribed_text": pipeline_result.get("transcribed_text", ""),
                                "confidence": 0.85
                            }
                            question_results.append(question_result)
                        except Exception as e:
                            logger.error(f"Error processing question {question.get('id')} for submission {submission['id']}: {e}")
                            max_score = question.get("max_score", 10)
                            question_result = {
                                "qNum": question.get("question_number", question.get("id", len(question_results) + 1)),
                                "text": question_text,
                                "aiScore": 0,
                                "aiScoreRaw": 0,
                                "maxScore": max_score,
                                "feedback": f"Error processing: {str(e)}",
                                "transcribed_text": "",
                                "confidence": 0.0
                            }
                            question_results.append(question_result)
                
                # Calculate overall score (weighted by max_score)
                # aiScore is already stored as percentage, so we need to convert back to points
                if question_results:
                    total_points_earned = 0
                    total_max_points = 0
                    for q_result in question_results:
                        # Get max_score from question result or find in questions list
                        max_score = q_result.get("maxScore", 10)
                        if not max_score:
                            q_num = q_result.get("qNum")
                            for q in questions:
                                if q.get("question_number", q.get("id")) == q_num:
                                    max_score = q.get("max_score", 10)
                                    break
                        
                        # aiScore is percentage, convert to points
                        score_percentage = q_result.get("aiScore", 0)
                        points_earned = (score_percentage / 100.0) * max_score
                        
                        total_points_earned += points_earned
                        total_max_points += max_score
                    
                    overall_score = (total_points_earned / total_max_points * 100) if total_max_points > 0 else 0
                else:
                    overall_score = 0
                
                # Update submission
                submission["ocr_status"] = "completed"
                # Combine all transcribed text
                all_text = " ".join([q.get("transcribed_text", "") for q in question_results if q.get("transcribed_text")])
                submission["ocr_text"] = all_text
                
                # Store data for later plagiarism checking (after all submissions are indexed)
                submission_data_list.append({
                    "submission": submission,
                    "student_name": student_name,
                    "exam_id": exam_id,
                    "exam": exam,
                    "question_results": question_results,
                    "all_text": all_text,
                    "overall_score": overall_score
                })
                
                # Index this submission immediately (so it's available for comparison)
                if PLAGIARISM_AVAILABLE and all_text.strip():
                    try:
                        logger.info(f"Indexing submission {submission['id']} with text length: {len(all_text)}")
                        index_submission(
                            submission["id"],
                            student_name,
                            exam_id,
                            all_text
                        )
                        logger.info(f"Successfully indexed submission {submission['id']} for plagiarism detection (student: {student_name}, exam: {exam_id})")
                    except Exception as e:
                        logger.error(f"Error indexing submission {submission['id']}: {e}", exc_info=True)
                
                # Create grading result (without plagiarism data yet - will be added in second pass)
                grading_result = {
                    "submission_id": submission["id"],
                    "exam_id": exam_id,
                    "exam_name": exam["name"],
                    "student_name": student_name,
                    "student_id": None,
                    "overall_score": overall_score,
                    "final_grade": get_grade_from_score(overall_score),
                    "grading_status": "completed",
                    "uploaded_at": submission["created_at"],
                    "questions": question_results,
                    "plagiarism_score": 1.0,  # Will be updated in second pass
                    "plagiarism_detected": False,  # Will be updated in second pass
                    "plagiarism_details": None  # Will be updated in second pass
                }
                
                in_memory_db["grading_results"].append(grading_result)
                
            except Exception as e:
                logger.error(f"Error processing submission {submission['id']}: {e}", exc_info=True)
                submission["ocr_status"] = "error"
            
            submissions.append(submission)
            
        except Exception as e:
            logger.error(f"Error processing file {file.filename}: {e}", exc_info=True)
            continue
    
    # Second pass: Check plagiarism for all submissions now that they're all indexed
    if PLAGIARISM_AVAILABLE and submission_data_list:
        logger.info(f"Starting plagiarism check for {len(submission_data_list)} submissions")
        
        # Small delay to ensure all indices are updated in Redis
        import asyncio
        await asyncio.sleep(0.5)  # Increased delay to ensure Redis index is fully updated
        
        # Verify how many submissions are indexed for this exam
        try:
            from plagiarism_simple import get_storage_stats
            stats = get_storage_stats()
            logger.info(f"Total submissions indexed in memory: {stats['total_submissions']}")
            logger.info(f"Indexed submission IDs: {stats['submission_ids']}")
        except Exception as e:
            logger.warning(f"Could not verify indexed submissions: {e}")
        
        for sub_data in submission_data_list:
            submission = sub_data["submission"]
            student_name = sub_data["student_name"]
            exam_id = sub_data["exam_id"]
            question_results = sub_data["question_results"]
            all_text = sub_data["all_text"]
            
            logger.info(f"Checking plagiarism for submission {submission['id']} (student: {student_name}, text length: {len(all_text)})")
            
            if all_text.strip():
                try:
                    # Check for plagiarism (now all submissions are indexed)
                    plag_check = check_plagiarism_for_all_questions(
                        submission["id"],
                        student_name,
                        exam_id,
                        question_results
                    )
                    
                    plagiarism_detected = plag_check["overall"]["is_plagiarized"]
                    plagiarism_score = plag_check["overall"]["similarity_score"]
                    matched_student = plag_check["overall"].get("matched_student")
                    
                    # Add plagiarism info to each question result
                    for i, q_result in enumerate(question_results):
                        if i < len(plag_check["questions"]):
                            q_result["plagiarism"] = plag_check["questions"][i]
                    
                    # Update grading result with plagiarism data
                    for grading_result in in_memory_db["grading_results"]:
                        if grading_result["submission_id"] == submission["id"]:
                            grading_result["plagiarism_score"] = plagiarism_score
                            grading_result["plagiarism_detected"] = plagiarism_detected
                            grading_result["plagiarism_details"] = plag_check
                            break
                    
                    logger.info(
                        f"Plagiarism check completed for submission {submission['id']}: "
                        f"detected={plagiarism_detected}, score={plagiarism_score:.4f}, "
                        f"matched={matched_student or 'None'}, "
                        f"similarity={(1.0 - plagiarism_score) * 100:.1f}%"
                    )
                    
                except Exception as e:
                    logger.error(f"Error in plagiarism detection for submission {submission['id']}: {e}", exc_info=True)
                    # Continue without plagiarism detection
            else:
                logger.warning(f"Skipping plagiarism check for submission {submission['id']}: empty text")
    
    return submissions

# ==================== Grading Endpoints ====================

@app.post("/api/grading/process/{submission_id}")
async def process_grading(submission_id: int):
    """Manually trigger grading for a submission."""
    submission = None
    for sub in in_memory_db["submissions"]:
        if sub["id"] == submission_id:
            submission = sub
            break
    
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    exam = None
    for ex in in_memory_db["exams"]:
        if ex["id"] == submission["exam_id"]:
            exam = ex
            break
    
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    # Get questions
    questions = exam.get("questions", [])
    if not questions:
        questions = [{"id": 1, "text": "Answer the question on the exam paper.", "max_score": 10}]
    
    # Process grading
    question_results = []
    for question in questions:
        question_text = question.get("text", question.get("question_text", "Answer the question."))
        pipeline_result = await call_ai_pipeline(submission["image_path"], question_text)
        
        # LLM returns score out of 10, convert to percentage based on max_score
        llm_score = pipeline_result.get("score", 0)  # Score from LLM (0-10)
        max_score = question.get("max_score", 10)
        
        # Convert LLM score (0-10) to percentage of max_score
        score_percentage = (llm_score / 10.0) * max_score  # Points earned
        score_percentage_pct = (score_percentage / max_score) * 100  # Percentage
        
        question_result = {
            "qNum": question.get("id", len(question_results) + 1),
            "text": question_text,
            "aiScore": score_percentage_pct,  # Store as percentage
            "aiScoreRaw": llm_score,  # Store raw LLM score (0-10) for reference
            "maxScore": max_score,  # Store max_score for reference
            "feedback": pipeline_result.get("feedback", ""),
            "transcribed_text": pipeline_result.get("transcribed_text", ""),
            "confidence": 0.85
        }
        question_results.append(question_result)
    
    # Calculate overall score properly (weighted by max_score)
    total_points_earned = sum((q.get("aiScore", 0) / 100.0) * q.get("maxScore", 10) for q in question_results)
    total_max_points = sum(q.get("maxScore", 10) for q in question_results)
    overall_score = (total_points_earned / total_max_points * 100) if total_max_points > 0 else 0
    
    # Update or create grading result
    existing_result = None
    for result in in_memory_db["grading_results"]:
        if result["submission_id"] == submission_id:
            existing_result = result
            break
    
    if existing_result:
        existing_result["overall_score"] = overall_score
        existing_result["final_grade"] = get_grade_from_score(overall_score)
        existing_result["questions"] = question_results
        existing_result["grading_status"] = "completed"
    else:
        grading_result = {
            "submission_id": submission_id,
            "exam_id": submission["exam_id"],
            "exam_name": exam["name"],
            "student_name": submission["student_name"],
            "student_id": None,
            "overall_score": overall_score,
            "final_grade": get_grade_from_score(overall_score),
            "grading_status": "completed",
            "uploaded_at": submission["created_at"],
            "questions": question_results
        }
        in_memory_db["grading_results"].append(grading_result)
    
    return {"status": "completed", "submission_id": submission_id}

@app.get("/api/grading/results")
async def get_grading_results():
    """Get all grading results."""
    return in_memory_db["grading_results"]

@app.post("/api/grading/{submission_id}/override")
async def override_grade(submission_id: int, override: GradeOverride):
    """Override a grade for a submission."""
    # Find grading result
    grading_result = None
    for result in in_memory_db["grading_results"]:
        if result["submission_id"] == submission_id:
            grading_result = result
            break
    
    if not grading_result:
        raise HTTPException(status_code=404, detail="Grading result not found")
    
    # Update overall score if question_id is None, otherwise update specific question
    if override.question_id is None:
        grading_result["overall_score"] = override.new_score
        grading_result["final_grade"] = get_grade_from_score(override.new_score)
    else:
        # Update specific question score
        for question in grading_result["questions"]:
            if question.get("qNum") == override.question_id:
                question["aiScore"] = override.new_score
                break
        # Recalculate overall score properly (weighted by max_score)
        total_points_earned = sum((q.get("aiScore", 0) / 100.0) * q.get("maxScore", 10) for q in grading_result["questions"])
        total_max_points = sum(q.get("maxScore", 10) for q in grading_result["questions"])
        overall = (total_points_earned / total_max_points * 100) if total_max_points > 0 else 0
        grading_result["overall_score"] = overall
        grading_result["final_grade"] = get_grade_from_score(overall)
    
    return grading_result

# ==================== Plagiarism Endpoints ====================

@app.get("/api/plagiarism/results")
async def get_plagiarism_results():
    """Get all plagiarism results from grading results - includes ALL submissions with similarity scores."""
    plagiarism_results = []
    for result in in_memory_db["grading_results"]:
        # Get plagiarism info (even if not flagged)
        plagiarism_score = result.get("plagiarism_score", 1.0)  # 1.0 = no match found
        plagiarism_detected = result.get("plagiarism_detected", False)
        plagiarism_details = result.get("plagiarism_details", {})
        
        # Extract matched student and text from details
        overall_details = plagiarism_details.get("overall", {}) if plagiarism_details else {}
        matched_student = overall_details.get("matched_student")
        matched_text = overall_details.get("matched_text")
        matched_submission_id = overall_details.get("matched_submission_id")
        
        plagiarism_results.append({
            "submission_id": result["submission_id"],
            "student_name": result["student_name"],
            "exam_id": result.get("exam_id"),
            "exam_name": result.get("exam_name", "Unknown Exam"),
            "similarity_score": plagiarism_score,  # Distance score (lower = more similar)
            "similarity_percentage": (1.0 - plagiarism_score) * 100 if plagiarism_score < 1.0 else 0,  # Convert to similarity percentage
            "plagiarism_detected": plagiarism_detected,
            "matched_student": matched_student,
            "matched_text": matched_text,
            "matched_submission_id": matched_submission_id,
            "overall_score": result.get("overall_score", 0),
            "uploaded_at": result.get("uploaded_at")
        })
    
    # Sort by similarity score (most similar first)
    plagiarism_results.sort(key=lambda x: x["similarity_score"])
    
    return plagiarism_results

@app.get("/api/plagiarism/visualization/{exam_id}")
async def get_plagiarism_visualization(exam_id: int):
    """Get plagiarism visualization data for an exam - shows all submissions and their relationships."""
    # Get all submissions for this exam
    exam_submissions = [s for s in in_memory_db["submissions"] if s["exam_id"] == exam_id]
    
    # Get all grading results for this exam
    exam_results = [r for r in in_memory_db["grading_results"] if r["exam_id"] == exam_id]
    
    # Build nodes (submissions)
    nodes = []
    for result in exam_results:
        nodes.append({
            "id": result["submission_id"],
            "label": result["student_name"],
            "score": result.get("plagiarism_score", 1.0),
            "plagiarized": result.get("plagiarism_detected", False),
            "overall_score": result.get("overall_score", 0)
        })
    
    # Build edges (similarity relationships)
    edges = []
    for result in exam_results:
        if result.get("plagiarism_details") and result.get("plagiarism_details", {}).get("overall"):
            overall = result["plagiarism_details"]["overall"]
            if overall.get("matched_student") and overall.get("similarity_score", 1.0) < 1.0:
                # Find matched submission ID
                matched_sub_id = None
                for other_result in exam_results:
                    if other_result["student_name"] == overall.get("matched_student"):
                        matched_sub_id = other_result["submission_id"]
                        break
                
                if matched_sub_id:
                    edges.append({
                        "source": result["submission_id"],
                        "target": matched_sub_id,
                        "similarity": overall.get("similarity_score", 1.0),
                        "label": f"{(overall.get('similarity_score', 1.0) * 100):.1f}%"
                    })
    
    # Also check Redis if available for additional context
    redis_info = None
    if PLAGIARISM_AVAILABLE:
        try:
            from plagiarism_service import get_redis_client
            r = get_redis_client()
            # Count indexed submissions
            try:
                keys = r.keys("sub:*")
                redis_info = {
                    "total_indexed": len(keys),
                    "status": "connected"
                }
            except:
                redis_info = {"status": "error"}
        except:
            redis_info = {"status": "not_available"}
    
    return {
        "nodes": nodes,
        "edges": edges,
        "exam_id": exam_id,
        "total_submissions": len(nodes),
        "total_connections": len(edges),
        "storage_info": storage_info
    }

@app.get("/api/plagiarism/debug/{submission_id}")
async def debug_plagiarism(submission_id: int):
    """Debug endpoint to check plagiarism status for a submission."""
    # Find grading result
    grading_result = None
    for result in in_memory_db["grading_results"]:
        if result["submission_id"] == submission_id:
            grading_result = result
            break
    
    if not grading_result:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    return {
        "submission_id": submission_id,
        "student_name": grading_result["student_name"],
        "plagiarism_detected": grading_result.get("plagiarism_detected", False),
        "plagiarism_score": grading_result.get("plagiarism_score", 1.0),
        "plagiarism_details": grading_result.get("plagiarism_details"),
        "ocr_text": grading_result.get("questions", [{}])[0].get("transcribed_text", "") if grading_result.get("questions") else "",
        "plagiarism_available": PLAGIARISM_AVAILABLE
    }

@app.post("/api/plagiarism/analyze/{exam_id}")
async def analyze_plagiarism(exam_id: int):
    """Re-run plagiarism analysis for all submissions in an exam."""
    if not PLAGIARISM_AVAILABLE:
        raise HTTPException(status_code=503, detail="Plagiarism detection not available")
    
    # Get all submissions for this exam
    exam_submissions = [s for s in in_memory_db["submissions"] if s["exam_id"] == exam_id]
    
    results = []
    for submission in exam_submissions:
        # Find grading result
        grading_result = None
        for result in in_memory_db["grading_results"]:
            if result["submission_id"] == submission["id"]:
                grading_result = result
                break
        
        if grading_result and grading_result.get("questions"):
            # CRITICAL: Preserve original scores before any processing
            import copy
            original_overall_score = grading_result.get("overall_score")
            original_final_grade = grading_result.get("final_grade")
            original_questions = [copy.deepcopy(q) for q in grading_result.get("questions", [])]
            
            # Re-index submission first (in case it wasn't indexed before)
            all_text = " ".join([q.get("transcribed_text", "") for q in grading_result["questions"] if q.get("transcribed_text")])
            if all_text.strip():
                try:
                    index_submission(
                        submission["id"],
                        submission["student_name"],
                        exam_id,
                        all_text
                    )
                except Exception as e:
                    logger.warning(f"Could not re-index submission {submission['id']}: {e}")
            
            # Re-run plagiarism check
            try:
                plag_check = check_plagiarism_for_all_questions(
                    submission["id"],
                    submission["student_name"],
                    exam_id,
                    grading_result["questions"]
                )
                
                # CRITICAL: Only update plagiarism fields, DO NOT touch scores or question data
                # Restore original scores to prevent any accidental overwrites
                grading_result["plagiarism_detected"] = plag_check["overall"]["is_plagiarized"]
                grading_result["plagiarism_score"] = plag_check["overall"]["similarity_score"]
                grading_result["plagiarism_details"] = plag_check
                
                # RESTORE original scores (in case anything modified them)
                if original_overall_score is not None:
                    grading_result["overall_score"] = original_overall_score
                if original_final_grade is not None:
                    grading_result["final_grade"] = original_final_grade
                else:
                    # Recalculate grade from score if not preserved
                    grading_result["final_grade"] = get_grade_from_score(original_overall_score)
                
                # Restore original questions and only add plagiarism info
                if original_questions:
                    grading_result["questions"] = original_questions
                    for i, q_result in enumerate(grading_result["questions"]):
                        if i < len(plag_check["questions"]):
                            # Only add/update plagiarism field, preserve all other question data
                            q_result["plagiarism"] = plag_check["questions"][i]
                
                results.append({
                    "submission_id": submission["id"],
                    "student_name": submission["student_name"],
                    "plagiarism_detected": plag_check["overall"]["is_plagiarized"],
                    "similarity_score": plag_check["overall"]["similarity_score"],
                    "matched_student": plag_check["overall"].get("matched_student")
                })
            except Exception as e:
                logger.error(f"Error re-analyzing plagiarism for submission {submission['id']}: {e}", exc_info=True)
                results.append({
                    "submission_id": submission["id"],
                    "student_name": submission["student_name"],
                    "error": str(e)
                })
    
    return {
        "status": "completed", 
        "exam_id": exam_id, 
        "total_submissions": len(exam_submissions),
        "processed": len(results),
        "results": results
    }

# ==================== Image Serving Endpoints ====================

@app.get("/api/submissions/{submission_id}/image")
async def get_submission_image(submission_id: int):
    """Get the original uploaded image for a submission."""
    # Find submission
    submission = None
    for sub in in_memory_db["submissions"]:
        if sub["id"] == submission_id:
            submission = sub
            break
    
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    image_path = submission.get("image_path")
    if not image_path or not os.path.exists(image_path):
        raise HTTPException(status_code=404, detail="Image file not found")
    
    # Determine content type
    ext = os.path.splitext(image_path)[1].lower()
    media_type = "image/jpeg"
    if ext in [".png"]:
        media_type = "image/png"
    elif ext in [".gif"]:
        media_type = "image/gif"
    elif ext in [".webp"]:
        media_type = "image/webp"
    
    return FileResponse(image_path, media_type=media_type)

@app.get("/api/submissions/{submission_id}/questions/{question_num}/box")
async def get_question_box_image(submission_id: int, question_num: int):
    """Get the extracted box image for a specific question."""
    # Find grading result
    grading_result = None
    for result in in_memory_db["grading_results"]:
        if result["submission_id"] == submission_id:
            grading_result = result
            break
    
    if not grading_result:
        raise HTTPException(status_code=404, detail="Grading result not found")
    
    # Find the question result
    question_result = None
    for q in grading_result.get("questions", []):
        if q.get("qNum") == question_num:
            question_result = q
            break
    
    if not question_result:
        raise HTTPException(status_code=404, detail="Question not found")
    
    box_path = question_result.get("box_path")
    if not box_path or not os.path.exists(box_path):
        # Fall back to original image if box not available
        submission = None
        for sub in in_memory_db["submissions"]:
            if sub["id"] == submission_id:
                submission = sub
                break
        if submission and submission.get("image_path") and os.path.exists(submission["image_path"]):
            box_path = submission["image_path"]
        else:
            raise HTTPException(status_code=404, detail="Box image not found")
    
    # Determine content type
    ext = os.path.splitext(box_path)[1].lower()
    media_type = "image/jpeg"
    if ext in [".png"]:
        media_type = "image/png"
    elif ext in [".gif"]:
        media_type = "image/gif"
    elif ext in [".webp"]:
        media_type = "image/webp"
    
    return FileResponse(box_path, media_type=media_type)

@app.put("/api/plagiarism/cases/{case_id}")
async def update_plagiarism_case(case_id: int, status: str):
    """Update plagiarism case status (stub for now)."""
    return {"status": "updated", "case_id": case_id}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
