"""
Tool system for SQL database operations
"""

import sqlite3
from typing import Dict, Callable, Any
from dataclasses import dataclass


@dataclass
class Tool:
    """Base class for agent tools"""
    name: str
    description: str
    parameters: Dict[str, str]
    function: Callable


class SQLTools:
    """SQL database tools for the agent"""
    
    def __init__(self, db_path: str):
        """
        Initialize SQL tools
        
        Args:
            db_path: Path to SQLite database
        """
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
    
    def list_tables(self) -> str:
        """List all tables in the database"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        return str([table[0] for table in tables])
    
    def describe_table(self, table_name: str) -> str:
        """Describe table schema and row count"""
        cursor = self.conn.cursor()
        
        # Get schema
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        
        # Get row count
        cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
        row_count = cursor.fetchone()[0]
        
        # Format output
        schema = f"Table: {table_name}\nColumns:\n"
        for col in columns:
            schema += f"  - {col[1]} ({col[2]})\n"
        schema += f"Row count: {row_count}"
        return schema
    
    def query_database(self, query: str) -> str:
        """
        Execute a SELECT query
        
        Args:
            query: SQL SELECT query
            
        Returns:
            Formatted query results
        """
        # Validate query is SELECT only
        query_upper = query.strip().upper()
        if not query_upper.startswith('SELECT'):
            return "Error: Only SELECT queries are allowed"
        
        # Check for dangerous keywords
        dangerous = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'CREATE']
        for keyword in dangerous:
            if keyword in query_upper:
                return f"Error: {keyword} operations are not allowed"
        
        # Enforce LIMIT 100 cap
        query_to_execute = query.strip()
        if 'LIMIT' not in query_upper:
            # No LIMIT specified, add LIMIT 100
            query_to_execute += ' LIMIT 100'
        else:
            # Extract and check existing LIMIT value
            import re
            limit_match = re.search(r'LIMIT\s+(\d+)', query_upper)
            if limit_match:
                limit_value = int(limit_match.group(1))
                if limit_value > 100:
                    # Replace with LIMIT 100
                    query_to_execute = re.sub(r'LIMIT\s+\d+', 'LIMIT 100', query_to_execute, flags=re.IGNORECASE)
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(query_to_execute)
            results = cursor.fetchall()
            
            if not results:
                return "No results found"
            
            # Format results as table
            columns = [desc[0] for desc in cursor.description]
            output = " | ".join(columns) + "\n"
            output += "-" * len(output) + "\n"
            
            # Display up to 100 rows
            for row in results[:100]:
                output += " | ".join(str(val) for val in row) + "\n"
            
            if len(results) > 100:
                output += f"\n... ({len(results) - 100} more rows)"
            
            return output
        except Exception as e:
            return f"Error executing query: {str(e)}"
    
    def get_tools(self) -> Dict[str, Tool]:
        """
        Get all available tools
        
        Returns:
            Dictionary of tool name to Tool object
        """
        return {
            'list_tables': Tool(
                name='list_tables',
                description='Lists all tables in the database',
                parameters={},
                function=self.list_tables
            ),
            'describe_table': Tool(
                name='describe_table',
                description='Describes the schema of a table including columns and row count',
                parameters={'table_name': 'string'},
                function=self.describe_table
            ),
            'query_database': Tool(
                name='query_database',
                description='Executes a SELECT query on the database (read-only)',
                parameters={'query': 'string'},
                function=self.query_database
            )
        }
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
