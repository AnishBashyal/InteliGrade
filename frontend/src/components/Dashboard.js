import React, { useState, useEffect } from 'react';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  Button,
  Chip,
  Paper,
  LinearProgress,
  Avatar,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  ListItemSecondaryAction,
  Divider,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogContentText,
  DialogActions,
  IconButton,
  Tooltip,
} from '@mui/material';
import {
  Upload as UploadIcon,
  Assessment as AssessmentIcon,
  Security as SecurityIcon,
  TrendingUp as TrendingUpIcon,
  School as SchoolIcon,
  CheckCircle as CheckCircleIcon,
  Schedule as ScheduleIcon,
  Delete as DeleteIcon,
  Edit as EditIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { Doughnut, Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip as ChartTooltip,
  Legend,
  ArcElement,
} from 'chart.js';
import { examService, gradingService, plagiarismService, handleApiError } from '../services/api';
import { toast } from 'react-toastify';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  ChartTooltip,
  Legend,
  ArcElement
);

const Dashboard = () => {
  const navigate = useNavigate();
  const [stats, setStats] = useState({
    totalExams: 0,
    totalSubmissions: 0,
    gradedExams: 0,
    pendingSubmissions: 0,
    plagiarismsDetected: 0,
    averageScore: 0,
  });
  const [recentActivity, setRecentActivity] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [exams, setExams] = useState([]);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [examToDelete, setExamToDelete] = useState(null);
  const [scoreDistribution, setScoreDistribution] = useState({
    labels: ['A (90-100)', 'B (80-89)', 'C (70-79)', 'D (60-69)', 'F (<60)'],
    datasets: [{
      data: [0, 0, 0, 0, 0],
      backgroundColor: ['#4caf50', '#8bc34a', '#ffc107', '#ff9800', '#f44336'],
      borderWidth: 2,
    }],
  });
  const [gradingEfficiency, setGradingEfficiency] = useState({
    labels: ['This Week', 'Last Week', '2 Weeks Ago', '3 Weeks Ago'],
    datasets: [{
      label: 'Exams Graded',
      data: [0, 0, 0, 0],
      backgroundColor: '#1976d2',
    }],
  });

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    setIsLoading(true);
    try {
      // Fetch all data in parallel
      const [examsData, gradingResults, plagiarismStats] = await Promise.all([
        examService.getExams().catch(() => []),
        gradingService.getGradingResults().catch(() => []),
        plagiarismService.getPlagiarismStatistics().catch(() => ({ total_cases: 0 })),
      ]);

      setExams(examsData);
      const exams = examsData;

      // Get all submissions (not just graded ones) to calculate total submissions
      // We need to fetch submissions from each exam
      const allSubmissionsPromises = exams.map(exam => 
        examService.getExamSubmissions ? examService.getExamSubmissions(exam.id).catch(() => []) : Promise.resolve([])
      );
      const allSubmissionsArrays = await Promise.all(allSubmissionsPromises).catch(() => []);
      const allSubmissions = allSubmissionsArrays.flat();
      
      // Calculate stats
      const totalExams = exams.length || 0;
      const totalSubmissions = allSubmissions.length || gradingResults.length || 0; // Fallback to graded if we can't get all
      const gradedSubmissions = gradingResults.length || 0; // Number of graded submissions
      const pendingSubmissions = totalSubmissions - gradedSubmissions;
      const plagiarismsDetected = plagiarismStats.total_cases || 0;
      
      // Calculate average score
      const scores = gradingResults
        .map(r => r.overall_score)
        .filter(s => s != null);
      const averageScore = scores.length > 0
        ? scores.reduce((sum, s) => sum + s, 0) / scores.length
        : 0;

      setStats({
        totalExams,
        totalSubmissions,
        gradedExams: gradedSubmissions, // Keep the same key name for compatibility
        pendingSubmissions,
        plagiarismsDetected,
        averageScore: Math.round(averageScore * 10) / 10,
      });

      // Calculate score distribution
      const distribution = [0, 0, 0, 0, 0]; // A, B, C, D, F
      scores.forEach(score => {
        if (score >= 90) distribution[0]++;
        else if (score >= 80) distribution[1]++;
        else if (score >= 70) distribution[2]++;
        else if (score >= 60) distribution[3]++;
        else distribution[4]++;
      });

      setScoreDistribution({
        labels: ['A (90-100)', 'B (80-89)', 'C (70-79)', 'D (60-69)', 'F (<60)'],
        datasets: [{
          data: distribution,
          backgroundColor: ['#4caf50', '#8bc34a', '#ffc107', '#ff9800', '#f44336'],
          borderWidth: 2,
        }],
      });

      // Get recent activity (last 5 graded submissions)
      const recent = gradingResults
        .sort((a, b) => {
          const dateA = a.uploaded_at ? new Date(a.uploaded_at) : new Date(0);
          const dateB = b.uploaded_at ? new Date(b.uploaded_at) : new Date(0);
          return dateB - dateA;
        })
        .slice(0, 5)
        .map(result => ({
          id: result.submission_id,
          exam: result.exam_name || 'Unknown Exam',
          status: result.grading_status === 'graded' ? 'Graded' : result.grading_status,
          student: result.student_name || 'Unknown Student',
          score: result.overall_score,
        }));

      setRecentActivity(recent);

      // Calculate grading efficiency by time periods
      const now = new Date();
      const periods = [
        { label: 'This Week', start: new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000) },
        { label: 'Last Week', start: new Date(now.getTime() - 14 * 24 * 60 * 60 * 1000), end: new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000) },
        { label: '2 Weeks Ago', start: new Date(now.getTime() - 21 * 24 * 60 * 60 * 1000), end: new Date(now.getTime() - 14 * 24 * 60 * 60 * 1000) },
        { label: '3 Weeks Ago', start: new Date(now.getTime() - 28 * 24 * 60 * 60 * 1000), end: new Date(now.getTime() - 21 * 24 * 60 * 60 * 1000) },
      ];

      const efficiencyData = periods.map(period => {
        return gradingResults.filter(result => {
          if (!result.uploaded_at) return false;
          const uploadDate = new Date(result.uploaded_at);
          if (period.end) {
            return uploadDate >= period.start && uploadDate < period.end;
          } else {
            return uploadDate >= period.start;
          }
        }).length;
      });

      setGradingEfficiency({
        labels: periods.map(p => p.label),
        datasets: [{
          label: 'Exams Graded',
          data: efficiencyData,
          backgroundColor: '#1976d2',
        }],
      });
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
      const errorInfo = handleApiError(error);
      toast.error(errorInfo.message || 'Failed to load dashboard data');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteExam = (exam) => {
    setExamToDelete(exam);
    setDeleteDialogOpen(true);
  };

  const confirmDeleteExam = async () => {
    if (!examToDelete) return;

    try {
      await examService.deleteExam(examToDelete.id);
      toast.success(`Exam "${examToDelete.exam_name}" deleted successfully`);
      setDeleteDialogOpen(false);
      setExamToDelete(null);
      // Refresh dashboard data
      fetchDashboardData();
    } catch (error) {
      console.error('Error deleting exam:', error);
      const errorInfo = handleApiError(error);
      toast.error(errorInfo.message || 'Failed to delete exam');
    }
  };

  const quickActions = [
    {
      title: 'Upload New Exam',
      description: 'Scan and upload student exam papers',
      icon: <UploadIcon sx={{ fontSize: 40 }} />,
      color: 'primary',
      action: () => navigate('/upload'),
    },
    {
      title: 'View Results',
      description: 'Review grading results and overrides',
      icon: <AssessmentIcon sx={{ fontSize: 40 }} />,
      color: 'secondary',
      action: () => navigate('/results'),
    },
    {
      title: 'Plagiarism Check',
      description: 'Detect similarity between submissions',
      icon: <SecurityIcon sx={{ fontSize: 40 }} />,
      color: 'info',
      action: () => navigate('/plagiarism'),
    },
  ];

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'bottom',
      },
    },
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Dashboard
      </Typography>
      <Typography variant="subtitle1" color="text.secondary" sx={{ mb: 4 }}>
        Welcome to the Intelligent Grading Assistant
      </Typography>

      {/* Quick Actions */}
      <Typography variant="h5" gutterBottom sx={{ mt: 4, mb: 2 }}>
        Quick Actions
      </Typography>
      <Grid container spacing={3} sx={{ mb: 4 }}>
        {quickActions.map((action, index) => (
          <Grid item xs={12} sm={6} md={4} key={index}>
            <Card
              sx={{
                height: '100%',
                cursor: 'pointer',
                transition: 'transform 0.2s',
                '&:hover': {
                  transform: 'translateY(-4px)',
                },
              }}
              onClick={action.action}
            >
              <CardContent sx={{ textAlign: 'center', p: 3 }}>
                <Avatar
                  sx={{
                    bgcolor: `${action.color}.main`,
                    width: 80,
                    height: 80,
                    mx: 'auto',
                    mb: 2,
                  }}
                >
                  {action.icon}
                </Avatar>
                <Typography variant="h6" gutterBottom>
                  {action.title}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {action.description}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {/* Statistics Cards */}
      <Typography variant="h5" gutterBottom sx={{ mt: 4, mb: 2 }}>
        Overview Statistics
      </Typography>
      {isLoading ? (
        <Box sx={{ mb: 4 }}>
          <LinearProgress />
        </Box>
      ) : (
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={6} sm={4} md={2}>
          <Paper sx={{ p: 2, textAlign: 'center' }}>
            <SchoolIcon sx={{ fontSize: 40, color: 'primary.main', mb: 1 }} />
            <Typography variant="h4">{stats.totalExams}</Typography>
            <Typography variant="body2" color="text.secondary">
              Total Exams
            </Typography>
          </Paper>
        </Grid>
        <Grid item xs={6} sm={4} md={2}>
          <Paper sx={{ p: 2, textAlign: 'center' }}>
            <AssessmentIcon sx={{ fontSize: 40, color: 'info.main', mb: 1 }} />
            <Typography variant="h4">{stats.totalSubmissions}</Typography>
            <Typography variant="body2" color="text.secondary">
              Total Submissions
            </Typography>
          </Paper>
        </Grid>
        <Grid item xs={6} sm={4} md={2}>
          <Paper sx={{ p: 2, textAlign: 'center' }}>
            <CheckCircleIcon sx={{ fontSize: 40, color: 'success.main', mb: 1 }} />
            <Typography variant="h4">{stats.gradedExams}</Typography>
            <Typography variant="body2" color="text.secondary">
              Graded
            </Typography>
          </Paper>
        </Grid>
        <Grid item xs={6} sm={4} md={2}>
          <Paper sx={{ p: 2, textAlign: 'center' }}>
            <ScheduleIcon sx={{ fontSize: 40, color: 'warning.main', mb: 1 }} />
            <Typography variant="h4">{stats.pendingSubmissions}</Typography>
            <Typography variant="body2" color="text.secondary">
              Pending
            </Typography>
          </Paper>
        </Grid>
        <Grid item xs={6} sm={4} md={2}>
          <Paper sx={{ p: 2, textAlign: 'center' }}>
            <SecurityIcon sx={{ fontSize: 40, color: 'error.main', mb: 1 }} />
            <Typography variant="h4">{stats.plagiarismsDetected}</Typography>
            <Typography variant="body2" color="text.secondary">
              Plagiarism Flags
            </Typography>
          </Paper>
        </Grid>
        <Grid item xs={6} sm={4} md={2}>
          <Paper sx={{ p: 2, textAlign: 'center' }}>
            <TrendingUpIcon sx={{ fontSize: 40, color: 'info.main', mb: 1 }} />
            <Typography variant="h4">{stats.averageScore}%</Typography>
            <Typography variant="body2" color="text.secondary">
              Average Score
            </Typography>
          </Paper>
        </Grid>
      </Grid>
      )}

      {/* Charts and Recent Activity */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Score Distribution
              </Typography>
              <Box sx={{ height: 300 }}>
                <Doughnut data={scoreDistribution} options={chartOptions} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Grading Efficiency
              </Typography>
              <Box sx={{ height: 300 }}>
                <Bar data={gradingEfficiency} options={chartOptions} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Recent Activity */}
      <Card sx={{ mt: 4 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Recent Activity
          </Typography>
          <List>
            {recentActivity.map((activity) => (
              <ListItem key={activity.id} divider>
                <ListItemAvatar>
                  <Avatar sx={{ bgcolor: 'primary.main' }}>
                    <ScheduleIcon />
                  </Avatar>
                </ListItemAvatar>
                <ListItemText
                  primary={activity.exam}
                  secondary={activity.student}
                />
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  {activity.score && (
                    <Chip
                      label={`${activity.score}%`}
                      color={activity.score >= 80 ? 'success' : activity.score >= 60 ? 'warning' : 'error'}
                      size="small"
                    />
                  )}
                  <Chip
                    label={activity.status}
                    color={
                      activity.status === 'Graded'
                        ? 'success'
                        : activity.status === 'Processing'
                        ? 'info'
                        : 'warning'
                    }
                    size="small"
                  />
                </Box>
              </ListItem>
            ))}
          </List>
        </CardContent>
      </Card>

      {/* Exams Management */}
      <Card sx={{ mt: 4 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Exams Management
          </Typography>
          {exams.length === 0 ? (
            <Typography variant="body2" color="text.secondary" sx={{ py: 2 }}>
              No exams found. Create an exam by uploading files.
            </Typography>
          ) : (
            <List>
              {exams.map((exam, index) => (
                <React.Fragment key={exam.id}>
                  <ListItem>
                    <ListItemAvatar>
                      <Avatar sx={{ bgcolor: 'primary.main' }}>
                        <SchoolIcon />
                      </Avatar>
                    </ListItemAvatar>
                    <ListItemText
                      primary={
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                          <Typography variant="body1" fontWeight="medium">
                            {exam.exam_name}
                          </Typography>
                          {exam.course_name && (
                            <Chip label={exam.course_name} size="small" variant="outlined" />
                          )}
                        </Box>
                      }
                      secondary={
                        <Box>
                          {exam.instructor && (
                            <Typography variant="body2" color="text.secondary">
                              Instructor: {exam.instructor}
                            </Typography>
                          )}
                          {exam.created_at && (
                            <Typography variant="caption" color="text.secondary">
                              Created: {new Date(exam.created_at).toLocaleDateString()}
                            </Typography>
                          )}
                        </Box>
                      }
                    />
                    <ListItemSecondaryAction>
                      <Tooltip title="Delete Exam">
                        <IconButton
                          edge="end"
                          aria-label="delete"
                          onClick={() => handleDeleteExam(exam)}
                          color="error"
                        >
                          <DeleteIcon />
                        </IconButton>
                      </Tooltip>
                    </ListItemSecondaryAction>
                  </ListItem>
                  {index < exams.length - 1 && <Divider />}
                </React.Fragment>
              ))}
            </List>
          )}
        </CardContent>
      </Card>

      {/* Delete Confirmation Dialog */}
      <Dialog
        open={deleteDialogOpen}
        onClose={() => {
          setDeleteDialogOpen(false);
          setExamToDelete(null);
        }}
      >
        <DialogTitle>Delete Exam</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Are you sure you want to delete the exam "{examToDelete?.exam_name}"? 
            This will also delete all associated submissions and cannot be undone.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => {
            setDeleteDialogOpen(false);
            setExamToDelete(null);
          }}>
            Cancel
          </Button>
          <Button onClick={confirmDeleteExam} color="error" variant="contained">
            Delete
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default Dashboard;
