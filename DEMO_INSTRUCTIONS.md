# SQL Server to Aurora Migration Demo - Quick Start Guide

## Overview

This demo showcases a complete SQL Server to Amazon Aurora migration workflow with automated test case generation. It creates a sample e-commerce database, inventories all objects, and generates comprehensive validation tests.

## Prerequisites

### Software Requirements
- **SQL Server** (Express, Standard, or Enterprise)
- **Python 3.7+** with pip
- **SQL Server Command Line Tools** (sqlcmd)
- **Git** (for cloning the demo)

### Optional (for full migration testing)
- **Amazon Aurora MySQL cluster**
- **AWS CLI** configured
- **MySQL client tools**

## Quick Demo (5 minutes)

### 1. Install Dependencies

```bash
# Navigate to demo directory
cd sql-aurora-migration-demo

# Install Python packages
pip install -r requirements.txt
```

### 2. Configure Connection

Edit `config.json` with your SQL Server details:

```json
{
  "sql_server": {
    "server": "localhost",
    "database": "ECommerceDemo",
    "username": "sa",
    "password": "YourPassword123!",
    "use_windows_auth": false
  }
}
```

For Windows Authentication, set `"use_windows_auth": true` and remove username/password.

### 3. Run Complete Demo

```bash
# Run all steps automatically
python run_demo.py --config config.json

# Or run individual steps
python run_demo.py --step database    # Create sample database
python run_demo.py --step inventory   # Scan database objects
python run_demo.py --step tests       # Generate test cases
python run_demo.py --step report      # Create migration report
```

### 4. Review Results

The demo generates several outputs:

**📁 inventory_output/**
- `database_inventory.json` - Complete database catalog
- `inventory_summary.csv` - Object count summary

**📁 validation-tests/**
- `aurora_migration_tests.json` - Test cases in JSON format
- `aurora_migration_tests.sql` - Executable SQL test script
- `aurora_migration_tests.html` - Human-readable test report

**📁 reports/**
- `executive_summary.md` - High-level migration assessment
- `technical_details.md` - Detailed technical analysis

## Sample Database Contents

The demo creates a comprehensive e-commerce database with:

### Core Tables (7)
- `Customer.Customers` - Customer information
- `Customer.Addresses` - Customer addresses
- `Inventory.Categories` - Product categories (hierarchical)
- `Inventory.Products` - Product catalog
- `Sales.Orders` - Order headers
- `Sales.OrderDetails` - Order line items
- `Inventory.StockTransactions` - Inventory movements

### Business Logic (3 Functions)
- `Customer.fn_GetCustomerLifetimeValue` - Calculate customer LTV
- `Inventory.fn_GetProductProfitMargin` - Calculate profit margins
- `Sales.fn_CalculateOrderTotal` - Calculate order totals with tax

### Stored Procedures (3)
- `Customer.sp_AddCustomerWithAddress` - Add customer with address
- `Sales.sp_ProcessOrder` - Process order with inventory updates
- `Customer.sp_GetCustomerOrderSummary` - Get customer summary

### Views (2)
- `Sales.vw_CustomerOrderHistory` - Customer order history
- `Inventory.vw_ProductSalesSummary` - Product sales analytics

### Additional Objects
- **Indexes**: Performance indexes on key columns
- **Constraints**: Foreign keys, check constraints
- **Sample Data**: Realistic test data across all tables

## Custom DDL Extension

The demo includes `custom_objects.sql` showing how to add additional objects:

```sql
-- Additional tables
CREATE TABLE Sales.Promotions (...);
CREATE TABLE Inventory.ProductReviews (...);

-- Custom functions
CREATE FUNCTION Sales.fn_CalculateShippingCost (...);

-- Custom procedures
CREATE PROCEDURE Sales.sp_ApplyPromotion (...);
```

When you run the test generator with `--custom-ddl`, it automatically creates test cases for these objects too.

## Generated Test Categories

### 1. Table Structure Tests
- Table existence validation
- Column count verification
- Data type mapping checks
- Constraint migration validation

### 2. Data Migration Tests
- Row count comparison (SQL Server vs Aurora)
- Data integrity verification
- Calculated column validation
- Foreign key relationship checks

### 3. Function Tests
- Function existence validation
- Parameter compatibility
- Return value verification
- Business logic accuracy

### 4. Procedure Tests
- Procedure existence validation
- Execution success verification
- Parameter handling
- Transaction behavior

### 5. Performance Tests
- Query execution validation
- Index effectiveness
- Join performance

### 6. Custom Object Tests
- Custom table validation
- Custom function testing
- Custom procedure verification

## Test Execution (Aurora Required)

If you have an Aurora MySQL cluster, you can execute the generated tests:

### 1. Update Aurora Configuration

```json
{
  "aurora": {
    "endpoint": "your-cluster.cluster-xyz.us-east-1.rds.amazonaws.com",
    "database": "ECommerceDemo",
    "username": "admin",
    "password": "YourPassword"
  }
}
```

### 2. Execute Migration Tests

```bash
# Connect to Aurora
mysql -h your-aurora-endpoint -u admin -p

# Run test suite
source validation-tests/aurora_migration_tests.sql

# View results
SELECT category, 
       COUNT(*) as total_tests,
       SUM(CASE WHEN status = 'PASS' THEN 1 ELSE 0 END) as passed,
       SUM(CASE WHEN status = 'FAIL' THEN 1 ELSE 0 END) as failed
FROM migration_test_results 
GROUP BY category;
```

## Demo Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   SQL Server    │───▶│  Inventory Tool  │───▶│  Test Generator │
│ Sample Database │    │ (Python Script)  │    │ (Python Script) │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
                       ┌──────────────────┐    ┌─────────────────┐
                       │ Database Catalog │    │   Test Suite    │
                       │     (JSON)       │    │ (SQL/HTML/JSON) │
                       └──────────────────┘    └─────────────────┘
```

## Key Features Demonstrated

### 1. **Automated Discovery**
- Scans all database objects automatically
- Captures metadata, relationships, and dependencies
- Generates comprehensive inventory

### 2. **Intelligent Test Generation**
- Creates appropriate tests for each object type
- Validates structure, data, and functionality
- Includes performance and integrity checks

### 3. **Multiple Output Formats**
- **JSON**: Machine-readable test definitions
- **SQL**: Executable test scripts for Aurora
- **HTML**: Human-readable test documentation
- **Markdown**: Executive and technical reports

### 4. **Extensible Framework**
- Add custom DDL objects
- Automatically generate corresponding tests
- Maintain test coverage as schema evolves

### 5. **Production-Ready**
- Comprehensive error handling
- Detailed logging and reporting
- Configurable connection settings
- Modular architecture

## Troubleshooting

### Common Issues

1. **SQL Server Connection Failed**
   ```
   Error: Login failed for user
   ```
   - Verify SQL Server is running
   - Check username/password in config.json
   - Ensure SQL Server authentication is enabled

2. **sqlcmd Not Found**
   ```
   Error: sqlcmd not found
   ```
   - Install SQL Server Command Line Tools
   - Add sqlcmd to system PATH

3. **Python Package Errors**
   ```
   Error: No module named 'pyodbc'
   ```
   - Install requirements: `pip install -r requirements.txt`
   - May need to install ODBC drivers

4. **Permission Denied**
   ```
   Error: CREATE DATABASE permission denied
   ```
   - Ensure user has dbcreator role
   - Or run as sysadmin

### Getting Help

1. **Check Logs**: Review console output for detailed error messages
2. **Verify Configuration**: Ensure config.json has correct connection details
3. **Test Connectivity**: Use sqlcmd to test SQL Server connection manually
4. **Review Documentation**: See `documentation/migration_guide.md` for detailed instructions

## Next Steps

After running the demo:

1. **Review Generated Reports**
   - Executive summary for high-level overview
   - Technical details for implementation planning

2. **Customize for Your Database**
   - Replace sample database with your actual database
   - Add your custom DDL objects
   - Modify test generation logic as needed

3. **Execute Real Migration**
   - Use AWS DMS for data migration
   - Apply generated test suite for validation
   - Monitor and optimize performance

4. **Extend the Framework**
   - Add more test categories
   - Integrate with CI/CD pipelines
   - Create custom validation rules

## Demo Value Proposition

This demo showcases how to:

✅ **Reduce Migration Risk** - Comprehensive validation ensures nothing is missed  
✅ **Accelerate Testing** - Automated test generation saves weeks of manual work  
✅ **Ensure Quality** - Systematic validation across all database objects  
✅ **Document Process** - Clear reports for stakeholders and technical teams  
✅ **Scale Approach** - Framework works for databases of any size  

The generated test suite provides confidence that your SQL Server to Aurora migration is complete and accurate!