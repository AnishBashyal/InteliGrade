import axios from "axios";

// Base API configuration
const API_BASE_URL = process.env.REACT_APP_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000, // Increased timeout for file uploads
  // Don't set Content-Type here - let axios set it automatically based on data type
});

// Request interceptor for authentication if needed
api.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = localStorage.getItem("authToken");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    // For FormData, don't set Content-Type - let browser set it with boundary
    if (config.data instanceof FormData) {
      delete config.headers["Content-Type"];
    } else if (!config.headers["Content-Type"]) {
      // Only set Content-Type for non-FormData requests
      config.headers["Content-Type"] = "application/json";
    }

    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized access
      localStorage.removeItem("authToken");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

// API service functions
export const examService = {
  // Upload exam papers
  uploadExam: async (files, examId, extractBoxes = false) => {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append("files", file);
    });
    formData.append("exam_id", examId);
    formData.append("extract_boxes", extractBoxes.toString());

    // Don't set Content-Type header - axios will set it automatically with boundary for FormData
    const response = await api.post("/api/exams/upload", formData, {
      headers: {
        // Let axios set Content-Type automatically for FormData
      },
      onUploadProgress: (progressEvent) => {
        const percentCompleted = Math.round(
          (progressEvent.loaded * 100) / progressEvent.total
        );
        // Can emit this to React components via events
        return percentCompleted;
      },
    });
    return response.data;
  },

  // Create exam
  createExam: async (examData) => {
    try {
      const response = await api.post("/api/exams/", examData);
      return response.data;
    } catch (error) {
      console.error("createExam API error:", error);
      console.error("Request config:", error.config);
      throw error;
    }
  },

  // Get exam processing status
  getProcessingStatus: async (examId) => {
    const response = await api.get(`/api/exams/${examId}/status`);
    return response.data;
  },

  // Get exam results
  getExamResults: async (examId) => {
    const response = await api.get(`/api/exams/${examId}/results`);
    return response.data;
  },

  // Get all exams for a course/instructor
  getExams: async (params = {}) => {
    const response = await api.get("/api/exams", { params });
    return response.data;
  },

  // Get submissions for a specific exam
  getExamSubmissions: async (examId) => {
    const response = await api.get(`/api/exams/${examId}/submissions`);
    return response.data;
  },

  // Test backend connection
  testConnection: async () => {
    try {
      const response = await api.get("/api/health");
      return { success: true, data: response.data };
    } catch (error) {
      return { success: false, error };
    }
  },

  // Delete an exam
  deleteExam: async (examId) => {
    const response = await api.delete(`/api/exams/${examId}`);
    return response.data;
  },

  // Question management
  createQuestion: async (examId, questionData) => {
    const response = await api.post(
      `/api/exams/${examId}/questions/`,
      questionData
    );
    return response.data;
  },

  getExamQuestions: async (examId) => {
    const response = await api.get(`/api/exams/${examId}/questions/`);
    return response.data;
  },

  updateQuestion: async (examId, questionId, questionData) => {
    const response = await api.put(
      `/api/exams/${examId}/questions/${questionId}`,
      questionData
    );
    return response.data;
  },

  deleteQuestion: async (examId, questionId) => {
    const response = await api.delete(
      `/api/exams/${examId}/questions/${questionId}`
    );
    return response.data;
  },
};

export const gradingService = {
  // Process grading for a submission
  processGrading: async (submissionId) => {
    const response = await api.post(`/api/grading/process/${submissionId}`);
    return response.data;
  },

  // Get grading results
  getGradingResults: async (params = {}) => {
    const response = await api.get("/api/grading/results", { params });
    return response.data;
  },

  // Override a grade
  overrideGrade: async (submissionId, questionId, newScore, reason) => {
    const response = await api.post(`/api/grading/${submissionId}/override`, {
      question_id: questionId,
      new_score: newScore,
      reason: reason,
    });
    return response.data;
  },

  // Get grade statistics
  getGradeStatistics: async (examId) => {
    const response = await api.get(`/api/grading/exams/${examId}/statistics`);
    return response.data;
  },

  // Export results
  exportResults: async (examId, format = "csv") => {
    const response = await api.get(`/api/grading/exams/${examId}/export`, {
      params: { format },
      responseType: "blob",
    });
    return response.data;
  },
};

export const plagiarismService = {
  // Run plagiarism analysis
  runAnalysis: async (examId) => {
    const response = await api.post(`/api/plagiarism/analyze/${examId}`);
    return response.data;
  },

  // Get plagiarism results
  getPlagiarismResults: async (params = {}) => {
    const response = await api.get("/api/plagiarism/results", { params });
    return response.data;
  },

  // Get plagiarism visualization data
  getVisualization: async (examId) => {
    const response = await api.get(`/api/plagiarism/visualization/${examId}`);
    return response.data;
  },

  // Update plagiarism case status
  updateCaseStatus: async (caseId, status) => {
    const response = await api.put(`/api/plagiarism/cases/${caseId}`, {
      status: status,
    });
    return response.data;
  },

  // Get plagiarism statistics
  getPlagiarismStatistics: async () => {
    const response = await api.get("/api/plagiarism/statistics");
    return response.data;
  },
};

export const ocrService = {
  // Extract text from image
  extractText: async (imageData) => {
    const response = await api.post("/api/ocr/extract", {
      image: imageData,
    });
    return response.data;
  },

  // Batch process multiple images
  batchExtract: async (images) => {
    const response = await api.post("/api/ocr/batch-extract", {
      images,
    });
    return response.data;
  },
};

export const aiService = {
  // Generate embeddings
  generateEmbeddings: async (texts) => {
    const response = await api.post("/api/ai/embeddings", {
      texts,
    });
    return response.data;
  },

  // Compare similarity
  compareSimilarity: async (text1, text2) => {
    const response = await api.post("/api/ai/similarity", {
      text1,
      text2,
    });
    return response.data;
  },

  // Grade submission
  gradeSubmission: async (studentAnswer, rubric) => {
    const response = await api.post("/api/ai/grade", {
      studentAnswer,
      rubric,
    });
    return response.data;
  },
};

// Utility functions
export const downloadFile = (data, filename, type = "application/json") => {
  const blob = new Blob([data], { type });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(url);
};

export const handleApiError = (error) => {
  if (error.response) {
    // Server responded with error status
    const message = error.response.data?.message || "Server error occurred";
    return { success: false, message, status: error.response.status };
  } else if (error.request) {
    // Request was made but no response received
    return {
      success: false,
      message: "Network error - please check your connection",
      status: 0,
    };
  } else {
    // Something else happened
    return {
      success: false,
      message: "An unexpected error occurred",
      status: 0,
    };
  }
};

// Export default API instance for custom requests
export default api;
