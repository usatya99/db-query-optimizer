# How It Works - Complete Guide

A detailed explanation of how the two-mode query optimizer works.

---

## 🎯 Quick Overview

### Mode 1: Sample Query Optimization
**User Input:** `SELECT * FROM users WHERE email = 'test@example.com'`

**What Happens:**
1. Query → Frontend → Backend
2. No "EXPLAIN ANALYZE" prefix → **Sample Mode**
3. Parse query with sqlparse
4. Run pattern-based checks
5. Generate suggestions in < 100ms
6. Return results

**Output:** 5-8 pattern-based suggestions

---

### Mode 2: EXPLAIN ANALYZE Mode
**User Input:** `EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'test@example.com'`

**What Happens:**
1. Query → Frontend → Backend
2. "EXPLAIN ANALYZE" prefix detected → **EXPLAIN ANALYZE Mode**
3. Check database connection
4. Extract actual query
5. Run pattern analysis (like Mode 1)
6. Execute EXPLAIN ANALYZE on database
7. Parse execution plan JSON
8. Analyze plan tree recursively
9. Get table statistics
10. Merge all suggestions
11. Return comprehensive results

**Output:** 8-15+ data-driven suggestions + execution metrics

---

## 📊 Detailed Flow: Sample Mode

### Step 1: User Interface
```
User opens: http://localhost:5001

┌──────────────────────────────────────┐
│  Database Query Analyzer & Optimizer │
│                                      │
│  ┌────────────────────────────────┐ │
│  │ SELECT * FROM users            │ │
│  │ WHERE email = 'test@...'       │ │
│  └────────────────────────────────┘ │
│                                      │
│  [Analyze Query]  [Format]  [Clear] │
└──────────────────────────────────────┘
```

### Step 2: Frontend (app.js)
```javascript
function analyzeQuery() {
    const query = queryInput.value.trim();
    
    fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query })
    })
    .then(response => response.json())
    .then(data => displayResults(data));
}
```

### Step 3: Backend Route (app.py)
```python
@app.route("/api/analyze", methods=["POST"])
def analyze_query():
    query = request.json["query"]
    
    # Check mode
    is_explain_analyze_mode = query.upper().startswith("EXPLAIN ANALYZE")
    
    if is_explain_analyze_mode:
        # Mode 2: Database-driven analysis
        # (see next section)
    else:
        # Mode 1: Pattern-based analysis
        result = analyzer.analyze(query)
        result["mode"] = "sample"
        return jsonify(result)
```

### Step 4: Query Analysis (query_analyzer.py)
```python
def analyze(self, query: str) -> Dict:
    # Parse query
    parsed = sqlparse.parse(query)[0]
    
    # Extract components
    query_type = self._get_query_type(parsed)      # SELECT
    tables = self._extract_tables(query)            # ["users"]
    columns = self._extract_columns(query)          # ["*"]
    where_conditions = self._extract_where_conditions(query)  # ["email = 'test@example.com'"]
    
    # Run optimization rules
    suggestions = []
    for rule in self.optimization_rules:
        result = rule(query, parsed, tables, columns, where_conditions)
        if result:
            suggestions.extend(result)
    
    # Rules include:
    # - _check_select_star()
    # - _check_missing_where()
    # - _check_missing_indexes()
    # - _check_implicit_conversions()
    # - _check_or_conditions()
    # - _check_function_in_where()
    # - _check_subquery_optimization()
    # - _check_join_order()
    # - _check_n_plus_one()
    
    return {
        "success": True,
        "query_type": query_type,
        "tables": tables,
        "columns": columns,
        "where_conditions": where_conditions,
        "complexity_score": self._calculate_complexity(query),
        "suggestions": suggestions,
        "optimized_query": self._generate_optimized_query(query, suggestions),
        "formatted_query": sqlparse.format(query, reindent=True, keyword_case='upper')
    }
```

### Step 5: Frontend Display
```javascript
function displayResults(data) {
    // Show mode indicator
    const modeIndicator = document.createElement('div');
    modeIndicator.className = 'mode-indicator mode-sample';
    modeIndicator.innerHTML = '📄 Sample Query Mode - Static Analysis';
    
    // Display query info
    document.getElementById('queryType').textContent = data.query_type;
    document.getElementById('queryTables').textContent = data.tables.join(', ');
    document.getElementById('complexityScore').textContent = data.complexity_score;
    document.getElementById('suggestionCount').textContent = data.suggestions.length;
    
    // Display suggestions
    data.suggestions.forEach(suggestion => {
        const card = createSuggestionCard(suggestion);
        suggestionsList.appendChild(card);
    });
    
    // Display formatted and optimized queries
    document.getElementById('formattedQuery').textContent = data.formatted_query;
    document.getElementById('optimizedQuery').textContent = data.optimized_query;
}
```

### Example Output
```json
{
  "mode": "sample",
  "success": true,
  "query_type": "SELECT",
  "tables": ["users"],
  "columns": ["*"],
  "where_conditions": ["email = 'test@example.com'"],
  "complexity_score": 1,
  "suggestions": [
    {
      "severity": "warning",
      "category": "Performance",
      "title": "Avoid SELECT *",
      "description": "SELECT * retrieves all columns, including ones you might not need. This increases data transfer and memory usage.",
      "recommendation": "Specify only the columns you need in the SELECT clause.",
      "impact": "Medium"
    },
    {
      "severity": "info",
      "category": "Indexing",
      "title": "Consider index on 'email'",
      "description": "Column 'email' is used in WHERE clause. An index can significantly speed up lookups.",
      "recommendation": "CREATE INDEX idx_users_email ON users(email);",
      "impact": "High"
    }
  ],
  "optimized_query": "-- Example only: replace the placeholders...\nSELECT <column1>, <column2>\nFROM users\nWHERE email = 'test@example.com'",
  "formatted_query": "SELECT *\nFROM users\nWHERE email = 'test@example.com'"
}
```

---

## 🗄️ Detailed Flow: EXPLAIN ANALYZE Mode

### Step 1: User Input with Prefix
```
User types: EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'test@example.com'
```

### Step 2: Backend Mode Detection (app.py)
```python
@app.route("/api/analyze", methods=["POST"])
def analyze_query():
    query = request.json["query"]
    
    # Check for EXPLAIN ANALYZE prefix
    is_explain_analyze_mode = query.upper().startswith("EXPLAIN ANALYZE")
    
    if is_explain_analyze_mode:
        # Check database connection
        if not db_connector.is_connected():
            return jsonify({
                "error": "Database not connected. EXPLAIN ANALYZE mode requires a database connection. Please check your DATABASE_URL in .env"
            }), 503
        
        # Extract actual query (remove prefix)
        actual_query = query[len("EXPLAIN ANALYZE"):].strip()
        
        # Step 1: Base analysis
        result = analyzer.analyze(actual_query)
        result["mode"] = "explain_analyze"
        
        # Step 2: Run EXPLAIN ANALYZE
        explain_result = db_connector.get_explain(actual_query, analyze=True)
        
        if explain_result.get("success"):
            result["explain_data"] = explain_result
            
            # Step 3: Get table statistics
            if result.get("tables"):
                table_stats = {}
                for table in result["tables"]:
                    stats = db_connector.get_table_stats(table)
                    if stats.get("success"):
                        table_stats[table] = stats
                if table_stats:
                    result["table_stats"] = table_stats
            
            # Step 4: Enhance suggestions with EXPLAIN data
            result = analyzer.enhance_suggestions_with_explain(result, explain_result)
        
        return jsonify(result)
```

### Step 3: Execute EXPLAIN ANALYZE (db_connector.py)
```python
def get_explain(self, query: str, analyze: bool = False) -> Dict:
    # Build EXPLAIN query
    explain_cmd = "EXPLAIN (FORMAT JSON, ANALYZE)" if analyze else "EXPLAIN (FORMAT JSON)"
    explain_query = f"{explain_cmd} {query}"
    
    # Execute on database
    cursor = self.connection.cursor()
    cursor.execute(explain_query)
    result = cursor.fetchone()
    
    # Parse JSON result
    explain_data = result[0] if isinstance(result, tuple) else result['QUERY PLAN']
    
    # Extract metrics
    plan = explain_data[0]['Plan']
    total_cost = plan.get('Total Cost', 0)
    startup_cost = plan.get('Startup Cost', 0)
    plan_rows = plan.get('Plan Rows', 0)
    execution_time = explain_data[0].get('Execution Time') if analyze else None
    
    return {
        "success": True,
        "explain_plan": explain_data,
        "metrics": {
            "total_cost": total_cost,
            "startup_cost": startup_cost,
            "estimated_rows": plan_rows,
            "execution_time_ms": execution_time
        },
        "visualization": self._parse_plan_tree(plan)
    }
```

### Example EXPLAIN Result from PostgreSQL
```json
{
  "Plan": {
    "Node Type": "Seq Scan",
    "Relation Name": "users",
    "Alias": "users",
    "Startup Cost": 0.00,
    "Total Cost": 234.56,
    "Plan Rows": 1,
    "Plan Width": 128,
    "Actual Time": 0.123,
    "Actual Rows": 1,
    "Actual Loops": 1,
    "Filter": "(email = 'test@example.com'::text)",
    "Rows Removed by Filter": 1234566
  },
  "Execution Time": 45.234
}
```

### Step 4: Enhance Suggestions (query_analyzer.py)
```python
def enhance_suggestions_with_explain(self, analysis_result: Dict, explain_result: Dict) -> Dict:
    suggestions = analysis_result.get("suggestions", [])
    explain_plan = explain_result.get("explain_plan", [{}])[0].get("Plan", {})
    
    new_suggestions = []
    
    # 1. Find Sequential Scans
    seq_scans = self._find_sequential_scans(explain_plan)
    for scan in seq_scans:
        new_suggestions.append({
            "severity": "warning",
            "category": "Performance",
            "title": f"Sequential Scan detected on '{scan['table']}'",
            "description": f"Table '{scan['table']}' is being scanned sequentially (cost: {scan['cost']:.2f}). This reads all rows and can be very slow on large tables.",
            "recommendation": f"Consider creating an index on the columns used in WHERE/JOIN conditions for this table. Detected filter: {scan.get('filter', 'N/A')}",
            "impact": "High"
        })
    
    # 2. Detect Missing Indexes (from seq scan filters)
    missing_indexes = self._detect_missing_indexes(explain_plan, analysis_result.get("where_conditions", []))
    new_suggestions.extend(missing_indexes)
    
    # 3. Analyze Joins
    join_issues = self._analyze_joins(explain_plan)
    new_suggestions.extend(join_issues)
    
    # 4. Check Row Estimation
    estimation_issues = self._check_row_estimation(explain_plan)
    new_suggestions.extend(estimation_issues)
    
    # 5. Find Expensive Sorts
    sort_issues = self._find_expensive_sorts(explain_plan)
    new_suggestions.extend(sort_issues)
    
    # 6. Find Bitmap Scans
    bitmap_scans = self._find_bitmap_scans(explain_plan)
    for scan in bitmap_scans:
        new_suggestions.append({
            "severity": "info",
            "category": "Indexing",
            "title": f"Bitmap Heap Scan on '{scan['table']}'",
            "description": f"Query uses a bitmap heap scan on '{scan['table']}', which is better than sequential scan but not as fast as index-only scan.",
            "recommendation": "Consider creating a covering index (including SELECT columns) to enable index-only scans, or ensure your indexes are more selective.",
            "impact": "Medium"
        })
    
    # Merge and deduplicate
    existing_titles = {s['title'] for s in suggestions}
    for new_sugg in new_suggestions:
        if new_sugg['title'] not in existing_titles:
            suggestions.append(new_sugg)
    
    analysis_result["suggestions"] = suggestions
    return analysis_result
```

### Step 5: Recursive Plan Analysis
```python
def _find_sequential_scans(self, plan: Dict, results: List = None) -> List[Dict]:
    """Recursively traverse execution plan tree"""
    if results is None:
        results = []
    
    # Check current node
    if plan.get("Node Type") == "Seq Scan":
        results.append({
            "table": plan.get("Relation Name", "unknown"),
            "cost": plan.get("Total Cost", 0),
            "rows": plan.get("Plan Rows", 0),
            "filter": plan.get("Filter", "")
        })
    
    # Recurse into children
    if "Plans" in plan:
        for child in plan["Plans"]:
            self._find_sequential_scans(child, results)
    
    return results
```

### Step 6: Get Table Statistics (db_connector.py)
```python
def get_table_stats(self, table_name: str) -> Dict:
    cursor = self.connection.cursor()
    
    # Get row count
    cursor.execute(f"SELECT COUNT(*) as count FROM {table_name}")
    row_count = cursor.fetchone()['count']
    
    # Get table size
    cursor.execute("""
        SELECT
            pg_size_pretty(pg_total_relation_size(%s)) as total_size,
            pg_size_pretty(pg_relation_size(%s)) as table_size,
            pg_size_pretty(pg_indexes_size(%s)) as indexes_size
    """, (table_name, table_name, table_name))
    sizes = cursor.fetchone()
    
    # Get index information
    cursor.execute("""
        SELECT indexname, indexdef
        FROM pg_indexes
        WHERE tablename = %s
    """, (table_name,))
    indexes = cursor.fetchall()
    
    return {
        "success": True,
        "table": table_name,
        "row_count": row_count,
        "total_size": sizes['total_size'],
        "table_size": sizes['table_size'],
        "indexes_size": sizes['indexes_size'],
        "indexes": [
            {"name": idx['indexname'], "definition": idx['indexdef']}
            for idx in indexes
        ]
    }
```

### Step 7: Frontend Enhanced Display
```javascript
function displayResults(data) {
    // Show mode indicator (green with pulsing glow)
    const modeIndicator = document.createElement('div');
    modeIndicator.className = 'mode-indicator mode-explain_analyze';
    modeIndicator.innerHTML = '🗄️ EXPLAIN ANALYZE Mode - Comprehensive Analysis';
    
    // Display all base info (like Sample Mode)
    // ...
    
    // Additionally display EXPLAIN results
    if (data.mode === 'explain_analyze' && data.explain_data) {
        displayExplainResults(data.explain_data);
    }
    
    // Display table statistics
    if (data.table_stats) {
        displayTableStats(data.table_stats);
    }
}

function displayExplainResults(explainData) {
    // Show execution metrics
    document.getElementById('totalCost').textContent = explainData.metrics.total_cost.toFixed(2);
    document.getElementById('executionTime').textContent = explainData.metrics.execution_time_ms.toFixed(2) + ' ms';
    
    // Render cost breakdown chart
    renderCostChart(explainData.visualization);
    
    // Render execution plan tree
    renderPlanTree(explainData.visualization);
}
```

### Example Complete Output
```json
{
  "mode": "explain_analyze",
  "success": true,
  "query_type": "SELECT",
  "tables": ["users"],
  "complexity_score": 1,
  "suggestions": [
    {
      "severity": "warning",
      "title": "Avoid SELECT *",
      "impact": "Medium"
    },
    {
      "severity": "warning",
      "title": "Sequential Scan detected on 'users'",
      "description": "Table 'users' is being scanned sequentially (cost: 234.56). This reads all rows and can be very slow on large tables.",
      "recommendation": "Consider creating an index on the columns used in WHERE/JOIN conditions for this table. Detected filter: (email = 'test@example.com'::text)",
      "impact": "High"
    },
    {
      "severity": "warning",
      "title": "Missing index on 'users.email'",
      "description": "Sequential scan with filter on 'email' indicates missing index. Query scanned 1,234,567 rows.",
      "recommendation": "CREATE INDEX idx_users_email ON users(email);",
      "impact": "High"
    }
  ],
  "explain_data": {
    "success": true,
    "metrics": {
      "total_cost": 234.56,
      "startup_cost": 12.34,
      "estimated_rows": 1,
      "execution_time_ms": 45.23
    },
    "visualization": {
      "node_type": "Seq Scan",
      "relation": "users",
      "total_cost": 234.56,
      "filter": "(email = 'test@example.com'::text)",
      "children": []
    }
  },
  "table_stats": {
    "users": {
      "success": true,
      "row_count": 1234567,
      "total_size": "123 MB",
      "table_size": "78 MB",
      "indexes_size": "45 MB",
      "indexes": [
        {
          "name": "users_pkey",
          "definition": "CREATE UNIQUE INDEX users_pkey ON users USING btree (id)"
        },
        {
          "name": "idx_users_created_at",
          "definition": "CREATE INDEX idx_users_created_at ON users USING btree (created_at)"
        }
      ]
    }
  }
}
```

---

## 🧠 Pattern Detection Examples

### 1. SELECT * Detection
```python
def _check_select_star(self, query, parsed, tables, columns, where_conditions):
    if '*' in columns:
        return [{
            "severity": "warning",
            "category": "Performance",
            "title": "Avoid SELECT *",
            "description": "SELECT * retrieves all columns...",
            "recommendation": "Specify only the columns you need...",
            "impact": "Medium"
        }]
    return []
```

### 2. N+1 Pattern Detection
```python
def _check_n_plus_one(self, query, parsed, tables, columns, where_conditions):
    if parsed.get_type() != 'SELECT':
        return []
    
    # Look for single ID equality condition
    single_id_pattern = r'^\s*([a-zA-Z_][a-zA-Z0-9_]*\.)?([a-zA-Z_]*id)\s*=\s*[\d\?:]'
    
    if len(where_conditions) == 1 and re.match(single_id_pattern, where_conditions[0]):
        has_aggregate = any(agg in query.upper() for agg in ['COUNT(', 'SUM(', 'AVG('])
        has_join = 'JOIN' in query.upper()
        
        if not has_aggregate and not has_join:
            return [{
                "severity": "warning",
                "category": "Performance",
                "title": "Potential N+1 query pattern",
                "description": "Query selects by a single ID. If executed in a loop for each parent record, this causes N+1 queries...",
                "recommendation": "If this query runs in a loop, consider batching with IN (id1, id2, ...) or using a JOIN...",
                "impact": "High"
            }]
    return []
```

### 3. Implicit Type Conversion Detection
```python
def _check_implicit_conversions(self, query, parsed, tables, columns, where_conditions):
    suggestions = []
    for condition in where_conditions:
        # Check if comparing numeric column with string (e.g., id = '123')
        if re.search(r"=\s*['\"](\d+)['\"]", condition):
            suggestions.append({
                "severity": "warning",
                "category": "Performance",
                "title": "Implicit type conversion detected",
                "description": "Comparing numeric column with string literal causes implicit conversion and prevents index usage.",
                "recommendation": "Remove quotes around numeric values.",
                "impact": "Medium"
            })
    return suggestions
```

---

## 🎨 UI Components

### Mode Indicator (CSS)
```css
.mode-indicator {
    padding: 16px 24px;
    border-radius: 8px;
    font-weight: 600;
}

.mode-indicator.mode-sample {
    background: linear-gradient(135deg, #334155 0%, #475569 100%);
    border-left: 4px solid var(--info-color);
    color: var(--text-primary);
}

.mode-indicator.mode-explain_analyze {
    background: linear-gradient(135deg, #065f46 0%, #047857 100%);
    border-left: 4px solid var(--success-color);
    color: #ecfdf5;
    animation: pulse-glow 2s ease-in-out infinite;
}

@keyframes pulse-glow {
    0%, 100% { box-shadow: 0 0 10px rgba(16, 185, 129, 0.3); }
    50% { box-shadow: 0 0 20px rgba(16, 185, 129, 0.5); }
}
```

---

## 🔄 Complete Request/Response Cycle

### Sample Mode
```
1. User types query → Frontend
2. POST /api/analyze → Backend
3. Mode detection → "sample"
4. Parse query → Extract components
5. Run pattern rules → Generate suggestions
6. Format query → Generate optimized version
7. Return JSON → Frontend
8. Display results → User sees suggestions

Time: < 100ms
Database queries: 0
```

### EXPLAIN ANALYZE Mode
```
1. User types "EXPLAIN ANALYZE ..." → Frontend
2. POST /api/analyze → Backend
3. Mode detection → "explain_analyze"
4. Check DB connection → Connected
5. Extract actual query
6. Parse query → Extract components
7. Run pattern rules → Base suggestions
8. Execute EXPLAIN ANALYZE → PostgreSQL
9. Parse execution plan → JSON tree
10. Traverse plan tree → Find issues
11. Extract columns from filters → Generate index suggestions
12. Query table stats → Row counts, sizes, indexes
13. Merge all suggestions → Deduplicate
14. Return comprehensive JSON → Frontend
15. Display mode indicator (green, pulsing)
16. Display base suggestions
17. Display execution-based suggestions
18. Display EXPLAIN metrics
19. Render cost chart
20. Render plan tree
21. Display table statistics

Time: Query execution time + 50-100ms overhead
Database queries: 1 EXPLAIN ANALYZE + N table stat queries (N = number of tables)
```

---

## 🎓 Key Takeaways

1. **Two distinct modes** with different triggers
2. **Sample Mode** = No DB, instant, pattern-based
3. **EXPLAIN ANALYZE Mode** = DB required, comprehensive, execution-based
4. **Backend** detects mode by checking query prefix
5. **Frontend** displays different UI based on mode
6. **Suggestions** are merged and deduplicated
7. **Execution plan** is recursively analyzed for issues
8. **Table statistics** provide context for recommendations

---

That's how it works! 🎉
