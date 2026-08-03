# Architecture Overview

Visual guide to how the two-mode query optimization system works.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         User Interface                          │
│                      (Browser - Port 5001)                      │
└────────────────┬───────────────────────────┬────────────────────┘
                 │                           │
                 │  1. Submit Query          │  2. Display Results
                 ▼                           ▲
┌─────────────────────────────────────────────────────────────────┐
│                        Flask Backend                            │
│                      (Python - Port 5001)                       │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │  app.py - Main API Endpoint: /api/analyze               │  │
│  │                                                          │  │
│  │  Query received → Check for "EXPLAIN ANALYZE" prefix    │  │
│  │                                                          │  │
│  │  ┌───────────────────┐    ┌──────────────────────┐     │  │
│  │  │   Sample Mode?    │    │ EXPLAIN ANALYZE Mode?│     │  │
│  │  │  (No DB needed)   │    │   (DB required)      │     │  │
│  │  └────────┬──────────┘    └──────────┬───────────┘     │  │
│  │           │                           │                  │  │
│  │           ▼                           ▼                  │  │
│  │  ┌────────────────┐       ┌────────────────────────┐   │  │
│  │  │ QueryAnalyzer  │       │  DatabaseConnector     │   │  │
│  │  │  .analyze()    │       │   .get_explain()       │   │  │
│  │  │                │       │                        │   │  │
│  │  │ Pattern-based  │       │ Execute EXPLAIN        │   │  │
│  │  │ suggestions    │       │ ANALYZE on database    │   │  │
│  │  └────────┬───────┘       └──────────┬─────────────┘   │  │
│  │           │                           │                  │  │
│  │           │                           ▼                  │  │
│  │           │                ┌────────────────────────┐   │  │
│  │           │                │   QueryAnalyzer        │   │  │
│  │           │                │   .enhance_            │   │  │
│  │           │                │    suggestions_        │   │  │
│  │           │                │     with_explain()     │   │  │
│  │           │                │                        │   │  │
│  │           │                │  Parse execution plan  │   │  │
│  │           │                │  Generate data-driven  │   │  │
│  │           │                │  suggestions           │   │  │
│  │           │                └──────────┬─────────────┘   │  │
│  │           │                           │                  │  │
│  │           └──────────┬────────────────┘                  │  │
│  │                      │                                   │  │
│  │                      ▼                                   │  │
│  │           ┌──────────────────────┐                      │  │
│  │           │  Merge suggestions   │                      │  │
│  │           │  Return JSON response│                      │  │
│  │           └──────────────────────┘                      │  │
│  └─────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                               │
                               ▼
                    ┌────────────────────┐
                    │  PostgreSQL DB     │
                    │  (Optional)        │
                    │                    │
                    │  - EXPLAIN ANALYZE │
                    │  - Table stats     │
                    │  - Index info      │
                    └────────────────────┘
```

---

## Data Flow: Sample Mode

```
User Input
    │
    ├─ "SELECT * FROM users WHERE email = 'test@example.com'"
    │
    ▼
Frontend (app.js)
    │
    ├─ POST /api/analyze
    ├─ { "query": "SELECT * FROM users WHERE email = 'test@example.com'" }
    │
    ▼
Backend (app.py)
    │
    ├─ Detect mode: "sample" (no EXPLAIN ANALYZE prefix)
    │
    ▼
QueryAnalyzer.analyze()
    │
    ├─ Parse query with sqlparse
    ├─ Extract: tables, columns, WHERE conditions
    ├─ Run optimization rules:
    │   ├─ Check SELECT *
    │   ├─ Check missing WHERE
    │   ├─ Check missing indexes
    │   ├─ Check implicit conversions
    │   ├─ Check OR conditions
    │   ├─ Check functions in WHERE
    │   ├─ Check subqueries
    │   ├─ Check join order
    │   └─ Check N+1 patterns
    │
    ▼
Generate Response
    │
    ├─ {
    │    "mode": "sample",
    │    "success": true,
    │    "query_type": "SELECT",
    │    "tables": ["users"],
    │    "columns": ["*"],
    │    "where_conditions": ["email = 'test@example.com'"],
    │    "complexity_score": 15,
    │    "suggestions": [
    │      {
    │        "severity": "warning",
    │        "category": "Performance",
    │        "title": "Avoid SELECT *",
    │        "description": "...",
    │        "recommendation": "...",
    │        "impact": "Medium"
    │      },
    │      {
    │        "severity": "info",
    │        "category": "Indexing",
    │        "title": "Consider index on 'email'",
    │        "description": "...",
    │        "recommendation": "CREATE INDEX idx_users_email ON users(email);",
    │        "impact": "High"
    │      }
    │    ],
    │    "optimized_query": "...",
    │    "formatted_query": "..."
    │  }
    │
    ▼
Frontend Display
    │
    ├─ Show mode indicator: "Sample Query Mode"
    ├─ Display suggestions (5 found)
    ├─ Show original vs optimized query
    └─ No EXPLAIN visualization (not run)
```

---

## Data Flow: EXPLAIN ANALYZE Mode

```
User Input
    │
    ├─ "EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'test@example.com'"
    │
    ▼
Frontend (app.js)
    │
    ├─ POST /api/analyze
    ├─ { "query": "EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'test@example.com'" }
    │
    ▼
Backend (app.py)
    │
    ├─ Detect mode: "explain_analyze" (prefix found)
    ├─ Extract actual query: "SELECT * FROM users WHERE email = 'test@example.com'"
    ├─ Check DB connection
    │   └─ If not connected: return 503 error
    │
    ▼
QueryAnalyzer.analyze() [Base Analysis]
    │
    ├─ Same as Sample Mode
    └─ Returns initial analysis result
    │
    ▼
DatabaseConnector.get_explain(analyze=True)
    │
    ├─ Build query: "EXPLAIN (FORMAT JSON, ANALYZE) SELECT * FROM ..."
    ├─ Execute on PostgreSQL
    ├─ Parse JSON response
    ├─ Extract metrics:
    │   ├─ Total Cost: 234.56
    │   ├─ Startup Cost: 12.34
    │   ├─ Estimated Rows: 1
    │   ├─ Actual Rows: 1
    │   └─ Execution Time: 45.23 ms
    │
    ├─ Build visualization tree:
    │   └─ {
    │        "node_type": "Seq Scan",
    │        "relation": "users",
    │        "total_cost": 234.56,
    │        "startup_cost": 12.34,
    │        "plan_rows": 1,
    │        "filter": "(email = 'test@example.com'::text)",
    │        "children": []
    │      }
    │
    ▼
QueryAnalyzer.enhance_suggestions_with_explain()
    │
    ├─ Traverse execution plan tree
    ├─ _find_sequential_scans()
    │   └─ Found: Seq Scan on users (cost: 234.56)
    │       Add suggestion: "Sequential Scan detected on 'users'"
    │
    ├─ _detect_missing_indexes()
    │   └─ Seq Scan has filter: "(email = 'test@example.com'::text)"
    │       Extract column: email
    │       Add suggestion: "CREATE INDEX idx_users_email ON users(email);"
    │
    ├─ _analyze_joins()
    │   └─ No joins in this query
    │
    ├─ _find_bitmap_scans()
    │   └─ No bitmap scans in this query
    │
    ├─ _check_row_estimation()
    │   └─ Estimated 1, Actual 1 → OK
    │
    ├─ _find_expensive_sorts()
    │   └─ No sort operations in this query
    │
    └─ Merge with base suggestions
        Remove duplicates by title
    │
    ▼
DatabaseConnector.get_table_stats("users")
    │
    ├─ SELECT COUNT(*) FROM users → 1,234,567 rows
    ├─ pg_total_relation_size() → 123 MB
    ├─ pg_indexes_size() → 45 MB
    ├─ SELECT * FROM pg_indexes WHERE tablename = 'users'
    │   └─ Found 3 indexes:
    │       ├─ users_pkey (PRIMARY KEY)
    │       ├─ idx_users_created_at
    │       └─ idx_users_status
    │
    ▼
Generate Response
    │
    ├─ {
    │    "mode": "explain_analyze",
    │    "success": true,
    │    "query_type": "SELECT",
    │    "tables": ["users"],
    │    "suggestions": [
    │      ... (base suggestions) ...,
    │      {
    │        "severity": "warning",
    │        "category": "Performance",
    │        "title": "Sequential Scan detected on 'users'",
    │        "description": "Table 'users' is being scanned sequentially (cost: 234.56). This reads all rows and can be very slow on large tables.",
    │        "recommendation": "Consider creating an index on the columns used in WHERE/JOIN conditions for this table. Detected filter: (email = 'test@example.com'::text)",
    │        "impact": "High"
    │      },
    │      {
    │        "severity": "warning",
    │        "category": "Indexing",
    │        "title": "Missing index on 'users.email'",
    │        "description": "Sequential scan with filter on 'email' indicates missing index. Query scanned 1,234,567 rows.",
    │        "recommendation": "CREATE INDEX idx_users_email ON users(email);",
    │        "impact": "High"
    │      }
    │    ],
    │    "explain_data": {
    │      "success": true,
    │      "metrics": {
    │        "total_cost": 234.56,
    │        "startup_cost": 12.34,
    │        "estimated_rows": 1,
    │        "execution_time_ms": 45.23
    │      },
    │      "visualization": { ... }
    │    },
    │    "table_stats": {
    │      "users": {
    │        "success": true,
    │        "row_count": 1234567,
    │        "total_size": "123 MB",
    │        "table_size": "78 MB",
    │        "indexes_size": "45 MB",
    │        "indexes": [
    │          {"name": "users_pkey", "definition": "..."},
    │          {"name": "idx_users_created_at", "definition": "..."},
    │          {"name": "idx_users_status", "definition": "..."}
    │        ]
    │      }
    │    }
    │  }
    │
    ▼
Frontend Display
    │
    ├─ Show mode indicator: "EXPLAIN ANALYZE Mode" (green, pulsing)
    ├─ Display suggestions (8 found - includes execution-based ones)
    ├─ Show original vs optimized query
    ├─ Automatically display EXPLAIN results:
    │   ├─ Execution metrics (cost, time, rows)
    │   ├─ Cost breakdown chart
    │   └─ Execution plan tree
    └─ Display table statistics:
        ├─ Row counts
        ├─ Sizes
        └─ Existing indexes
```

---

## Component Responsibilities

### Frontend (HTML/CSS/JS)

**app.js**
- Submit query to backend
- Detect mode from response
- Display mode indicator
- Render suggestions list
- Show EXPLAIN visualization
- Display table statistics

**index.html**
- Query input textarea
- Help section with mode explanations
- Results containers
- EXPLAIN visualization area

**style.css**
- Mode indicator styles (blue/green)
- Pulsing animation for EXPLAIN ANALYZE mode
- Help section styling

---

### Backend (Python/Flask)

**app.py**
- `/api/analyze` endpoint
- Mode detection (check for EXPLAIN ANALYZE prefix)
- Route to appropriate analysis pipeline
- Error handling and validation

**query_analyzer.py**
- Base query analysis (pattern-based)
- Optimization rule checks
- EXPLAIN plan parsing and enhancement
- Suggestion generation and deduplication

**db_connector.py**
- Database connection management
- EXPLAIN/EXPLAIN ANALYZE execution
- Execution plan parsing (JSON format)
- Table statistics retrieval
- Index information queries

---

## Decision Flow

```
Query Submitted
    │
    ├─ Contains "EXPLAIN ANALYZE"?
    │
    ├─ NO → Sample Mode
    │   │
    │   ├─ Run pattern analysis
    │   ├─ Generate generic suggestions
    │   └─ Return results
    │
    └─ YES → EXPLAIN ANALYZE Mode
        │
        ├─ Database connected?
        │
        ├─ NO → Return 503 error
        │        "Database not connected. Please set DATABASE_URL"
        │
        └─ YES → Continue
            │
            ├─ Extract actual query (remove prefix)
            ├─ Run base pattern analysis
            ├─ Execute EXPLAIN ANALYZE on DB
            │   │
            │   ├─ Success?
            │   │
            │   ├─ NO → Return 500 error
            │   │        "EXPLAIN ANALYZE failed: <error>"
            │   │
            │   └─ YES → Continue
            │       │
            │       ├─ Parse execution plan
            │       ├─ Analyze plan tree
            │       ├─ Generate execution-based suggestions
            │       ├─ Fetch table statistics
            │       ├─ Merge all suggestions
            │       └─ Return enriched results
```

---

## Execution Plan Analysis Algorithm

```python
def enhance_suggestions_with_explain(analysis_result, explain_result):
    """
    Recursively traverse execution plan tree and generate suggestions
    """
    
    plan = explain_result["explain_plan"][0]["Plan"]
    suggestions = []
    
    # 1. Find Sequential Scans
    for seq_scan in find_sequential_scans(plan):
        if seq_scan has filter:
            → Add "Sequential Scan detected" warning
            → Extract column from filter
            → Add "CREATE INDEX" suggestion
    
    # 2. Analyze Joins
    for join_node in find_joins(plan):
        if join_node is Nested Loop:
            if outer_rows > 1000:
                → Add "Nested Loop on large dataset" warning
    
    # 3. Find Bitmap Scans
    for bitmap_scan in find_bitmap_scans(plan):
        → Add "Consider covering index" info
    
    # 4. Check Row Estimation
    for node in traverse_tree(plan):
        if actual_rows / estimated_rows > 10:
            → Add "Run ANALYZE on table" warning
    
    # 5. Find Expensive Sorts
    for sort_node in find_sorts(plan):
        if sort_rows > 10000 or sort_cost > 100:
            → Add "Expensive sort" info
            → Suggest index on ORDER BY columns
    
    # 6. Merge with base suggestions
    merge_and_deduplicate(suggestions, analysis_result["suggestions"])
    
    return enhanced_result
```

---

## Error Handling

### Frontend
- Connection errors → Show error banner
- Empty query → Validation message
- Server errors → Display error from response
- Timeout → "Server not responding"

### Backend
- Database not connected (Mode 2) → 503 with clear message
- EXPLAIN ANALYZE fails → 500 with error details
- Invalid query syntax → sqlparse error returned
- Table doesn't exist → Database error returned
- Permission denied → Database error returned

---

## Performance Characteristics

### Sample Mode
- **Latency**: < 100ms
- **CPU**: Low (parsing + pattern matching)
- **Memory**: Low (single query in memory)
- **Database**: Zero load (not connected)
- **Scalability**: High (stateless, no DB bottleneck)

### EXPLAIN ANALYZE Mode
- **Latency**: Depends on query execution time
- **CPU**: Medium (parsing + plan tree traversal)
- **Memory**: Medium (stores execution plan tree)
- **Database**: Executes query + stats queries
- **Scalability**: Limited by database connections

---

## Security Considerations

### Input Validation
- No SQL injection risk (we don't modify the query)
- Query is passed as-is to sqlparse and PostgreSQL
- PostgreSQL handles query validation

### Database Access
- Uses read-only connection (best practice)
- But EXPLAIN ANALYZE actually executes queries
- ⚠️ INSERT/UPDATE/DELETE will modify data!
- Recommendation: Use read-only database user

### Connection String
- Stored in .env file (not in version control)
- Never exposed in API responses (shows "***")
- Server restart required after change

---

## Monitoring & Observability

### Metrics to Track
- Requests per mode (sample vs explain_analyze)
- Average latency per mode
- Database connection pool usage
- EXPLAIN ANALYZE execution times
- Error rates by type
- Popular query patterns

### Logging Points
- Mode selection
- Database connection status
- EXPLAIN execution start/end
- Error conditions
- Suggestion count per query

---

This architecture provides clear separation of concerns, extensibility for future enhancements, and robust error handling while maintaining simplicity and performance.
