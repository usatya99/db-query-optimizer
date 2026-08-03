# Quick Start Guide

Get started with the Database Query Analyzer & Optimizer in under 5 minutes!

---

## 🚀 Installation

```bash
# 1. Clone the repository
cd /path/to/db-query-optimizer

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) Set up database connection for Mode 2
cp .env.example .env
# Edit .env and add your PostgreSQL connection string

# 4. Start the server
python backend/app.py
```

The dashboard will be available at: **http://localhost:5001**

---

## 📝 Usage: Two Modes

### Mode 1: Sample Query Optimization (Quick & Easy)

Perfect for learning, code review, and when you don't have database access.

```
┌─────────────────────────────────────────────────────┐
│  Just paste your query and click "Analyze Query"   │
└─────────────────────────────────────────────────────┘

INPUT:
┌─────────────────────────────────────────────┐
│ SELECT * FROM users                         │
│ WHERE email = 'test@example.com'            │
│ OR id = '123'                               │
└─────────────────────────────────────────────┘

OUTPUT:
✓ Mode: Sample Query Mode
✓ Suggestions: 5
  ⚠️  Avoid SELECT * - specify columns
  💡 Consider index on 'email'
  💡 Consider index on 'id'
  ⚠️  Implicit type conversion detected (id = '123')
  💡 OR condition detected - use IN clause
```

**Key Features:**
- ⚡ Instant results (< 100ms)
- ❌ No database required
- 🎓 Great for learning SQL best practices
- 📊 Query complexity scoring

---

### Mode 2: EXPLAIN ANALYZE (Deep Dive)

For production optimization and understanding actual query performance.

```
┌──────────────────────────────────────────────────────┐
│  Type "EXPLAIN ANALYZE" before your query           │
└──────────────────────────────────────────────────────┘

INPUT:
┌─────────────────────────────────────────────┐
│ EXPLAIN ANALYZE                             │
│ SELECT * FROM users                         │
│ WHERE email = 'test@example.com'            │
└─────────────────────────────────────────────┘

OUTPUT:
✓ Mode: EXPLAIN ANALYZE Mode - Comprehensive Analysis
✓ Database: Connected
✓ Execution Time: 45.23 ms
✓ Total Cost: 234.56
✓ Suggestions: 8

Pattern-Based:
  ⚠️  Avoid SELECT * - specify columns
  💡 Consider index on 'email'

Execution-Based:
  ⚠️  Sequential Scan on 'users' (cost: 234.56)
      → CREATE INDEX idx_users_email ON users(email);
  ⚠️  Row estimation mismatch (estimated 100, got 5,432)
      → Run ANALYZE users;
  💡 Bitmap Heap Scan detected
      → Consider covering index for index-only scan

Table Statistics:
  users: 1,234,567 rows | 123 MB | 3 indexes
  Existing indexes:
    - users_pkey (PRIMARY KEY)
    - idx_users_created_at
    - idx_users_status
```

**Key Features:**
- 🔍 Actual query execution analysis
- 📊 Real performance metrics
- 🗂️ Table statistics and existing indexes
- 🎯 Data-driven index recommendations
- ⚡ Sequential scan detection
- 🔄 Join performance analysis
- 📈 Row estimation accuracy

---

## 🎯 Common Workflows

### Workflow 1: Quick Code Review
```
1. Paste query in text area
2. Click "Analyze Query"
3. Review suggestions
4. Apply fixes
5. Re-analyze
```

### Workflow 2: Production Query Optimization
```
1. Copy slow query from logs
2. Add "EXPLAIN ANALYZE" prefix
3. Set DATABASE_URL in .env (if not done)
4. Restart server
5. Analyze query
6. Review execution plan
7. Check table statistics
8. Apply suggested indexes on test DB
9. Re-analyze to verify improvement
10. Deploy to production
```

### Workflow 3: Learning SQL Best Practices
```
1. Write a query
2. Analyze in Sample Mode
3. Read suggestions
4. Apply recommendations
5. Compare optimized version
6. Repeat with different patterns
```

---

## 💡 Tips & Tricks

### Sample Mode Tips
- Use for quick checks before committing code
- Great for SQL interview prep
- No risk - no database needed
- Pattern-based, so suggestions are generic

### EXPLAIN ANALYZE Mode Tips
- ⚠️ **Important**: Only use on SELECT queries or test databases
- Watch for Sequential Scans on large tables
- Pay attention to row estimation mismatches (>10x)
- Check if suggested indexes already exist in table stats
- Use EXPLAIN (without ANALYZE) first for safety on prod

### General Tips
- Start with Sample Mode, graduate to EXPLAIN ANALYZE
- Bookmark common queries for quick testing
- Use the formatted query output in your code
- Check the help section (?) for examples
- Keep .env file secure (contains DB credentials)

---

## 🔧 Troubleshooting

### Problem: "Database not connected" in Mode 2

**Solution:**
```bash
# 1. Check .env file exists
ls -la .env

# 2. Verify DATABASE_URL format
cat .env | grep DATABASE_URL
# Should be: DATABASE_URL=postgresql://user:pass@host:port/dbname

# 3. Test connection manually
psql $DATABASE_URL -c "SELECT 1"

# 4. Restart server
python backend/app.py
```

---

### Problem: Server won't start

**Solution:**
```bash
# 1. Check if port 5001 is in use
lsof -i :5001

# 2. Kill existing process if needed
kill -9 <PID>

# 3. Install missing dependencies
pip install -r requirements.txt

# 4. Check Python version (requires 3.9+)
python --version
```

---

### Problem: EXPLAIN ANALYZE fails with error

**Common causes:**
- **Table doesn't exist**: Create tables in connected DB
- **Permission denied**: Grant SELECT to DB user
- **Syntax error**: Check query syntax
- **Wrong database**: Verify DATABASE_URL points to correct DB

---

## 📚 Next Steps

1. **Read the detailed guide**: [MODES.md](MODES.md)
2. **Run automated tests**: `python test_modes.py`
3. **Try the examples**: Use the "Quick Examples" buttons
4. **Check the help**: Click the (?) in the UI
5. **Star the repo**: If you find it useful! ⭐

---

## 🎓 Example Queries to Try

### Beginner
```sql
-- Sample Mode
SELECT * FROM users WHERE id = 1
```

### Intermediate
```sql
-- Sample Mode
SELECT u.id, u.name, COUNT(o.id) 
FROM users u 
LEFT JOIN orders o ON u.id = o.user_id 
GROUP BY u.id, u.name
```

### Advanced
```sql
-- EXPLAIN ANALYZE Mode (requires DB)
EXPLAIN ANALYZE
SELECT u.*, o.order_count, p.product_count
FROM users u
LEFT JOIN (
    SELECT user_id, COUNT(*) as order_count 
    FROM orders 
    GROUP BY user_id
) o ON u.id = o.user_id
LEFT JOIN (
    SELECT user_id, COUNT(DISTINCT product_id) as product_count
    FROM order_items oi
    JOIN orders ord ON oi.order_id = ord.id
    GROUP BY user_id
) p ON u.id = p.user_id
WHERE u.created_at > NOW() - INTERVAL '30 days'
  AND u.status = 'active'
ORDER BY o.order_count DESC
LIMIT 100
```

---

## 🎉 You're All Set!

Open **http://localhost:5001** and start optimizing! 🚀

For detailed documentation, see [README.md](README.md) and [MODES.md](MODES.md).
