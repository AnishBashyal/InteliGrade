# Integration Guide: Frontend + Backend + AI Pipeline

This guide explains how to run the complete system with frontend, backend, and AI pipeline connected.

## Architecture

```
Frontend (React) 
    ↓
Backend (main.py on port 8000)
    ↓
AI Pipeline API (api_server.py on port 8001)
    ↓
Gradio LLM Model (cloud)
```

## Prerequisites

1. **Python dependencies for backend:**
   ```bash
   cd backend
   pip install fastapi uvicorn httpx python-multipart
   ```

2. **Python dependencies for AI pipeline:**
   ```bash
   # In the root directory
   pip install fastapi uvicorn gradio-client transformers torch pillow python-multipart
   ```

3. **Node.js dependencies for frontend:**
   ```bash
   cd frontend
   npm install
   ```

## Running the System

### Step 1: Start the AI Pipeline API

The AI pipeline API runs on port **8001** and handles OCR + LLM grading.

```bash
# In the root directory (where api_server.py is)
python api_server.py
```

Or with uvicorn:
```bash
uvicorn api_server:app --host 0.0.0.0 --port 8001
```

**Note:** Make sure your Gradio URL is set. The default is already configured in `api_server.py`, but you can override it:
```bash
export GRADIO_URL="https://your-model.gradio.live"
python api_server.py
```

### Step 2: Start the Backend

The main backend runs on port **8000** and connects to the AI pipeline.

```bash
cd backend
python main.py
```

Or with uvicorn:
```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Note:** The backend expects the AI pipeline to be at `http://localhost:8001`. You can override this:
```bash
export AI_PIPELINE_URL="http://localhost:8001"
python main.py
```

### Step 3: Start the Frontend

The frontend runs on port **3000** (default React port).

```bash
cd frontend
npm start
```

## Configuration

### Environment Variables

**For AI Pipeline API (`api_server.py`):**
- `GRADIO_URL`: URL of your Gradio-hosted LLM (default: already set in code)
- `OCR_MODEL_DIR`: Path to TrOCR model (default: `"trocr-finetuned-model"`)
- `API_PORT`: Port for AI pipeline API (default: `8001`)

**For Backend (`backend/main.py`):**
- `AI_PIPELINE_URL`: URL of AI pipeline API (default: `"http://localhost:8001"`)

**For Frontend:**
- `REACT_APP_API_URL`: Backend API URL (default: `"http://localhost:8000"`)

## API Endpoints

### Backend (port 8000)

- `GET /api/health` - Health check
- `POST /api/exams/` - Create exam
- `GET /api/exams/` - Get all exams
- `GET /api/exams/{exam_id}` - Get specific exam
- `POST /api/exams/upload` - Upload exam files (triggers OCR + grading)
- `GET /api/grading/results` - Get all grading results
- `POST /api/grading/process/{submission_id}` - Manually trigger grading
- `POST /api/grading/{submission_id}/override` - Override a grade

### AI Pipeline API (port 8001)

- `POST /grade` - Grade a submission (image + question)
- `GET /health` - Health check

## Data Flow

1. **User uploads exam files** → Frontend sends to `POST /api/exams/upload`
2. **Backend receives files** → Saves temporarily, creates submissions
3. **Backend calls AI Pipeline** → Sends image + question to `POST http://localhost:8001/grade`
4. **AI Pipeline processes**:
   - OCR: Extracts text from image using TrOCR
   - LLM Grading: Sends to Gradio-hosted LLM
   - Parsing: Extracts feedback and score
5. **Backend stores results** → Saves grading results in memory
6. **Frontend fetches results** → Calls `GET /api/grading/results`

## Troubleshooting

### Backend can't connect to AI Pipeline

**Error:** `Error calling AI pipeline: Connection refused`

**Solution:**
1. Make sure `api_server.py` is running on port 8001
2. Check that `AI_PIPELINE_URL` environment variable is correct
3. Verify the AI pipeline health endpoint: `curl http://localhost:8001/health`

### AI Pipeline can't connect to Gradio

**Error:** `Error connecting to Gradio server`

**Solution:**
1. Verify your Gradio URL is correct and accessible
2. Check that the Gradio server is running
3. Test the Gradio URL in a browser

### Frontend can't connect to Backend

**Error:** `Cannot connect to backend`

**Solution:**
1. Make sure backend is running on port 8000
2. Check CORS settings (should be enabled)
3. Verify `REACT_APP_API_URL` is set correctly

### OCR Model not found

**Error:** `Error loading OCR model`

**Solution:**
1. Make sure `trocr-finetuned-model/` directory exists
2. Check that all model files are present
3. Verify `OCR_MODEL_DIR` environment variable if using custom path

## Testing the Integration

### 1. Test AI Pipeline API directly:

```bash
curl -X POST "http://localhost:8001/grade" \
  -F "question=What is the difference between a process and a thread?" \
  -F "image=@path/to/test_image.png"
```

### 2. Test Backend:

```bash
# Create exam
curl -X POST "http://localhost:8000/api/exams/" \
  -H "Content-Type: application/json" \
  -d '{"name": "Test Exam", "course": "CSCI 101"}'

# Check health
curl http://localhost:8000/api/health
```

### 3. Test through Frontend:

1. Open `http://localhost:3000`
2. Go to "Upload Exam"
3. Configure exam settings
4. Upload an image file
5. Click "Start Processing"
6. Go to "View Results" to see grading results

## Notes

- **In-Memory Storage**: All data is stored in memory. Restarting the backend will lose all data.
- **File Cleanup**: Temporary image files are cleaned up after processing, but you may want to add a cleanup job for old files.
- **Production**: For production, consider:
  - Using a real database (PostgreSQL) instead of in-memory storage
  - Adding authentication
  - Using background tasks for processing
  - Setting up proper file storage (S3, etc.)
  - Adding rate limiting
  - Using environment variables for all configuration

## Quick Start Script

Create a `start_all.sh` script:

```bash
#!/bin/bash

# Start AI Pipeline API in background
echo "Starting AI Pipeline API on port 8001..."
python api_server.py &
AI_PIPELINE_PID=$!

# Wait a bit for it to start
sleep 2

# Start Backend
echo "Starting Backend on port 8000..."
cd backend
python main.py &
BACKEND_PID=$!

# Wait a bit
sleep 2

# Start Frontend
echo "Starting Frontend on port 3000..."
cd ../frontend
npm start &
FRONTEND_PID=$!

echo "All services started!"
echo "AI Pipeline: http://localhost:8001"
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for user interrupt
trap "kill $AI_PIPELINE_PID $BACKEND_PID $FRONTEND_PID" EXIT
wait
```

Make it executable:
```bash
chmod +x start_all.sh
./start_all.sh
```

