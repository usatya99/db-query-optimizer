"""Query Analyzer - Analyzes SQL queries and provides optimization suggestions"""
import sqlparse
import re
from typing import Dict, List, Any


class QueryAnalyzer:
    """Analyzes SQL queries for optimization opportunities"""

    def __init__(self):
        self.optimization_rules = [
            self._check_select_star,
            self._check_missing_where,
            self._check_missing_indexes,
            self._check_implicit_conversions,
            self._check_or_conditions,
            self._check_function_in_where,
            self._check_subquery_optimization,
            self._check_join_order,
            self._check_n_plus_one,
        ]

    def analyze(self, query: str) -> Dict[str, Any]:
        """Main analysis function"""
        try:
            # Parse the query
            parsed = sqlparse.parse(query)[0]

            # Extract query components
            query_type = self._get_query_type(parsed)
            tables = self._extract_tables(query)
            columns = self._extract_columns(query)
            where_conditions = self._extract_where_conditions(query)

            # Run optimization checks
            suggestions = []
            for rule in self.optimization_rules:
                result = rule(query, parsed, tables, columns, where_conditions)
                if result:
                    suggestions.extend(result)

            # Calculate complexity score
            complexity_score = self._calculate_complexity(query, parsed)

            # Generate optimized query suggestion
            optimized_query = self._generate_optimized_query(query, suggestions)

            return {
                "success": True,
                "query_type": query_type,
                "tables": tables,
                "columns": columns,
                "where_conditions": where_conditions,
                "complexity_score": complexity_score,
                "suggestions": suggestions,
                "optimized_query": optimized_query,
                "formatted_query": sqlparse.format(query, reindent=True, keyword_case='upper')
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to analyze query: {str(e)}"
            }

    def _get_query_type(self, parsed) -> str:
        """Determine query type (SELECT, INSERT, UPDATE, DELETE)"""
        return parsed.get_type()

    def _extract_tables(self, query: str) -> List[str]:
        """Extract table names from query, in first-seen order"""
        seen = []
        for table, _alias in self._extract_table_aliases(query):
            if table not in seen:
                seen.append(table)
        return seen

    def _extract_table_aliases(self, query: str) -> List[tuple]:
        """Extract (table, alias) pairs from FROM/JOIN clauses, in query order.
        alias is the table's own name when no alias is given."""
        pairs = []
        pattern = r'(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)(?:\s+(?:AS\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?'
        for match in re.finditer(pattern, query, re.IGNORECASE):
            table = match.group(1)
            alias = match.group(2)
            # Don't treat a following JOIN keyword as an alias (e.g. "FROM a JOIN b")
            if alias and alias.upper() in ('JOIN', 'ON', 'WHERE', 'INNER', 'LEFT', 'RIGHT', 'OUTER'):
                alias = None
            pairs.append((table, alias or table))
        return pairs

    def _resolve_table_for_column(self, column: str, tables: List[str], alias_map: Dict[str, str]) -> str:
        """Resolve the real table name for a (possibly alias-qualified) column reference"""
        if '.' in column:
            prefix = column.split('.', 1)[0]
            if prefix in alias_map:
                return alias_map[prefix]
            return prefix
        return tables[0] if tables else 'table_name'

    def _extract_columns(self, query: str) -> List[str]:
        """Extract column names from SELECT clause"""
        columns = []
        select_pattern = r'SELECT\s+(.*?)\s+FROM'
        match = re.search(select_pattern, query, re.IGNORECASE | re.DOTALL)
        if match:
            col_str = match.group(1).strip()
            if col_str == '*':
                columns = ['*']
            else:
                # Split by comma and clean up
                cols = col_str.split(',')
                columns = [c.strip().split()[-1] for c in cols]
        return columns

    def _extract_where_conditions(self, query: str) -> List[str]:
        """Extract WHERE conditions"""
        conditions = []
        where_pattern = r'WHERE\s+(.*?)(?:GROUP BY|ORDER BY|LIMIT|$)'
        match = re.search(where_pattern, query, re.IGNORECASE | re.DOTALL)
        if match:
            condition_str = match.group(1).strip()
            # Split by AND/OR
            parts = re.split(r'\s+(?:AND|OR)\s+', condition_str, flags=re.IGNORECASE)
            conditions = [p.strip() for p in parts]
        return conditions

    def _check_select_star(self, query, parsed, tables, columns, where_conditions) -> List[Dict]:
        """Check if SELECT * is used"""
        if '*' in columns:
            return [{
                "severity": "warning",
                "category": "Performance",
                "title": "Avoid SELECT *",
                "description": "SELECT * retrieves all columns, including ones you might not need. This increases data transfer and memory usage.",
                "recommendation": "Specify only the columns you need in the SELECT clause.",
                "impact": "Medium"
            }]
        return []

    def _check_missing_where(self, query, parsed, tables, columns, where_conditions) -> List[Dict]:
        """Check if WHERE clause is missing on SELECT"""
        if parsed.get_type() == 'SELECT' and not where_conditions:
            return [{
                "severity": "warning",
                "category": "Performance",
                "title": "Missing WHERE clause",
                "description": "Query without WHERE clause may return all rows from the table, leading to full table scan.",
                "recommendation": "Add appropriate WHERE conditions to filter rows and use indexes.",
                "impact": "High"
            }]
        return []

    def _check_missing_indexes(self, query, parsed, tables, columns, where_conditions) -> List[Dict]:
        """Suggest indexes based on WHERE conditions"""
        suggestions = []
        alias_map = {alias: table for table, alias in self._extract_table_aliases(query)}
        seen_columns = set()

        for condition in where_conditions:
            # Extract column name from condition (may be alias-qualified, e.g. "o.status")
            col_match = re.match(r'([a-zA-Z_][a-zA-Z0-9_\.]*)', condition)
            if not col_match:
                continue

            full_column = col_match.group(1)
            # Strip alias/table qualifier for the actual column name used in the index
            column = full_column.split('.')[-1]

            table = self._resolve_table_for_column(full_column, tables, alias_map)
            dedupe_key = (table, column)
            if dedupe_key in seen_columns:
                continue
            seen_columns.add(dedupe_key)

            suggestions.append({
                "severity": "info",
                "category": "Indexing",
                "title": f"Consider index on '{column}'",
                "description": f"Column '{column}' is used in WHERE clause. An index can significantly speed up lookups.",
                "recommendation": f"CREATE INDEX idx_{table}_{column} ON {table}({column});",
                "impact": "High"
            })
        return suggestions

    def _check_implicit_conversions(self, query, parsed, tables, columns, where_conditions) -> List[Dict]:
        """Check for implicit type conversions in WHERE"""
        suggestions = []
        for condition in where_conditions:
            # Check if comparing string column with number (e.g., id = '123')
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

    def _check_or_conditions(self, query, parsed, tables, columns, where_conditions) -> List[Dict]:
        """Check for OR conditions that might prevent index usage"""
        if re.search(r'\bOR\b', query, re.IGNORECASE):
            return [{
                "severity": "info",
                "category": "Performance",
                "title": "OR condition detected",
                "description": "OR conditions can sometimes prevent index usage. Consider using UNION or IN clause.",
                "recommendation": "If querying same column, use IN (...) instead of multiple OR conditions.",
                "impact": "Medium"
            }]
        return []

    def _check_function_in_where(self, query, parsed, tables, columns, where_conditions) -> List[Dict]:
        """Check for functions on columns in WHERE clause"""
        functions = ['LOWER', 'UPPER', 'SUBSTRING', 'DATE', 'YEAR', 'MONTH']
        for func in functions:
            if re.search(rf'\b{func}\s*\(', query, re.IGNORECASE):
                return [{
                    "severity": "warning",
                    "category": "Performance",
                    "title": "Function applied to column in WHERE",
                    "description": f"Using {func}() on a column prevents index usage. The database must compute the function for every row.",
                    "recommendation": "Consider using functional/expression indexes or restructure the query.",
                    "impact": "High"
                }]
        return []

    def _check_subquery_optimization(self, query, parsed, tables, columns, where_conditions) -> List[Dict]:
        """Check for subqueries that might be optimized"""
        if '(' in query and 'SELECT' in query.upper()[query.upper().index('('):]:
            return [{
                "severity": "info",
                "category": "Performance",
                "title": "Subquery detected",
                "description": "Subqueries can sometimes be rewritten as JOINs for better performance.",
                "recommendation": "Consider using JOIN instead of subquery if the subquery returns a small result set.",
                "impact": "Medium"
            }]
        return []

    def _check_join_order(self, query, parsed, tables, columns, where_conditions) -> List[Dict]:
        """Check join order and suggest optimizations"""
        if len(tables) > 2:
            return [{
                "severity": "info",
                "category": "Performance",
                "title": "Multiple table JOIN detected",
                "description": "Join order can significantly impact performance. Smaller tables should typically be joined first.",
                "recommendation": "Use EXPLAIN ANALYZE to verify join order. Consider table statistics and cardinality.",
                "impact": "Medium"
            }]
        return []

    def _check_n_plus_one(self, query, parsed, tables, columns, where_conditions) -> List[Dict]:
        """Detect potential N+1 query patterns"""
        # N+1 pattern: queries with WHERE on a single primary/foreign key with exact match
        # These are often executed in loops in application code
        if parsed.get_type() != 'SELECT':
            return []

        # Look for WHERE clauses with single equality condition on ID-like columns
        single_id_pattern = r'^\s*([a-zA-Z_][a-zA-Z0-9_]*\.)?([a-zA-Z_]*id)\s*=\s*[\d\?:]'

        if len(where_conditions) == 1 and re.match(single_id_pattern, where_conditions[0], re.IGNORECASE):
            # Additional heuristic: if selecting from a related table with simple columns (not aggregations)
            has_aggregate = any(agg in query.upper() for agg in ['COUNT(', 'SUM(', 'AVG(', 'MAX(', 'MIN(', 'GROUP BY'])
            has_join = 'JOIN' in query.upper()

            if not has_aggregate and not has_join:
                return [{
                    "severity": "warning",
                    "category": "Performance",
                    "title": "Potential N+1 query pattern",
                    "description": "Query selects by a single ID. If executed in a loop for each parent record, this causes N+1 queries. For N parent records, you'd execute 1 query + N additional queries.",
                    "recommendation": "If this query runs in a loop, consider batching with IN (id1, id2, ...) or using a JOIN at the parent query level to fetch related data in one query.",
                    "impact": "High"
                }]

        return []

    def _calculate_complexity(self, query: str, parsed) -> int:
        """Calculate query complexity score (0-100)"""
        score = 0

        # Base score
        score += len(query) // 50  # Length factor

        # Count operations
        score += query.upper().count('JOIN') * 10
        score += query.upper().count('UNION') * 15
        score += query.upper().count('GROUP BY') * 5
        score += query.upper().count('ORDER BY') * 5
        score += query.upper().count('DISTINCT') * 8

        # Subqueries
        score += (query.count('(') - query.count(')')) * 12

        return min(score, 100)

    def _generate_optimized_query(self, query: str, suggestions: List[Dict]) -> str:
        """Generate an optimized version of the query.

        Mechanical fixes (safe regardless of schema) are applied directly.
        Fixes that require schema knowledge we don't have (real column names,
        real filter conditions) are shown as a labeled example rewrite rather
        than leaving the query byte-for-byte identical to the input.
        """
        optimized = query
        auto_fixed_titles = set()
        example_fixed_titles = set()
        suggestion_titles = {s['title'] for s in suggestions}

        # Auto-fix: strip quotes around numeric literals (implicit type conversion)
        implicit_conversion_pattern = r"(=\s*)['\"](\d+)['\"]"
        if re.search(implicit_conversion_pattern, optimized):
            optimized = re.sub(implicit_conversion_pattern, r"\1\2", optimized)
            auto_fixed_titles.add("Implicit type conversion detected")

        # Example fix: replace SELECT * with a placeholder column list
        if "Avoid SELECT *" in suggestion_titles:
            rewritten = re.sub(r'SELECT\s+\*', 'SELECT <column1>, <column2>', optimized, count=1, flags=re.IGNORECASE)
            if rewritten != optimized:
                optimized = rewritten
                example_fixed_titles.add("Avoid SELECT *")

        # Example fix: insert a placeholder WHERE clause when one is missing
        if "Missing WHERE clause" in suggestion_titles:
            optimized = self._insert_placeholder_where(optimized)
            example_fixed_titles.add("Missing WHERE clause")

        optimized = sqlparse.format(optimized, reindent=True, keyword_case='upper')

        remaining_titles = [
            s['title'] for s in suggestions
            if s['title'] not in auto_fixed_titles and s['title'] not in example_fixed_titles
        ]

        notes = []
        if auto_fixed_titles:
            notes.append("-- Auto-fixed: removed quotes around numeric literals (implicit type conversion).")
        if example_fixed_titles:
            notes.append("-- Example only: replace the placeholders below with your actual columns/conditions:")
            notes.extend(f"--   - {title}" for title in sorted(example_fixed_titles))
        if remaining_titles:
            notes.append("-- Manual review needed for:")
            notes.extend(f"--   - {title}" for title in remaining_titles)

        if notes:
            optimized = "\n".join(notes) + "\n" + optimized

        return optimized

    def _insert_placeholder_where(self, query: str) -> str:
        """Insert an example WHERE clause before GROUP BY/ORDER BY/LIMIT, or at the end"""
        where_clause = "WHERE <filter_condition>"
        clause_boundary = re.search(r'\b(GROUP BY|ORDER BY|LIMIT)\b', query, re.IGNORECASE)

        if clause_boundary:
            idx = clause_boundary.start()
            return f"{query[:idx]}{where_clause}\n{query[idx:]}"

        stripped = query.rstrip()
        has_semicolon = stripped.endswith(';')
        if has_semicolon:
            stripped = stripped[:-1]
        return f"{stripped}\n{where_clause}" + (';' if has_semicolon else '')

    def enhance_suggestions_with_explain(self, analysis_result: Dict[str, Any], explain_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhance optimization suggestions based on EXPLAIN ANALYZE data

        This provides comprehensive suggestions including:
        - Index usage analysis
        - Sequential scan detection
        - Join performance issues
        - Actual vs estimated row differences
        - Index recommendations based on actual query plan
        """
        suggestions = analysis_result.get("suggestions", [])
        explain_plan = explain_result.get("explain_plan", [{}])[0].get("Plan", {})

        # Analyze the execution plan for specific issues
        new_suggestions = []

        # Check for sequential scans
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

        # Check for missing indexes based on index scan vs seq scan
        missing_indexes = self._detect_missing_indexes(explain_plan, analysis_result.get("where_conditions", []))
        for idx_suggestion in missing_indexes:
            new_suggestions.append(idx_suggestion)

        # Analyze join performance
        join_issues = self._analyze_joins(explain_plan)
        for issue in join_issues:
            new_suggestions.append(issue)

        # Check for bitmap heap scans (may need better indexes)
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

        # Check for row estimation issues (actual vs estimated)
        estimation_issues = self._check_row_estimation(explain_plan)
        for issue in estimation_issues:
            new_suggestions.append(issue)

        # Check for expensive sorts
        sort_issues = self._find_expensive_sorts(explain_plan)
        for issue in sort_issues:
            new_suggestions.append(issue)

        # Merge new suggestions with existing ones (deduplicate by title)
        existing_titles = {s['title'] for s in suggestions}
        for new_sugg in new_suggestions:
            if new_sugg['title'] not in existing_titles:
                suggestions.append(new_sugg)

        analysis_result["suggestions"] = suggestions
        analysis_result["suggestion_count"] = len(suggestions)

        return analysis_result

    def _find_sequential_scans(self, plan: Dict, results: List = None) -> List[Dict]:
        """Recursively find all sequential scans in the plan"""
        if results is None:
            results = []

        if plan.get("Node Type") == "Seq Scan":
            results.append({
                "table": plan.get("Relation Name", "unknown"),
                "cost": plan.get("Total Cost", 0),
                "rows": plan.get("Plan Rows", 0),
                "filter": plan.get("Filter", "")
            })

        # Recurse into child plans
        if "Plans" in plan:
            for child in plan["Plans"]:
                self._find_sequential_scans(child, results)

        return results

    def _detect_missing_indexes(self, plan: Dict, where_conditions: List[str]) -> List[Dict]:
        """Detect missing indexes based on sequential scans with filters"""
        suggestions = []
        seq_scans = self._find_sequential_scans(plan)

        for scan in seq_scans:
            if scan.get("filter"):
                # Extract column from filter
                filter_text = scan["filter"]
                col_match = re.search(r'\(([a-zA-Z_][a-zA-Z0-9_]*)\s*[=<>]', filter_text)
                if col_match:
                    column = col_match.group(1)
                    suggestions.append({
                        "severity": "warning",
                        "category": "Indexing",
                        "title": f"Missing index on '{scan['table']}.{column}'",
                        "description": f"Sequential scan with filter on '{column}' indicates missing index. Query scanned {scan['rows']} rows.",
                        "recommendation": f"CREATE INDEX idx_{scan['table']}_{column} ON {scan['table']}({column});",
                        "impact": "High"
                    })

        return suggestions

    def _analyze_joins(self, plan: Dict, results: List = None) -> List[Dict]:
        """Analyze join performance issues"""
        if results is None:
            results = []

        node_type = plan.get("Node Type", "")

        # Check for nested loop joins on large datasets
        if "Nested Loop" in node_type:
            outer_rows = plan.get("Actual Rows", plan.get("Plan Rows", 0))
            if outer_rows > 1000:
                results.append({
                    "severity": "warning",
                    "category": "Performance",
                    "title": "Nested Loop Join on large dataset",
                    "description": f"Nested Loop join processing {outer_rows} rows. This can be slow for large datasets as it executes the inner query once per outer row.",
                    "recommendation": "Consider adding indexes on join columns, or restructure query to use Hash Join or Merge Join if appropriate.",
                    "impact": "High"
                })

        # Check for hash joins with high memory usage
        if "Hash Join" in node_type:
            # This is generally good, but note it
            pass

        # Recurse
        if "Plans" in plan:
            for child in plan["Plans"]:
                self._analyze_joins(child, results)

        return results

    def _find_bitmap_scans(self, plan: Dict, results: List = None) -> List[Dict]:
        """Find bitmap heap scans which may benefit from better indexes"""
        if results is None:
            results = []

        if plan.get("Node Type") == "Bitmap Heap Scan":
            results.append({
                "table": plan.get("Relation Name", "unknown"),
                "cost": plan.get("Total Cost", 0)
            })

        if "Plans" in plan:
            for child in plan["Plans"]:
                self._find_bitmap_scans(child, results)

        return results

    def _check_row_estimation(self, plan: Dict, results: List = None) -> List[Dict]:
        """Check for significant differences between estimated and actual rows"""
        if results is None:
            results = []

        actual_rows = plan.get("Actual Rows")
        estimated_rows = plan.get("Plan Rows")

        if actual_rows is not None and estimated_rows is not None and estimated_rows > 0:
            ratio = actual_rows / estimated_rows

            # If estimation is off by more than 10x in either direction
            if ratio > 10 or ratio < 0.1:
                node_type = plan.get("Node Type", "Unknown")
                relation = plan.get("Relation Name", "")

                results.append({
                    "severity": "warning",
                    "category": "Statistics",
                    "title": f"Row estimation mismatch on {relation or node_type}",
                    "description": f"Estimated {estimated_rows} rows but got {actual_rows} rows (ratio: {ratio:.2f}x). Poor estimates can lead to suboptimal query plans.",
                    "recommendation": f"Run ANALYZE on the affected table{' (' + relation + ')' if relation else ''} to update statistics: ANALYZE {relation + ';' if relation else '<table_name>;'}",
                    "impact": "Medium"
                })

        if "Plans" in plan:
            for child in plan["Plans"]:
                self._check_row_estimation(child, results)

        return results

    def _find_expensive_sorts(self, plan: Dict, results: List = None) -> List[Dict]:
        """Find expensive sort operations"""
        if results is None:
            results = []

        if plan.get("Node Type") == "Sort":
            sort_cost = plan.get("Total Cost", 0)
            sort_rows = plan.get("Plan Rows", 0)

            # If sorting many rows or high cost
            if sort_rows > 10000 or sort_cost > 100:
                sort_key = plan.get("Sort Key", [])
                results.append({
                    "severity": "info",
                    "category": "Performance",
                    "title": "Expensive sort operation",
                    "description": f"Sorting {sort_rows} rows with cost {sort_cost:.2f}. Sort keys: {', '.join(sort_key) if sort_key else 'unknown'}",
                    "recommendation": "Consider creating an index on the ORDER BY columns to avoid sorting, or add LIMIT clause if you don't need all rows.",
                    "impact": "Medium"
                })

        if "Plans" in plan:
            for child in plan["Plans"]:
                self._find_expensive_sorts(child, results)

        return results
