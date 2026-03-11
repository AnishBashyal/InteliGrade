import React, { useState, useEffect } from "react";
import { useDropzone } from "react-dropzone";
import { toast } from "react-toastify";
import {
  Box,
  Typography,
  Button,
  Paper,
  Card,
  CardContent,
  Grid,
  Chip,
  LinearProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  IconButton,
  Alert,
  Divider,
  Tooltip,
} from "@mui/material";
import {
  CloudUpload as CloudUploadIcon,
  Delete as DeleteIcon,
  Edit as EditIcon,
  CheckCircle as CheckCircleIcon,
  Warning as WarningIcon,
  Image as ImageIcon,
  Description as DescriptionIcon,
} from "@mui/icons-material";
import { TailSpin } from "react-loader-spinner";
import { examService, gradingService, handleApiError } from "../services/api";

const UploadExam = () => {
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [processingFiles, setProcessingFiles] = useState(new Set());
  const [uploadProgress, setUploadProgress] = useState(0);
  const [backendConnected, setBackendConnected] = useState(null); // null = checking, true = connected, false = disconnected

  // Test backend connection and load exams on mount
  useEffect(() => {
    const testConnection = async () => {
      try {
        const result = await examService.testConnection();
        setBackendConnected(result.success);
        if (!result.success) {
          console.error("Backend connection test failed:", result.error);
          toast.error(
            "Cannot connect to backend server. Please ensure it is running on http://localhost:8000",
            { autoClose: 10000 }
          );
        }
      } catch (error) {
        console.error("Connection test error:", error);
        setBackendConnected(false);
        toast.error(
          "Cannot connect to backend server. Please ensure it is running on http://localhost:8000",
          { autoClose: 10000 }
        );
      }
    };

    const loadExams = async () => {
      try {
        const exams = await examService.getExams();
        setAvailableExams(exams);
        // If there's a current exam, try to match it
        if (currentExamId) {
          const currentExam = exams.find((e) => e.id === currentExamId);
          if (currentExam) {
            setSelectedExamForUpload(currentExam);
            loadExamQuestions(currentExam.id);
          }
        }
      } catch (error) {
        console.error("Error loading exams:", error);
      }
    };

    testConnection();
    loadExams();
  }, []);

  const loadExamQuestions = async (examId) => {
    try {
      const examQuestions = await examService.getExamQuestions(examId);
      if (examQuestions && examQuestions.length > 0) {
        setQuestions(
          examQuestions.map((q) => ({
            question_text: q.question_text || q.text || "",
            max_score: q.max_score || 10,
            question_number: q.question_number || q.id || 1,
          }))
        );
      }
    } catch (error) {
      console.error("Error loading exam questions:", error);
    }
  };
  const [examSettings, setExamSettings] = useState({
    examName: "",
    courseName: "",
    instructor: "",
    dueDate: "",
    gradingRubric: "standard",
    extractBoxes: false, // Enable box extraction for full-page scans
  });
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [currentExamId, setCurrentExamId] = useState(null);
  const [questions, setQuestions] = useState([
    { question_text: "", max_score: 10, question_number: 1 },
  ]);
  const [questionsOpen, setQuestionsOpen] = useState(false);
  const [availableExams, setAvailableExams] = useState([]);
  const [selectedExamForUpload, setSelectedExamForUpload] = useState(null);

  const onDrop = (acceptedFiles) => {
    const newFiles = acceptedFiles.map((file) => ({
      id: Date.now() + Math.random(),
      file,
      name: file.name,
      size: file.size,
      type: file.type,
      preview: URL.createObjectURL(file),
      status: "pending",
      studentName: "",
      plagiarismScore: null,
    }));
    setUploadedFiles((prev) => [...prev, ...newFiles]);
    toast.success(`${acceptedFiles.length} file(s) added successfully`);
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "image/*": [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"],
      "application/pdf": [".pdf"],
    },
    multiple: true,
  });

  const removeFile = (fileId) => {
    setUploadedFiles((prev) => prev.filter((file) => file.id !== fileId));
  };

  const editStudentName = (fileId, studentName) => {
    setUploadedFiles((prev) =>
      prev.map((file) => (file.id === fileId ? { ...file, studentName } : file))
    );
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return "0 Bytes";
    const k = 1024;
    const sizes = ["Bytes", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
  };

  const getFileIcon = (type) => {
    if (type.startsWith("image/")) {
      return <ImageIcon />;
    }
    return <DescriptionIcon />;
  };

  const startProcessing = async () => {
    if (uploadedFiles.length === 0) {
      toast.error("Please upload at least one file");
      return;
    }

    // Use selected exam if available, otherwise fall back to currentExamId
    const examIdToUse = selectedExamForUpload?.id || currentExamId;
    if (!examIdToUse) {
      toast.error("Please select an exam from the dropdown first");
      return;
    }

    setIsUploading(true);
    const filesToProcess = uploadedFiles.filter(
      (file) => file.status === "pending"
    );

    // Check if there are any files to process
    if (filesToProcess.length === 0) {
      toast.info(
        "All files have already been processed. Upload new files to process them."
      );
      setIsUploading(false);
      return;
    }

    try {
      // Upload files to backend
      const fileObjects = filesToProcess
        .filter((f) => f.file) // Only include files that still have the file object
        .map((f) => f.file);

      if (fileObjects.length === 0) {
        toast.error("No valid files to upload. Please upload new files.");
        setIsUploading(false);
        return;
      }

      setUploadProgress(25);

      // Check if box extraction should be enabled (for full-page scans)
      const extractBoxes =
        selectedExamForUpload?.extractBoxes ||
        examSettings.extractBoxes ||
        false;
      const submissions = await examService.uploadExam(
        fileObjects,
        examIdToUse,
        extractBoxes
      );

      setUploadProgress(50);

      // Update file statuses
      const updatedFiles = uploadedFiles.map((f, idx) => {
        const submission = submissions[idx];
        if (submission) {
          return {
            ...f,
            id: submission.id,
            status:
              submission.ocr_status === "completed"
                ? "completed"
                : "processing",
            studentName: submission.student_name,
          };
        }
        return f;
      });

      setUploadedFiles(updatedFiles);

      // Trigger grading for completed OCR files in the background (non-blocking)
      // Wait a bit to ensure OCR processing is fully complete
      const completedSubmissions = submissions.filter(
        (s) => s.ocr_status === "completed" && s.id
      );

      if (completedSubmissions.length > 0) {
        // Process grading in the background after a short delay
        // Use a longer delay to ensure OCR text is fully saved
        setTimeout(() => {
          completedSubmissions.forEach(async (submission) => {
            try {
              // Wait a bit more to ensure database is ready
              await new Promise((resolve) => setTimeout(resolve, 500));
              await gradingService.processGrading(submission.id);
              console.log(
                `✅ Grading completed for submission ${submission.id}`
              );
            } catch (error) {
              console.error(
                `❌ Grading error for submission ${submission.id}:`,
                error
              );
              // Silently fail - don't show error to user
              // Grading can be triggered manually later or will be retried
            }
          });
        }, 2000); // Wait 2 seconds before triggering grading
      }

      setUploadProgress(100);
      toast.success(
        'Files uploaded and processed successfully! View results in the "View Results" page.'
      );
    } catch (error) {
      const errorInfo = handleApiError(error);
      console.error("Upload error:", error);
      console.error("Error details:", errorInfo);
      console.error("Error response:", error.response);
      console.error("Error request:", error.request);

      // Show more specific error message
      let errorMessage = errorInfo.message || "Error uploading files";

      if (error.code === "ECONNABORTED") {
        errorMessage =
          "Request timeout. The file might be too large or the server is slow.";
      } else if (
        error.code === "ERR_NETWORK" ||
        error.message?.includes("Network Error")
      ) {
        errorMessage =
          "Network error. Please check:\n1. Backend server is running (http://localhost:8000)\n2. No firewall blocking the connection\n3. Check browser console for CORS errors";
      } else if (error.response?.data?.detail) {
        errorMessage = error.response.data.detail;
      } else if (error.response?.status === 404) {
        errorMessage = "Exam not found. Please configure exam settings again.";
      } else if (error.response?.status === 500) {
        errorMessage = "Server error. Please check backend logs.";
      } else if (error.response?.status === 413) {
        errorMessage = "File too large. Please upload smaller files.";
      }

      toast.error(errorMessage, { autoClose: 5000 });
    } finally {
      setIsUploading(false);
      setUploadProgress(0);
    }
  };

  const handleSettingsSave = async () => {
    try {
      // Create exam in backend
      const examData = {
        exam_name: examSettings.examName,
        course_name: examSettings.courseName,
        instructor: examSettings.instructor,
        due_date: examSettings.dueDate || null,
        grading_rubric: examSettings.gradingRubric,
      };

      console.log("Creating exam with data:", examData);
      const exam = await examService.createExam(examData);
      console.log("Exam created successfully:", exam);
      setCurrentExamId(exam.id);
      setSelectedExamForUpload(exam);

      // Save questions if any are provided
      if (
        questions.length > 0 &&
        questions.some((q) => q.question_text.trim())
      ) {
        try {
          for (const question of questions) {
            if (question.question_text.trim()) {
              await examService.createQuestion(exam.id, {
                question_text: question.question_text.trim(),
                max_score: question.max_score || 10,
                question_number:
                  question.question_number || questions.indexOf(question) + 1,
              });
            }
          }
          toast.success(
            `Exam settings saved with ${
              questions.filter((q) => q.question_text.trim()).length
            } question(s)`
          );
        } catch (questionError) {
          console.error("Error saving questions:", questionError);
          toast.warning("Exam created but some questions failed to save");
        }
      } else {
        toast.success("Exam settings saved");
      }

      // Reload exams list
      const exams = await examService.getExams();
      setAvailableExams(exams);

      setSettingsOpen(false);
    } catch (error) {
      console.error("Error creating exam:", error);
      const errorInfo = handleApiError(error);
      let errorMessage = errorInfo.message || "Failed to save exam settings";

      if (
        error.code === "ERR_NETWORK" ||
        error.message?.includes("Network Error")
      ) {
        errorMessage =
          "Cannot connect to backend. Please ensure the server is running on http://localhost:8000";
      }

      toast.error(errorMessage);
    }
  };

  const handleAddQuestion = () => {
    setQuestions([
      ...questions,
      {
        question_text: "",
        max_score: 10,
        question_number: questions.length + 1,
      },
    ]);
  };

  const handleRemoveQuestion = (index) => {
    const newQuestions = questions.filter((_, i) => i !== index);
    // Renumber questions
    newQuestions.forEach((q, i) => {
      q.question_number = i + 1;
    });
    setQuestions(newQuestions);
  };

  const handleQuestionChange = (index, field, value) => {
    const newQuestions = [...questions];
    newQuestions[index] = {
      ...newQuestions[index],
      [field]: field === "max_score" ? parseInt(value) || 10 : value,
    };
    setQuestions(newQuestions);
  };

  const getStatusColor = (status) => {
    switch (status) {
      case "completed":
        return "success";
      case "processing":
        return "info";
      case "error":
        return "error";
      default:
        return "default";
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case "completed":
        return <CheckCircleIcon />;
      case "processing":
        return <WarningIcon />;
      case "error":
        return <WarningIcon />;
      default:
        return null;
    }
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Upload Exam Papers
      </Typography>
      <Typography variant="subtitle1" color="text.secondary" sx={{ mb: 4 }}>
        Upload scanned or photographed exam papers for AI-powered grading
      </Typography>

      {/* Exam Selection */}
      <Card sx={{ mb: 4 }}>
        <CardContent>
          <Box
            sx={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              mb: 2,
            }}
          >
            <Typography variant="h6">Select Exam</Typography>
            <Button
              variant="outlined"
              startIcon={<EditIcon />}
              onClick={() => setSettingsOpen(true)}
            >
              Create New Exam
            </Button>
          </Box>

          <FormControl fullWidth sx={{ mb: 2 }}>
            <InputLabel>Select Exam for Upload</InputLabel>
            <Select
              value={selectedExamForUpload?.id || ""}
              onChange={(e) => {
                const exam = availableExams.find(
                  (ex) => ex.id === e.target.value
                );
                setSelectedExamForUpload(exam);
                setCurrentExamId(exam?.id || null);
                // Load questions for selected exam
                if (exam?.id) {
                  loadExamQuestions(exam.id);
                }
              }}
              label="Select Exam for Upload"
            >
              {availableExams.map((exam) => (
                <MenuItem key={exam.id} value={exam.id}>
                  {exam.name} - {exam.course}
                  {exam.questions &&
                    exam.questions.length > 0 &&
                    ` (${exam.questions.length} question${
                      exam.questions.length > 1 ? "s" : ""
                    })`}
                </MenuItem>
              ))}
            </Select>
          </FormControl>

          {selectedExamForUpload && (
            <Alert severity="success" sx={{ mt: 2 }}>
              <Typography variant="body2">
                <strong>Selected:</strong> {selectedExamForUpload.name} (
                {selectedExamForUpload.course})
              </Typography>
              {selectedExamForUpload.questions &&
                selectedExamForUpload.questions.length > 0 && (
                  <Typography variant="body2" sx={{ mt: 1 }}>
                    <strong>Questions:</strong>{" "}
                    {selectedExamForUpload.questions.length} configured
                  </Typography>
                )}
            </Alert>
          )}

          {!selectedExamForUpload && (
            <Alert severity="info">
              Select an exam from the dropdown above, or create a new exam.
              Questions will be automatically applied to uploaded submissions.
            </Alert>
          )}
        </CardContent>
      </Card>

      {/* Upload Area */}
      <Paper
        {...getRootProps()}
        sx={{
          p: 4,
          mb: 4,
          cursor: "pointer",
          border: isDragActive ? "2px dashed" : "2px dashed",
          borderColor: isDragActive ? "grey.400" : "grey.300",
          borderRadius: 2,
          backgroundColor: isDragActive ? "action.hover" : "background.paper",
          transition: "all 0.2s",
          "&:hover": {
            borderColor: "grey.400",
            backgroundColor: "action.hover",
          },
        }}
      >
        <input {...getInputProps()} />
        <Box sx={{ textAlign: "center" }}>
          <CloudUploadIcon sx={{ fontSize: 64, color: "grey.400", mb: 2 }} />
          <Typography variant="h6" gutterBottom>
            {isDragActive ? "Drop files here" : "Drag & drop exam papers here"}
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            or click to browse files
          </Typography>
          <Typography variant="caption" display="block">
            Supported formats: JPG, PNG, PDF (Max 10MB per file)
          </Typography>
        </Box>
      </Paper>

      {/* Upload Progress */}
      {(isUploading || processingFiles.size > 0) && (
        <Card sx={{ mb: 4 }}>
          <CardContent>
            <Typography marginLeft={`${uploadProgress}%`}>
              Processing Files...
            </Typography>
            <LinearProgress
              variant="determinate"
              value={uploadProgress}
              sx={{ height: 8, borderRadius: 4 }}
            />
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
              {isUploading
                ? "Uploading and processing files..."
                : "OCR and AI analysis in progress..."}
            </Typography>
          </CardContent>
        </Card>
      )}

      {/* File List */}
      {uploadedFiles.length > 0 && (
        <Card>
          <CardContent>
            <Box
              sx={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                mb: 2,
              }}
            >
              <Typography variant="h6">
                Uploaded Files ({uploadedFiles.length})
              </Typography>
              {uploadedFiles.some((f) => f.status === "completed") && (
                <Button
                  variant="text"
                  size="small"
                  onClick={() => (window.location.href = "/results")}
                  sx={{ textTransform: "none" }}
                >
                  View Processed Files →
                </Button>
              )}
            </Box>
            <List>
              {uploadedFiles.map((file, index) => (
                <React.Fragment key={file.id}>
                  <ListItem>
                    <Box sx={{ display: "flex", alignItems: "center", mr: 2 }}>
                      {getFileIcon(file.type)}
                    </Box>
                    <ListItemText
                      primary={
                        <Box
                          sx={{ display: "flex", alignItems: "center", gap: 1 }}
                        >
                          <Typography variant="body1">{file.name}</Typography>
                          <Chip
                            label={file.status}
                            color={getStatusColor(file.status)}
                            size="small"
                            icon={getStatusIcon(file.status)}
                          />
                        </Box>
                      }
                      secondary={
                        <Box>
                          <Typography variant="body2" color="text.secondary">
                            Size: {formatFileSize(file.size)}
                          </Typography>
                          {file.studentName && (
                            <Typography variant="body2" color="text.secondary">
                              Student: {file.studentName}
                            </Typography>
                          )}
                          {file.score && (
                            <Typography variant="body2" color="text.secondary">
                              Score: {file.score}%
                            </Typography>
                          )}
                          {file.plagiarismScore && (
                            <Typography variant="body2" color="text.secondary">
                              Plagiarism Score:{" "}
                              {(file.plagiarismScore * 100).toFixed(1)}%
                            </Typography>
                          )}
                        </Box>
                      }
                    />
                    <ListItemSecondaryAction>
                      <IconButton
                        edge="end"
                        onClick={() => removeFile(file.id)}
                        disabled={processingFiles.has(file.id)}
                      >
                        <DeleteIcon />
                      </IconButton>
                    </ListItemSecondaryAction>
                  </ListItem>
                  {index < uploadedFiles.length - 1 && <Divider />}
                </React.Fragment>
              ))}
            </List>
          </CardContent>
        </Card>
      )}

      {/* Action Buttons */}
      {uploadedFiles.length > 0 && (
        <Box sx={{ mt: 4, display: "flex", justifyContent: "space-between" }}>
          <Button
            variant="outlined"
            onClick={() => setUploadedFiles([])}
            disabled={isUploading}
          >
            Clear All
          </Button>
          <Tooltip
            title={
              !currentExamId
                ? "Please configure and save exam settings first"
                : ""
            }
            arrow
          >
            <span>
              <Button
                variant="contained"
                onClick={startProcessing}
                disabled={
                  isUploading || (!currentExamId && !selectedExamForUpload)
                }
                sx={{ ml: "auto" }}
              >
                {isUploading ? (
                  <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                    <TailSpin color="#fff" height={20} width={20} />
                    Processing...
                  </Box>
                ) : (
                  "Start Processing"
                )}
              </Button>
            </span>
          </Tooltip>
        </Box>
      )}

      {/* Exam Settings Dialog */}
      <Dialog
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Configure Exam Settings</DialogTitle>
        <DialogContent>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Exam Name"
                value={examSettings.examName}
                onChange={(e) =>
                  setExamSettings({ ...examSettings, examName: e.target.value })
                }
                required
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Course Name"
                value={examSettings.courseName}
                onChange={(e) =>
                  setExamSettings({
                    ...examSettings,
                    courseName: e.target.value,
                  })
                }
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Instructor Name"
                value={examSettings.instructor}
                onChange={(e) =>
                  setExamSettings({
                    ...examSettings,
                    instructor: e.target.value,
                  })
                }
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Due Date"
                type="date"
                value={examSettings.dueDate}
                onChange={(e) =>
                  setExamSettings({ ...examSettings, dueDate: e.target.value })
                }
                InputLabelProps={{ shrink: true }}
              />
            </Grid>
            <Grid item xs={12}>
              <FormControl fullWidth>
                <InputLabel>Grading Rubric</InputLabel>
                <Select
                  value={examSettings.gradingRubric}
                  onChange={(e) =>
                    setExamSettings({
                      ...examSettings,
                      gradingRubric: e.target.value,
                    })
                  }
                  label="Grading Rubric"
                >
                  <MenuItem value="standard">Standard (A-F)</MenuItem>
                  <MenuItem value="percentage">Percentage (0-100)</MenuItem>
                  <MenuItem value="passfail">Pass/Fail</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12}>
              <FormControl fullWidth>
                <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                  <input
                    type="checkbox"
                    checked={examSettings.extractBoxes}
                    onChange={(e) =>
                      setExamSettings({
                        ...examSettings,
                        extractBoxes: e.target.checked,
                      })
                    }
                  />
                  <Typography variant="body2">
                    Extract answer boxes from full-page scans
                  </Typography>
                </Box>
                <Typography
                  variant="caption"
                  color="text.secondary"
                  sx={{ mt: 0.5, ml: 4 }}
                >
                  Enable this if uploading full exam pages. The system will
                  automatically extract handwriting boxes and match them to
                  questions.
                </Typography>
              </FormControl>
            </Grid>
            <Grid item xs={12}>
              <Divider sx={{ my: 2 }} />
              <Box
                sx={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  mb: 2,
                }}
              >
                <Typography variant="h6">Exam Questions</Typography>
                <Button
                  size="small"
                  onClick={handleAddQuestion}
                  variant="outlined"
                >
                  Add Question
                </Button>
              </Box>
              {questions.map((question, index) => (
                <Box
                  key={index}
                  sx={{
                    mb: 2,
                    p: 2,
                    border: "1px solid",
                    borderColor: "divider",
                    borderRadius: 1,
                  }}
                >
                  <Box
                    sx={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      mb: 1,
                    }}
                  >
                    <Typography variant="subtitle2">
                      Question {question.question_number}
                    </Typography>
                    {questions.length > 1 && (
                      <IconButton
                        size="small"
                        onClick={() => handleRemoveQuestion(index)}
                        color="error"
                      >
                        <DeleteIcon fontSize="small" />
                      </IconButton>
                    )}
                  </Box>
                  <TextField
                    fullWidth
                    label="Question Text"
                    value={question.question_text}
                    onChange={(e) =>
                      handleQuestionChange(
                        index,
                        "question_text",
                        e.target.value
                      )
                    }
                    multiline
                    rows={2}
                    sx={{ mb: 1 }}
                    placeholder="Enter the question text..."
                  />
                  <TextField
                    label="Max Score"
                    type="number"
                    value={question.max_score}
                    onChange={(e) =>
                      handleQuestionChange(index, "max_score", e.target.value)
                    }
                    inputProps={{ min: 1, max: 100 }}
                    sx={{ width: 150 }}
                  />
                </Box>
              ))}
              {questions.length === 0 && (
                <Alert severity="info">
                  No questions added. The system will use a default question
                  when grading.
                </Alert>
              )}
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSettingsOpen(false)}>Cancel</Button>
          <Button onClick={handleSettingsSave} variant="contained">
            Save
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default UploadExam;
