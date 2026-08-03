#!/bin/bash
# Test script to validate all features of the DB Query Analyzer

set -e

echo "================================"
echo "DB Query Analyzer - Feature Test"
echo "================================"
echo ""

API_BASE="http://localhost:5001"

# Check if server is running
if ! curl -s "$API_BASE/api/health" > /dev/null 2>&1; then
    echo "❌ Server not running on port 5001"
    echo "Start it with: ./venv/bin/python backend/app.py"
    exit 1
fi

echo "✅ Server is running"
echo ""

# Test 1: Health check
echo "Test 1: Health Check"
HEALTH=$(curl -s "$API_BASE/api/health" | jq -r '.status')
if [ "$HEALTH" = "healthy" ]; then
    echo "✅ Health check passed"
else
    echo "❌ Health check failed"
    exit 1
fi
echo ""

# Test 2: Basic query analysis
echo "Test 2: Basic Query Analysis"
RESULT=$(curl -s -X POST "$API_BASE/api/analyze" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT id FROM users WHERE id = 1"}' | jq -r '.success')
if [ "$RESULT" = "true" ]; then
    echo "✅ Query analysis works"
else
    echo "❌ Query analysis failed"
    exit 1
fi
echo ""

# Test 3: SELECT * detection
echo "Test 3: SELECT * Detection"
SELECT_STAR=$(curl -s -X POST "$API_BASE/api/analyze" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT * FROM users"}' | jq -r '.suggestions[] | select(.title | contains("SELECT *")) | .title')
if [ -n "$SELECT_STAR" ]; then
    echo "✅ SELECT * detection works"
else
    echo "❌ SELECT * detection failed"
    exit 1
fi
echo ""

# Test 4: Missing WHERE detection
echo "Test 4: Missing WHERE Detection"
MISSING_WHERE=$(curl -s -X POST "$API_BASE/api/analyze" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT id FROM users"}' | jq -r '.suggestions[] | select(.title | contains("WHERE")) | .title')
if [ -n "$MISSING_WHERE" ]; then
    echo "✅ Missing WHERE detection works"
else
    echo "❌ Missing WHERE detection failed"
    exit 1
fi
echo ""

# Test 5: Implicit type conversion detection
echo "Test 5: Implicit Type Conversion Detection"
IMPLICIT=$(curl -s -X POST "$API_BASE/api/analyze" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT * FROM users WHERE id = \"123\""}' | jq -r '.suggestions[] | select(.title | contains("type conversion")) | .title')
if [ -n "$IMPLICIT" ]; then
    echo "✅ Implicit type conversion detection works"
else
    echo "❌ Implicit type conversion detection failed"
    exit 1
fi
echo ""

# Test 6: Auto-fix for implicit conversion
echo "Test 6: Auto-fix Implicit Conversion"
AUTOFIXED=$(curl -s -X POST "$API_BASE/api/analyze" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT * FROM users WHERE id = \"456\""}' | jq -r '.optimized_query' | grep "WHERE id = 456")
if [ -n "$AUTOFIXED" ]; then
    echo "✅ Auto-fix works (removed quotes)"
else
    echo "❌ Auto-fix failed"
    exit 1
fi
echo ""

# Test 7: N+1 pattern detection
echo "Test 7: N+1 Pattern Detection"
N_PLUS_ONE=$(curl -s -X POST "$API_BASE/api/analyze" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT * FROM orders WHERE user_id = 123"}' | jq -r '.suggestions[] | select(.title | contains("N+1")) | .title')
if [ -n "$N_PLUS_ONE" ]; then
    echo "✅ N+1 pattern detection works"
else
    echo "❌ N+1 pattern detection failed"
    exit 1
fi
echo ""

# Test 8: JOIN alias resolution
echo "Test 8: JOIN Alias Resolution"
ALIAS=$(curl -s -X POST "$API_BASE/api/analyze" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT u.id FROM users u JOIN orders o ON u.id = o.user_id WHERE o.status = \"paid\""}' | jq -r '.suggestions[] | select(.category == "Indexing") | .recommendation')
if [[ "$ALIAS" == *"orders(status)"* ]]; then
    echo "✅ JOIN alias resolution works (o.status → orders)"
else
    echo "❌ JOIN alias resolution failed"
    echo "Got: $ALIAS"
    exit 1
fi
echo ""

# Test 9: Placeholder rewrites
echo "Test 9: Placeholder Rewrites"
PLACEHOLDER=$(curl -s -X POST "$API_BASE/api/analyze" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT * FROM users"}' | jq -r '.optimized_query' | grep "<column1>, <column2>")
if [ -n "$PLACEHOLDER" ]; then
    echo "✅ Placeholder rewrites work"
else
    echo "❌ Placeholder rewrites failed"
    exit 1
fi
echo ""

# Test 10: Complexity scoring
echo "Test 10: Complexity Scoring"
SIMPLE_SCORE=$(curl -s -X POST "$API_BASE/api/analyze" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT id FROM users WHERE id = 1"}' | jq -r '.complexity_score')
COMPLEX_SCORE=$(curl -s -X POST "$API_BASE/api/analyze" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT u.id FROM users u JOIN orders o ON u.id = o.user_id JOIN products p ON o.product_id = p.id GROUP BY u.id ORDER BY u.id"}' | jq -r '.complexity_score')

if [ "$COMPLEX_SCORE" -gt "$SIMPLE_SCORE" ]; then
    echo "✅ Complexity scoring works (complex: $COMPLEX_SCORE > simple: $SIMPLE_SCORE)"
else
    echo "❌ Complexity scoring failed"
    exit 1
fi
echo ""

echo "================================"
echo "✅ All 10 feature tests passed!"
echo "================================"
echo ""
echo "🎉 The DB Query Analyzer is fully functional!"
echo ""
echo "Next steps:"
echo "  1. Open http://localhost:5001 in your browser"
echo "  2. Try the example queries"
echo "  3. Test with your own SQL queries"
echo ""
