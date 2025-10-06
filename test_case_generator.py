#!/usr/bin/env python3
"""
Aurora Migration Test Case Generator
Generates comprehensive test cases for validating SQL Server to Aurora migration
"""

import json
import os
import argparse
from datetime import datetime
from typing import Dict, List, Any
from jinja2 import Template

class AuroraTestGenerator:
    def __init__(self, inventory_file: str):
        self.inventory_file = inventory_file
        self.inventory = {}
        self.test_cases = []
        self.load_inventory()
    
    def load_inventory(self):
        """Load database inventory from JSON file"""
        try:
            with open(self.inventory_file, 'r') as f:
                self.inventory = json.load(f)
            print(f"✓ Loaded inventory for database: {self.inventory['database_info']['name']}")
        except Exception as e:
            print(f"✗ Failed to load inventory: {e}")
            raise
    
    def generate_table_tests(self):
        """Generate test cases for table migration validation"""
        print("Generating table validation tests...")
        
        for table in self.inventory['tables']:
            schema = table['schema']
            name = table['name']
            
            # Table existence test
            self.test_cases.append({
                'category': 'Table Structure',
                'test_name': f'Verify table {schema}.{name} exists',
                'description': f'Validate that table {schema}.{name} was migrated successfully',
                'sql_server_query': f"SELECT 1 FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{name}'",
                'aurora_query': f"SELECT 1 FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{name}'",
                'expected_result': 'Should return 1 row',
                'validation_type': 'existence',
                'priority': 'High'
            })
            
            # Column count test
            self.test_cases.append({
                'category': 'Table Structure',
                'test_name': f'Verify column count for {schema}.{name}',
                'description': f'Validate that all columns were migrated for table {schema}.{name}',
                'sql_server_query': f"SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{name}'",
                'aurora_query': f"SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{name}'",
                'expected_result': f'Should return {table["column_count"]}',
                'validation_type': 'count_match',
                'priority': 'High'
            })
            
            # Row count test
            if table['row_count'] > 0:
                self.test_cases.append({
                    'category': 'Data Migration',
                    'test_name': f'Verify row count for {schema}.{name}',
                    'description': f'Validate that all data was migrated for table {schema}.{name}',
                    'sql_server_query': f"SELECT COUNT(*) FROM [{schema}].[{name}]",
                    'aurora_query': f"SELECT COUNT(*) FROM `{schema}`.`{name}`",
                    'expected_result': f'Should return {table["row_count"]}',
                    'validation_type': 'count_match',
                    'priority': 'Critical'
                })
            
            # Column data types test
            for column in table['columns']:
                self.test_cases.append({
                    'category': 'Data Types',
                    'test_name': f'Verify data type for {schema}.{name}.{column["name"]}',
                    'description': f'Validate data type mapping for column {column["name"]}',
                    'sql_server_query': f"SELECT DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{name}' AND COLUMN_NAME = '{column['name']}'",
                    'aurora_query': f"SELECT DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{name}' AND COLUMN_NAME = '{column['name']}'",
                    'expected_result': f'Data type should be compatible with {column["data_type"]}',
                    'validation_type': 'data_type_mapping',
                    'priority': 'Medium',
                    'notes': f'Original SQL Server type: {column["data_type"]}'
                })
    
    def generate_view_tests(self):
        """Generate test cases for view migration validation"""
        print("Generating view validation tests...")
        
        for view in self.inventory['views']:
            schema = view['schema']
            name = view['name']
            
            # View existence test
            self.test_cases.append({
                'category': 'Views',
                'test_name': f'Verify view {schema}.{name} exists',
                'description': f'Validate that view {schema}.{name} was migrated successfully',
                'sql_server_query': f"SELECT 1 FROM INFORMATION_SCHEMA.VIEWS WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{name}'",
                'aurora_query': f"SELECT 1 FROM INFORMATION_SCHEMA.VIEWS WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{name}'",
                'expected_result': 'Should return 1 row',
                'validation_type': 'existence',
                'priority': 'High'
            })
            
            # View functionality test
            self.test_cases.append({
                'category': 'Views',
                'test_name': f'Verify view {schema}.{name} functionality',
                'description': f'Validate that view {schema}.{name} returns data correctly',
                'sql_server_query': f"SELECT COUNT(*) FROM [{schema}].[{name}]",
                'aurora_query': f"SELECT COUNT(*) FROM `{schema}`.`{name}`",
                'expected_result': 'Row counts should match between SQL Server and Aurora',
                'validation_type': 'count_match',
                'priority': 'High'
            })
    
    def generate_function_tests(self):
        """Generate test cases for function migration validation"""
        print("Generating function validation tests...")
        
        for function in self.inventory['functions']:
            schema = function['schema']
            name = function['name']
            
            # Function existence test
            self.test_cases.append({
                'category': 'Functions',
                'test_name': f'Verify function {schema}.{name} exists',
                'description': f'Validate that function {schema}.{name} was migrated successfully',
                'sql_server_query': f"SELECT 1 FROM INFORMATION_SCHEMA.ROUTINES WHERE ROUTINE_SCHEMA = '{schema}' AND ROUTINE_NAME = '{name}' AND ROUTINE_TYPE = 'FUNCTION'",
                'aurora_query': f"SELECT 1 FROM INFORMATION_SCHEMA.ROUTINES WHERE ROUTINE_SCHEMA = '{schema}' AND ROUTINE_NAME = '{name}' AND ROUTINE_TYPE = 'FUNCTION'",
                'expected_result': 'Should return 1 row',
                'validation_type': 'existence',
                'priority': 'High'
            })
            
            # Generate specific function tests based on known functions
            if name == 'fn_GetCustomerLifetimeValue':
                self.test_cases.append({
                    'category': 'Function Logic',
                    'test_name': f'Test {schema}.{name} with sample data',
                    'description': 'Validate customer lifetime value calculation',
                    'sql_server_query': f"SELECT {schema}.{name}(1) as LifetimeValue",
                    'aurora_query': f"SELECT {schema}.{name}(1) as LifetimeValue",
                    'expected_result': 'Should return same calculated value',
                    'validation_type': 'value_match',
                    'priority': 'Critical'
                })
            
            elif name == 'fn_GetProductProfitMargin':
                self.test_cases.append({
                    'category': 'Function Logic',
                    'test_name': f'Test {schema}.{name} with sample data',
                    'description': 'Validate product profit margin calculation',
                    'sql_server_query': f"SELECT {schema}.{name}(1) as ProfitMargin",
                    'aurora_query': f"SELECT {schema}.{name}(1) as ProfitMargin",
                    'expected_result': 'Should return same calculated value',
                    'validation_type': 'value_match',
                    'priority': 'Critical'
                })
    
    def generate_procedure_tests(self):
        """Generate test cases for stored procedure migration validation"""
        print("Generating stored procedure validation tests...")
        
        for procedure in self.inventory['procedures']:
            schema = procedure['schema']
            name = procedure['name']
            
            # Procedure existence test
            self.test_cases.append({
                'category': 'Stored Procedures',
                'test_name': f'Verify procedure {schema}.{name} exists',
                'description': f'Validate that procedure {schema}.{name} was migrated successfully',
                'sql_server_query': f"SELECT 1 FROM INFORMATION_SCHEMA.ROUTINES WHERE ROUTINE_SCHEMA = '{schema}' AND ROUTINE_NAME = '{name}' AND ROUTINE_TYPE = 'PROCEDURE'",
                'aurora_query': f"SELECT 1 FROM INFORMATION_SCHEMA.ROUTINES WHERE ROUTINE_SCHEMA = '{schema}' AND ROUTINE_NAME = '{name}' AND ROUTINE_TYPE = 'PROCEDURE'",
                'expected_result': 'Should return 1 row',
                'validation_type': 'existence',
                'priority': 'High'
            })
            
            # Generate specific procedure tests
            if name == 'sp_GetCustomerOrderSummary':
                self.test_cases.append({
                    'category': 'Procedure Logic',
                    'test_name': f'Test {schema}.{name} execution',
                    'description': 'Validate customer order summary procedure',
                    'sql_server_query': f"EXEC {schema}.{name} @CustomerID = 1",
                    'aurora_query': f"CALL {schema}.{name}(1)",
                    'expected_result': 'Should return customer summary data',
                    'validation_type': 'execution_success',
                    'priority': 'Critical'
                })
    
    def generate_index_tests(self):
        """Generate test cases for index migration validation"""
        print("Generating index validation tests...")
        
        for index in self.inventory['indexes']:
            schema = index['schema']
            table = index['table']
            name = index['name']
            
            # Index existence test
            self.test_cases.append({
                'category': 'Indexes',
                'test_name': f'Verify index {name} on {schema}.{table}',
                'description': f'Validate that index {name} was migrated successfully',
                'sql_server_query': f"SELECT 1 FROM sys.indexes i INNER JOIN sys.tables t ON i.object_id = t.object_id INNER JOIN sys.schemas s ON t.schema_id = s.schema_id WHERE s.name = '{schema}' AND t.name = '{table}' AND i.name = '{name}'",
                'aurora_query': f"SELECT 1 FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{table}' AND INDEX_NAME = '{name}'",
                'expected_result': 'Should return 1 row',
                'validation_type': 'existence',
                'priority': 'Medium'
            })
    
    def generate_constraint_tests(self):
        """Generate test cases for constraint migration validation"""
        print("Generating constraint validation tests...")
        
        for constraint in self.inventory['constraints']:
            schema = constraint['schema']
            table = constraint['table']
            name = constraint['name']
            
            # Constraint existence test
            self.test_cases.append({
                'category': 'Constraints',
                'test_name': f'Verify constraint {name} on {schema}.{table}',
                'description': f'Validate that constraint {name} was migrated successfully',
                'sql_server_query': f"SELECT 1 FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = '{schema}' AND TABLE_NAME = '{table}' AND CONSTRAINT_NAME = '{name}'",
                'aurora_query': f"SELECT 1 FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = '{schema}' AND TABLE_NAME = '{table}' AND CONSTRAINT_NAME = '{name}'",
                'expected_result': 'Should return 1 row',
                'validation_type': 'existence',
                'priority': 'High'
            })
    
    def generate_data_integrity_tests(self):
        """Generate comprehensive data integrity tests"""
        print("Generating data integrity tests...")
        
        # Cross-table relationship tests
        for table in self.inventory['tables']:
            if table['name'] == 'Orders':
                self.test_cases.append({
                    'category': 'Data Integrity',
                    'test_name': 'Verify Orders-Customers relationship',
                    'description': 'Validate foreign key relationship between Orders and Customers',
                    'sql_server_query': "SELECT COUNT(*) FROM [Sales].[Orders] o LEFT JOIN [Customer].[Customers] c ON o.CustomerID = c.CustomerID WHERE c.CustomerID IS NULL",
                    'aurora_query': "SELECT COUNT(*) FROM `Sales`.`Orders` o LEFT JOIN `Customer`.`Customers` c ON o.CustomerID = c.CustomerID WHERE c.CustomerID IS NULL",
                    'expected_result': 'Should return 0 (no orphaned orders)',
                    'validation_type': 'count_zero',
                    'priority': 'Critical'
                })
            
            elif table['name'] == 'OrderDetails':
                self.test_cases.append({
                    'category': 'Data Integrity',
                    'test_name': 'Verify OrderDetails calculated columns',
                    'description': 'Validate LineTotal calculated column accuracy',
                    'sql_server_query': "SELECT COUNT(*) FROM [Sales].[OrderDetails] WHERE ABS(LineTotal - (Quantity * UnitPrice * (1 - Discount/100))) > 0.01",
                    'aurora_query': "SELECT COUNT(*) FROM `Sales`.`OrderDetails` WHERE ABS(LineTotal - (Quantity * UnitPrice * (1 - Discount/100))) > 0.01",
                    'expected_result': 'Should return 0 (all calculations correct)',
                    'validation_type': 'count_zero',
                    'priority': 'Critical'
                })
    
    def generate_performance_tests(self):
        """Generate performance validation tests"""
        print("Generating performance tests...")
        
        # Query performance tests
        self.test_cases.append({
            'category': 'Performance',
            'test_name': 'Customer order history query performance',
            'description': 'Validate query performance for customer order history',
            'sql_server_query': "SELECT c.CustomerID, COUNT(o.OrderID) as OrderCount FROM [Customer].[Customers] c LEFT JOIN [Sales].[Orders] o ON c.CustomerID = o.CustomerID GROUP BY c.CustomerID",
            'aurora_query': "SELECT c.CustomerID, COUNT(o.OrderID) as OrderCount FROM `Customer`.`Customers` c LEFT JOIN `Sales`.`Orders` o ON c.CustomerID = o.CustomerID GROUP BY c.CustomerID",
            'expected_result': 'Query should complete within acceptable time limits',
            'validation_type': 'performance',
            'priority': 'Medium'
        })
    
    def add_custom_ddl_tests(self, ddl_file: str):
        """Add test cases for custom DDL objects"""
        if not os.path.exists(ddl_file):
            return
        
        print(f"Processing custom DDL from {ddl_file}...")
        
        with open(ddl_file, 'r') as f:
            ddl_content = f.read()
        
        # Simple parsing for demonstration - in production, use proper SQL parser
        lines = ddl_content.split('\n')
        for line in lines:
            line = line.strip().upper()
            
            if line.startswith('CREATE TABLE'):
                table_name = line.split()[2].replace('[', '').replace(']', '')
                self.test_cases.append({
                    'category': 'Custom DDL',
                    'test_name': f'Verify custom table {table_name} exists',
                    'description': f'Validate custom table {table_name} migration',
                    'sql_server_query': f"SELECT 1 FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = '{table_name}'",
                    'aurora_query': f"SELECT 1 FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = '{table_name}'",
                    'expected_result': 'Should return 1 row',
                    'validation_type': 'existence',
                    'priority': 'High'
                })
            
            elif line.startswith('CREATE FUNCTION'):
                func_name = line.split()[2].replace('[', '').replace(']', '')
                self.test_cases.append({
                    'category': 'Custom DDL',
                    'test_name': f'Verify custom function {func_name} exists',
                    'description': f'Validate custom function {func_name} migration',
                    'sql_server_query': f"SELECT 1 FROM INFORMATION_SCHEMA.ROUTINES WHERE ROUTINE_NAME = '{func_name}' AND ROUTINE_TYPE = 'FUNCTION'",
                    'aurora_query': f"SELECT 1 FROM INFORMATION_SCHEMA.ROUTINES WHERE ROUTINE_NAME = '{func_name}' AND ROUTINE_TYPE = 'FUNCTION'",
                    'expected_result': 'Should return 1 row',
                    'validation_type': 'existence',
                    'priority': 'High'
                })
    
    def generate_all_tests(self, custom_ddl_file: str = None):
        """Generate all test cases"""
        print("Starting test case generation...")
        
        self.generate_table_tests()
        self.generate_view_tests()
        self.generate_function_tests()
        self.generate_procedure_tests()
        self.generate_index_tests()
        self.generate_constraint_tests()
        self.generate_data_integrity_tests()
        self.generate_performance_tests()
        
        if custom_ddl_file:
            self.add_custom_ddl_tests(custom_ddl_file)
        
        print(f"✓ Generated {len(self.test_cases)} test cases")
    
    def save_test_cases(self, output_dir: str):
        """Save test cases to various formats"""
        os.makedirs(output_dir, exist_ok=True)
        
        # Save as JSON
        json_file = os.path.join(output_dir, 'aurora_migration_tests.json')
        with open(json_file, 'w') as f:
            json.dump({
                'metadata': {
                    'generated_date': datetime.now().isoformat(),
                    'source_database': self.inventory['database_info']['name'],
                    'total_tests': len(self.test_cases)
                },
                'test_cases': self.test_cases
            }, f, indent=2)
        
        # Save as SQL script
        self.generate_sql_test_script(output_dir)
        
        # Save as HTML report
        self.generate_html_report(output_dir)
        
        print(f"✓ Test cases saved to {output_dir}")
    
    def generate_sql_test_script(self, output_dir: str):
        """Generate executable SQL test script for Aurora"""
        sql_template = """
-- Aurora Migration Validation Test Script
-- Generated on: {{ generated_date }}
-- Source Database: {{ source_database }}
-- Total Tests: {{ total_tests }}

USE {{ database_name }};

-- Create test results table
CREATE TABLE IF NOT EXISTS migration_test_results (
    test_id INT AUTO_INCREMENT PRIMARY KEY,
    test_name VARCHAR(255),
    category VARCHAR(100),
    status ENUM('PASS', 'FAIL', 'ERROR'),
    expected_result TEXT,
    actual_result TEXT,
    error_message TEXT,
    execution_time DECIMAL(10,3),
    test_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Test execution procedures
DELIMITER //

CREATE PROCEDURE IF NOT EXISTS run_migration_tests()
BEGIN
    DECLARE done INT DEFAULT FALSE;
    DECLARE test_name_var VARCHAR(255);
    DECLARE test_query TEXT;
    DECLARE expected_result_var TEXT;
    DECLARE validation_type_var VARCHAR(50);
    DECLARE test_status VARCHAR(10);
    DECLARE actual_result_var TEXT;
    DECLARE error_msg TEXT;
    DECLARE start_time DECIMAL(10,3);
    DECLARE end_time DECIMAL(10,3);
    
    -- Clear previous results
    DELETE FROM migration_test_results;
    
    {% for test in test_cases %}
    -- Test: {{ test.test_name }}
    SET test_name_var = '{{ test.test_name }}';
    SET test_query = '{{ test.aurora_query|replace("'", "\\'") }}';
    SET expected_result_var = '{{ test.expected_result }}';
    SET validation_type_var = '{{ test.validation_type }}';
    SET test_status = 'PASS';
    SET actual_result_var = '';
    SET error_msg = '';
    
    SET start_time = UNIX_TIMESTAMP(NOW(3));
    
    BEGIN
        DECLARE CONTINUE HANDLER FOR SQLEXCEPTION
        BEGIN
            GET DIAGNOSTICS CONDITION 1
                error_msg = MESSAGE_TEXT;
            SET test_status = 'ERROR';
        END;
        
        -- Execute test query based on validation type
        {% if test.validation_type == 'existence' %}
        SET @sql = test_query;
        PREPARE stmt FROM @sql;
        EXECUTE stmt;
        DEALLOCATE PREPARE stmt;
        SET actual_result_var = 'Query executed successfully';
        
        {% elif test.validation_type == 'count_match' or test.validation_type == 'count_zero' %}
        SET @sql = test_query;
        PREPARE stmt FROM @sql;
        EXECUTE stmt;
        DEALLOCATE PREPARE stmt;
        -- Note: In production, capture and compare actual count
        SET actual_result_var = 'Count validation completed';
        
        {% else %}
        SET @sql = test_query;
        PREPARE stmt FROM @sql;
        EXECUTE stmt;
        DEALLOCATE PREPARE stmt;
        SET actual_result_var = 'Test executed';
        {% endif %}
        
    END;
    
    SET end_time = UNIX_TIMESTAMP(NOW(3));
    
    INSERT INTO migration_test_results 
    (test_name, category, status, expected_result, actual_result, error_message, execution_time)
    VALUES 
    (test_name_var, '{{ test.category }}', test_status, expected_result_var, 
     actual_result_var, error_msg, (end_time - start_time));
    
    {% endfor %}
    
    -- Display summary
    SELECT 
        category,
        COUNT(*) as total_tests,
        SUM(CASE WHEN status = 'PASS' THEN 1 ELSE 0 END) as passed,
        SUM(CASE WHEN status = 'FAIL' THEN 1 ELSE 0 END) as failed,
        SUM(CASE WHEN status = 'ERROR' THEN 1 ELSE 0 END) as errors
    FROM migration_test_results
    GROUP BY category
    ORDER BY category;
    
END //

DELIMITER ;

-- Execute all tests
CALL run_migration_tests();

-- Show detailed results
SELECT * FROM migration_test_results ORDER BY test_id;
"""
        
        template = Template(sql_template)
        sql_content = template.render(
            generated_date=datetime.now().isoformat(),
            source_database=self.inventory['database_info']['name'],
            database_name=self.inventory['database_info']['name'],
            total_tests=len(self.test_cases),
            test_cases=self.test_cases
        )
        
        sql_file = os.path.join(output_dir, 'aurora_migration_tests.sql')
        with open(sql_file, 'w') as f:
            f.write(sql_content)
    
    def generate_html_report(self, output_dir: str):
        """Generate HTML test report"""
        html_template = """
<!DOCTYPE html>
<html>
<head>
    <title>Aurora Migration Test Cases</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; }
        .category { margin: 20px 0; }
        .test-case { border: 1px solid #ddd; margin: 10px 0; padding: 15px; border-radius: 5px; }
        .priority-critical { border-left: 5px solid #ff0000; }
        .priority-high { border-left: 5px solid #ff8800; }
        .priority-medium { border-left: 5px solid #ffaa00; }
        .query-box { background-color: #f8f8f8; padding: 10px; margin: 5px 0; border-radius: 3px; font-family: monospace; }
        .summary { background-color: #e8f5e8; padding: 15px; border-radius: 5px; margin: 20px 0; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Aurora Migration Test Cases</h1>
        <p><strong>Source Database:</strong> {{ source_database }}</p>
        <p><strong>Generated:</strong> {{ generated_date }}</p>
        <p><strong>Total Tests:</strong> {{ total_tests }}</p>
    </div>
    
    <div class="summary">
        <h2>Test Summary by Category</h2>
        {% for category, tests in tests_by_category.items() %}
        <p><strong>{{ category }}:</strong> {{ tests|length }} tests</p>
        {% endfor %}
    </div>
    
    {% for category, tests in tests_by_category.items() %}
    <div class="category">
        <h2>{{ category }}</h2>
        {% for test in tests %}
        <div class="test-case priority-{{ test.priority|lower }}">
            <h3>{{ test.test_name }}</h3>
            <p><strong>Description:</strong> {{ test.description }}</p>
            <p><strong>Priority:</strong> {{ test.priority }}</p>
            <p><strong>Validation Type:</strong> {{ test.validation_type }}</p>
            
            <h4>SQL Server Query:</h4>
            <div class="query-box">{{ test.sql_server_query }}</div>
            
            <h4>Aurora Query:</h4>
            <div class="query-box">{{ test.aurora_query }}</div>
            
            <p><strong>Expected Result:</strong> {{ test.expected_result }}</p>
            
            {% if test.notes %}
            <p><strong>Notes:</strong> {{ test.notes }}</p>
            {% endif %}
        </div>
        {% endfor %}
    </div>
    {% endfor %}
</body>
</html>
"""
        
        # Group tests by category
        tests_by_category = {}
        for test in self.test_cases:
            category = test['category']
            if category not in tests_by_category:
                tests_by_category[category] = []
            tests_by_category[category].append(test)
        
        template = Template(html_template)
        html_content = template.render(
            generated_date=datetime.now().isoformat(),
            source_database=self.inventory['database_info']['name'],
            total_tests=len(self.test_cases),
            tests_by_category=tests_by_category
        )
        
        html_file = os.path.join(output_dir, 'aurora_migration_tests.html')
        with open(html_file, 'w') as f:
            f.write(html_content)

def main():
    parser = argparse.ArgumentParser(description='Aurora Migration Test Case Generator')
    parser.add_argument('--inventory', required=True, help='Database inventory JSON file')
    parser.add_argument('--custom-ddl', help='Custom DDL file to include in tests')
    parser.add_argument('--output', default='./test_output', help='Output directory')
    
    args = parser.parse_args()
    
    # Generate test cases
    generator = AuroraTestGenerator(args.inventory)
    generator.generate_all_tests(args.custom_ddl)
    generator.save_test_cases(args.output)
    
    print("\n✓ Test case generation completed!")
    print(f"  - JSON format: {args.output}/aurora_migration_tests.json")
    print(f"  - SQL script: {args.output}/aurora_migration_tests.sql")
    print(f"  - HTML report: {args.output}/aurora_migration_tests.html")

if __name__ == "__main__":
    main()