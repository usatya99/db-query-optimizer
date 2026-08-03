"""Tests for QueryAnalyzer"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import pytest
from query_analyzer import QueryAnalyzer


@pytest.fixture
def analyzer():
    return QueryAnalyzer()


def test_analyze_simple_select(analyzer):
    result = analyzer.analyze("SELECT id, name FROM users WHERE id = 1")
    assert result["success"] is True
    assert result["query_type"] == "SELECT"
    assert "users" in result["tables"]


def test_detects_select_star(analyzer):
    result = analyzer.analyze("SELECT * FROM users WHERE id = 1")
    titles = [s["title"] for s in result["suggestions"]]
    assert any("SELECT *" in t for t in titles)


def test_detects_missing_where(analyzer):
    result = analyzer.analyze("SELECT id FROM users")
    titles = [s["title"] for s in result["suggestions"]]
    assert any("Missing WHERE" in t for t in titles)


def test_suggests_index_on_where_column(analyzer):
    result = analyzer.analyze("SELECT id FROM users WHERE email = 'test@example.com'")
    titles = [s["title"] for s in result["suggestions"]]
    assert any("index" in t.lower() for t in titles)


def test_detects_implicit_conversion(analyzer):
    result = analyzer.analyze("SELECT id FROM users WHERE id = '123'")
    titles = [s["title"] for s in result["suggestions"]]
    assert any("implicit type conversion" in t.lower() for t in titles)


def test_detects_function_in_where(analyzer):
    result = analyzer.analyze("SELECT id FROM users WHERE LOWER(email) = 'test@example.com'")
    titles = [s["title"] for s in result["suggestions"]]
    assert any("Function applied" in t for t in titles)


def test_detects_multiple_joins(analyzer):
    query = """
        SELECT u.id FROM users u
        JOIN orders o ON u.id = o.user_id
        JOIN products p ON o.product_id = p.id
    """
    result = analyzer.analyze(query)
    titles = [s["title"] for s in result["suggestions"]]
    assert any("JOIN" in t for t in titles)


def test_complexity_score_increases_with_joins(analyzer):
    simple = analyzer.analyze("SELECT id FROM users WHERE id = 1")
    complex_query = analyzer.analyze("""
        SELECT u.id FROM users u
        JOIN orders o ON u.id = o.user_id
        GROUP BY u.id
        ORDER BY u.id
    """)
    assert complex_query["complexity_score"] > simple["complexity_score"]


def test_formatted_query_is_uppercase_keywords(analyzer):
    result = analyzer.analyze("select id from users where id = 1")
    assert "SELECT" in result["formatted_query"]
    assert "FROM" in result["formatted_query"]


def test_invalid_query_returns_error(analyzer):
    result = analyzer.analyze("")
    assert result["success"] is False


def test_index_recommendation_resolves_join_alias_to_real_table(analyzer):
    query = "SELECT u.id, o.total FROM users u JOIN orders o ON u.id = o.user_id WHERE o.status = 'paid'"
    result = analyzer.analyze(query)
    index_suggestions = [s for s in result["suggestions"] if "index" in s["title"].lower()]
    assert len(index_suggestions) == 1
    recommendation = index_suggestions[0]["recommendation"]
    assert "orders(status)" in recommendation
    assert "o.status" not in recommendation
    assert "." not in recommendation.split("ON")[1].split("(")[0]


def test_index_recommendation_not_duplicated_across_or_conditions(analyzer):
    query = "SELECT * FROM users WHERE name = 'John' OR name = 'Jane'"
    result = analyzer.analyze(query)
    name_index_suggestions = [
        s for s in result["suggestions"] if s["title"] == "Consider index on 'name'"
    ]
    assert len(name_index_suggestions) == 1


def test_index_recommendation_uses_correct_table_for_multiple_tables(analyzer):
    query = "SELECT u.id FROM users u JOIN orders o ON u.id = o.user_id WHERE o.status = 'paid'"
    result = analyzer.analyze(query)
    index_suggestions = [s for s in result["suggestions"] if "index" in s["title"].lower()]
    assert all("ON orders(" in s["recommendation"] for s in index_suggestions)


def test_optimized_query_shows_example_rewrite_for_select_star_and_missing_where(analyzer):
    result = analyzer.analyze("SELECT * FROM users;")
    optimized = result["optimized_query"]
    assert "<column1>, <column2>" in optimized
    assert "WHERE <filter_condition>" in optimized
    assert "Example only" in optimized
    # The rewritten query body (excluding comment lines) should no longer contain SELECT *
    query_lines = [line for line in optimized.splitlines() if not line.startswith("--")]
    assert "SELECT *" not in "\n".join(query_lines)


def test_optimized_query_placeholder_not_mangled_by_formatter(analyzer):
    result = analyzer.analyze("SELECT * FROM users;")
    optimized = result["optimized_query"]
    assert "<filter_condition>" in optimized
    assert "<FILTER_CONDITION>" not in optimized


def test_detects_n_plus_one_pattern_single_id_query(analyzer):
    result = analyzer.analyze("SELECT * FROM orders WHERE user_id = 123")
    titles = [s["title"] for s in result["suggestions"]]
    assert any("N+1" in t for t in titles)


def test_no_n_plus_one_for_queries_with_joins(analyzer):
    result = analyzer.analyze("SELECT * FROM orders o JOIN users u ON o.user_id = u.id WHERE o.id = 123")
    titles = [s["title"] for s in result["suggestions"]]
    assert not any("N+1" in t for t in titles)


def test_no_n_plus_one_for_aggregations(analyzer):
    result = analyzer.analyze("SELECT COUNT(*) FROM orders WHERE user_id = 123")
    titles = [s["title"] for s in result["suggestions"]]
    assert not any("N+1" in t for t in titles)
