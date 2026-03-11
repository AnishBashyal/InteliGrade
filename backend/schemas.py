from pydantic import BaseModel
from datetime import datetime
from typing import List

class SubmissionBase(BaseModel):
    student_name: str

class SubmissionCreate(SubmissionBase):
    pass

class Submission(SubmissionBase):
    id: int
    exam_id: int
    created_at: datetime
    class Config:
        orm_mode = True

class ExamBase(BaseModel):
    name: str
    course: str

class ExamCreate(ExamBase):
    pass

class Exam(ExamBase):
    id: int
    created_at: datetime
    submissions: List[Submission] = []
    class Config:
        orm_mode = True