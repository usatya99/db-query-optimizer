# 🔍 Database Query Analyzer & Optimizer

A powerful tool for analyzing and optimizing PostgreSQL queries. Paste your SQL query and get instant optimization suggestions, explain plan analysis, and performance recommendations.

## ✨ Features

### Two Powerful Modes

1. **Sample Query Optimization Mode** (No DB required)
   - Static analysis and pattern-based suggestions
   - Best practices checking
   - Query complexity scoring
   - Instant feedback

2. **EXPLAIN ANALYZE Mode** (Requires DB connection)
   - Actual query execution analysis
   - Sequential scan detection
   - Index usage validation
   - Row estimation accuracy
   - Join performance analysis
   - Table statistics and existing indexes

📖 **[Read detailed mode comparison →](MODES.md)**

### Core Features

- **Query Analysis**: Parse and analyze SQL queries for potential issues
- **EXPLAIN Plan Visualization**: Interactive visualization of PostgreSQL EXPLAIN output
- **Index Suggestions**: Automatic index recommendations (pattern-based or plan-based)
- **Query Rewriting**: Suggest optimized query alternatives
- **Performance Metrics**: Estimate query cost and execution time
- **Best Practices**: Check queries against PostgreSQL best practices
- **Before/After Comparison**: Compare original vs optimized query performance

## 🚀 Tech Stack

- **Backend**: Python 3.9+, Flask
- **Database**: PostgreSQL
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Visualization**: Chart.js, D3.js
- **Query Parsing**: sqlparse

## 📦 Installation

```bash
# Clone the repository
git clone https://github.com/satya-uppada/db-query-optimizer.git
cd db-query-optimizer

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your PostgreSQL connection details

# Run the application
python backend/app.py
```

## 🔧 Configuration

Create a `.env` file with your PostgreSQL connection:

```env
DATABASE_URL=postgresql://user:password@localhost:5432/dbname
FLASK_ENV=development
SECRET_KEY=your-secret-key
PORT=5001
```

## 📖 Usage

The tool supports **two distinct modes** for query optimization:

### 🔹 Mode 1: Sample Query Optimization (Default)

Static analysis without requiring a database connection. Perfect for quick checks and learning.

1. Open http://localhost:5001
2. Paste your SQL query in the text area
3. Click "Analyze Query"
4. Review optimization suggestions based on query patterns

**Example:**
```sql
SELECT * FROM users WHERE id = '123'
```

**What you get:**
- Query structure analysis
- Best practice violations
- Index recommendations based on WHERE/JOIN conditions
- Query complexity score
- Optimized query suggestions

### 🔹 Mode 2: EXPLAIN ANALYZE Mode

Comprehensive analysis using actual database execution. Connects to your database, runs the query, and analyzes the real execution plan.

1. Type `EXPLAIN ANALYZE` before your query
2. Click "Analyze Query"
3. Get comprehensive insights based on actual query execution

**Example:**
```sql
EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'test@example.com'
```

**What you get (in addition to Mode 1):**
- ✅ Sequential scan detection with actual costs
- ✅ Missing index identification from execution plan
- ✅ Join performance analysis (nested loops, hash joins)
- ✅ Row estimation accuracy (actual vs estimated)
- ✅ Expensive sort operations
- ✅ Bitmap heap scan analysis
- ✅ Index usage patterns
- ✅ Table statistics (row counts, sizes, existing indexes)
- ✅ Automatic EXPLAIN visualization with metrics

**Requirements:** Database connection must be configured (DATABASE_URL in .env)

## 🎯 Examples

### Example 1: Sample Query Mode

**Original Query:**
```sql
SELECT * FROM users WHERE email = 'test@example.com';
```

**Suggestions Received:**
- ⚠️ Avoid SELECT * - specify columns
- 💡 Consider index on `email` column
- 💡 Consider using lowercase for email comparison

**Optimized Query:**
```sql
SELECT id, name, email, created_at 
FROM users 
WHERE LOWER(email) = 'test@example.com';
```

### Example 2: EXPLAIN ANALYZE Mode

**Query with EXPLAIN ANALYZE:**
```sql
EXPLAIN ANALYZE 
SELECT u.*, o.order_count 
FROM users u 
LEFT JOIN (
    SELECT user_id, COUNT(*) as order_count 
    FROM orders 
    GROUP BY user_id
) o ON u.id = o.user_id 
WHERE u.created_at > '2024-01-01';
```

**Comprehensive Suggestions Received:**
- ⚠️ Sequential Scan detected on 'users' (cost: 245.00) - Add index on `created_at`
- ⚠️ Sequential Scan detected on 'orders' (cost: 1234.56) - Add index on `user_id`
- ⚠️ Row estimation mismatch - Estimated 100 rows but got 5000 rows (50x). Run `ANALYZE users;`
- 💡 Avoid SELECT * - specify needed columns
- 💡 Subquery detected - Consider JOIN rewrite
- ℹ️ Bitmap Heap Scan on 'orders' - Consider covering index

**Plus automatic EXPLAIN visualization** showing cost breakdown, execution time, and plan tree!

## 🛠️ Features In Detail

### 1. Query Parsing
- Validates SQL syntax
- Identifies query type (SELECT, INSERT, UPDATE, DELETE)
- Extracts tables, columns, and conditions
- Resolves table aliases in JOINs

### 2. Index Analysis
- Detects missing indexes on WHERE clauses
- Suggests indexes with correct table names (resolves aliases)
- Deduplicates index suggestions across OR conditions
- Shows existing indexes when database is connected

### 3. Performance Estimation
- Calculates query complexity score (0-100)
- Visual cost breakdown chart using Chart.js
- Shows table statistics (row counts, sizes) when DB connected
- EXPLAIN plan analysis with cost metrics

### 4. Best Practices Check
- Detects SELECT * (with example column rewrite)
- Identifies N+1 query patterns (single-ID queries in loops)
- Checks for implicit type conversions (auto-fixes quoted numbers)
- Warns about missing WHERE clauses (inserts example placeholder)
- Detects functions on columns in WHERE (prevents index usage)
- Flags OR conditions that could use IN clause
- Suggests JOIN rewrites for subqueries

## 🧪 Testing

```bash
# Run tests
pytest tests/

# Run with coverage
pytest --cov=backend tests/
```

## 📊 Screenshots

*(Add screenshots after deployment)*

## 📚 Documentation

- **[QUICK_START.md](QUICK_START.md)** - Get started in 5 minutes
- **[MODES.md](MODES.md)** - Detailed comparison of both modes
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System architecture and data flow
- **[CHANGELOG.md](CHANGELOG.md)** - Version history and changes
- **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)** - Technical implementation details

## 🤝 Contributing

This is a work-related portfolio project. Contributions, issues, and feature requests are welcome!

## 📝 License

MIT License - see LICENSE file for details

## 👤 Author

**Satyanarayana Uppada**
- Technical Support Engineer @ Salesforce/Heroku
- GitHub: [@satya-uppada](https://github.com/satya-uppada)
- LinkedIn: [satya99](https://linkedin.com/in/satya99)

## 🙏 Acknowledgments

- Built as part of Technical Support Engineer portfolio
- Inspired by real-world customer support scenarios
- Uses PostgreSQL query optimization best practices
