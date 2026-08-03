"""Database Connector - Manages PostgreSQL connections and EXPLAIN queries"""
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Dict, Any, Optional
import json


class DatabaseConnector:
    """Manages database connections and query execution"""

    def __init__(self, database_url: Optional[str] = None):
        """Initialize database connector with connection URL"""
        self.database_url = database_url
        self.connection = None

        if self.database_url:
            try:
                self._connect()
            except Exception as e:
                print(f"Warning: Failed to connect to database: {e}")

    def _connect(self):
        """Establish database connection"""
        if self.database_url:
            self.connection = psycopg2.connect(
                self.database_url,
                cursor_factory=RealDictCursor
            )

    def is_connected(self) -> bool:
        """Check if database is connected"""
        if not self.connection:
            return False

        try:
            # Test connection
            cursor = self.connection.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            return True
        except Exception:
            return False

    def get_explain(self, query: str, analyze: bool = False) -> Dict[str, Any]:
        """
        Execute EXPLAIN (or EXPLAIN ANALYZE) on the query

        Args:
            query: SQL query to explain
            analyze: If True, run EXPLAIN ANALYZE (actually executes the query)

        Returns:
            Dictionary with explain results
        """
        try:
            if not self.is_connected():
                self._connect()

            cursor = self.connection.cursor()

            # Build EXPLAIN query
            explain_cmd = "EXPLAIN (FORMAT JSON, ANALYZE)" if analyze else "EXPLAIN (FORMAT JSON)"
            explain_query = f"{explain_cmd} {query}"

            # Execute EXPLAIN
            cursor.execute(explain_query)
            result = cursor.fetchone()
            cursor.close()

            # Parse the result
            if result and len(result) > 0:
                explain_data = result[0] if isinstance(result, tuple) else result['QUERY PLAN']

                # Extract key metrics
                plan = explain_data[0]['Plan']
                total_cost = plan.get('Total Cost', 0)
                startup_cost = plan.get('Startup Cost', 0)
                plan_rows = plan.get('Plan Rows', 0)
                plan_width = plan.get('Plan Width', 0)

                # Extract execution time if ANALYZE was used
                execution_time = None
                if analyze and 'Execution Time' in explain_data[0]:
                    execution_time = explain_data[0]['Execution Time']

                return {
                    "success": True,
                    "explain_plan": explain_data,
                    "metrics": {
                        "total_cost": total_cost,
                        "startup_cost": startup_cost,
                        "estimated_rows": plan_rows,
                        "row_width": plan_width,
                        "execution_time_ms": execution_time
                    },
                    "visualization": self._parse_plan_tree(plan)
                }

            return {
                "success": False,
                "error": "No EXPLAIN output received"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to explain query: {str(e)}"
            }

    def _parse_plan_tree(self, plan: Dict) -> Dict[str, Any]:
        """
        Parse EXPLAIN plan into a tree structure for visualization

        Args:
            plan: Plan node from EXPLAIN output

        Returns:
            Tree structure with node type, cost, and children
        """
        node = {
            "node_type": plan.get('Node Type', 'Unknown'),
            "relation": plan.get('Relation Name', ''),
            "total_cost": plan.get('Total Cost', 0),
            "startup_cost": plan.get('Startup Cost', 0),
            "plan_rows": plan.get('Plan Rows', 0),
            "plan_width": plan.get('Plan Width', 0),
            "filter": plan.get('Filter', ''),
            "index_name": plan.get('Index Name', ''),
            "join_type": plan.get('Join Type', ''),
            "children": []
        }

        # Recursively parse child plans
        if 'Plans' in plan:
            for child_plan in plan['Plans']:
                node['children'].append(self._parse_plan_tree(child_plan))

        return node

    def get_table_stats(self, table_name: str) -> Dict[str, Any]:
        """
        Get statistics for a table

        Args:
            table_name: Name of the table

        Returns:
            Dictionary with table statistics
        """
        try:
            if not self.is_connected():
                self._connect()

            cursor = self.connection.cursor()

            # Get row count
            cursor.execute(f"SELECT COUNT(*) as count FROM {table_name}")
            row_count = cursor.fetchone()['count']

            # Get table size
            cursor.execute(f"""
                SELECT
                    pg_size_pretty(pg_total_relation_size(%s)) as total_size,
                    pg_size_pretty(pg_relation_size(%s)) as table_size,
                    pg_size_pretty(pg_indexes_size(%s)) as indexes_size
            """, (table_name, table_name, table_name))

            sizes = cursor.fetchone()

            # Get index information
            cursor.execute(f"""
                SELECT
                    indexname,
                    indexdef
                FROM pg_indexes
                WHERE tablename = %s
            """, (table_name,))

            indexes = cursor.fetchall()
            cursor.close()

            return {
                "success": True,
                "table": table_name,
                "row_count": row_count,
                "total_size": sizes['total_size'],
                "table_size": sizes['table_size'],
                "indexes_size": sizes['indexes_size'],
                "indexes": [
                    {
                        "name": idx['indexname'],
                        "definition": idx['indexdef']
                    }
                    for idx in indexes
                ]
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to get table stats: {str(e)}"
            }

    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None

    def __del__(self):
        """Cleanup on object destruction"""
        self.close()
