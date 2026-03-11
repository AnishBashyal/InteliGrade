import React, { useState, useEffect } from "react";
import {
  gradingService,
  plagiarismService,
  handleApiError,
} from "../services/api";
import { toast } from "react-toastify";
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  IconButton,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
  Slider,
  List,
  ListItem,
  ListItemText,
  Divider,
  Badge,
  LinearProgress,
} from "@mui/material";
import {
  Visibility as VisibilityIcon,
  Edit as EditIcon,
  Download as DownloadIcon,
  Check as CheckIcon,
  Close as CloseIcon,
  Grade as GradeIcon,
  Warning as WarningIcon,
  Security as SecurityIcon,
  Timeline as TimelineIcon,
  Image as ImageIcon,
} from "@mui/icons-material";

const ViewResults = () => {
  const [results, setResults] = useState([]);
  const [selectedExam, setSelectedExam] = useState(null);
  const [viewDialogOpen, setViewDialogOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [editingScore, setEditingScore] = useState(null);
  const [examFilter, setExamFilter] = useState("all");
  const [gradeOverride, setGradeOverride] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [visualizationData, setVisualizationData] = useState(null);
  const [showVisualization, setShowVisualization] = useState(false);
  const [imageDialogOpen, setImageDialogOpen] = useState(false);
  const [viewingImageUrl, setViewingImageUrl] = useState(null);
  const [viewingImageTitle, setViewingImageTitle] = useState("");

  useEffect(() => {
    fetchResults();
  }, []);

  const fetchResults = async () => {
    setIsLoading(true);
    try {
      console.log("Fetching grading results...");
      const data = await gradingService.getGradingResults();
      console.log("Received grading results:", data);

      // Transform backend data to match frontend format
      const transformedData = (data || []).map((result) => ({
        id: result.submission_id,
        examId: result.exam_id, // Add exam_id for visualization
        examName: result.exam_name || "Unknown Exam",
        studentName: result.student_name || "Unknown Student",
        studentId: result.student_id || "",
        originalScore: result.overall_score || 0,
        currentScore: result.overall_score || 0,
        finalGrade: result.final_grade || "N/A",
        submissionDate: result.uploaded_at || new Date().toISOString(),
        gradingStatus: result.grading_status || "completed",
        questions: result.questions || [],
        plagiarismscore: result.plagiarism_score || 0.0,
        plagiarismDetected: result.plagiarism_detected || false,
        plagiarismDetails: result.plagiarism_details || null,
        needsReview:
          result.grading_status === "needs_review" ||
          result.plagiarism_detected ||
          false,
      }));
      console.log("Transformed data:", transformedData);
      setResults(transformedData);
    } catch (error) {
      console.error("Error fetching results:", error);
      const errorInfo = handleApiError(error);
      let errorMessage = errorInfo.message || "Failed to fetch results";

      if (
        error.code === "ERR_NETWORK" ||
        error.message?.includes("Network Error")
      ) {
        errorMessage =
          "Cannot connect to backend. Please ensure the server is running on http://localhost:8000";
      } else if (error.response?.status === 500) {
        errorMessage = "Server error. Please check backend logs.";
      }

      toast.error(errorMessage);
      // Fallback to empty array on error
      setResults([]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleViewDetails = (exam) => {
    setSelectedExam(exam);
    setViewDialogOpen(true);
  };

  const handleEditGrade = (exam) => {
    setSelectedExam(exam);
    setGradeOverride(exam.currentScore);
    setEditingScore(exam);
    setEditDialogOpen(true);
  };

  const handleSaveOverride = async () => {
    if (selectedExam && gradeOverride !== null) {
      try {
        await gradingService.overrideGrade(
          selectedExam.id,
          null, // question_id - null for overall grade override
          gradeOverride,
          "Instructor override"
        );

        // Refresh results
        await fetchResults();

        setEditDialogOpen(false);
        setSelectedExam(null);
        setGradeOverride(null);
        setEditingScore(null);
        toast.success("Grade overridden successfully");
      } catch (error) {
        const errorInfo = handleApiError(error);
        toast.error(errorInfo.message || "Failed to override grade");
      }
    }
  };

  const getGradeFromScore = (score) => {
    if (score >= 90) return "A";
    if (score >= 80) return "B";
    if (score >= 70) return "C";
    if (score >= 60) return "D";
    return "F";
  };

  const getGradeColor = (grade) => {
    switch (grade) {
      case "A":
        return "success";
      case "B":
        return "primary";
      case "C":
        return "warning";
      case "D":
        return "warning";
      case "F":
        return "error";
      default:
        return "default";
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case "completed":
        return "success";
      case "processing":
        return "info";
      case "needs_review":
        return "warning";
      default:
        return "default";
    }
  };

  const filteredResults =
    examFilter === "all"
      ? results
      : results.filter((result) => result.gradingStatus === examFilter);

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Grading Results
      </Typography>
      <Typography variant="subtitle1" color="text.secondary" sx={{ mb: 4 }}>
        Review and manage AI-generated scores and grades
      </Typography>

      {/* Statistics Overview */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent sx={{ textAlign: "center" }}>
              <GradeIcon sx={{ fontSize: 40, color: "primary.main", mb: 1 }} />
              <Typography variant="h4">{results.length}</Typography>
              <Typography variant="body2" color="text.secondary">
                Total Submissions
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent sx={{ textAlign: "center" }}>
              <CheckIcon sx={{ fontSize: 40, color: "success.main", mb: 1 }} />
              <Typography variant="h4">
                {results.filter((r) => r.currentScore >= 80).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                High Scores (A/B)
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent sx={{ textAlign: "center" }}>
              <WarningIcon
                sx={{ fontSize: 40, color: "warning.main", mb: 1 }}
              />
              <Typography variant="h4">
                {results.filter((r) => r.needsReview).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Need Review
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent sx={{ textAlign: "center" }}>
              <SecurityIcon sx={{ fontSize: 40, color: "info.main", mb: 1 }} />
              <Typography variant="h4">
                {results.filter((r) => r.plagiarismscore > 0.3).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Plagiarism Flags
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Filter and Actions */}
      <Box
        sx={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          mb: 3,
        }}
      >
        <FormControl sx={{ minWidth: 200 }}>
          <InputLabel>Filter by Status</InputLabel>
          <Select
            value={examFilter}
            onChange={(e) => setExamFilter(e.target.value)}
            label="Filter by Status"
          >
            <MenuItem value="all">All Submissions</MenuItem>
            <MenuItem value="completed">Completed</MenuItem>
            <MenuItem value="processing">Processing</MenuItem>
            <MenuItem value="needs_review">Needs Review</MenuItem>
          </Select>
        </FormControl>

        <Box sx={{ display: "flex", gap: 1 }}>
          <Button
            variant="outlined"
            startIcon={<DownloadIcon />}
            onClick={() => {
              /* Export functionality */
            }}
          >
            Export Results
          </Button>
          <Button
            variant="contained"
            onClick={fetchResults}
            disabled={isLoading}
          >
            Refresh
          </Button>
        </Box>
      </Box>

      {/* Results Table */}
      {isLoading ? (
        <Box sx={{ display: "flex", justifyContent: "center", p: 4 }}>
          <LinearProgress sx={{ width: "100%" }} />
        </Box>
      ) : (
        <TableContainer component={Paper}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Student</TableCell>
                <TableCell>Exam</TableCell>
                <TableCell align="center">Score</TableCell>
                <TableCell align="center">Grade</TableCell>
                <TableCell align="center">Status</TableCell>
                <TableCell align="center">Plagiarism</TableCell>
                <TableCell align="center">Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {filteredResults.map((result) => (
                <TableRow key={result.id} hover>
                  <TableCell>
                    <Box>
                      <Typography variant="body2" fontWeight="medium">
                        {result.studentName}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {result.studentId}
                      </Typography>
                    </Box>
                  </TableCell>
                  <TableCell>
                    <Box>
                      <Typography variant="body2">{result.examName}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        {result.submissionDate}
                      </Typography>
                    </Box>
                  </TableCell>
                  <TableCell align="center">
                    <Box
                      sx={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                      }}
                    >
                      <Typography variant="body1" fontWeight="medium">
                        {result.currentScore}%
                      </Typography>
                      {result.currentScore !== result.originalScore && (
                        <Badge
                          badgeContent={`-${
                            result.originalScore - result.currentScore
                          }`}
                          color="error"
                          sx={{ ml: 1 }}
                        />
                      )}
                    </Box>
                  </TableCell>
                  <TableCell align="center">
                    <Chip
                      label={result.finalGrade}
                      color={getGradeColor(result.finalGrade)}
                      size="small"
                    />
                  </TableCell>
                  <TableCell align="center">
                    <Chip
                      label={result.gradingStatus}
                      color={getStatusColor(result.gradingStatus)}
                      size="small"
                      icon={
                        result.needsReview ? <WarningIcon /> : <CheckIcon />
                      }
                    />
                  </TableCell>
                  <TableCell align="center">
                    <Chip
                      label={
                        result.plagiarismDetected
                          ? "⚠️ Detected"
                          : result.plagiarismscore < 1.0
                          ? `${(result.plagiarismscore * 100).toFixed(1)}%`
                          : "N/A"
                      }
                      color={
                        result.plagiarismDetected ||
                        (result.plagiarismscore < 0.25 &&
                          result.plagiarismscore < 1.0)
                          ? "error"
                          : result.plagiarismscore < 0.4 &&
                            result.plagiarismscore < 1.0
                          ? "warning"
                          : "success"
                      }
                      size="small"
                      title={
                        result.plagiarismDetected
                          ? `⚠️ Plagiarism detected! Similarity: ${(
                              (1.0 - result.plagiarismscore) *
                              100
                            ).toFixed(1)}%`
                          : result.plagiarismscore < 1.0
                          ? `Similarity: ${(
                              (1.0 - result.plagiarismscore) *
                              100
                            ).toFixed(1)}%`
                          : "No plagiarism check performed"
                      }
                    />
                  </TableCell>
                  <TableCell align="center">
                    <Box sx={{ display: "flex", gap: 1 }}>
                      <IconButton
                        size="small"
                        onClick={() => handleViewDetails(result)}
                        color="primary"
                      >
                        <VisibilityIcon />
                      </IconButton>
                      <IconButton
                        size="small"
                        onClick={() => handleEditGrade(result)}
                        color="secondary"
                      >
                        <EditIcon />
                      </IconButton>
                    </Box>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      )}

      {/* View Details Dialog */}
      <Dialog
        open={viewDialogOpen}
        onClose={() => setViewDialogOpen(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>
          <Box
            sx={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
            }}
          >
            <Typography variant="h6">
              Exam Details - {selectedExam?.studentName}
            </Typography>
            <Box sx={{ display: "flex", gap: 1, alignItems: "center" }}>
              <Button
                size="small"
                variant="outlined"
                startIcon={<ImageIcon />}
                onClick={() => {
                  const imageUrl = `${
                    process.env.REACT_APP_API_URL || "http://localhost:8000"
                  }/api/submissions/${selectedExam.id}/image`;
                  setViewingImageUrl(imageUrl);
                  setViewingImageTitle(
                    `Submission Image - ${selectedExam.studentName}`
                  );
                  setImageDialogOpen(true);
                }}
              >
                View Image
              </Button>
              <Chip
                label={selectedExam?.examName}
                color="primary"
                size="small"
              />
            </Box>
          </Box>
        </DialogTitle>
        <DialogContent>
          {selectedExam && (
            <Box>
              {/* Overall Score */}
              <Alert severity="info" sx={{ mb: 3 }}>
                <Typography variant="h6">
                  Overall Score: {selectedExam.currentScore}% (Grade:{" "}
                  {selectedExam.finalGrade})
                </Typography>
                <Typography variant="body2">
                  Confidence:{" "}
                  {selectedExam.plagiarismscore < 0.3 ? "High" : "Medium"}
                  {selectedExam.plagiarismscore > 0.3 &&
                    " - Check for plagiarism"}
                </Typography>
              </Alert>

              {/* Overall AI Feedback - if available */}
              {selectedExam.questions && selectedExam.questions.length > 0 && (
                <Alert severity="success" sx={{ mb: 3 }}>
                  <Typography
                    variant="subtitle2"
                    fontWeight="bold"
                    gutterBottom
                  >
                    Overall AI Assessment:
                  </Typography>
                  <Typography variant="body2">
                    {selectedExam.questions
                      .map((q) => q.feedback)
                      .filter((f) => f)
                      .join(" ")}
                    {!selectedExam.questions.some((q) => q.feedback) &&
                      "AI grading completed. See individual question feedback below."}
                  </Typography>
                </Alert>
              )}

              {/* Overall Plagiarism Status */}
              {selectedExam.plagiarismDetected && (
                <Alert severity="error" sx={{ mb: 3 }}>
                  <Typography
                    variant="subtitle2"
                    fontWeight="bold"
                    gutterBottom
                  >
                    ⚠️ Plagiarism Detected in This Submission
                  </Typography>
                  <Typography variant="body2">
                    Similarity:{" "}
                    {((1.0 - selectedExam.plagiarismscore) * 100).toFixed(1)}%
                    {selectedExam.plagiarismDetails?.overall
                      ?.matched_student && (
                      <span>
                        {" "}
                        - Matched with:{" "}
                        <strong>
                          {
                            selectedExam.plagiarismDetails.overall
                              .matched_student
                          }
                        </strong>
                      </span>
                    )}
                  </Typography>
                  <Typography
                    variant="caption"
                    sx={{ mt: 1, display: "block" }}
                  >
                    Threshold: 25% similarity
                  </Typography>
                </Alert>
              )}

              {/* Plagiarism Visualization */}
              {visualizationData && (
                <Box sx={{ mb: 3 }}>
                  <Box
                    sx={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      mb: 2,
                    }}
                  >
                    <Typography variant="h6">
                      Plagiarism Network Visualization
                    </Typography>
                    <Button
                      size="small"
                      onClick={() => setShowVisualization(!showVisualization)}
                    >
                      {showVisualization ? "Hide" : "Show"} Visualization
                    </Button>
                  </Box>

                  {showVisualization && (
                    <Paper sx={{ p: 2, bgcolor: "grey.50" }}>
                      <Grid container spacing={2}>
                        <Grid item xs={12} md={6}>
                          <Typography variant="subtitle2" gutterBottom>
                            Submissions ({visualizationData.total_submissions})
                          </Typography>
                          <List dense>
                            {visualizationData.nodes.map((node) => (
                              <ListItem key={node.id}>
                                <Box sx={{ width: "100%" }}>
                                  <Box
                                    sx={{
                                      display: "flex",
                                      justifyContent: "space-between",
                                      alignItems: "center",
                                    }}
                                  >
                                    <Typography
                                      variant="body2"
                                      fontWeight="medium"
                                    >
                                      {node.label}
                                    </Typography>
                                    <Chip
                                      label={node.plagiarized ? "⚠️" : "✓"}
                                      color={
                                        node.plagiarized ? "error" : "success"
                                      }
                                      size="small"
                                    />
                                  </Box>
                                  <Typography
                                    variant="caption"
                                    color="text.secondary"
                                  >
                                    Score: {node.overall_score}% | Similarity:{" "}
                                    {(node.score * 100).toFixed(1)}%
                                  </Typography>
                                </Box>
                              </ListItem>
                            ))}
                          </List>
                        </Grid>
                        <Grid item xs={12} md={6}>
                          <Typography variant="subtitle2" gutterBottom>
                            Similarity Connections (
                            {visualizationData.total_connections})
                          </Typography>
                          {visualizationData.edges.length > 0 ? (
                            <List dense>
                              {visualizationData.edges.map((edge, idx) => {
                                const sourceNode = visualizationData.nodes.find(
                                  (n) => n.id === edge.source
                                );
                                const targetNode = visualizationData.nodes.find(
                                  (n) => n.id === edge.target
                                );
                                return (
                                  <ListItem key={idx}>
                                    <Box sx={{ width: "100%" }}>
                                      <Box
                                        sx={{
                                          display: "flex",
                                          alignItems: "center",
                                          gap: 1,
                                        }}
                                      >
                                        <Typography
                                          variant="body2"
                                          fontWeight="medium"
                                        >
                                          {sourceNode?.label || edge.source}
                                        </Typography>
                                        <Typography
                                          variant="caption"
                                          color="text.secondary"
                                        >
                                          →
                                        </Typography>
                                        <Typography
                                          variant="body2"
                                          fontWeight="medium"
                                        >
                                          {targetNode?.label || edge.target}
                                        </Typography>
                                        <Chip
                                          label={edge.label}
                                          color={
                                            edge.similarity < 0.25
                                              ? "error"
                                              : edge.similarity < 0.4
                                              ? "warning"
                                              : "default"
                                          }
                                          size="small"
                                        />
                                      </Box>
                                      <Typography
                                        variant="caption"
                                        color="text.secondary"
                                      >
                                        Distance:{" "}
                                        {(edge.similarity * 100).toFixed(2)}%
                                        {edge.similarity < 0.25 &&
                                          " ⚠️ Plagiarism"}
                                      </Typography>
                                    </Box>
                                  </ListItem>
                                );
                              })}
                            </List>
                          ) : (
                            <Alert severity="info">
                              No similarity connections found. All submissions
                              appear to be original.
                            </Alert>
                          )}

                          {visualizationData.redis_info && (
                            <Box
                              sx={{
                                mt: 2,
                                p: 1,
                                bgcolor: "background.paper",
                                borderRadius: 1,
                              }}
                            >
                              <Typography
                                variant="caption"
                                color="text.secondary"
                              >
                                Redis Status:{" "}
                                {visualizationData.redis_info.status}
                                {visualizationData.redis_info.total_indexed !==
                                  undefined &&
                                  ` | Indexed: ${visualizationData.redis_info.total_indexed}`}
                              </Typography>
                            </Box>
                          )}
                        </Grid>
                      </Grid>
                    </Paper>
                  )}
                </Box>
              )}

              {/* Question Breakdown */}
              <Typography variant="h6" gutterBottom>
                Question Breakdown
              </Typography>
              <List>
                {selectedExam.questions.map((question, index) => (
                  <ListItem
                    key={question.qNum}
                    divider={index < selectedExam.questions.length - 1}
                  >
                    <Box sx={{ width: "100%" }}>
                      <Box
                        sx={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                          mb: 1,
                        }}
                      >
                        <Typography variant="subtitle1" fontWeight="medium">
                          Question {question.qNum}
                        </Typography>
                        <Box
                          sx={{ display: "flex", gap: 1, alignItems: "center" }}
                        >
                          <Button
                            size="small"
                            variant="outlined"
                            startIcon={<ImageIcon />}
                            onClick={() => {
                              const qNum = question.qNum || index + 1;
                              const imageUrl = `${
                                process.env.REACT_APP_API_URL ||
                                "http://localhost:8000"
                              }/api/submissions/${
                                selectedExam.id
                              }/questions/${qNum}/box`;
                              setViewingImageUrl(imageUrl);
                              setViewingImageTitle(
                                `Question ${qNum} - ${selectedExam.studentName}`
                              );
                              setImageDialogOpen(true);
                            }}
                          >
                            View Image
                          </Button>
                          <Chip
                            label={`${question.aiScore}%`}
                            color={
                              question.aiScore >= 80
                                ? "success"
                                : question.aiScore >= 60
                                ? "warning"
                                : "error"
                            }
                            size="small"
                          />
                          <Typography variant="body2" color="text.secondary">
                            {(question.confidence * 100).toFixed(0)}% confidence
                          </Typography>
                        </Box>
                      </Box>
                      <Typography
                        variant="body2"
                        color="text.secondary"
                        sx={{ mb: 1 }}
                      >
                        {question.text}
                      </Typography>
                      {question.transcribed_text && (
                        <Alert severity="info" sx={{ mb: 1, mt: 1 }}>
                          <Typography variant="caption" fontWeight="bold">
                            Transcribed Answer:
                          </Typography>
                          <Typography variant="body2">
                            {question.transcribed_text}
                          </Typography>
                        </Alert>
                      )}
                      {question.feedback && (
                        <Alert
                          severity={
                            question.aiScore >= 80
                              ? "success"
                              : question.aiScore >= 60
                              ? "warning"
                              : "error"
                          }
                          sx={{ mt: 1 }}
                        >
                          <Typography variant="caption" fontWeight="bold">
                            AI Feedback:
                          </Typography>
                          <Typography variant="body2" sx={{ mt: 0.5 }}>
                            {question.feedback}
                          </Typography>
                        </Alert>
                      )}
                      {question.plagiarism && (
                        <Box sx={{ mt: 1 }}>
                          <Alert
                            severity={
                              question.plagiarism.is_plagiarized
                                ? "error"
                                : "info"
                            }
                            sx={{ mb: 1 }}
                          >
                            <Typography variant="caption" fontWeight="bold">
                              {question.plagiarism.is_plagiarized
                                ? "⚠️ Plagiarism Detected"
                                : "✓ Original Work"}
                            </Typography>
                            {question.plagiarism.matched_student && (
                              <Typography variant="body2" sx={{ mt: 0.5 }}>
                                Similar to:{" "}
                                <strong>
                                  {question.plagiarism.matched_student}
                                </strong>{" "}
                                (Similarity:{" "}
                                {(
                                  (1.0 - question.plagiarism.similarity_score) *
                                  100
                                ).toFixed(1)}
                                %)
                                {question.plagiarism.similarity_score <
                                  0.25 && (
                                  <span> - ⚠️ Below threshold (25%)</span>
                                )}
                              </Typography>
                            )}
                            {!question.plagiarism.matched_student && (
                              <Typography variant="body2" sx={{ mt: 0.5 }}>
                                No similar submissions found
                              </Typography>
                            )}
                          </Alert>

                          {/* Show matched answer comparison if plagiarism detected */}
                          {question.plagiarism.is_plagiarized &&
                            question.plagiarism.matched_text && (
                              <Paper sx={{ p: 2, bgcolor: "grey.50", mt: 1 }}>
                                <Typography
                                  variant="subtitle2"
                                  fontWeight="bold"
                                  gutterBottom
                                >
                                  Comparison with Matched Answer:
                                </Typography>
                                <Grid container spacing={2}>
                                  <Grid item xs={12} md={6}>
                                    <Typography
                                      variant="caption"
                                      color="text.secondary"
                                    >
                                      This Student's Answer:
                                    </Typography>
                                    <Paper
                                      sx={{
                                        p: 1.5,
                                        bgcolor: "error.light",
                                        color: "error.contrastText",
                                        mt: 0.5,
                                      }}
                                    >
                                      <Typography variant="body2">
                                        {question.transcribed_text ||
                                          "No text available"}
                                      </Typography>
                                    </Paper>
                                  </Grid>
                                  <Grid item xs={12} md={6}>
                                    <Typography
                                      variant="caption"
                                      color="text.secondary"
                                    >
                                      Matched Answer (
                                      {question.plagiarism.matched_student}):
                                    </Typography>
                                    <Paper
                                      sx={{
                                        p: 1.5,
                                        bgcolor: "warning.light",
                                        color: "warning.contrastText",
                                        mt: 0.5,
                                      }}
                                    >
                                      <Typography variant="body2">
                                        {question.plagiarism.matched_text}
                                      </Typography>
                                    </Paper>
                                  </Grid>
                                </Grid>
                                <Typography
                                  variant="caption"
                                  color="text.secondary"
                                  sx={{ mt: 1, display: "block" }}
                                >
                                  Similarity:{" "}
                                  {(
                                    (1.0 -
                                      question.plagiarism.similarity_score) *
                                    100
                                  ).toFixed(1)}
                                  % (Threshold: 75% similarity)
                                </Typography>
                              </Paper>
                            )}
                        </Box>
                      )}
                      <Box sx={{ width: 200, mt: 1 }}>
                        <Typography
                          variant="body2"
                          color="text.secondary"
                          gutterBottom
                        >
                          AI Confidence
                        </Typography>
                        <LinearProgress
                          variant="determinate"
                          value={question.confidence * 100}
                          sx={{ height: 6, borderRadius: 3 }}
                        />
                      </Box>
                    </Box>
                  </ListItem>
                ))}
              </List>
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setViewDialogOpen(false)}>Close</Button>
          <Button
            variant="outlined"
            startIcon={<EditIcon />}
            onClick={() => {
              setViewDialogOpen(false);
              handleEditGrade(selectedExam);
            }}
          >
            Edit Score
          </Button>
        </DialogActions>
      </Dialog>

      {/* Edit Grade Dialog */}
      <Dialog
        open={editDialogOpen}
        onClose={() => setEditDialogOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Override Grade</DialogTitle>
        <DialogContent>
          {editingScore && (
            <Box sx={{ mt: 2 }}>
              <Alert severity="info" sx={{ mb: 3 }}>
                <Typography variant="body1">
                  Overriding grade for{" "}
                  <strong>{editingScore.studentName}</strong>
                </Typography>
                <Typography variant="body2">
                  Original AI Score: {editingScore.originalScore}%
                </Typography>
              </Alert>

              <TextField
                fullWidth
                label="New Score"
                type="number"
                value={gradeOverride}
                onChange={(e) => setGradeOverride(parseInt(e.target.value))}
                inputProps={{ min: 0, max: 100 }}
                sx={{ mb: 2 }}
              />

              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Grade: {getGradeFromScore(gradeOverride)} ({gradeOverride}%)
              </Typography>

              <TextField
                fullWidth
                label="Reason for Override (Optional)"
                multiline
                rows={3}
                placeholder="Explain why this score was overridden..."
              />
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleSaveOverride} variant="contained">
            Save Override
          </Button>
        </DialogActions>
      </Dialog>

      {/* Image Viewing Dialog */}
      <Dialog
        open={imageDialogOpen}
        onClose={() => {
          setImageDialogOpen(false);
          setViewingImageUrl(null);
          setViewingImageTitle("");
        }}
        maxWidth="lg"
        fullWidth
      >
        <DialogTitle>
          <Box
            sx={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
            }}
          >
            <Typography variant="h6">{viewingImageTitle}</Typography>
            <IconButton
              onClick={() => {
                setImageDialogOpen(false);
                setViewingImageUrl(null);
                setViewingImageTitle("");
              }}
            >
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        <DialogContent>
          {viewingImageUrl && (
            <Box sx={{ textAlign: "center" }}>
              <img
                src={viewingImageUrl}
                alt="Submission"
                style={{
                  maxWidth: "100%",
                  maxHeight: "70vh",
                  objectFit: "contain",
                  borderRadius: "8px",
                }}
                onError={(e) => {
                  e.target.style.display = "none";
                  const errorDiv = document.createElement("div");
                  errorDiv.innerHTML =
                    '<Alert severity="error">Failed to load image. The file may have been deleted or moved.</Alert>';
                  e.target.parentNode.appendChild(errorDiv);
                }}
              />
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button
            onClick={() => {
              setImageDialogOpen(false);
              setViewingImageUrl(null);
              setViewingImageTitle("");
            }}
          >
            Close
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default ViewResults;
