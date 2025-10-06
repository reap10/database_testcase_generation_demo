#!/usr/bin/env python3
"""
SQL Server to Aurora Migration Demo Runner
Orchestrates the complete migration validation workflow
"""

import os
import sys
import subprocess
import argparse
import json
from datetime import datetime

class MigrationDemo:
    def __init__(self, config_file: str = None):
        self.config = self.load_config(config_file)
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        
    def load_config(self, config_file: str) -> dict:
        """Load configuration from file or use defaults"""
        default_config = {
            "sql_server": {
                "server": "localhost",
                "database": "ECommerceDemo",
                "username": "",
                "password": "",
                "use_windows_auth": True
            },
            "aurora": {
                "endpoint": "",
                "database": "ECommerceDemo",
                "username": "admin",
                "password": ""
            },
            "output_dirs": {
                "inventory": "./inventory_output",
                "tests": "./validation-tests",
                "reports": "./reports"
            },
            "custom_ddl_file": None
        }
        
        if config_file and os.path.exists(config_file):
            with open(config_file, 'r') as f:
                user_config = json.load(f)
                # Merge with defaults
                for key, value in user_config.items():
                    if isinstance(value, dict) and key in default_config:
                        default_config[key].update(value)
                    else:
                        default_config[key] = value
        
        return default_config
    
    def create_sample_database(self):
        """Create the sample SQL Server database"""
        print("=" * 60)
        print("STEP 1: Creating Sample SQL Server Database")
        print("=" * 60)
        
        sql_files = [
            os.path.join(self.base_dir, "source-database", "create_sample_database.sql"),
            os.path.join(self.base_dir, "source-database", "insert_sample_data.sql")
        ]
        
        for sql_file in sql_files:
            if not os.path.exists(sql_file):
                print(f"✗ SQL file not found: {sql_file}")
                return False
            
            print(f"📄 Executing: {os.path.basename(sql_file)}")
            
            # Build sqlcmd command
            cmd = ["sqlcmd", "-S", self.config["sql_server"]["server"]]
            
            if not self.config["sql_server"]["use_windows_auth"]:
                cmd.extend(["-U", self.config["sql_server"]["username"]])
                cmd.extend(["-P", self.config["sql_server"]["password"]])
            else:
                cmd.append("-E")  # Use Windows authentication
            
            cmd.extend(["-i", sql_file])
            
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, check=True)
                print("✓ SQL script executed successfully")
                if result.stdout:
                    print(f"Output: {result.stdout.strip()}")
            except subprocess.CalledProcessError as e:
                print(f"✗ Error executing SQL script: {e}")
                if e.stderr:
                    print(f"Error details: {e.stderr}")
                return False
            except FileNotFoundError:
                print("✗ sqlcmd not found. Please install SQL Server command line tools.")
                return False
        
        print("✅ Sample database created successfully!")
        return True
    
    def run_inventory_scan(self):
        """Run database inventory scan"""
        print("\n" + "=" * 60)
        print("STEP 2: Running Database Inventory Scan")
        print("=" * 60)
        
        inventory_script = os.path.join(self.base_dir, "migration-scripts", "database_inventory.py")
        
        if not os.path.exists(inventory_script):
            print(f"✗ Inventory script not found: {inventory_script}")
            return False
        
        # Build command
        cmd = [
            sys.executable, inventory_script,
            "--server", self.config["sql_server"]["server"],
            "--database", self.config["sql_server"]["database"],
            "--output", self.config["output_dirs"]["inventory"]
        ]
        
        if not self.config["sql_server"]["use_windows_auth"]:
            cmd.extend(["--username", self.config["sql_server"]["username"]])
            cmd.extend(["--password", self.config["sql_server"]["password"]])
        
        try:
            print("🔍 Scanning database objects...")
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            print(result.stdout)
            print("✅ Database inventory completed!")
            return True
        except subprocess.CalledProcessError as e:
            print(f"✗ Inventory scan failed: {e}")
            if e.stderr:
                print(f"Error details: {e.stderr}")
            return False
    
    def generate_test_cases(self):
        """Generate migration test cases"""
        print("\n" + "=" * 60)
        print("STEP 3: Generating Migration Test Cases")
        print("=" * 60)
        
        test_generator = os.path.join(self.base_dir, "test-generator", "test_case_generator.py")
        inventory_file = os.path.join(self.config["output_dirs"]["inventory"], "database_inventory.json")
        
        if not os.path.exists(test_generator):
            print(f"✗ Test generator not found: {test_generator}")
            return False
        
        if not os.path.exists(inventory_file):
            print(f"✗ Inventory file not found: {inventory_file}")
            print("Please run inventory scan first.")
            return False
        
        # Build command
        cmd = [
            sys.executable, test_generator,
            "--inventory", inventory_file,
            "--output", self.config["output_dirs"]["tests"]
        ]
        
        if self.config["custom_ddl_file"] and os.path.exists(self.config["custom_ddl_file"]):
            cmd.extend(["--custom-ddl", self.config["custom_ddl_file"]])
            print(f"📄 Including custom DDL: {self.config['custom_ddl_file']}")
        
        try:
            print("🧪 Generating test cases...")
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            print(result.stdout)
            print("✅ Test cases generated successfully!")
            return True
        except subprocess.CalledProcessError as e:
            print(f"✗ Test generation failed: {e}")
            if e.stderr:
                print(f"Error details: {e.stderr}")
            return False
    
    def create_migration_report(self):
        """Create comprehensive migration report"""
        print("\n" + "=" * 60)
        print("STEP 4: Creating Migration Report")
        print("=" * 60)
        
        # Load inventory data
        inventory_file = os.path.join(self.config["output_dirs"]["inventory"], "database_inventory.json")
        
        if not os.path.exists(inventory_file):
            print("✗ Inventory file not found")
            return False
        
        with open(inventory_file, 'r') as f:
            inventory = json.load(f)
        
        # Load test cases
        test_file = os.path.join(self.config["output_dirs"]["tests"], "aurora_migration_tests.json")
        
        if not os.path.exists(test_file):
            print("✗ Test cases file not found")
            return False
        
        with open(test_file, 'r') as f:
            tests = json.load(f)
        
        # Create reports directory
        os.makedirs(self.config["output_dirs"]["reports"], exist_ok=True)
        
        # Generate executive summary
        self.create_executive_summary(inventory, tests)
        
        # Generate technical details
        self.create_technical_report(inventory, tests)
        
        print("✅ Migration report created successfully!")
        return True
    
    def create_executive_summary(self, inventory: dict, tests: dict):
        """Create executive summary report"""
        summary_file = os.path.join(self.config["output_dirs"]["reports"], "executive_summary.md")
        
        with open(summary_file, 'w') as f:
            f.write(f"""# SQL Server to Aurora Migration - Executive Summary

## Migration Overview

**Source Database:** {inventory['database_info']['name']}  
**Target Platform:** Amazon Aurora MySQL  
**Assessment Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Total Test Cases Generated:** {tests['metadata']['total_tests']}

## Database Inventory Summary

| Object Type | Count | Migration Complexity |
|-------------|-------|---------------------|
| Tables | {len(inventory['tables'])} | Low-Medium |
| Views | {len(inventory['views'])} | Medium |
| Functions | {len(inventory['functions'])} | High |
| Stored Procedures | {len(inventory['procedures'])} | High |
| Indexes | {len(inventory['indexes'])} | Low |
| Constraints | {len(inventory['constraints'])} | Medium |

## Migration Readiness Assessment

### ✅ Low Risk Items
- **Tables**: Standard table structures with common data types
- **Indexes**: Most indexes can be migrated with minimal changes
- **Basic Constraints**: Primary keys and foreign keys

### ⚠️ Medium Risk Items
- **Views**: May require syntax adjustments for MySQL compatibility
- **Constraints**: Check constraints need validation
- **Data Types**: Some SQL Server specific types need mapping

### 🔴 High Risk Items
- **Functions**: Require complete rewrite for MySQL syntax
- **Stored Procedures**: Complex logic needs careful conversion
- **Advanced Features**: Identity columns, computed columns

## Recommended Migration Approach

1. **Phase 1**: Schema and table migration
2. **Phase 2**: Data migration with validation
3. **Phase 3**: Function and procedure conversion
4. **Phase 4**: Performance optimization and testing

## Test Coverage

The generated test suite provides comprehensive validation across:

- **Structure Validation**: {sum(1 for tc in tests['test_cases'] if tc['category'] in ['Table Structure', 'Indexes', 'Constraints'])} tests
- **Data Integrity**: {sum(1 for tc in tests['test_cases'] if tc['category'] == 'Data Migration')} tests  
- **Functional Testing**: {sum(1 for tc in tests['test_cases'] if tc['category'] in ['Functions', 'Stored Procedures', 'Views'])} tests
- **Performance Validation**: {sum(1 for tc in tests['test_cases'] if tc['category'] == 'Performance')} tests

## Next Steps

1. Review detailed technical report
2. Execute schema migration
3. Run data migration
4. Execute validation test suite
5. Performance tuning and optimization

## Estimated Timeline

- **Preparation**: 1-2 days
- **Schema Migration**: 2-3 days  
- **Data Migration**: 1-2 days
- **Testing & Validation**: 2-3 days
- **Performance Tuning**: 1-2 days

**Total Estimated Duration**: 7-12 days
""")
        
        print(f"📊 Executive summary: {summary_file}")
    
    def create_technical_report(self, inventory: dict, tests: dict):
        """Create detailed technical report"""
        tech_file = os.path.join(self.config["output_dirs"]["reports"], "technical_details.md")
        
        with open(tech_file, 'w') as f:
            f.write(f"""# Technical Migration Details

## Database Schema Analysis

### Tables ({len(inventory['tables'])})
""")
            
            for table in inventory['tables']:
                f.write(f"""
#### {table['schema']}.{table['name']}
- **Columns**: {table['column_count']}
- **Rows**: {table['row_count']:,}
- **Migration Priority**: {'High' if table['row_count'] > 10000 else 'Medium' if table['row_count'] > 1000 else 'Low'}
""")
            
            f.write(f"""
### Functions ({len(inventory['functions'])})
""")
            
            for func in inventory['functions']:
                f.write(f"""
#### {func['schema']}.{func['name']}
- **Type**: {func['type']}
- **Created**: {func['created']}
- **Conversion Required**: Yes (T-SQL to MySQL syntax)
""")
            
            f.write(f"""
### Stored Procedures ({len(inventory['procedures'])})
""")
            
            for proc in inventory['procedures']:
                f.write(f"""
#### {proc['schema']}.{proc['name']}
- **Type**: {proc['type']}
- **Created**: {proc['created']}
- **Conversion Required**: Yes (T-SQL to MySQL syntax)
""")
            
            f.write("""
## Data Type Mapping Requirements

| SQL Server Type | Aurora MySQL Type | Action Required |
|----------------|-------------------|-----------------|
| INT IDENTITY | INT AUTO_INCREMENT | Syntax change |
| NVARCHAR | VARCHAR | Character set consideration |
| DATETIME2 | DATETIME(6) | Precision mapping |
| BIT | TINYINT(1) | Type conversion |

## Test Execution Instructions

1. **Connect to Aurora MySQL**:
   ```bash
   mysql -h your-aurora-endpoint -u username -p
   ```

2. **Execute test suite**:
   ```sql
   source validation-tests/aurora_migration_tests.sql
   ```

3. **Review results**:
   ```sql
   SELECT * FROM migration_test_results WHERE status != 'PASS';
   ```

## Performance Considerations

- **Indexing Strategy**: Review and optimize indexes for Aurora
- **Query Optimization**: Update queries for MySQL optimizer
- **Connection Pooling**: Configure appropriate connection limits
- **Read Replicas**: Consider for read-heavy workloads

## Risk Mitigation

1. **Backup Strategy**: Full backup before migration
2. **Rollback Plan**: Documented rollback procedures
3. **Parallel Testing**: Run both systems during transition
4. **Monitoring**: Comprehensive monitoring setup
""")
        
        print(f"📋 Technical report: {tech_file}")
    
    def display_summary(self):
        """Display final summary"""
        print("\n" + "=" * 60)
        print("MIGRATION DEMO COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        
        print("\n📁 Generated Files:")
        
        # Inventory files
        inventory_dir = self.config["output_dirs"]["inventory"]
        if os.path.exists(inventory_dir):
            print(f"\n🔍 Database Inventory ({inventory_dir}):")
            for file in os.listdir(inventory_dir):
                print(f"  - {file}")
        
        # Test files
        test_dir = self.config["output_dirs"]["tests"]
        if os.path.exists(test_dir):
            print(f"\n🧪 Test Cases ({test_dir}):")
            for file in os.listdir(test_dir):
                print(f"  - {file}")
        
        # Report files
        report_dir = self.config["output_dirs"]["reports"]
        if os.path.exists(report_dir):
            print(f"\n📊 Reports ({report_dir}):")
            for file in os.listdir(report_dir):
                print(f"  - {file}")
        
        print(f"\n📖 Documentation:")
        print(f"  - Migration Guide: documentation/migration_guide.md")
        print(f"  - README: README.md")
        
        print(f"\n🚀 Next Steps:")
        print(f"  1. Review the executive summary in {report_dir}/executive_summary.md")
        print(f"  2. Execute the migration following documentation/migration_guide.md")
        print(f"  3. Run validation tests using {test_dir}/aurora_migration_tests.sql")
        print(f"  4. Monitor results and optimize performance")
    
    def run_complete_demo(self):
        """Run the complete migration demo workflow"""
        print("🚀 Starting SQL Server to Aurora Migration Demo")
        print(f"Configuration loaded from: {self.config}")
        
        steps = [
            ("Create Sample Database", self.create_sample_database),
            ("Run Inventory Scan", self.run_inventory_scan),
            ("Generate Test Cases", self.generate_test_cases),
            ("Create Migration Report", self.create_migration_report)
        ]
        
        for step_name, step_func in steps:
            if not step_func():
                print(f"\n❌ Demo failed at step: {step_name}")
                return False
        
        self.display_summary()
        return True

def main():
    parser = argparse.ArgumentParser(description='SQL Server to Aurora Migration Demo')
    parser.add_argument('--config', help='Configuration file (JSON format)')
    parser.add_argument('--step', choices=['database', 'inventory', 'tests', 'report', 'all'], 
                       default='all', help='Run specific step or all steps')
    
    args = parser.parse_args()
    
    demo = MigrationDemo(args.config)
    
    if args.step == 'all':
        demo.run_complete_demo()
    elif args.step == 'database':
        demo.create_sample_database()
    elif args.step == 'inventory':
        demo.run_inventory_scan()
    elif args.step == 'tests':
        demo.generate_test_cases()
    elif args.step == 'report':
        demo.create_migration_report()

if __name__ == "__main__":
    main()