// Application constants

export const API_ENDPOINTS = {
  UPLOAD_EXAM: '/api/exams/upload',
  GET_EXAMS: '/api/exams',
  GET_RESULTS: '/api/grading/results',
  OVERRIDE_GRADE: '/api/grading/{id}/override',
  PLAGARISM_ANALYZE: '/api/plagiarism/analyze/{examId}',
  PLAGIARISM_RESULTS: '/api/plagiarism/results',
  OCR_EXTRACT: '/api/ocr/extract',
  AI_GRADE: '/api/ai/grade',
  AI_SIMILARITY: '/api/ai/similarity',
};

export const SUPPORTED_FILE_TYPES = {
  IMAGES: ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/bmp', 'image/webp'],
  PDFS: ['application/pdf'],
  ALL: ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/bmp', 'image/webp', 'application/pdf'],
};

export const FILE_SIZE_LIMITS = {
  MAX_FILE_SIZE: 10 * 1024 * 1024, // 10MB
  MAX_BATCH_SIZE: 50 * 1024 * 1024, // 50MB total
};

export const GRADE_SCALES = {
  STANDARD: {
    A: { min: 90, max: 100, color: 'success' },
    B: { min: 80, max: 89, color: 'primary' },
    C: { min: 70, max: 79, color: 'warning' },
    D: { min: 60, max: 69, color: 'warning' },
    F: { min: 0, max: 59, color: 'error' },
  },
  PERCENTAGE: {
    HIGH: { min: 80, max: 100, color: 'success' },
    MEDIUM: { min: 60, max: 79, color: 'warning' },
    LOW: { min: 0, max: 59, color: 'error' },
  },
  PASSFAIL: {
    PASS: { min: 70, max: 100, color: 'success' },
    FAIL: { min: 0, max: 69, color: 'error' },
  },
};

export const PLAGIARISM_THRESHOLDS = {
  HIGH: 0.8, // 80% or higher similarity
  MEDIUM: 0.5, // 50-79% similarity
  LOW: 0.3, // 30-49% similarity
};

export const AI_CONFIDENCE_LEVELS = {
  HIGH: 0.9, // 90% or higher confidence
  MEDIUM: 0.7, // 70-89% confidence
  LOW: 0.5, // Below 70% confidence
};

export const STATUS_LABELS = {
  EXAM: {
    UPLOADING: 'Uploading',
    PROCESSING: 'Processing',
    COMPLETED: 'Completed',
    FAILED: 'Failed',
  },
  GRADING: {
    PENDING: 'Pending',
    GRADED: 'Graded',
    OVERRIDDEN: 'Overridden',
    NEEDS_REVIEW: 'Needs Review',
  },
  PLAGIARISM: {
    PENDING: 'Pending',
    CONFIRMED: 'Confirmed',
    DISMISSED: 'Dismissed',
  },
};

export const ERROR_MESSAGES = {
  NETWORK_ERROR: 'Network error. Please check your connection and try again.',
  UPLOAD_ERROR: 'Failed to upload files. Please try again.',
  PROCESSING_ERROR: 'Error processing files. Please contact support.',
  FILE_SIZE_ERROR: 'File size exceeds the 10MB limit.',
  FILE_TYPE_ERROR: 'Unsupported file type. Please use JPG, PNG, or PDF files.',
  AUTH_ERROR: 'Authentication required. Please log in again.',
  SERVER_ERROR: 'Server error occurred. Please try again later.',
};

export const SUCCESS_MESSAGES = {
  UPLOAD_SUCCESS: 'Files uploaded successfully!',
  PROCESSING_COMPLETE: 'Processing completed successfully!',
  GRADE_SAVED: 'Grade saved successfully!',
  ANALYSIS_COMPLETE: 'Analysis completed successfully!',
};

export const ROUTES = {
  DASHBOARD: '/',
  UPLOAD: '/upload',
  RESULTS: '/results',
  PLAGIARISM: '/plagiarism',
};

export const DEFAULT_EXAM_SETTINGS = {
  examName: '',
  courseName: '',
  instructor: '',
  dueDate: '',
  gradingRubric: 'standard',
  answerKey: '',
  plagiarismThreshold: PLAGIARISM_THRESHOLDS.MEDIUM,
};
