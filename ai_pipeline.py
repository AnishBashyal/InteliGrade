import os
import torch
import re
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
from PIL import Image
from gradio_client import Client
from typing import Optional, Dict, Union
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIPipeline:
    """
    Full AI pipeline for grading student submissions:
    1. OCR: Extract text from student answer image using TrOCR
    2. LLM Grading: Call LLM model via Gradio to grade the answer
    3. Parsing: Extract feedback and score from LLM output
    """
    
    def __init__(
        self,
        ocr_model_dir: str = "trocr-finetuned-model",
        gradio_url: Optional[str] = None,
        gradio_api_name: Optional[str] = None
    ):
        """
        Initialize the AI pipeline.
        
        Args:
            ocr_model_dir: Path to the fine-tuned TrOCR model directory
            gradio_url: URL of the Gradio-hosted LLM model (e.g., "https://xxx.gradio.live")
            gradio_api_name: Name of the Gradio API function to call (default: None, will use first function)
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.ocr_model_dir = ocr_model_dir
        self.gradio_url = gradio_url
        self.gradio_api_name = gradio_api_name
        
        # Initialize OCR model
        self._load_ocr_model()
        
        # Initialize Gradio client (lazy loading when first used)
        self.gradio_client = None
        
    def _load_ocr_model(self):
        """Load the TrOCR model and processor for OCR."""
        try:
            logger.info(f"Loading OCR model from {self.ocr_model_dir}")
            self.ocr_processor = TrOCRProcessor.from_pretrained(self.ocr_model_dir)
            self.ocr_model = VisionEncoderDecoderModel.from_pretrained(self.ocr_model_dir)
            self.ocr_model.to(self.device)
            self.ocr_model.eval()
            logger.info("OCR model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading OCR model: {e}")
            raise
    
    def _get_gradio_client(self):
        """Get or create Gradio client."""
        if self.gradio_client is None:
            if self.gradio_url is None:
                raise ValueError("Gradio URL not provided. Please set gradio_url when initializing the pipeline.")
            try:
                logger.info(f"Connecting to Gradio server at {self.gradio_url}")
                self.gradio_client = Client(self.gradio_url)
                logger.info("Gradio client connected successfully")
            except Exception as e:
                logger.error(f"Error connecting to Gradio server: {e}")
                raise
        return self.gradio_client
    
    def run_ocr(self, image_path: str) -> str:
        """
        Run OCR on an image to extract text.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Extracted text string
        """
        try:
            image = Image.open(image_path).convert("RGB")
            
            # Process image and generate text
            pixel_values = self.ocr_processor(images=image, return_tensors="pt").pixel_values.to(self.device)
            
            with torch.no_grad():
                generated_ids = self.ocr_model.generate(pixel_values)
            
            # Decode the generated IDs into text
            transcribed_text = self.ocr_processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
            
            logger.info(f"OCR transcription: {transcribed_text}")
            return transcribed_text
            
        except Exception as e:
            logger.error(f"Error during OCR: {e}")
            raise
    
    def call_llm_grader(self, question: str, student_answer: str) -> str:
        """
        Call the LLM grader via Gradio.
        
        Args:
            question: The test question
            student_answer: The transcribed student answer from OCR
            
        Returns:
            LLM response string
        """
        try:
            client = self._get_gradio_client()
            
            # Prepare the prompt/input for the LLM
            # Adjust this based on your Gradio interface structure
            # Common patterns: (question, answer) or a single formatted string
            if self.gradio_api_name:
                # If specific API name is provided, use it
                result = client.predict(
                    question,
                    student_answer,
                    api_name=self.gradio_api_name
                )
            else:
                # Try to infer the API function - usually the first one
                # You may need to adjust this based on your Gradio interface
                result = client.predict(
                    question,
                    student_answer
                )
            
            logger.info(f"LLM grader response received")
            return result
            
        except Exception as e:
            logger.error(f"Error calling LLM grader: {e}")
            raise
    
    def parse_llm_output(self, llm_output: str) -> Dict[str, Union[str, int]]:
        """
        Parse LLM output to extract feedback and score.
        
        This function attempts to extract structured information from the LLM response.
        Adjust the parsing logic based on your LLM's output format.
        
        Args:
            llm_output: Raw output from LLM
            
        Returns:
            Dictionary with 'feedback' and 'score' keys
        """
        feedback = ""
        score = None
        
        # Try to extract score (look for patterns like "Score: 7", "7/10", etc.)
        score_patterns = [
            r'score[:\s]+(\d+)',
            r'(\d+)/10',
            r'(\d+)/100',
            r'grade[:\s]+(\d+)',
            r'rating[:\s]+(\d+)',
        ]
        
        for pattern in score_patterns:
            match = re.search(pattern, llm_output.lower())
            if match:
                try:
                    score = int(match.group(1))
                    break
                except ValueError:
                    continue
        
        # If no score found, try to find any number that might be a score
        if score is None:
            numbers = re.findall(r'\b(\d+)\b', llm_output)
            if numbers:
                # Take the first number that's in a reasonable range (0-100)
                for num_str in numbers:
                    num = int(num_str)
                    if 0 <= num <= 100:
                        score = num
                        break
        
        # Default score if still not found
        if score is None:
            score = 0
            logger.warning("Could not extract score from LLM output, defaulting to 0")
        
        # Extract feedback - everything except the score-related parts
        # This is a simple approach; you may need to adjust based on your LLM's format
        feedback = llm_output.strip()
        
        # Remove score-related text if it's at the beginning/end
        feedback = re.sub(r'^(score|grade|rating)[:\s]+\d+[^\n]*\n?', '', feedback, flags=re.IGNORECASE)
        feedback = re.sub(r'\n?(score|grade|rating)[:\s]+\d+[^\n]*$', '', feedback, flags=re.IGNORECASE)
        feedback = feedback.strip()
        
        # If feedback is empty, use the full output
        if not feedback:
            feedback = llm_output.strip()
        
        return {
            "feedback": feedback,
            "score": score
        }
    
    def run_pipeline(self, image_path: Optional[str], question: str, transcribed_text: Optional[str] = None) -> Dict[str, Union[str, int]]:
        """
        Run the complete pipeline: OCR -> LLM Grading -> Parsing.
        
        Args:
            image_path: Path to the student answer image
            question: The test question
            
        Returns:
            Dictionary with 'transcribed_text', 'feedback', and 'score'
        """
        logger.info(f"Starting pipeline for image: {image_path}")
        logger.info(f"Question: {question}")
        
        # Step 1: OCR (skip if transcribed_text provided)
        if transcribed_text is None:
            if image_path is None:
                raise ValueError("Either image_path or transcribed_text must be provided")
            logger.info("Running OCR transcription...")
            transcribed_text = self.run_ocr(image_path)
        else:
            logger.info("Using pre-transcribed text, skipping OCR")
        
        # Step 2: LLM Grading
        logger.info("Running LLM grader...")
        llm_output = self.call_llm_grader(question, transcribed_text)
        
        # Step 3: Parsing
        logger.info("Parsing LLM output...")
        parsed_result = self.parse_llm_output(llm_output)
        
        # Combine results
        result = {
            "transcribed_text": transcribed_text,
            "feedback": parsed_result["feedback"],
            "score": parsed_result["score"]
        }
        
        logger.info(f"Pipeline completed. Score: {result['score']}")
        return result


def run_pipeline(image_name: str, question: str, **kwargs) -> dict:
    """
    Convenience function that matches the interface of test_ai_pipeline.py
    
    Args:
        image_name: Name or path to the image file
        question: The test question
        **kwargs: Additional arguments (ocr_model_dir, gradio_url, gradio_api_name)
        
    Returns:
        Dictionary with 'transcribed_text', 'feedback', and 'score'
    """
    # Initialize pipeline with provided kwargs
    pipeline = AIPipeline(
        ocr_model_dir=kwargs.get("ocr_model_dir", "trocr-finetuned-model"),
        gradio_url=kwargs.get("gradio_url"),
        gradio_api_name=kwargs.get("gradio_api_name")
    )
    
    # Run pipeline
    return pipeline.run_pipeline(image_name, question)


if __name__ == '__main__':
    # Example usage
    import sys
    
    # You need to provide the Gradio URL
    gradio_url = "https://bcf03bc71bc33f7c10.gradio.live"
    
    if gradio_url is None:
        print("Error: Please set GRADIO_URL environment variable or pass it as a parameter")
        print("Example: export GRADIO_URL='https://your-model.gradio.live'")
        sys.exit(1)
    
    # Test the pipeline
    test_image = "sample_student_submission_0.jpg"
    test_question = "What is Opearting System?"
    
    result = run_pipeline(
        test_image,
        test_question,
        gradio_url=gradio_url
    )
    
    import json
    print("\n--- PIPELINE RESULT ---")
    print(json.dumps(result, indent=2))

