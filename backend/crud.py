from sqlalchemy.orm import Session
import models, schemas

def create_exam(db: Session, exam: schemas.ExamCreate):
    db_exam = models.Exam(name=exam.name, course=exam.course)
    db.add(db_exam)
    db.commit()
    db.refresh(db_exam)
    return db_exam

def get_exams(db: Session):
    return db.query(models.Exam).all()