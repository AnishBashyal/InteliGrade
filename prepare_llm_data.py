import pandas as pd
from sklearn.model_selection import train_test_split
import json
import os 

def create_and_save_dataset(input_csv_path, train_output_path, val_output_path):
    try:
        if not os.path.exists(input_csv_path):
             raise FileNotFoundError(f"Input CSV not found at '{input_csv_path}'")
             
        df = pd.read_csv(input_csv_path)

        formatted_data = []
        required_columns = ['question', 'student_answer', 'instructor_feedback', 'assigned_score']
        if not all(col in df.columns for col in required_columns):
            raise ValueError(f"CSV must contain the following columns: {required_columns}")

        for _, row in df.iterrows():
            question = str(row['question'])
            student_answer = str(row['student_answer'])
            instructor_feedback = str(row['instructor_feedback'])
            assigned_score = str(row['assigned_score'])

            # --- CRITICAL EOS FIX ---
            # Append the Phi-3 stop token (<|end|>) and a newline (\n) 
            # to signal the end of the desired output.
            prompt = (
                "### INSTRUCTION:\n"
                "You are an AI grading assistant. Grade the following student's answer for the given question. "
                "Provide constructive feedback and an integer score from 1 to 10.\n\n"
                "### QUESTION:\n"
                f"{question}\n\n"
                "### STUDENT'S ANSWER:\n"
                f"{student_answer}\n\n"
                "### ASSISTANT'S RESPONSE:\n"
                f"Feedback: {instructor_feedback}\n"
                f"Score: {assigned_score}<|end|>\n"
            )
            formatted_data.append({'text': prompt})

        # Split the data
        train_data, val_data = train_test_split(formatted_data, test_size=0.1, random_state=42)

        # Save the formatted data to JSONL files
        with open(train_output_path, 'w', encoding='utf-8') as f:
            for item in train_data:
                f.write(json.dumps(item) + '\n')
        
        with open(val_output_path, 'w', encoding='utf-8') as f:
            for item in val_data:
                f.write(json.dumps(item) + '\n')

        print(f"LLM data preparation complete.")
        print(f"Training Samples: {len(train_data)}, Validation Samples: {len(val_data)}")

    except FileNotFoundError as e:
        print(f"Error: {e}")
    except ValueError as e:
        print(f"Error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == '__main__':
    input_csv = 'llm_training_data.csv'
    train_output_jsonl = 'llm_train_dataset.jsonl'
    validation_output_jsonl = 'llm_validation_dataset.jsonl'
    
    create_and_save_dataset(input_csv, train_output_jsonl, validation_output_jsonl)
