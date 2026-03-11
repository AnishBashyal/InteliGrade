import React, { useState, useEffect } from "react";
import {
  plagiarismService,
  gradingService,
  handleApiError,
} from "../services/api";
import { toast } from "react-toastify";
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  ListItemSecondaryAction,
  Paper,
  Chip,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Alert,
  LinearProgress,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Tooltip,
  Divider,
} from "@mui/material";
import {
  Security as SecurityIcon,
  Warning as WarningIcon,
  ContentCopy as ContentCopyIcon,
  ExpandMore as ExpandMoreIcon,
  PlayCircle as PlayCircleIcon,
  CheckCircle as CheckCircleIcon,
  Cancel as CancelIcon,
  Timeline as TimelineIcon,
} from "@mui/icons-material";
import { TailSpin } from "react-loader-spinner";

const PlagiarismDetector = () => {
  const [comparisons, setComparisons] = useState([]);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [selectedComparison, setSelectedComparison] = useState(null);
  const [detailDialogOpen, setDetailDialogOpen] = useState(false);
  const [analysisProgress, setAnalysisProgress] = useState(0);

  useEffect(() => {
    fetchPlagiarismData();
  }, []);

  const fetchPlagiarismData = async () => {
    try {
      const data = await plagiarismService.getPlagiarismResults();
      console.log("Fetched plagiarism data:", data);

      // Transform data to match component expectations
      // Backend now returns all submissions with similarity scores
      const transformedData = (data || []).map((item) => {
        const similarityScore = item.similarity_score || 1.0; // Distance score (lower distance = higher similarity)
        const similarityPercentage =
          item.similarity_percentage || (1.0 - similarityScore) * 100;
        const isPlagiarized =
          item.plagiarism_detected || similarityScore < 0.25;

        // Determine risk level based on similarity
        let riskLevel = "Low";
        if (similarityScore < 0.25) {
          riskLevel = "High";
        } else if (similarityScore < 0.4) {
          riskLevel = "Medium";
        }

            return {
          id: item.submission_id,
          submission_id: item.submission_id,
          student_name: item.student_name,
          exam_name: item.exam_name,
          exam_id: item.exam_id,
          similarityScore: similarityScore,
          similarityPercentage: similarityPercentage,
          plagiarism_detected: isPlagiarized,
          matched_student: item.matched_student,
          matched_text: item.matched_text,
          matched_submission_id: item.matched_submission_id,
          overall_score: item.overall_score,
          uploaded_at: item.uploaded_at,
          riskLevel: riskLevel,
          status: isPlagiarized ? "pending" : "dismissed",
          detectedDate: item.uploaded_at
            ? new Date(item.uploaded_at).toISOString().split("T")[0]
            : new Date().toISOString().split("T")[0],
        };
      });

      console.log("Transformed plagiarism data:", transformedData);
      setComparisons(transformedData);
    } catch (error) {
      console.error("Error fetching plagiarism data:", error);
      const errorInfo = handleApiError(error);
      toast.error(errorInfo.message || "Failed to fetch plagiarism data");
      setComparisons([]);
    }
  };

  const runNewAnalysis = async () => {
    setIsAnalyzing(true);
    setAnalysisProgress(0);

    try {
      // Get all exams first
      const { examService } = await import("../services/api");
      const exams = await examService.getExams({ limit: 10 });
      
      if (exams.length === 0) {
        toast.error("No exams found. Please create an exam first.");
        setIsAnalyzing(false);
        return;
      }
      
      // Analyze all exams that have submissions
      let totalProcessed = 0;
      let totalSubmissions = 0;

      for (let i = 0; i < exams.length; i++) {
        const exam = exams[i];
        setAnalysisProgress((i / exams.length) * 90);
      
        try {
          // Run plagiarism analysis for this exam
          const result = await plagiarismService.runAnalysis(exam.id);
          totalProcessed += result.processed || 0;
          totalSubmissions += result.total_submissions || 0;
        } catch (error) {
          console.error(`Error analyzing exam ${exam.id}:`, error);
          // Continue with other exams
        }
      }
      
      setAnalysisProgress(100);
      toast.success(
        `Analysis completed! Processed ${totalProcessed} submission(s) across ${exams.length} exam(s).`,
        { autoClose: 5000 }
      );
      
      // Refresh the data
      await fetchPlagiarismData();
    } catch (error) {
      const errorInfo = handleApiError(error);
      toast.error(errorInfo.message || "Analysis failed");
    } finally {
      setIsAnalyzing(false);
      setAnalysisProgress(0);
    }
  };

  const handleViewDetails = (comparison) => {
    setSelectedComparison(comparison);
    setDetailDialogOpen(true);
  };

  const handleStatusUpdate = async (comparisonId, newStatus) => {
    try {
      await plagiarismService.updateCaseStatus(comparisonId, newStatus);
      toast.success("Case status updated");
      // Refresh data
      await fetchPlagiarismData();
    } catch (error) {
      const errorInfo = handleApiError(error);
      toast.error(errorInfo.message || "Failed to update status");
    }
  };

  const getRiskColor = (level) => {
    switch (level) {
      case "High":
        return "error";
      case "Medium":
        return "warning";
      case "Low":
        return "success";
      default:
        return "default";
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case "confirmed":
        return "error";
      case "pending":
        return "warning";
      case "dismissed":
        return "success";
      default:
        return "default";
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case "confirmed":
        return <WarningIcon />;
      case "pending":
        return <TimelineIcon />;
      case "dismissed":
        return <CheckCircleIcon />;
      default:
        return null;
    }
  };

  const plagiarismStats = {
    totalSubmissions: comparisons.length,
    flaggedCases: comparisons.filter((c) => c.plagiarism_detected).length,
    highRiskCases: comparisons.filter((c) => c.riskLevel === "High").length,
    averageSimilarity:
      comparisons.length > 0
        ? (
            comparisons.reduce(
              (sum, c) => sum + (c.similarityPercentage || 0),
              0
            ) / comparisons.length
          ).toFixed(1)
      : 0,
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Plagiarism Detection
      </Typography>
      <Typography variant="subtitle1" color="text.secondary" sx={{ mb: 4 }}>
        Monitor and analyze similarity between student submissions using LLM
        embeddings
      </Typography>

      {/* Statistics */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent sx={{ textAlign: "center" }}>
              <SecurityIcon
                sx={{ fontSize: 40, color: "primary.main", mb: 1 }}
              />
              <Typography variant="h4">
                {plagiarismStats.totalSubmissions}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Total Submissions
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent sx={{ textAlign: "center" }}>
              <WarningIcon sx={{ fontSize: 40, color: "error.main", mb: 1 }} />
              <Typography variant="h4">
                {plagiarismStats.flaggedCases}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Flagged Cases
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent sx={{ textAlign: "center" }}>
              <TimelineIcon
                sx={{ fontSize: 40, color: "warning.main", mb: 1 }}
              />
              <Typography variant="h4">
                {plagiarismStats.highRiskCases}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                High Risk
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent sx={{ textAlign: "center" }}>
              <ContentCopyIcon
                sx={{ fontSize: 40, color: "info.main", mb: 1 }}
              />
              <Typography variant="h4">
                {plagiarismStats.averageSimilarity}%
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Avg Similarity
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Action Bar */}
      <Box
        sx={{
          mb: 3,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <Typography variant="h6">
          Submissions with Similarity Scores ({comparisons.length})
        </Typography>
        
        <Button
          variant="contained"
          startIcon={<PlayCircleIcon />}
          onClick={runNewAnalysis}
          disabled={isAnalyzing}
        >
          {isAnalyzing ? (
            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <TailSpin color="#fff" height={16} width={16} />
              Analyzing...
            </Box>
          ) : (
            "Run New Analysis"
          )}
        </Button>
      </Box>

      {/* Progress Bar */}
      {isAnalyzing && (
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Typography gutterBottom>Analyzing submissions...</Typography>
            <LinearProgress
              variant="determinate"
              value={analysisProgress}
              sx={{ height: 8, borderRadius: 4 }}
            />
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
              Scanning {Math.floor(analysisProgress / 10)} pairs of submissions
            </Typography>
          </CardContent>
        </Card>
      )}

      {/* Comparisons List */}
      {comparisons.length === 0 ? (
        <Alert severity="info" sx={{ mt: 3 }}>
          <Typography variant="body1">
            No plagiarism data available. Run analysis on an exam to see
            similarity scores.
          </Typography>
        </Alert>
      ) : (
      <List>
        {comparisons.map((comparison, index) => (
            <React.Fragment
              key={comparison.id || comparison.submission_id || index}
            >
            <Paper sx={{ mb: 2 }}>
              <ListItem>
                <ListItemIcon>
                    <SecurityIcon
                      color={
                        comparison.plagiarism_detected
                          ? "error"
                          : comparison.riskLevel === "High"
                          ? "warning"
                          : "primary"
                      }
                    />
                </ListItemIcon>
                <ListItemText
                  primary={
                      <Box
                        sx={{
                          display: "flex",
                          alignItems: "center",
                          gap: 2,
                          mb: 1,
                        }}
                      >
                      <Typography variant="body1" fontWeight="medium">
                          {comparison.student_name ||
                            `Submission ${comparison.submission_id}`}
                      </Typography>
                        {comparison.plagiarism_detected && (
                          <Chip label="⚠️ Flagged" color="error" size="small" />
                        )}
                      <Chip
                        label={comparison.riskLevel}
                        color={getRiskColor(comparison.riskLevel)}
                        size="small"
                      />
                      <Chip
                          label={`${comparison.similarityPercentage.toFixed(
                            1
                          )}% similar`}
                          color={
                            comparison.similarityPercentage > 75
                              ? "error"
                              : comparison.similarityPercentage > 50
                              ? "warning"
                              : "default"
                          }
                        size="small"
                      />
                    </Box>
                  }
                  secondary={
                    <Box>
                      <Typography variant="body2" color="text.secondary">
                          Exam: {comparison.exam_name || "Unknown"} • Similarity
                          Score: {(comparison.similarityScore * 100).toFixed(2)}
                          % distance • Overall Score:{" "}
                          {comparison.overall_score?.toFixed(1) || "N/A"}%
                        </Typography>
                        {comparison.matched_student && (
                          <Typography variant="caption" color="text.secondary">
                            Matched with: {comparison.matched_student} •
                            Uploaded: {comparison.detectedDate}
                          </Typography>
                        )}
                        {!comparison.matched_student &&
                          comparison.similarityScore < 1.0 && (
                            <Typography
                              variant="caption"
                              color="text.secondary"
                            >
                              No close match found (distance:{" "}
                              {(comparison.similarityScore * 100).toFixed(2)}%)
                              • Uploaded: {comparison.detectedDate}
                      </Typography>
                          )}
                        {comparison.similarityScore >= 1.0 && (
                      <Typography variant="caption" color="text.secondary">
                            No plagiarism analysis performed • Uploaded:{" "}
                            {comparison.detectedDate}
                      </Typography>
                        )}
                    </Box>
                  }
                />
                <ListItemSecondaryAction>
                    <Box sx={{ display: "flex", gap: 1 }}>
                    <Button
                      size="small"
                      variant="outlined"
                      onClick={() => handleViewDetails(comparison)}
                    >
                      View Details
                    </Button>
                  </Box>
                </ListItemSecondaryAction>
              </ListItem>
            </Paper>
          </React.Fragment>
        ))}
      </List>
      )}

      {/* Detail Dialog */}
      <Dialog
        open={detailDialogOpen}
        onClose={() => setDetailDialogOpen(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>Plagiarism Analysis Details</DialogTitle>
        <DialogContent>
          {selectedComparison && (
            <Box>
              <Alert 
                severity={
                  selectedComparison.plagiarism_detected
                    ? "error"
                    : selectedComparison.riskLevel === "High"
                    ? "warning"
                    : "info"
                }
                sx={{ mb: 3 }}
              >
                <Typography variant="h6">
                  {selectedComparison.plagiarism_detected
                    ? "⚠️ Plagiarism Detected"
                    : "Similarity Analysis"}
                </Typography>
                <Typography variant="body2">
                  Student:{" "}
                  {selectedComparison.student_name ||
                    `Submission ${selectedComparison.submission_id}`}
                </Typography>
                <Typography variant="body2">
                  Similarity:{" "}
                  {selectedComparison.similarityPercentage.toFixed(1)}%
                  (Distance:{" "}
                  {(selectedComparison.similarityScore * 100).toFixed(2)}%)
                </Typography>
              </Alert>

              <Grid container spacing={2} sx={{ mb: 3 }}>
                <Grid item xs={12}>
                  <Card variant="outlined">
                    <CardContent>
                      <Typography variant="h6" gutterBottom>
                        Submission Details
                      </Typography>
                      <Typography variant="body2">
                        <strong>Student:</strong>{" "}
                        {selectedComparison.student_name ||
                          `Submission ${selectedComparison.submission_id}`}
                      </Typography>
                      <Typography variant="body2">
                        <strong>Submission ID:</strong>{" "}
                        {selectedComparison.submission_id}
                      </Typography>
                      <Typography variant="body2">
                        <strong>Exam:</strong>{" "}
                        {selectedComparison.exam_name || "Unknown"}
                      </Typography>
                      <Typography variant="body2">
                        <strong>Overall Score:</strong>{" "}
                        {selectedComparison.overall_score?.toFixed(1) || "N/A"}%
                      </Typography>
                      <Typography variant="body2">
                        <strong>Uploaded:</strong>{" "}
                        {selectedComparison.detectedDate}
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>
              </Grid>

              {selectedComparison.matched_student && (
                <Box sx={{ mb: 3 }}>
              <Typography variant="h6" gutterBottom>
                    Matched Submission
                  </Typography>
                  <Card variant="outlined">
                    <CardContent>
                      <Typography variant="body2">
                        <strong>Matched Student:</strong>{" "}
                        {selectedComparison.matched_student}
              </Typography>
                      {selectedComparison.matched_submission_id && (
                        <Typography variant="body2">
                          <strong>Matched Submission ID:</strong>{" "}
                          {selectedComparison.matched_submission_id}
                        </Typography>
                      )}
                      <Typography variant="body2">
                        <strong>Similarity:</strong>{" "}
                        {selectedComparison.similarityPercentage.toFixed(1)}%
                      </Typography>
                      {selectedComparison.matched_text && (
                        <Box sx={{ mt: 2 }}>
                          <Typography variant="subtitle2" gutterBottom>
                            Matched Text:
                          </Typography>
                          <Paper
                            sx={{
                              p: 2,
                              bgcolor: "grey.50",
                              maxHeight: 200,
                              overflow: "auto",
                            }}
                          >
                      <Typography variant="body2" color="text.secondary">
                              {selectedComparison.matched_text}
                            </Typography>
                          </Paper>
                        </Box>
                      )}
                    </CardContent>
                  </Card>
                </Box>
              )}

              {!selectedComparison.matched_student &&
                selectedComparison.similarityScore < 1.0 && (
                  <Alert severity="info" sx={{ mb: 3 }}>
                    <Typography variant="body2">
                      No close match found. Similarity distance:{" "}
                      {(selectedComparison.similarityScore * 100).toFixed(2)}%
                      </Typography>
                  </Alert>
                )}

              {selectedComparison.similarityScore >= 1.0 && (
                <Alert severity="warning" sx={{ mb: 3 }}>
                  <Typography variant="body2">
                    No plagiarism analysis has been performed for this
                    submission. Run analysis on the exam to check for
                    similarities.
                </Typography>
                </Alert>
              )}

              <Box sx={{ mt: 3 }}>
                <Typography variant="body2" color="text.secondary">
                  <strong>Analysis Details:</strong>
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  • Risk Level: {selectedComparison.riskLevel}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  • Similarity Distance:{" "}
                  {(selectedComparison.similarityScore * 100).toFixed(2)}%
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  • Similarity Percentage:{" "}
                  {selectedComparison.similarityPercentage.toFixed(1)}%
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  • Plagiarism Detected:{" "}
                  {selectedComparison.plagiarism_detected ? "Yes" : "No"}
                </Typography>
              </Box>
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDetailDialogOpen(false)}>Close</Button>
          {selectedComparison?.status === "pending" && (
            <>
              <Button
                color="error"
                onClick={() => {
                  handleStatusUpdate(selectedComparison.id, "confirmed");
                  setDetailDialogOpen(false);
                }}
                startIcon={<WarningIcon />}
              >
                Confirm Plagiarism
              </Button>
              <Button
                color="success"
                onClick={() => {
                  handleStatusUpdate(selectedComparison.id, "dismissed");
                  setDetailDialogOpen(false);
                }}
                startIcon={<CheckCircleIcon />}
              >
                Dismiss Case
              </Button>
            </>
          )}
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default PlagiarismDetector;
