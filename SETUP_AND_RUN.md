# CityPulse: Setup & Run Guide

Complete instructions for running the CityPulse backend and frontend locally.

---

## 📋 Prerequisites

- **Python 3.10+** (for backend)
- **Node.js 18+** (for frontend)
- **npm or yarn** (package manager for frontend)
- **Git** (version control)
- **AWS Credentials** (for Amazon Bedrock access)

---

## 🗂️ Project Structure

```
nova_hackathon/
├── backend/                    # FastAPI REST API
│   ├── app/
│   │   ├── main.py            # FastAPI app entry point
│   │   ├── config.py          # Configuration & env vars
│   │   ├── database.py        # SQLAlchemy setup
│   │   ├── logging_config.py  # Centralized logging
│   │   ├── agents/            # AI pipeline agents
│   │   ├── models/            # Database models & schemas
│   │   ├── routers/           # API endpoints
│   │   └── services/          # Business logic
│   ├── tests/                 # Unit & integration tests
│   ├── pyproject.toml         # Python dependencies
│   └── requirements.txt        # Python packages
├── frontend/                   # Next.js React app
│   ├── app/
│   │   ├── page.tsx           # Home page
│   │   ├── dashboard/         # Dashboard pages
│   │   ├── issues/            # Issues pages
│   │   └── components/        # React components
│   ├── lib/
│   │   ├── api.ts             # API client
│   │   └── types.ts           # TypeScript types
│   ├── package.json           # Node dependencies
│   └── tsconfig.json          # TypeScript config
├── LOGGING_GUIDE.md           # How to view logs
├── WORKFLOW_DIAGRAM.md        # Visual workflow
└── SETUP_AND_RUN.md          # This file
```

---

## 🚀 Backend Setup

### Step 1: Navigate to Backend Directory
```powershell
cd backend
```

### Step 2: Create Python Virtual Environment
```powershell
# Windows
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
```powershell
pip install -r requirements.txt
```

Or if using poetry:
```powershell
poetry install
```

### Step 4: Set Up Environment Variables

Create a `.env` file in the `backend/` directory:

```bash
# Database
DATABASE_URL=sqlite:///citypulse.db

# ChromaDB Vector Store
CHROMA_PERSIST_DIR=./chroma_data

# AWS & Bedrock
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_key_here
AWS_SECRET_ACCESS_KEY=your_secret_here

# Model IDs (Amazon Bedrock)
NOVA_LITE_MODEL_ID=amazon.nova-lite-v1:0
NOVA_EMBED_MODEL_ID=amazon.nova-embed-multimodal-v1:0

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# Agent Pipeline
MAX_AGENT_RETRIES=3
SIMILARITY_THRESHOLD=0.85
DISTANCE_THRESHOLD_METERS=200

# Upload Limits
MAX_UPLOAD_SIZE_MB=10
MAX_IMAGES_PER_REPORT=5
```

### Step 5: Run Database Migrations & Seed Data
```powershell
# Database initialization happens automatically on first run
# The backend will create tables and seed departments
```

### Step 6: Start Backend Server
```powershell
# From backend/ directory
python -m app.main

# Or using uvicorn directly:
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Expected Output:**
```
2026-03-16 12:34:56.123 [INFO] app.main: CityPulse backend starting...
2026-03-16 12:34:56.234 [INFO] app.main: Log file: D:/Doc/nova hackathon/backend/backend.log
2026-03-16 12:34:57.456 [INFO] app.main: ✅ Database initialised and seeded.
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Press CTRL+C to quit
```

Backend is now running at: **http://localhost:8000**

---

## 🎨 Frontend Setup

### Step 1: Navigate to Frontend Directory
```powershell
cd frontend
```

### Step 2: Install Dependencies
```powershell
npm install
# or
yarn install
```

### Step 3: Set Up Environment Variables

Create a `.env.local` file in the `frontend/` directory:

```bash
# Backend API URL
NEXT_PUBLIC_API_URL=http://localhost:8000

# Optional: Analytics, etc.
```

### Step 4: Start Frontend Development Server
```powershell
npm run dev
# or
yarn dev
```

**Expected Output:**
```
> frontend@0.1.0 dev
> next dev

  ▲ Next.js 15.x.x
  ▲ Local:        http://localhost:3000
  ▲ Environments: .env.local
```

Frontend is now running at: **http://localhost:3000**

---

## 🧪 Testing

### Backend Unit Tests
```powershell
cd backend

# Run all tests
pytest

# Run specific test file
pytest tests/agents/test_classifier.py

# Run with verbose output
pytest -v

# Coverage report
pytest --cov=app
```

### Backend Integration Tests
```powershell
# Full end-to-end test
pytest tests/e2e/test_integration.py -v
```

### Frontend Tests
```powershell
cd frontend

# Run Jest tests
npm test

# Watch mode
npm test -- --watch
```

---

## 📡 API Endpoints

### Base URL
```
http://localhost:8000/api
```

### Health Check
```bash
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "CityPulse API"
}
```

---

## 📝 Report Submission Endpoints

### 1. Submit Report with File Upload

**Endpoint:** `POST /api/reports`

**Request (multipart/form-data):**
```bash
curl -X POST http://localhost:8000/api/reports \
  -F "description=Pothole on Main Street near the coffee shop" \
  -F "latitude=40.7128" \
  -F "longitude=-74.0060" \
  -F "address=Main Street, NY" \
  -F "reporter_name=John Doe" \
  -F "reporter_email=john@example.com" \
  -F "reporter_phone=+1-555-1234" \
  -F "images=@pothole.jpg" \
  -F "images=@damage.jpg"
```

**Response:**
```json
{
  "ticket_number": "CP-2026-0001",
  "status": "processing",
  "estimated_processing_time": 10.0
}
```

**Notes:**
- `latitude` & `longitude` are required
- Max 5 images per report
- Max 10MB per image
- Allowed formats: JPEG, PNG, WebP, GIF
- Reporter info is optional (can submit anonymously)

---

### 2. Chat Interface (Conversational Reporting)

**Endpoint:** `POST /api/chat`

**Request:**
```bash
# Step 1: Describe the issue
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-123",
    "message": "There is a broken traffic light at the corner of 5th and Main",
    "context": {}
  }'
```

**Response:**
```json
{
  "reply": "Thank you for the description! 📸\n\nWould you like to attach any photos of the issue? You can drag-and-drop images or skip this step by typing 'skip'.",
  "next_step": "images",
  "collected_data": {
    "description": "There is a broken traffic light at the corner of 5th and Main"
  }
}
```

**Step 2: Provide Images (or skip)**
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-123",
    "message": "skip",
    "context": {}
  }'
```

**Response:**
```json
{
  "reply": "Great! Now I need the location. 📍\n\nYou can either:\n1. Allow location access for GPS coordinates\n2. Type an address\n3. Place a pin on the map\n\nPlease provide the location of the issue.",
  "next_step": "location",
  "collected_data": {}
}
```

**Step 3: Provide Location**
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-123",
    "message": "5th and Main Street",
    "context": {
      "location": {
        "lat": 40.7128,
        "lng": -74.0060,
        "address": "5th and Main Street"
      }
    }
  }'
```

**Step 4: Provide Contact Info (or skip)**
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-123",
    "message": "John Doe",
    "context": {}
  }'
```

**Final Response:**
```json
{
  "reply": "✅ Your report has been submitted successfully!\n\n🎫 **Ticket Number: CP-2026-0002**\n\nOur AI agents are now classifying, prioritizing, and routing your issue. You'll receive updates soon. Thank you for helping make our city better!",
  "next_step": "description",
  "collected_data": {}
}
```

---

## 📊 Query Endpoints

### Get All Issues

**Endpoint:** `GET /api/issues`

**Query Parameters:**
- `status` (optional): `open`, `in_progress`, `resolved`
- `category` (optional): `roads`, `water`, `lighting`, `sanitation`, `parks`, `traffic`, `buildings`, `other`
- `priority_min` (optional): Min priority (1-10)
- `priority_max` (optional): Max priority (1-10)
- `skip` (optional): Pagination offset (default: 0)
- `limit` (optional): Pagination limit (default: 20)

**Example:**
```bash
curl "http://localhost:8000/api/issues?category=roads&priority_min=7&limit=10"
```

**Response:**
```json
[
  {
    "id": "abc-123",
    "ticket_number": "CP-2026-0001",
    "title": "Pothole on Main Street...",
    "description": "Pothole on Main Street near the coffee shop",
    "category": "roads",
    "sub_category": "pothole",
    "priority": 7,
    "status": "open",
    "department_id": "dept-456",
    "created_at": "2026-03-16T12:35:01Z",
    "updated_at": "2026-03-16T12:36:15Z"
  }
]
```

---

### Get Single Issue

**Endpoint:** `GET /api/issues/{issue_id}`

**Example:**
```bash
curl http://localhost:8000/api/issues/abc-123
```

**Response:**
```json
{
  "id": "abc-123",
  "ticket_number": "CP-2026-0001",
  "title": "Pothole on Main Street...",
  "description": "Pothole on Main Street near the coffee shop",
  "category": "roads",
  "sub_category": "pothole",
  "ai_confidence": 0.92,
  "ai_reasoning": "Clear pothole damage visible in image",
  "priority": 7,
  "priority_reasoning": "High traffic area, safety risk to cyclists",
  "priority_factors": {
    "safety_risk": 8.0,
    "population_impact": 6.0,
    "infrastructure_criticality": 7.0,
    "report_frequency": 1.0,
    "time_sensitivity": 6.0
  },
  "status": "open",
  "is_duplicate": false,
  "duplicate_of_id": null,
  "similarity_score": 0.0,
  "department_id": "dept-456",
  "department_name": "Roads & Transportation",
  "sla_deadline": "2026-03-17T12:35:01Z",
  "reporter_name": "John Doe",
  "reporter_email": "john@example.com",
  "latitude": 40.7128,
  "longitude": -74.0060,
  "address": "Main Street, NY",
  "images": ["/uploads/abc-123-pothole1.jpg", "/uploads/abc-123-pothole2.jpg"],
  "processing_status": "completed",
  "processing_time": 54.23,
  "created_at": "2026-03-16T12:35:01Z",
  "updated_at": "2026-03-16T12:36:15Z",
  "updates": [
    {
      "id": "upd-1",
      "action": "created",
      "details": "Issue report submitted by citizen.",
      "performed_by": "citizen",
      "created_at": "2026-03-16T12:35:01Z"
    },
    {
      "id": "upd-2",
      "action": "classified",
      "details": "Category: roads/pothole (confidence: 0.92)",
      "performed_by": "ai_pipeline",
      "created_at": "2026-03-16T12:35:15Z"
    },
    {
      "id": "upd-3",
      "action": "duplicate_detected",
      "details": "Unique issue, no duplicates found",
      "performed_by": "ai_pipeline",
      "created_at": "2026-03-16T12:35:27Z"
    },
    {
      "id": "upd-4",
      "action": "prioritized",
      "details": "Priority: 7/10",
      "performed_by": "ai_pipeline",
      "created_at": "2026-03-16T12:35:40Z"
    },
    {
      "id": "upd-5",
      "action": "routed",
      "details": "Routed to Roads & Transportation, SLA: 2026-03-17T12:35:01Z",
      "performed_by": "ai_pipeline",
      "created_at": "2026-03-16T12:36:15Z"
    }
  ]
}
```

---

### Get Issue Activity Updates

**Endpoint:** `GET /api/issues/{issue_id}/updates`

**Response:**
```json
[
  {
    "id": "upd-1",
    "action": "created",
    "details": "Issue report submitted by citizen.",
    "performed_by": "citizen",
    "created_at": "2026-03-16T12:35:01Z"
  },
  {
    "id": "upd-2",
    "action": "classified",
    "details": "Category: roads/pothole (confidence: 0.92)",
    "performed_by": "ai_pipeline",
    "created_at": "2026-03-16T12:35:15Z"
  }
]
```

---

### Get Dashboard Summary

**Endpoint:** `GET /api/dashboard`

**Response:**
```json
{
  "total_issues": 42,
  "open_issues": 28,
  "in_progress": 10,
  "resolved": 4,
  "average_processing_time": 54.3,
  "issues_by_category": {
    "roads": 12,
    "water": 8,
    "lighting": 5,
    "sanitation": 4,
    "parks": 3,
    "traffic": 7,
    "buildings": 2,
    "other": 1
  },
  "issues_by_priority": {
    "8-10": 5,
    "5-7": 18,
    "1-4": 19
  },
  "recent_issues": [
    { "ticket_number": "CP-2026-0042", "status": "open", "priority": 8 },
    { "ticket_number": "CP-2026-0041", "status": "in_progress", "priority": 6 }
  ]
}
```

---

### Get Departments

**Endpoint:** `GET /api/departments`

**Response:**
```json
[
  {
    "id": "dept-1",
    "name": "Roads & Transportation",
    "description": "Handles road maintenance, traffic, signage",
    "contact_email": "roads@citypulse.gov",
    "categories": ["roads", "traffic"]
  },
  {
    "id": "dept-2",
    "name": "Water & Sewage",
    "description": "Manages water supply and sewage systems",
    "contact_email": "water@citypulse.gov",
    "categories": ["water"]
  },
  {
    "id": "dept-3",
    "name": "Street Lighting",
    "description": "Maintains street lights and public lighting",
    "contact_email": "lighting@citypulse.gov",
    "categories": ["lighting"]
  }
]
```

---

## 📱 Frontend Pages

Once frontend is running at http://localhost:3000:

| Page | URL | Purpose |
|------|-----|---------|
| Home | `/` | Landing page with feature highlights |
| New Report | `/report` | Form-based report submission |
| Chat Report | `/chat` | Conversational report submission |
| Dashboard | `/dashboard` | Issue overview, stats, filters |
| Issues List | `/issues` | Browsable list of all issues |
| Issue Detail | `/issues/[id]` | Single issue view with activity trail |
| Department Map | `/map` | Geographic visualization |
| Reports | `/report` | Report history |

---

## 🐛 Troubleshooting

### Backend won't start

**Error:** `ModuleNotFoundError: No module named 'app'`

**Solution:**
```powershell
# Make sure you're in the backend/ directory
cd backend

# Reinstall dependencies
pip install -r requirements.txt
```

**Error:** `sqlite3.OperationalError: database is locked`

**Solution:**
```powershell
# Remove old database and let it recreate
rm citypulse.db

# Restart backend
python -m app.main
```

---

### Frontend won't start

**Error:** `Module not found: Can't resolve '@/lib/api'`

**Solution:**
```powershell
cd frontend
npm install
npm run dev
```

---

### AWS Bedrock connection fails

**Error:** `An error occurred (ValidationException) when calling the InvokeModel operation`

**Solution:**
1. Verify AWS credentials in `.env`:
   ```bash
   AWS_ACCESS_KEY_ID=your_key
   AWS_SECRET_ACCESS_KEY=your_secret
   AWS_REGION=us-east-1
   ```

2. Test credentials:
   ```bash
   aws bedrock list-foundation-models --region us-east-1
   ```

3. Ensure you have Bedrock access in your AWS account

---

### Embedding generation fails

**Error:** `Model not found: amazon.nova-embed-multimodal-v1:0`

**Solution:**
1. Check AWS region supports this model (us-east-1, us-west-2, etc.)
2. Verify model ID in `.env` matches available models
3. Check Bedrock API documentation for current model IDs

---

## 📋 Development Workflow

### 1. Watch Logs While Testing
```powershell
# Terminal 1: Backend
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.main

# Terminal 2: Tail logs
Get-Content .\backend.log -Wait -Tail 50

# Terminal 3: Submit test report
curl -X POST http://localhost:8000/api/reports \
  -F "description=Test issue" \
  -F "latitude=40.7128" \
  -F "longitude=-74.0060" \
  -F "reporter_name=Tester"
```

### 2. Frontend Development
```powershell
# Terminal 1: Frontend dev server
cd frontend
npm run dev

# Terminal 2: Browser
# Open http://localhost:3000 and use HMR (hot reload)
```

### 3. Run Tests
```powershell
cd backend
pytest -v --tb=short
```

---

## 📚 Additional Resources

- [Logging Guide](LOGGING_GUIDE.md) — How to view and search logs
- [Workflow Diagram](WORKFLOW_DIAGRAM.md) — Visual pipeline overview
- [AWS Bedrock Docs](https://docs.aws.amazon.com/bedrock/)
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Next.js Docs](https://nextjs.org/docs)
- [ChromaDB Docs](https://docs.trychroma.com/)

---

## 🎯 Quick Start (TL;DR)

```powershell
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Create .env file with AWS credentials
python -m app.main

# Frontend (in new terminal)
cd frontend
npm install
npm run dev

# Submit test report
curl -X POST http://localhost:8000/api/reports \
  -F "description=Pothole" \
  -F "latitude=40.7128" \
  -F "longitude=-74.0060"

# View in browser
# Backend: http://localhost:8000
# Frontend: http://localhost:3000
# Logs: backend/backend.log
```
