# Intelligent Grading Assistant - Frontend

A React-based frontend application for the Intelligent Grading Assistant system that provides AI-powered automated exam scoring and analysis.

## 🎯 Project Overview

This frontend application provides a comprehensive interface for instructors to:

- Upload scanned or photographed exam papers
- Monitor AI-powered grading progress
- Review and override AI-suggested grades
- Detect plagiarism between student submissions
- Analyze grading statistics and patterns

## 🚀 Features

### 📊 Dashboard
- Real-time statistics overview
- Quick action cards for common tasks
- Recent activity feed
- Score distribution charts
- Grading efficiency metrics

### 📁 File Upload
- Drag-and-drop file upload interface
- Support for multiple image formats (JPG, PNG, PDF)
- Batch file processing
- Real-time upload progress tracking
- File validation and error handling

### 📋 Results Management
- Comprehensive results table with filtering
- Individual exam detail views
- Grade override functionality
- Score confidence indicators
- Export capabilities

### 🔍 Plagiarism Detection
- AI-powered similarity analysis
- Interactive comparison views
- Risk assessment indicators
- Case management workflow
- Statistical reporting

## 🛠️ Technical Stack

- **Frontend Framework**: React 18.2.0
- **UI Library**: Material-UI (MUI) 5.14.0
- **Routing**: React Router DOM 6.8.0
- **HTTP Client**: Axios 1.6.0
- **File Upload**: React Dropzone 14.2.3
- **Charts**: Chart.js & React ChartJS 2
- **Notifications**: React Toastify 9.1.3
- **Icons**: Material Icons
- **Styling**: Emotion for CSS-in-JS

## 📦 Installation

### Prerequisites
- Node.js (version 16.0 or higher)
- npm or yarn package manager

### Setup
1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd intelligent-grading-assistant-frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   # or
   yarn install
   ```

3. Create environment file:
   ```bash
   cp .env.example .env.local
   ```

4. Update environment variables in `.env.local`:
   ```env
   REACT_APP_API_URL=http://localhost:8000
   REACT_APP_ENVIRONMENT=development
   ```

5. Start the development server:
   ```bash
   npm start
   # or
   yarn start
   ```

6. Open your browser and navigate to `http://localhost:3000`

## 🏗️ Project Structure

```
src/
├── components/           # React components
│   ├── Dashboard.js      # Main dashboard component
│   ├── Navigation.js     # Sidebar navigation
│   ├── UploadExam.js     # File upload interface
│   ├── ViewResults.js    # Results management
│   └── PlagiarismDetector.js # Plagiarism analysis
├── services/            # API service layer
│   └── api.js           # HTTP client configuration
├── styles/              # Styling and themes
│   ├── theme.js         # MUI theme configuration
│   └── global.css       # Global CSS styles
├── utils/               # Utility functions
│   ├── constants.js     # Application constants
│   └── helpers.js       # Helper functions
├── App.js               # Main application component
└── index.js             # Application entry point
```

## 🔧 Available Scripts

- `npm start` - Start development server
- `npm build` - Build for production
- `npm test` - Run tests
- `npm run eject` - Eject from Create React App

## 🚀 Deployment

### Production Build
```bash
npm run build
```

This creates a `build` folder with optimized production files ready for deployment.

### Environment Variables
For production deployment, ensure these environment variables are set:
- `REACT_APP_API_URL` - Backend API URL
- `REACT_APP_ENVIRONMENT` - Environment (production/development)

## 📁 Key Components

### Dashboard (`components/Dashboard.js`)
- Statistics cards with key metrics
- Interactive charts for score distribution
- Quick action buttons
- Recent activity timeline

### UploadExam (`components/UploadExam.js`)
- Drag-and-drop upload interface
- File validation and preview
- Progress tracking
- Exam settings configuration

### ViewResults (`components/ViewResults.js`)
- Results table with sorting and filtering
- Grade override interface
- Individual submission details
- Export functionality

### PlagiarismDetector (`components/PlagiarismDetector.js`)
- Similarity analysis interface
- Case management system
- Detailed comparison views
- Status tracking

## 🔌 API Integration

The frontend communicates with a FastAPI backend through defined service modules:

- **examService** - Exam upload and management
- **gradingService** - Grade processing and overrides
- **plagiarismService** - Plagiarism detection and analysis
- **ocrService** - Optical Character Recognition
- **aiService** - AI/ML model interactions

### Error Handling
- Global error interceptors
- User-friendly error messages
- Fallback UI states
- Network error handling

## 🎨 Styling & Theme

### Custom MUI Theme
- Consistent color palette
- Custom component overrides
- Responsive breakpoints
- Accessibility considerations

### Global Styles
- CSS utility classes
- Animation keyframes
- Responsive design helpers
- Print-friendly styles

## 📱 Responsive Design

The application is fully responsive with:
- Mobile-first approach
- Adaptive navigation
- Touch-friendly interactions
- Optimized layouts for tablets and phones

## ♿ Accessibility

- Semantic HTML structure
- ARIA labels and descriptions
- Keyboard navigation support
- Screen reader compatibility
- Color contrast compliance

## 🔒 Security Considerations

- Input validation
- XSS protection
- CSRF token handling
- Secure file upload validation
- Environment variable protection

## 🧪 Testing

### Running Tests
```bash
npm test
```

### Test Coverage
- Unit tests for utility functions
- Integration tests for API services
- Component testing with React Testing Library
- E2E testing scenarios

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

For support and questions:
- Create an issue in the repository
- Contact the development team
- Check the documentation

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🏆 Credits

**Team Members:**
- Aditya Raj Dhakal (Backend Lead)
- Rupak Kunwar (Frontend Lead) 
- Anish Bashyal (AI/ML Lead)

**Course:** CSCI 310: Junior Seminar  
**Instructor:** Dr. Yu Zhang  
**Institution:** [Your University Name]

---

Built with ❤️ for educators and students everywhere.
