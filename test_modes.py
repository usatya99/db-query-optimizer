#!/usr/bin/env python3
"""
Test script to verify both modes of the Query Optimizer
"""
import requests
import json
from pprint import pprint

API_BASE = "http://localhost:5001"

def test_sample_mode():
    """Test Mode 1: Sample Query Optimization"""
    print("=" * 80)
    print("Testing Mode 1: Sample Query Optimization")
    print("=" * 80)

    query = """
    SELECT * FROM users
    WHERE email = 'test@example.com'
    OR id = '123'
    ORDER BY created_at DESC
    """

    response = requests.post(
        f"{API_BASE}/api/analyze",
        json={"query": query}
    )

    if response.status_code == 200:
        data = response.json()
        print(f"✓ Mode: {data.get('mode', 'unknown')}")
        print(f"✓ Query Type: {data.get('query_type')}")
        print(f"✓ Tables: {', '.join(data.get('tables', []))}")
        print(f"✓ Complexity Score: {data.get('complexity_score')}")
        print(f"✓ Suggestions: {len(data.get('suggestions', []))}")
        print("\nSuggestions:")
        for i, suggestion in enumerate(data.get('suggestions', []), 1):
            print(f"  {i}. [{suggestion['severity'].upper()}] {suggestion['title']}")
            print(f"     {suggestion['description']}")
            print(f"     💡 {suggestion['recommendation']}\n")
    else:
        print(f"✗ Error: {response.status_code} - {response.text}")

def test_explain_analyze_mode():
    """Test Mode 2: EXPLAIN ANALYZE Mode"""
    print("\n" + "=" * 80)
    print("Testing Mode 2: EXPLAIN ANALYZE Mode")
    print("=" * 80)

    # Note: This requires a database connection
    query = """
    EXPLAIN ANALYZE
    SELECT * FROM users
    WHERE email = 'test@example.com'
    """

    response = requests.post(
        f"{API_BASE}/api/analyze",
        json={"query": query}
    )

    if response.status_code == 200:
        data = response.json()
        print(f"✓ Mode: {data.get('mode', 'unknown')}")
        print(f"✓ Query Type: {data.get('query_type')}")
        print(f"✓ Tables: {', '.join(data.get('tables', []))}")
        print(f"✓ Complexity Score: {data.get('complexity_score')}")
        print(f"✓ Suggestions: {len(data.get('suggestions', []))}")

        # EXPLAIN data
        if 'explain_data' in data:
            explain = data['explain_data']
            metrics = explain.get('metrics', {})
            print("\nEXPLAIN Metrics:")
            print(f"  Total Cost: {metrics.get('total_cost', 'N/A')}")
            print(f"  Startup Cost: {metrics.get('startup_cost', 'N/A')}")
            print(f"  Estimated Rows: {metrics.get('estimated_rows', 'N/A')}")
            print(f"  Execution Time: {metrics.get('execution_time_ms', 'N/A')} ms")

        # Table stats
        if 'table_stats' in data:
            print("\nTable Statistics:")
            for table, stats in data['table_stats'].items():
                print(f"  {table}:")
                print(f"    Rows: {stats.get('row_count', 'N/A'):,}")
                print(f"    Size: {stats.get('total_size', 'N/A')}")
                print(f"    Indexes: {len(stats.get('indexes', []))}")

        print("\nSuggestions:")
        for i, suggestion in enumerate(data.get('suggestions', []), 1):
            print(f"  {i}. [{suggestion['severity'].upper()}] {suggestion['title']}")
            print(f"     {suggestion['description']}")
            if suggestion.get('recommendation'):
                print(f"     💡 {suggestion['recommendation']}\n")
    elif response.status_code == 503:
        print("✗ Database not connected - EXPLAIN ANALYZE mode requires DATABASE_URL")
        print("  Set DATABASE_URL in .env file to test this mode")
    else:
        print(f"✗ Error: {response.status_code}")
        print(response.text)

def test_health():
    """Test health endpoint"""
    print("=" * 80)
    print("Checking Server Health")
    print("=" * 80)

    response = requests.get(f"{API_BASE}/api/health")
    if response.status_code == 200:
        data = response.json()
        print(f"✓ Status: {data['status']}")
        print(f"✓ Database Connected: {data['database_connected']}")
    else:
        print(f"✗ Server not responding")

if __name__ == "__main__":
    try:
        test_health()
        test_sample_mode()
        test_explain_analyze_mode()

        print("\n" + "=" * 80)
        print("✓ All tests completed!")
        print("=" * 80)

    except requests.exceptions.ConnectionError:
        print("\n✗ Error: Cannot connect to server at http://localhost:5001")
        print("  Make sure to start the server first:")
        print("  $ cd db-query-optimizer")
        print("  $ python backend/app.py")
