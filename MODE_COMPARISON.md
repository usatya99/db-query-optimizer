# Mode Comparison: Quick Reference

Side-by-side comparison of Sample Mode vs EXPLAIN ANALYZE Mode.

---

## 📊 Quick Comparison Table

| Aspect | Sample Mode | EXPLAIN ANALYZE Mode |
|--------|-------------|----------------------|
| **Activation** | Default (just paste query) | Type `EXPLAIN ANALYZE` before query |
| **Database Required** | ❌ No | ✅ Yes |
| **Speed** | ⚡ < 100ms | 🐢 Depends on query |
| **Query Execution** | ❌ Not executed | ✅ Actually executed |
| **Use Case** | Quick checks, learning, code review | Production optimization, deep analysis |
| **Safety** | ✅ Always safe | ⚠️ Executes queries (including DML) |
| **Output Quantity** | 3-8 suggestions | 5-15+ suggestions |
| **Suggestion Quality** | Generic, pattern-based | Specific, data-driven |

---

## 🎯 When to Use Which Mode

### Use Sample Mode When...
- ✅ You don't have database access
- ✅ Doing code review before deployment
- ✅ Learning SQL best practices
- ✅ Want instant feedback
- ✅ Working on development machine without DB
- ✅ Reviewing multiple queries quickly
- ✅ Checking for obvious anti-patterns

### Use EXPLAIN ANALYZE Mode When...
- ✅ Investigating slow queries in production
- ✅ Need to know actual execution costs
- ✅ Want to validate index effectiveness
- ✅ Troubleshooting performance issues
- ✅ Have access to test/production database
- ✅ Need specific index recommendations
- ✅ Want to see real row estimation accuracy
- ⚠️ **On SELECT queries only** (or test DB)

---

## 🔍 Analysis Capabilities

### Base Analysis (Both Modes)

| Check | Sample Mode | EXPLAIN ANALYZE Mode |
|-------|-------------|----------------------|
| SELECT * detection | ✅ | ✅ |
| Missing WHERE clause | ✅ | ✅ |
| Implicit type conversions | ✅ | ✅ |
| OR condition optimization | ✅ | ✅ |
| Functions in WHERE clause | ✅ | ✅ |
| Subquery detection | ✅ | ✅ |
| N+1 query pattern | ✅ | ✅ |
| Basic index suggestions | ✅ Generic | ✅ Enhanced |

### Advanced Analysis (EXPLAIN ANALYZE Mode Only)

| Check | Description | Impact |
|-------|-------------|--------|
| **Sequential Scan Detection** | Identifies full table scans with actual cost | 🔴 High |
| **Index Usage Validation** | Shows which indexes are/aren't being used | 🔴 High |
| **Row Estimation Accuracy** | Compares estimated vs actual rows (>10x mismatch) | 🟡 Medium |
| **Nested Loop Performance** | Detects nested loops on large datasets | 🔴 High |
| **Bitmap Heap Scans** | Identifies partial index usage opportunities | 🟡 Medium |
| **Expensive Sorts** | Finds sorts with >10K rows or high cost | 🟡 Medium |
| **Join Strategy Analysis** | Analyzes hash join, merge join patterns | 🟡 Medium |
| **Table Statistics** | Shows row counts, sizes, existing indexes | 🟢 Info |

---

## 💰 Cost & Performance

### Sample Mode
```
Request Cost:
├─ CPU: Low (< 10ms)
├─ Memory: Low (< 1MB)
├─ Database: None
└─ Total Time: < 100ms

Scalability: ★★★★★
Can handle 1000s of requests/second
```

### EXPLAIN ANALYZE Mode
```
Request Cost:
├─ CPU: Medium (10-50ms parsing)
├─ Memory: Medium (5-10MB with plan tree)
├─ Database: High (executes query + stats queries)
└─ Total Time: Query execution time + 50-100ms overhead

Scalability: ★★★☆☆
Limited by database connection pool and query execution time
```

---

## 📈 Output Examples

### Sample Mode Output
```json
{
  "mode": "sample",
  "success": true,
  "query_type": "SELECT",
  "tables": ["users"],
  "complexity_score": 15,
  "suggestions": [
    {
      "severity": "warning",
      "title": "Avoid SELECT *",
      "impact": "Medium"
    },
    {
      "severity": "info",
      "title": "Consider index on 'email'",
      "recommendation": "CREATE INDEX idx_users_email ON users(email);",
      "impact": "High"
    }
  ]
}
```

### EXPLAIN ANALYZE Mode Output
```json
{
  "mode": "explain_analyze",
  "success": true,
  "query_type": "SELECT",
  "tables": ["users"],
  "complexity_score": 15,
  "suggestions": [
    ... (all Sample Mode suggestions) ...,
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
    "metrics": {
      "total_cost": 234.56,
      "startup_cost": 12.34,
      "estimated_rows": 1,
      "execution_time_ms": 45.23
    },
    "visualization": { ... }
  },
  "table_stats": {
    "users": {
      "row_count": 1234567,
      "total_size": "123 MB",
      "indexes": [...]
    }
  }
}
```

---

## 🎨 Visual Indicators

### Sample Mode Indicator
```
┌────────────────────────────────────────────┐
│ 📄 Sample Query Mode - Static Analysis    │
│ (Blue background, standard styling)       │
└────────────────────────────────────────────┘
```

### EXPLAIN ANALYZE Mode Indicator
```
┌────────────────────────────────────────────┐
│ 🗄️  EXPLAIN ANALYZE Mode - Comprehensive  │
│ (Green background, pulsing glow effect)   │
└────────────────────────────────────────────┘
```

---

## 🔐 Security & Safety

### Sample Mode
```
Safety Level: ★★★★★ (Completely Safe)

✅ No database connection
✅ No query execution
✅ No data access
✅ No risk to production
✅ Can analyze any query safely
```

### EXPLAIN ANALYZE Mode
```
Safety Level: ★★★☆☆ (Use with Caution)

⚠️  Connects to database
⚠️  Executes the query
⚠️  DML queries will modify data
✅ Read-only SELECTs are safe
⚠️  Use on test DB for DML queries

Recommendation:
- ✅ Use on SELECT queries
- ✅ Or use on test databases
- ❌ Avoid on production for DML queries
```

---

## 📊 Suggestion Breakdown

### Typical Sample Mode (5-8 suggestions)
```
├─ Best Practices (40%)
│  ├─ SELECT * warnings
│  ├─ Missing WHERE warnings
│  └─ Type conversion warnings
│
├─ Indexing (40%)
│  ├─ Generic index suggestions
│  └─ Based on WHERE/JOIN columns
│
└─ Query Structure (20%)
   ├─ OR condition optimization
   ├─ Subquery suggestions
   └─ N+1 pattern detection
```

### Typical EXPLAIN ANALYZE Mode (8-15 suggestions)
```
├─ Best Practices (25%)
│  └─ (Same as Sample Mode)
│
├─ Indexing (35%)
│  ├─ Missing indexes from Seq Scans
│  ├─ Index usage validation
│  └─ Covering index opportunities
│
├─ Execution Plan Issues (25%)
│  ├─ Sequential scan warnings
│  ├─ Row estimation mismatches
│  ├─ Expensive sorts
│  └─ Nested loop on large data
│
└─ Statistics & Info (15%)
   ├─ Table statistics
   ├─ Existing indexes
   └─ Query metrics
```

---

## 🚦 Decision Guide

### Quick Decision Tree

```
Do you have database access?
│
├─ NO → Use Sample Mode
│       Get pattern-based suggestions instantly
│
└─ YES → Is this a SELECT query?
         │
         ├─ YES → Use EXPLAIN ANALYZE Mode
         │        Get comprehensive analysis with real metrics
         │
         └─ NO (INSERT/UPDATE/DELETE) → Options:
                  │
                  ├─ Test Database?
                  │  └─ YES → Use EXPLAIN ANALYZE Mode
                  │           (Safe to execute)
                  │
                  └─ Production Database?
                     └─ Use Sample Mode
                        (Don't execute DML on prod without review)
```

---

## 🎓 Learning Path

### Beginner
```
Start with Sample Mode
├─ Learn SQL best practices
├─ Understand common anti-patterns
├─ Get familiar with index concepts
└─ Build good query habits
```

### Intermediate
```
Graduate to EXPLAIN ANALYZE Mode
├─ Understand execution plans
├─ Learn about sequential scans
├─ See real index performance impact
└─ Analyze join strategies
```

### Advanced
```
Use Both Modes Strategically
├─ Sample Mode for quick checks
├─ EXPLAIN ANALYZE for deep dives
├─ Compare suggestions between modes
└─ Validate optimizations on test DB
```

---

## 📋 Checklist: Which Mode Should I Use?

### Choose Sample Mode if:
- [ ] I don't have database credentials
- [ ] I want results in < 100ms
- [ ] I'm doing code review
- [ ] I'm learning SQL
- [ ] I'm checking multiple queries quickly
- [ ] The query is for a database I don't have access to

### Choose EXPLAIN ANALYZE Mode if:
- [ ] I have database credentials configured
- [ ] I'm investigating a slow query
- [ ] I want to see actual execution costs
- [ ] I need to validate index effectiveness
- [ ] I want to see real table statistics
- [ ] This is a SELECT query (or test database)
- [ ] I need specific, data-driven recommendations

---

## 🔄 Typical Workflow Comparison

### Sample Mode Workflow (30 seconds)
```
1. Copy query from code
2. Paste into tool
3. Click "Analyze Query"
4. Review 5-8 suggestions
5. Apply obvious fixes
6. Done ✓
```

### EXPLAIN ANALYZE Mode Workflow (5 minutes)
```
1. Copy slow query from logs
2. Add "EXPLAIN ANALYZE" prefix
3. Ensure DATABASE_URL is set
4. Click "Analyze Query"
5. Review 8-15 suggestions
6. Check table statistics
7. Review execution plan visualization
8. Note specific index recommendations
9. Test suggested indexes on test DB
10. Validate improvement with EXPLAIN ANALYZE
11. Deploy to production ✓
```

---

## 💡 Pro Tips

### Sample Mode Tips
- Use for all queries during development
- Integrate into CI/CD pipeline for code review
- Great for teaching SQL to junior developers
- No risk of breaking anything

### EXPLAIN ANALYZE Mode Tips
- Always test suggested indexes on non-prod first
- Compare before/after execution times
- Check if suggested indexes already exist (in table stats)
- Watch for row estimation mismatches (>10x)
- Use during performance testing phase
- Never use on production for unreviewed DML queries

---

## 🎯 ROI Comparison

### Sample Mode ROI
```
Time Investment:     < 1 minute per query
Value Returned:      Catch 60-70% of common issues
Risk:               Zero
Best For:           High-volume quick checks
```

### EXPLAIN ANALYZE Mode ROI
```
Time Investment:     5-10 minutes per query
Value Returned:      Catch 90-95% of all issues
Risk:               Low to Medium (depends on query type)
Best For:           Critical production queries
```

---

## 📈 Success Metrics

### Sample Mode Success
- ✅ Caught SELECT * early in code review
- ✅ Identified N+1 queries before deployment
- ✅ Fixed type conversions before hitting production
- ✅ Improved team's SQL knowledge over time

### EXPLAIN ANALYZE Mode Success
- ✅ Reduced query execution time by 10-100x
- ✅ Identified specific missing indexes
- ✅ Caught table statistics issues
- ✅ Validated index effectiveness before deployment
- ✅ Solved production performance issues

---

Use this guide to quickly decide which mode fits your current needs!
