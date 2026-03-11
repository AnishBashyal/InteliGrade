"""
FastAPI server to expose the AI pipeline as a REST API.
Simple endpoint: receives image + question, runs pipeline, returns results.
"""
import os
import tempfile
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
import logging
from ai_pipeline import AIPipeline

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AI Grading Pipeline API",
    description="API for grading student submissions using OCR and LLM",
    version="1.0.0"
)

# Add CORS middleware to allow frontend/backend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize pipeline (lazy loading)
pipeline: Optional[AIPipeline] = None


def get_pipeline() -> AIPipeline:
    """Get or initialize the pipeline."""
    global pipeline
    if pipeline is None:
        gradio_url = os.getenv("GRADIO_URL", "https://05b4da1b403d3cd718.gradio.live")
        
        pipeline = AIPipeline(
            ocr_model_dir=os.getenv("OCR_MODEL_DIR", "trocr-finetuned-model"),
            gradio_url=gradio_url,
            gradio_api_name=os.getenv("GRADIO_API_NAME", None)
        )
        logger.info("Pipeline initialized")
    
    return pipeline


@app.post("/grade")
async def grade_submission(
    question: str = Form(..., description="The test question"),
    image: Optional[UploadFile] = File(None, description="Student answer image file"),
    transcribed_text: Optional[str] = Form(None, description="Pre-transcribed text (skips OCR if provided)")
):
    """
    Grade a student submission.
    
    Backend should send:
    - Content-Type: multipart/form-data
    - question: The test question (form field)
    - image: Student answer image file (file upload) - required if transcribed_text not provided
    - transcribed_text: Optional pre-transcribed text (skips OCR if provided)
    
    Returns JSON with:
    - transcribed_text: Text extracted from image via OCR or provided text
    - feedback: Feedback from LLM grader
    - score: Numerical score (0-10)
    """
    tmp_path = None
    try:
        if transcribed_text:
            pipeline_instance = get_pipeline()
            result = pipeline_instance.run_pipeline(None, question, transcribed_text=transcribed_text)
            
            return {
                "transcribed_text": result["transcribed_text"],
                "feedback": result["feedback"],
                "score": result["score"]
            }
        
        if not image:
            raise HTTPException(status_code=400, detail="Either image or transcribed_text must be provided")
        
        # Save uploaded file temporarily
        file_ext = os.path.splitext(image.filename)[1] if image.filename else ".png"
        if not file_ext:
            file_ext = ".png"
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            tmp_path = tmp_file.name
            content = await image.read()
            tmp_file.write(content)
        
        # Get pipeline and run
        pipeline_instance = get_pipeline()
        result = pipeline_instance.run_pipeline(tmp_path, question)
        
        # Return only the three required fields
        return {
            "transcribed_text": result["transcribed_text"],
            "feedback": result["feedback"],
            "score": result["score"]
        }
        
    except Exception as e:
        logger.error(f"Error processing request: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing submission: {str(e)}"
        )
    finally:
        # Clean up temporary file
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception as e:
                logger.warning(f"Failed to delete temp file {tmp_path}: {e}")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        _ = get_pipeline()
        return {"status": "healthy"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}


if __name__ == "__main__":
    import uvicorn
    
    # Get configuration from environment variables
    # Run on port 8001 to avoid conflict with main backend (8000)
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8001"))
    
    logger.info(f"Starting AI Pipeline API server on {host}:{port}")
    logger.info(f"Backend should connect to: http://{host}:{port}")
    
    uvicorn.run(app, host=host, port=port)

