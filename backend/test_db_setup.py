from sqlalchemy.orm import Session
import crud, models, schemas
from database import SessionLocal, engine

def setup_and_test_postgres():
    print("--- Setting up PostgreSQL Database ---")
    
    models.Base.metadata.create_all(bind=engine)
    print("Tables created successfully (if they didn't exist).")

    db: Session = SessionLocal()

    try:
        print("\n--- Testing CRUD functions ---")

        print("1. Creating a new exam...")
        exam_to_create = schemas.ExamCreate(name="CS 310 Midterm", course="Junior Seminar")
        new_exam = crud.create_exam(db=db, exam=exam_to_create)
        print(f"--> Success: Created exam with ID={new_exam.id}")

        print("\n2. Fetching all exams...")
        all_exams = crud.get_exams(db=db)
        print(f"--> Success: Found {len(all_exams)} exams in the database.")
        for ex in all_exams:
            print(f"    - ID: {ex.id}, Name: {ex.name}")

    finally:
        db.close()

if __name__ == "__main__":
    setup_and_test_postgres()