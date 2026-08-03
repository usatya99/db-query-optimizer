"""Flask application for Database Query Analyzer & Optimizer"""
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import os
from dotenv import load_dotenv

from query_analyzer import QueryAnalyzer
from db_connector import DatabaseConnector

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__,
            template_folder='../frontend',
            static_folder='../frontend',
            static_url_path='')
CORS(app)

app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")

# Initialize analyzer and database connector
analyzer = QueryAnalyzer()
db_connector = DatabaseConnector(os.getenv("DATABASE_URL"))

@app.route("/")
def home():
    """Serve the main page"""
    return render_template("index.html")

@app.route("/api/analyze", methods=["POST"])
def analyze_query():
    """Analyze a SQL query and return optimization suggestions

    Supports two modes:
    1. Sample query optimization - Static analysis without DB connection
    2. EXPLAIN ANALYZE mode - Runs actual EXPLAIN ANALYZE and provides comprehensive suggestions
    """
    try:
        data = request.get_json()
        query = data.get("query", "").strip()

        if not query:
            return jsonify({"error": "Query cannot be empty"}), 400

        # Check if this is EXPLAIN ANALYZE mode
        is_explain_analyze_mode = query.upper().startswith("EXPLAIN ANALYZE")

        # Extract the actual query if EXPLAIN ANALYZE prefix exists
        actual_query = query
        if is_explain_analyze_mode:
            # Remove EXPLAIN ANALYZE prefix for analysis
            actual_query = query[len("EXPLAIN ANALYZE"):].strip()

        # Analyze the query structure
        result = analyzer.analyze(actual_query)
        result["mode"] = "explain_analyze" if is_explain_analyze_mode else "sample"

        if is_explain_analyze_mode:
            # EXPLAIN ANALYZE mode - comprehensive analysis with DB
            if not db_connector.is_connected():
                return jsonify({
                    "error": "Database not connected. EXPLAIN ANALYZE mode requires a database connection. Please check your DATABASE_URL in .env"
                }), 503

            # Run EXPLAIN ANALYZE
            explain_result = db_connector.get_explain(actual_query, analyze=True)

            if explain_result.get("success"):
                result["explain_data"] = explain_result

                # Get comprehensive table stats
                if result.get("tables"):
                    table_stats = {}
                    for table in result["tables"]:
                        stats = db_connector.get_table_stats(table)
                        if stats.get("success"):
                            table_stats[table] = stats
                    if table_stats:
                        result["table_stats"] = table_stats

                # Enhance suggestions with EXPLAIN ANALYZE data
                result = analyzer.enhance_suggestions_with_explain(result, explain_result)
            else:
                return jsonify({
                    "error": f"EXPLAIN ANALYZE failed: {explain_result.get('error')}"
                }), 500
        else:
            # Sample mode - static analysis, optionally enriched with table stats
            if db_connector.is_connected() and result.get("success") and result.get("tables"):
                table_stats = {}
                for table in result["tables"]:
                    stats = db_connector.get_table_stats(table)
                    if stats.get("success"):
                        table_stats[table] = stats
                if table_stats:
                    result["table_stats"] = table_stats

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/explain", methods=["POST"])
def explain_query():
    """Run EXPLAIN on the query using the connected database"""
    try:
        data = request.get_json()
        query = data.get("query", "").strip()

        if not query:
            return jsonify({"error": "Query cannot be empty"}), 400

        # Check if database is connected
        if not db_connector.is_connected():
            return jsonify({
                "error": "Database not connected. Please check your DATABASE_URL in .env"
            }), 503

        # Get EXPLAIN output
        explain_result = db_connector.get_explain(query)

        return jsonify(explain_result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/health")
def health_check():
    """Health check endpoint"""
    db_connected = db_connector.is_connected()

    return jsonify({
        "status": "healthy",
        "database_connected": db_connected,
        "database_url": "***" if os.getenv("DATABASE_URL") else None
    })

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 5001))
    debug = os.getenv("FLASK_ENV") == "development"

    print("=" * 60)
    print("Database Query Analyzer & Optimizer")
    print("=" * 60)
    print(f"Dashboard: http://{host}:{port}")
    print(f"Database: {'Connected' if db_connector.is_connected() else 'Not Connected'}")
    print(f"Debug mode: {debug}")
    print("=" * 60)

    app.run(host=host, port=port, debug=debug)
