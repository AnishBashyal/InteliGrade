import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { Box } from '@mui/material';
import Dashboard from './components/Dashboard';
import UploadExam from './components/UploadExam';
import ViewResults from './components/ViewResults';
import PlagiarismDetector from './components/PlagiarismDetector';
import Navigation from './components/Navigation';
import Error404 from './components/Error404';
import theme from './styles/theme';
import './styles/global.css';

function App() {
  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <Navigation />
      <Box component="main" sx={{ flexGrow: 1, p: 3, paddingTop: 10 }}>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/upload" element={<UploadExam />} />
          <Route path="/results" element={<ViewResults />} />
          <Route path="/plagiarism" element={<PlagiarismDetector />} />
          <Route path="*" element={<Error404 />} />
        </Routes>
      </Box>
    </Box>
  );
}

export default App;
