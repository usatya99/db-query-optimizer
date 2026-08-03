# Query Optimizer Modes

The Database Query Analyzer & Optimizer supports two powerful modes for analyzing and optimizing your PostgreSQL queries.

---

## 🔹 Mode 1: Sample Query Optimization

**Static analysis mode** - No database connection required.

### When to Use
- Quick query review
- Learning SQL best practices
- Pre-deployment code review
- When you don't have access to the production database
- Pattern-based optimization suggestions

### How It Works
1. Paste your SQL query in the text area
2. Click "Analyze Query"
3. Get instant feedback based on query patterns

### What You Get
- **Query Structure Analysis**: Tables, columns, WHERE conditions
- **Complexity Score**: 0-100 rating of query complexity
- **Best Practice Checks**:
  - SELECT * detection
  - Missing WHERE clauses
  - Implicit type conversions
  - OR conditions that could use IN
  - Functions on columns in WHERE
  - N+1 query pattern detection
  - Subquery optimization opportunities
- **Index Recommendations**: Based on WHERE/JOIN conditions
- **Optimized Query**: Automatically generated improved version

### Example

**Input:**
```sql
SELECT * FROM users 
WHERE email = 'test@example.com' 
OR status = '1'
```

**Output:**
- ⚠️ Avoid SELECT * - specify columns
- ⚠️ Implicit type conversion (status = '1')
- 💡 OR condition detected - use IN clause
- 💡 Consider index on email column
- 💡 Consider index on status column

**Optimized:**
```sql
SELECT id, name, email, status, created_at
FROM users
WHERE email = 'test@example.com'
   OR status = 1
```

---

## 🔹 Mode 2: EXPLAIN ANALYZE Mode

**Comprehensive database-driven analysis** - Requires database connection.

### When to Use
- Production query optimization
- Performance troubleshooting
- Finding actual bottlenecks
- Validating index effectiveness
- Understanding real query execution

### How It Works
1. Type `EXPLAIN ANALYZE` before your query
2. Click "Analyze Query"
3. The tool:
   - Connects to your database
   - Runs EXPLAIN ANALYZE
   - Analyzes the execution plan
   - Checks table structures and indexes
   - Provides comprehensive suggestions

### What You Get

**Everything from Mode 1, PLUS:**

#### Execution Plan Analysis
- **Sequential Scan Detection**: Identifies full table scans with actual costs
- **Index Usage**: Shows which indexes are being used (or not used)
- **Bitmap Heap Scans**: Detects partial index usage opportunities
- **Join Analysis**: 
  - Nested Loop performance on large datasets
  - Hash Join efficiency
  - Merge Join opportunities

#### Performance Metrics
- **Total Cost**: Query execution cost estimate
- **Startup Cost**: Cost before first row is returned
- **Estimated vs Actual Rows**: Detect poor cardinality estimates
- **Execution Time**: Real milliseconds (when using ANALYZE)

#### Table Statistics
- Row counts
- Table sizes
- Index sizes
- Existing indexes and their definitions

#### Advanced Suggestions
- **Row Estimation Issues**: When actual ≠ estimated by >10x
  - Suggests running `ANALYZE` on affected tables
- **Expensive Sort Operations**: Detects sorts that could use indexes
- **Missing Indexes**: Based on actual sequential scans with filters
- **Index-Only Scan Opportunities**: Covering index suggestions

### Example

**Input:**
```sql
EXPLAIN ANALYZE
SELECT u.id, u.name, COUNT(o.id) as order_count
FROM users u
LEFT JOIN orders o ON u.id = o.user_id
WHERE u.created_at > '2024-01-01'
  AND u.status = 'active'
GROUP BY u.id, u.name
ORDER BY order_count DESC
LIMIT 100
```

**Output (Sample):**

```
Mode: EXPLAIN ANALYZE - Comprehensive Analysis

EXPLAIN Metrics:
  Total Cost: 1234.56
  Startup Cost: 12.34
  Estimated Rows: 500
  Actual Rows: 4823
  Execution Time: 245.67 ms

Table Statistics:
  users: 1,234,567 rows, 123 MB, 3 indexes
  orders: 5,678,901 rows, 567 MB, 5 indexes

Suggestions:

1. [WARNING] Sequential Scan detected on 'users' (cost: 234.56)
   Description: Table 'users' is being scanned sequentially. This reads all rows and can be very slow.
   💡 Recommendation: CREATE INDEX idx_users_created_at_status ON users(created_at, status);

2. [WARNING] Row estimation mismatch on users
   Description: Estimated 500 rows but got 4823 rows (9.65x). Poor estimates can lead to suboptimal plans.
   💡 Recommendation: Run ANALYZE on users: ANALYZE users;

3. [WARNING] Nested Loop Join on large dataset
   Description: Nested Loop join processing 4823 rows. This executes the inner query once per outer row.
   💡 Recommendation: Consider adding indexes on join columns (user_id) to enable faster join methods.

4. [INFO] Expensive sort operation
   Description: Sorting 4823 rows with cost 123.45. Sort keys: order_count
   💡 Recommendation: Consider adding LIMIT clause earlier or index on ORDER BY columns.

5. [INFO] Consider index on 'status'
   Description: Column 'status' is used in WHERE clause. An index can significantly speed up lookups.
   💡 Recommendation: CREATE INDEX idx_users_status ON users(status);
```

---

## Comparison Table

| Feature | Sample Mode | EXPLAIN ANALYZE Mode |
|---------|-------------|----------------------|
| Database connection required | ❌ No | ✅ Yes |
| Speed | ⚡ Instant | 🐢 Depends on query |
| Query patterns analysis | ✅ | ✅ |
| Best practices check | ✅ | ✅ |
| Index suggestions | Basic | Advanced (plan-based) |
| Actual costs | ❌ | ✅ |
| Execution time | ❌ | ✅ |
| Sequential scan detection | Pattern-based | Actual |
| Row estimation accuracy | ❌ | ✅ |
| Join performance analysis | Pattern-based | Actual |
| Table statistics | ❌ | ✅ |
| Existing indexes shown | ❌ | ✅ |
| Safe for production | ✅ Always | ⚠️ Read-only queries |

---

## Configuration

### For Sample Mode (Mode 1)
No configuration needed! Just paste your query and go.

### For EXPLAIN ANALYZE Mode (Mode 2)
1. Create `.env` file in project root
2. Add your PostgreSQL connection string:
   ```env
   DATABASE_URL=postgresql://user:password@localhost:5432/dbname
   ```
3. Restart the server

**Security Note**: EXPLAIN ANALYZE with `ANALYZE` actually **executes** the query. For:
- `SELECT` queries: ✅ Safe (read-only)
- `INSERT/UPDATE/DELETE`: ⚠️ Will modify data!

The tool accepts any query, but be cautious with write operations.

---

## Tips & Best Practices

### When to Use Sample Mode
- ✅ Code reviews
- ✅ Learning SQL
- ✅ Quick checks before deployment
- ✅ When DB is unavailable

### When to Use EXPLAIN ANALYZE Mode
- ✅ Production performance issues
- ✅ Slow query investigation
- ✅ Validating index strategy
- ✅ Understanding actual query behavior
- ⚠️ **Important**: Only on **read-only** queries or test databases!

### Workflow Suggestion
1. **Start with Sample Mode**: Get quick wins on obvious issues
2. **Test locally**: Apply suggested indexes on a test database
3. **Use EXPLAIN ANALYZE Mode**: Validate improvements
4. **Deploy**: Push changes to production with confidence

---

## Troubleshooting

### "Database not connected" error
- Check your `.env` file exists
- Verify `DATABASE_URL` is correct
- Test connection: `psql $DATABASE_URL`
- Restart the Flask server

### "EXPLAIN ANALYZE failed"
- Check query syntax
- Verify tables exist in connected database
- Check user has SELECT permissions

### Suggestions seem generic
- Use **EXPLAIN ANALYZE mode** for specific, data-driven suggestions
- Sample mode is pattern-based and won't know your actual data distribution

---

## Examples

See `test_modes.py` for a working example that tests both modes programmatically.

Run the test:
```bash
# Start the server first
python backend/app.py

# In another terminal
python test_modes.py
```
