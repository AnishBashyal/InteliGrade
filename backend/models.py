from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

class Exam(Base):
    __tablename__ = "exams"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    course = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    submissions = relationship("Submission", back_populates="exam")

class Submission(Base):
    __tablename__ = "submissions"
    id = Column(Integer, primary_key=True)
    student_name = Column(String)
    exam_id = Column(Integer, ForeignKey("exams.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    exam = relationship("Exam", back_populates="submissions")