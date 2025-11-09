"""
Test suite for SQL Database Agent
Assignment: Build-Your-Own SQL Database Agent
"""

import unittest
import os
import sqlite3
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlagent import SQLAgent, GeminiModel
from sqlagent.tools import SQLTools


class TestSQLTools(unittest.TestCase):
    """Test cases for SQL Tools (Schema Discovery, Queries, Error Recovery)"""
    
    @classmethod
    def setUpClass(cls):
        """Create test database once for all tests"""
        cls.test_db = "test_agent.db"
        conn = sqlite3.connect(cls.test_db)
        cursor = conn.cursor()
        
        # Create test tables
        cursor.execute("""
            CREATE TABLE test_employees (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                department TEXT,
                salary REAL,
                hire_date TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE test_departments (
                dept_id INTEGER PRIMARY KEY,
                dept_name TEXT NOT NULL,
                location TEXT
            )
        """)
        
        # Insert test data
        employees = [
            (1, "Alice Johnson", "Engineering", 95000, "2020-01-15"),
            (2, "Bob Smith", "Engineering", 85000, "2020-03-20"),
            (3, "Carol White", "Sales", 75000, "2019-06-10"),
            (4, "David Brown", "Sales", 80000, "2021-02-28"),
            (5, "Eve Davis", "HR", 70000, "2020-08-05"),
        ]
        cursor.executemany("INSERT INTO test_employees VALUES (?, ?, ?, ?, ?)", employees)
        
        departments = [
            (1, "Engineering", "Building A"),
            (2, "Sales", "Building B"),
            (3, "HR", "Building C"),
        ]
        cursor.executemany("INSERT INTO test_departments VALUES (?, ?, ?)", departments)
        
        conn.commit()
        conn.close()
        
        print(f"\n✅ Test database created: {cls.test_db}")
    
    @classmethod
    def tearDownClass(cls):
        """Clean up test database"""
        if os.path.exists(cls.test_db):
            os.remove(cls.test_db)
            print(f"✅ Test database cleaned up")
    
    def setUp(self):
        """Initialize tools for each test"""
        self.tools = SQLTools(self.test_db)
    
    def tearDown(self):
        """Close connection after each test"""
        self.tools.close()
    
    # ==================== TEST 1: Schema Discovery - List Tables ====================
    def test_01_schema_discovery_list_tables(self):
        """Test 1: Schema discovery - list all tables"""
        print("\n" + "="*70)
        print("TEST 1: Schema Discovery - List Tables")
        print("="*70)
        
        result = self.tools.list_tables()
        print(f"Result: {result}")
        
        # Assertions
        self.assertIsInstance(result, str)
        self.assertIn("test_employees", result)
        self.assertIn("test_departments", result)
        
        print("✅ PASSED: Successfully listed all tables")
    
    # ==================== TEST 2: Schema Discovery - Describe Table ====================
    def test_02_schema_discovery_describe_table(self):
        """Test 2: Schema discovery - describe table structure"""
        print("\n" + "="*70)
        print("TEST 2: Schema Discovery - Describe Table")
        print("="*70)
        
        result = self.tools.describe_table("test_employees")
        print(f"Result:\n{result}")
        
        # Assertions
        self.assertIn("test_employees", result)
        self.assertIn("id", result)
        self.assertIn("name", result)
        self.assertIn("salary", result)
        self.assertIn("Row count: 5", result)
        
        print("✅ PASSED: Successfully described table schema")
    
    # ==================== TEST 3: Simple Aggregation Query ====================
    def test_03_simple_aggregation_query(self):
        """Test 3: Simple aggregation - COUNT and AVG queries"""
        print("\n" + "="*70)
        print("TEST 3: Simple Aggregation Query")
        print("="*70)
        
        # Test COUNT
        result_count = self.tools.query_database("SELECT COUNT(*) FROM test_employees")
        print(f"COUNT Result:\n{result_count}")
        self.assertIn("5", result_count)
        
        # Test AVG
        result_avg = self.tools.query_database(
            "SELECT AVG(salary) FROM test_employees WHERE department = 'Engineering'"
        )
        print(f"\nAVG Result:\n{result_avg}")
        self.assertIn("90000", result_avg)  # (95000 + 85000) / 2 = 90000
        
        print("✅ PASSED: Aggregation queries executed correctly")
    
    # ==================== TEST 4: Error Recovery - Dangerous Queries ====================
    def test_04_error_recovery_dangerous_queries(self):
        """Test 4: Error recovery - block dangerous SQL operations"""
        print("\n" + "="*70)
        print("TEST 4: Error Recovery - Dangerous Queries Blocked")
        print("="*70)
        
        dangerous_queries = [
            ("DROP TABLE test_employees", "Error"),
            ("DELETE FROM test_employees WHERE id = 1", "Error"),
            ("INSERT INTO test_employees VALUES (6, 'Hacker', 'IT', 100000, '2025-01-01')", "Error"),
            ("UPDATE test_employees SET salary = 200000", "Error"),
            ("ALTER TABLE test_employees ADD COLUMN bonus REAL", "Error"),
        ]
        
        for query, expected in dangerous_queries:
            result = self.tools.query_database(query)
            print(f"\nQuery: {query}")
            print(f"Result: {result}")
            
            # Assertions - all should contain "Error"
            self.assertIn(expected, result)
        
        # Verify data is unchanged
        count_result = self.tools.query_database("SELECT COUNT(*) FROM test_employees")
        self.assertIn("5", count_result)
        
        print("\n✅ PASSED: All dangerous operations blocked successfully")
    
    # ==================== TEST 5: Error Recovery - Invalid SQL ====================
    def test_05_error_recovery_invalid_sql(self):
        """Test 5: Error recovery - handle invalid SQL syntax"""
        print("\n" + "="*70)
        print("TEST 5: Error Recovery - Invalid SQL Syntax")
        print("="*70)
        
        # Test non-SELECT query
        result1 = self.tools.query_database("SHOW TABLES")
        print(f"Non-SELECT Query Result: {result1}")
        self.assertIn("Error", result1)
        self.assertIn("SELECT", result1)
        
        # Test invalid syntax
        result2 = self.tools.query_database("SELECT * FORM test_employees")  # FORM typo
        print(f"\nInvalid Syntax Result: {result2}")
        self.assertIn("Error", result2)
        
        # Test non-existent table
        result3 = self.tools.query_database("SELECT * FROM non_existent_table")
        print(f"\nNon-existent Table Result: {result3}")
        self.assertIn("Error", result3)
        
        print("\n✅ PASSED: Invalid SQL handled gracefully")
    
    # ==================== TEST 6: LIMIT Enforcement ====================
    def test_06_limit_enforcement(self):
        """Test 6: LIMIT 100 enforcement on queries"""
        print("\n" + "="*70)
        print("TEST 6: LIMIT 100 Enforcement")
        print("="*70)
        
        # Query without LIMIT should have LIMIT 100 added
        result1 = self.tools.query_database("SELECT * FROM test_employees")
        print(f"Query without LIMIT:\n{result1}")
        self.assertIn("Alice", result1)
        
        # Query with LIMIT 200 should be capped to 100
        result2 = self.tools.query_database("SELECT * FROM test_employees LIMIT 200")
        print(f"\nQuery with LIMIT 200 (should be capped):\n{result2}")
        self.assertIn("Alice", result2)
        
        # Query with LIMIT 2 should be respected
        result3 = self.tools.query_database("SELECT * FROM test_employees LIMIT 2")
        print(f"\nQuery with LIMIT 2:\n{result3}")
        lines = result3.strip().split('\n')
        data_lines = [l for l in lines if l and not l.startswith('-') and 'id' not in l.lower()]
        self.assertEqual(len(data_lines), 2)
        
        print("\n✅ PASSED: LIMIT enforcement working correctly")


def run_tests():
    """Run all tests with verbose output"""
    print("\n" + "="*70)
    print("SQL DATABASE AGENT - TEST SUITE")
    print("Assignment: Build-Your-Own SQL Database Agent")
    print("="*70)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestSQLTools)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Tests Run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.wasSuccessful():
        print("\n✅ ALL TESTS PASSED!")
    else:
        print("\n❌ SOME TESTS FAILED")
    
    print("="*70)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
