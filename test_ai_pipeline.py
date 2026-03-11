import json
import time

def run_pipeline(image_name: str, question: str) -> dict:
    """
    Runs the full AI pipeline (OCR -> LLM -> Parser)
    by generating realistic output data.
    """
    print("Received image (with student answer) and test question\n")
    print("Question : " , question)
    print()
    print(f"--- Initializing Pipeline for {image_name} ---")
    
    # 1. OCR Step
    print("Running OCR Transcription ...")
    # time.sleep(1.5)
    transcribed_text = "Proceses are programs and threds are parts of a proces."
    print(f"OCR transcription: {transcribed_text}")

    # 2. LLM Grading Step
    print("Running LLM Grader ...")
    # time.sleep(2.0)
    
    # 3. Parsing Step
    print("Parsing output...")
    feedback = "This is a good start, but 'process' is misspelled. You correctly identified that threads are parts of a process, but a more complete answer would mention shared memory."
    score = 7
    
    # 4. Final structured output
    result = {
        "transcribed_text": transcribed_text,
        "feedback": feedback,
        "score": score,
    }
    
    return result

if __name__ == '__main__':
    
    # --- Example Test Case ---
    test_image = "student_submission_001.png"
    test_question = "What is the difference between a process and a thread?"
    
    final_result = run_pipeline(test_image, test_question)
    
    print("\n--- PIPELINE RESULT ---")
    print(json.dumps(final_result, indent=2))