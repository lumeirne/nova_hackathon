# CityPulse Report Processing Workflow

## Visual Diagram

```mermaid
graph TD
    A["👤 User Submits Report<br/>POST /api/reports or /api/chat"] -->|Quick Response| B["✅ Ticket Generated<br/>e.g., CP-2026-0001<br/>Status: PROCESSING"]
    
    B -->|"Issue stored in DB"| C["📝 Issue Record Created<br/>- title, description<br/>- location lat/lng<br/>- reporter contact<br/>- images saved to uploads/<br/>- processing_status: pending"]
    
    C -->|Activity Log| D["📋 IssueUpdate#1<br/>action: created<br/>performed_by: citizen"]
    
    D -->|Background Task| E["🚀 Agent Pipeline Starts<br/>processing_status: processing"]
    
    E -->|Stage 1/4| F["🤖 Classifier Agent<br/>Model: amazon.nova-lite-v1<br/>📥 Input: description + images<br/>🔍 Action: Classify issue"]
    
    F -->|Bedrock API Call| G["🌐 Invoke Nova Lite Model<br/>- Generate embeddings<br/>- Analyze text/images<br/>- Output JSON"]
    
    G -->|Response| H["📊 Classification Result<br/>- category: e.g., 'roads'<br/>- sub_category: 'pothole'<br/>- confidence: 0.92<br/>- reasoning: explantion"]
    
    H -->|Update Issue| I["💾 Store Classification<br/>- category<br/>- sub_category<br/>- ai_confidence<br/>- ai_reasoning"]
    
    I -->|Activity Log| J["📋 IssueUpdate#2<br/>action: classified"]
    
    J -->|Stage 2/4| K["🤖 Deduplicator Agent<br/>Model: amazon.nova-embed-multimodal-v1<br/>🔍 Action: Find duplicates"]
    
    K -->|Generate Embeddings| L["🌐 Invoke Nova Embed Model<br/>- Encode description + image<br/>- Returns vector embedding<br/>- dims: ~384-768"]
    
    L -->|Semantic Search| M["🗂️ Query ChromaDB<br/>- Vector similarity search<br/>- Filter by category<br/>- Get top 5 candidates"]
    
    M -->|Similarity Check| N{"Is Similarity<br/>≥ 0.85?<br/>AND Distance<br/>≤ 200m?"}
    
    N -->|YES| O["⚠️ Duplicate Detected<br/>- is_duplicate: true<br/>- duplicate_of_id: original<br/>- similarity_score<br/>- distance_meters"]
    
    N -->|NO| P["✅ Unique Issue<br/>- is_duplicate: false<br/>- cluster_id: new issue"]
    
    O -->|Store in DB| Q["💾 Update Dedup Fields"]
    P -->|Store in DB| Q
    
    Q -->|Add to ChromaDB| R["📦 Store New Embedding<br/>- Add to vector DB<br/>- For future comparisons"]
    
    R -->|Activity Log| S["📋 IssueUpdate#3<br/>action: duplicate_detected<br/>or: unique"]
    
    S -->|Stage 3/4| T["🤖 Prioritizer Agent<br/>Model: amazon.nova-lite-v1<br/>📥 Input: category, location,<br/>report_count"]
    
    T -->|Bedrock API Call| U["🌐 Invoke Nova Lite Model<br/>- Evaluate 5 factors:<br/>&nbsp;&nbsp;• Safety Risk 30%<br/>&nbsp;&nbsp;• Population Impact 25%<br/>&nbsp;&nbsp;• Infrastructure 20%<br/>&nbsp;&nbsp;• Report Frequency 15%<br/>&nbsp;&nbsp;• Time Sensitivity 10%"]
    
    U -->|Response| V["📊 Priority Result<br/>- priority_score: 1-10<br/>- reasoning<br/>- factors dict"]
    
    V -->|Update Issue| W["💾 Store Priority<br/>- priority: 1-10<br/>- priority_reasoning<br/>- priority_factors JSON"]
    
    W -->|Activity Log| X["📋 IssueUpdate#4<br/>action: prioritized"]
    
    X -->|Stage 4/4| Y["🤖 Router Agent<br/>Model: amazon.nova-lite-v1<br/>🔍 Action: Assign dept & SLA"]
    
    Y -->|Load Departments| Z["📚 Query DB<br/>- Fetch all departments<br/>- Build prompt with<br/>  departments list"]
    
    Z -->|Bedrock API Call| AA["🌐 Invoke Nova Lite Model<br/>- Select best department<br/>- Output: dept_name + reasoning"]
    
    AA -->|Response| AB{"Department<br/>Found in DB?"}
    
    AB -->|YES| AC["✅ Department Resolved<br/>- department_id<br/>- department_name"]
    
    AB -->|NO| AD["⚠️ Fallback Logic<br/>- Use CATEGORY_DEPARTMENT_MAP<br/>- Category → Default Dept"]
    
    AD -->|Resolve| AC
    
    AC -->|Calculate SLA| AE["⏱️ SLA Deadline<br/>Priority 8-10 → 24h<br/>Priority 5-7 → 72h<br/>Priority 1-4 → 7 days"]
    
    AE -->|Update Issue| AF["💾 Store Routing<br/>- department_id<br/>- sla_deadline<br/>- routing_reasoning<br/>- processing_status: completed<br/>- processing_time"]
    
    AF -->|Activity Log| AG["📋 IssueUpdate#5<br/>action: routed"]
    
    AG -->|Success| AH["✅ Pipeline Complete<br/>Issue fully processed<br/>Ready for dashboard"]
    
    AH -->|Dashboard UI| AI["📱 Display on CityPulse<br/>- Ticket visible<br/>- Department assigned<br/>- Priority shown<br/>- Status tracked"]
    
    style A fill:#e1f5ff
    style B fill:#c8e6c9
    style E fill:#fff3e0
    style F fill:#f3e5f5
    style K fill:#f3e5f5
    style T fill:#f3e5f5
    style Y fill:#f3e5f5
    style G fill:#ffe0b2
    style L fill:#ffe0b2
    style U fill:#ffe0b2
    style AA fill:#ffe0b2
    style AH fill:#c8e6c9
    style AI fill:#81c784
```

## Workflow Stages Explained

### 1. **User Submission**
- User submits report via POST /api/reports (form upload) or /api/chat (conversational)
- System immediately returns ticket number and processing status
- Response is fast (no AI processing blocking the request)

### 2. **Issue Creation**
- Issue record stored in database with pending status
- Images saved to `backend/uploads/`
- Initial activity log entry created

### 3. **Background Pipeline Trigger**
- Issue enters background processing queue
- Status changes to "processing"
- 4-agent pipeline begins asynchronously

### 4. **Stage 1: Classification**
- **Model:** Amazon Nova Lite v1
- **Input:** Description + images (if present)
- **Output:** Category (8 options), sub-category, confidence (0-1), reasoning
- **Logged:** Classification metrics, duration
- **Stored:** In Issue.category, Issue.sub_category, Issue.ai_confidence

### 5. **Stage 2: Deduplication**
- **Model:** Amazon Nova Multimodal Embeddings
- **Process:**
  1. Generate embedding for new issue
  2. Query ChromaDB for similar issues (top 5)
  3. Check similarity threshold (≥0.85) AND geo-proximity (≤200m)
  4. If match found → mark as duplicate
  5. Store embedding in ChromaDB for future comparisons
- **Logged:** Embedding dimension, ChromaDB results, similarity scores, distances
- **Stored:** In Issue.is_duplicate, Issue.duplicate_of_id, Issue.similarity_score

### 6. **Stage 3: Prioritization**
- **Model:** Amazon Nova Lite v1
- **Factors:** Safety Risk (30%), Population Impact (25%), Infrastructure (20%), Report Frequency (15%), Time Sensitivity (10%)
- **Output:** Priority score 1-10, factor breakdowns, reasoning
- **Logged:** All factor scores
- **Stored:** In Issue.priority, Issue.priority_reasoning, Issue.priority_factors

### 7. **Stage 4: Routing**
- **Model:** Amazon Nova Lite v1 (with fallback)
- **Process:**
  1. Load all departments from database
  2. Ask LLM to recommend best department
  3. If LLM fails or dept not found, use category→department mapping
  4. Calculate SLA deadline based on priority:
     - Priority 8-10 → 24 hours
     - Priority 5-7 → 72 hours
     - Priority 1-4 → 7 days
- **Logged:** Department lookup, SLA calculation, fallback triggers
- **Stored:** In Issue.department_id, Issue.sla_deadline, Issue.routing_reasoning

### 8. **Completion**
- Status changes to "completed" (or "error" if any stage failed)
- Total processing time recorded
- Issue ready for dashboard display

## Key Features

✅ **Asynchronous Processing** - Users get immediate response, no waiting for AI  
✅ **4-Stage AI Pipeline** - Classification → Dedup → Priority → Routing  
✅ **Model Logging** - Every model invocation logged with inputs/outputs  
✅ **Duplicate Detection** - Semantic + geographic proximity checks  
✅ **Vector DB** - ChromaDB stores embeddings for efficient similarity search  
✅ **SLA Automation** - Dynamic deadlines based on priority  
✅ **Activity Trail** - Complete audit log of all changes  
✅ **Fallback Logic** - Router uses category mapping if LLM fails  
✅ **Error Handling** - Pipeline failures captured with error messages  
✅ **Retry Logic** - Agent retries with exponential backoff (up to 3 attempts)

## Log File Reference

All processing is logged to `backend/backend.log`. See [LOGGING_GUIDE.md](LOGGING_GUIDE.md) for how to view and trace logs in real-time.
