# CityPulse Logging Guide

## 📋 Overview
All backend processing—from report submission through all 4 AI agent stages—is now logged to a single rotating file with console output.

---

## 🗂️ Log File Location

**Main Log File:** `backend/backend.log`

- **Auto-rotates** when it exceeds 5MB
- **Keeps 3 backup files** (backend.log.1, backend.log.2, backend.log.3)
- **Encoding:** UTF-8
- **Format:** `YYYY-MM-DD HH:MM:SS [LEVEL] module.name: message`

---

## 🚀 What Gets Logged

### 1. **Application Startup** (`app.main`)
```
2026-03-16 12:34:56.123 [INFO] app.main: CityPulse backend starting...
2026-03-16 12:34:56.234 [INFO] app.main: Log file: D:/Doc/nova hackathon/backend/backend.log
2026-03-16 12:34:57.456 [INFO] app.main: ✅ Database initialised and seeded.
```

### 2. **Report Submission** (`app.routers.reports`)
```
2026-03-16 12:35:01.123 [INFO] app.routers.reports: Incoming report submission: has_contact=True image_count=2
2026-03-16 12:35:01.234 [INFO] app.routers.reports: Saved 2 image(s) for new report
2026-03-16 12:35:01.345 [INFO] app.routers.reports: Issue created: issue_id=abc-123 ticket=CP-2026-0001
2026-03-16 12:35:01.456 [INFO] app.routers.reports: Issue persisted and initial activity log stored: issue_id=abc-123
2026-03-16 12:35:01.567 [INFO] app.routers.reports: Pipeline background task queued: issue_id=abc-123
```

### 3. **Pipeline Processing** (`app.agents.pipeline`)

#### Pipeline Start
```
2026-03-16 12:35:02.111 [INFO] app.agents.pipeline: Pipeline started: issue_id=abc-123
2026-03-16 12:35:02.222 [INFO] app.agents.pipeline: Issue marked processing: issue_id=abc-123 ticket=CP-2026-0001
```

#### Stage 1: Classification
```
2026-03-16 12:35:02.333 [INFO] app.agents.pipeline: Stage 1/4 classification started: issue_id=abc-123
2026-03-16 12:35:15.444 [INFO] app.agents.pipeline: Stage 1/4 classification completed: issue_id=abc-123 category=roads/pothole confidence=0.92 duration=13.11s
```

**Agent Logs** (`app.agents.classifier`)
```
2026-03-16 12:35:02.334 [INFO] app.agents.classifier: Classifier loaded 2 image(s) for ticket CP-2026-0001
2026-03-16 12:35:02.345 [INFO] app.agents.classifier: Classifier invoking model amazon.nova-lite-v1:0 for ticket CP-2026-0001
2026-03-16 12:35:02.456 [DEBUG] app.agents.classifier: Classifier model response received for ticket CP-2026-0001
2026-03-16 12:35:02.567 [INFO] app.agents.classifier: Classifier parsed response for ticket CP-2026-0001: roads/pothole
2026-03-16 12:35:02.678 [INFO] app.agents.classifier: Classifier completed for ticket CP-2026-0001 (confidence: 0.92)
```

#### Stage 2: Deduplication
```
2026-03-16 12:35:16.555 [INFO] app.agents.pipeline: Stage 2/4 deduplication started: issue_id=abc-123
2026-03-16 12:35:28.666 [INFO] app.agents.pipeline: Stage 2/4 deduplication completed: issue_id=abc-123 is_duplicate=False similarity=0.00 duration=12.11s
```

**Agent Logs** (`app.agents.deduplicator`)
```
2026-03-16 12:35:16.556 [INFO] app.agents.deduplicator: Deduplicator starting for ticket CP-2026-0001, category roads
2026-03-16 12:35:16.667 [INFO] app.agents.deduplicator: Deduplicator generating embedding using model amazon.nova-embed-multimodal-v1:0 for ticket CP-2026-0001
2026-03-16 12:35:16.778 [DEBUG] app.agents.deduplicator: Deduplicator embedding generated (dim: 1024) for ticket CP-2026-0001
2026-03-16 12:35:16.889 [INFO] app.agents.deduplicator: Deduplicator querying ChromaDB (threshold=0.85, distance=200m) for ticket CP-2026-0001
2026-03-16 12:35:17.001 [INFO] app.agents.deduplicator: Deduplicator ChromaDB returned 3 potential matches for ticket CP-2026-0001
2026-03-16 12:35:17.112 [DEBUG] app.agents.deduplicator: Deduplicator checking match 1: similarity=0.78 vs threshold=0.85
2026-03-16 12:35:17.223 [DEBUG] app.agents.deduplicator: Deduplicator checking match 2: similarity=0.72 vs threshold=0.85
2026-03-16 12:35:17.334 [INFO] app.agents.deduplicator: Deduplicator storing embedding in ChromaDB for ticket CP-2026-0001
2026-03-16 12:35:17.445 [INFO] app.agents.deduplicator: Deduplicator result for ticket CP-2026-0001: UNIQUE (no duplicates found)
```

#### Stage 3: Prioritization
```
2026-03-16 12:35:29.777 [INFO] app.agents.pipeline: Stage 3/4 prioritization started: issue_id=abc-123
2026-03-16 12:35:42.888 [INFO] app.agents.pipeline: Stage 3/4 prioritization completed: issue_id=abc-123 priority=7 duration=13.11s
```

**Agent Logs** (`app.agents.prioritizer`)
```
2026-03-16 12:35:29.778 [INFO] app.agents.prioritizer: Prioritizer starting for ticket CP-2026-0001, report_count=1
2026-03-16 12:35:29.889 [INFO] app.agents.prioritizer: Prioritizer invoking model amazon.nova-lite-v1:0 for ticket CP-2026-0001
2026-03-16 12:35:29.990 [DEBUG] app.agents.prioritizer: Prioritizer model response received for ticket CP-2026-0001
2026-03-16 12:35:30.101 [INFO] app.agents.prioritizer: Prioritizer result for ticket CP-2026-0001: priority=7/10, factors={'safety_risk': 8, 'population_impact': 6, 'infrastructure_criticality': 7, 'report_frequency': 1, 'time_sensitivity': 6}
```

#### Stage 4: Routing
```
2026-03-16 12:35:43.999 [INFO] app.agents.pipeline: Stage 4/4 routing started: issue_id=abc-123
2026-03-16 12:35:56.001 [INFO] app.agents.pipeline: Stage 4/4 routing completed: issue_id=abc-123 department=Roads & Transportation duration=13.002s
```

**Agent Logs** (`app.agents.router`)
```
2026-03-16 12:35:44.000 [INFO] app.agents.router: Router starting for ticket CP-2026-0001, priority=7/10
2026-03-16 12:35:44.111 [DEBUG] app.agents.router: Router loaded 8 departments from database
2026-03-16 12:35:44.222 [INFO] app.agents.router: Router invoking model amazon.nova-lite-v1:0 for ticket CP-2026-0001
2026-03-16 12:35:44.333 [DEBUG] app.agents.router: Router model response received for ticket CP-2026-0001
2026-03-16 12:35:44.444 [INFO] app.agents.router: Router LLM decision for ticket CP-2026-0001: department='Roads & Transportation'
2026-03-16 12:35:44.555 [INFO] app.agents.router: Router SLA deadline for ticket CP-2026-0001: 2026-03-17T12:35:44+00:00 (priority=7)
2026-03-16 12:35:44.666 [INFO] app.agents.router: Router completed for ticket CP-2026-0001: assigned to Roads & Transportation
```

#### Pipeline Complete
```
2026-03-16 12:35:56.102 [INFO] app.agents.pipeline: Pipeline completed successfully: issue_id=abc-123 total_duration=54.00s
```

---

## 🔍 How to Tail Live Logs

### **On Windows (PowerShell):**
```powershell
Get-Content .\backend\backend.log -Wait -Tail 50
```

This will display the last 50 lines and update in real-time as new log entries are written.

### **On Linux/macOS:**
```bash
tail -f backend/backend.log
```

---

## 🎯 Using Logs to Trace a Report

### Example: Trace ticket CP-2026-0001
```powershell
# Find all log entries for a specific ticket:
Select-String -Path .\backend\backend.log -Pattern "CP-2026-0001"

# Output:
# Line 45: ...Incoming report submission... 
# Line 48: Issue created: issue_id=abc-123 ticket=CP-2026-0001
# Line 51: Pipeline background task queued: issue_id=abc-123
# Line 54: Classifier invoking model... CP-2026-0001
# Line 67: Stage 1/4 classification completed... CP-2026-0001
# Line 78: Deduplicator starting... CP-2026-0001
# etc.
```

### Example: Find all duplicate detections
```powershell
Select-String -Path .\backend\backend.log -Pattern "Duplicate Detected|DUPLICATE"
```

### Example: Find slow agents (duration > 15s)
```powershell
Select-String -Path .\backend\backend.log -Pattern "duration=.*[1-9][5-9]\..*s"
```

### Example: Find errors
```powershell
Select-String -Path .\backend\backend.log -Pattern "\[ERROR\]|\[WARNING\]"
```

---

## 📊 Log Levels

| Level | Color | When Used |
|-------|-------|-----------|
| **DEBUG** | Gray | Detailed technical info (embeddings, DB queries) |
| **INFO** | Green | Normal operations (agent start/end, issue created) |
| **WARNING** | Orange | Recoverable issues (invalid category, fallback logic, no duplicates) |
| **ERROR** | Red | Failures (model errors, DB errors, pipeline failure) |

---

## 📝 Log Anatomy

Each log line contains:

1. **Timestamp:** `2026-03-16 12:35:44.123` (UTC-aware)
2. **Level:** `[INFO]`, `[DEBUG]`, `[WARNING]`, `[ERROR]`
3. **Logger Name:** `app.agents.classifier`, `app.routers.reports`, etc.
4. **Message:** Context-specific text with variables

Example:
```
2026-03-16 12:35:44.444 [INFO] app.agents.router: Router LLM decision for ticket CP-2026-0001: department='Roads & Transportation'
                                                  └─ module ────────────────────────── message ────────────────────────────┘
```

---

## 🛠️ Configuration

**File:** `backend/app/logging_config.py`

- **Log File Path:** `backend/backend.log`
- **Max File Size:** 5 MB
- **Backup Files:** 3 (rotating)
- **Format:** `%(asctime)s [%(levelname)s] %(name)s: %(message)s`
- **Console?** Yes (stdout + file)

To change these settings, edit `logging_config.py` and restart the backend.

---

## 🐛 Debugging Checklist

When troubleshooting a report:

- [ ] Check **report submission** logs (look for `Incoming report submission`)
- [ ] Verify **issue creation** (look for `Issue created: issue_id=...`)
- [ ] Check **pipeline queuing** (look for `Pipeline background task queued`)
- [ ] Trace **each agent stage** (look for `Stage 1/4`, `Stage 2/4`, etc.)
- [ ] Check for **errors** (look for `[ERROR]` or `[WARNING]`)
- [ ] Check **model invocation** (look for `invoking model`)
- [ ] Check **embedding operations** (look for `embedding generated`)
- [ ] Check **ChromaDB queries** (look for `ChromaDB returned`)
- [ ] Check **final status** (look for `Pipeline completed successfully`)

---

## 📋 Log File Rotation

When `backend.log` reaches 5 MB:
1. Automatically renamed to `backend.log.1`
2. New `backend.log` is created
3. Old files rotate: `.log.1` → `.log.2` → `.log.3`
4. `.log.3` is deleted

This ensures logs don't consume unlimited disk space while maintaining history.

---

## 🎓 Quick Start

### To view live logs while testing:
```powershell
# Terminal 1: Start the backend
python backend/app/main.py

# Terminal 2: Tail logs
Get-Content .\backend\backend.log -Wait -Tail 50
```

### To submit a test report and watch logs:
```powershell
# Terminal 3: Submit report
curl -X POST http://localhost:8000/api/reports `
  -F "description=Pothole on Main Street" `
  -F "latitude=40.7128" `
  -F "longitude=-74.0060" `
  -F "reporter_name=John"

# Watch Terminal 2 for real-time logs
```

---

## 📞 Questions?

All logging happens centrally in `backend/backend.log`. No need to check multiple files or services.
