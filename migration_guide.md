# SQL Server to Aurora Migration Guide

## Overview

This guide provides step-by-step instructions for migrating a SQL Server database to Amazon Aurora MySQL and validating the migration using automated test cases.

## Prerequisites

- SQL Server database (source)
- Amazon Aurora MySQL cluster (target)
- Python 3.7+ with required packages
- AWS CLI configured
- Database migration tools (AWS DMS or similar)

## Migration Process

### Phase 1: Pre-Migration Assessment

#### 1. Set Up Sample Database

```sql
-- Execute on SQL Server
sqlcmd -S your-server -d master -i source-database/create_sample_database.sql
sqlcmd -S your-server -d ECommerceDemo -i source-database/insert_sample_data.sql
```

#### 2. Run Database Inventory

```bash
# Install required Python packages
pip install pyodbc jinja2

# Run inventory scan
python migration-scripts/database_inventory.py \
  --server your-sql-server \
  --database ECommerceDemo \
  --username your-username \
  --password your-password \
  --output ./inventory_output
```

This generates:
- `database_inventory.json` - Complete database catalog
- `inventory_summary.csv` - High-level summary

#### 3. Generate Test Cases

```bash
# Generate comprehensive test suite
python test-generator/test_case_generator.py \
  --inventory ./inventory_output/database_inventory.json \
  --output ./validation-tests
```

Outputs:
- `aurora_migration_tests.json` - Test cases in JSON format
- `aurora_migration_tests.sql` - Executable SQL test script
- `aurora_migration_tests.html` - Human-readable test report

### Phase 2: Migration Execution

#### 1. Schema Migration

Use AWS Database Migration Service (DMS) or manual scripts to migrate:

1. **Schemas and Tables**
   - Convert SQL Server schemas to MySQL schemas
   - Map data types (see Data Type Mapping section)
   - Migrate table structures with constraints

2. **Views**
   - Convert T-SQL syntax to MySQL syntax
   - Update function calls and operators

3. **Functions and Procedures**
   - Rewrite using MySQL syntax
   - Handle parameter differences
   - Update control flow statements

4. **Indexes**
   - Recreate indexes with MySQL syntax
   - Optimize for Aurora performance characteristics

#### 2. Data Migration

```bash
# Using AWS DMS
aws dms create-replication-task \
  --replication-task-identifier sqlserver-to-aurora \
  --source-endpoint-arn arn:aws:dms:region:account:endpoint:source \
  --target-endpoint-arn arn:aws:dms:region:account:endpoint:target \
  --replication-instance-arn arn:aws:dms:region:account:rep:instance \
  --migration-type full-load-and-cdc \
  --table-mappings file://table-mappings.json
```

### Phase 3: Post-Migration Validation

#### 1. Execute Test Suite

```sql
-- Connect to Aurora MySQL
mysql -h your-aurora-endpoint -u username -p

-- Run the generated test script
source validation-tests/aurora_migration_tests.sql
```

#### 2. Review Test Results

```sql
-- View test summary
SELECT 
    category,
    COUNT(*) as total_tests,
    SUM(CASE WHEN status = 'PASS' THEN 1 ELSE 0 END) as passed,
    SUM(CASE WHEN status = 'FAIL' THEN 1 ELSE 0 END) as failed,
    SUM(CASE WHEN status = 'ERROR' THEN 1 ELSE 0 END) as errors,
    ROUND(AVG(execution_time), 3) as avg_execution_time
FROM migration_test_results
GROUP BY category;

-- View failed tests
SELECT test_name, category, error_message, actual_result
FROM migration_test_results
WHERE status IN ('FAIL', 'ERROR')
ORDER BY category, test_name;
```

## Data Type Mapping

| SQL Server Type | Aurora MySQL Type | Notes |
|----------------|-------------------|-------|
| INT IDENTITY | INT AUTO_INCREMENT | Identity becomes auto_increment |
| NVARCHAR(n) | VARCHAR(n) | Character set: utf8mb4 |
| DATETIME2 | DATETIME(6) | Microsecond precision |
| DECIMAL(p,s) | DECIMAL(p,s) | Direct mapping |
| BIT | TINYINT(1) | Boolean representation |
| UNIQUEIDENTIFIER | CHAR(36) | GUID as string |

## Function and Procedure Migration

### SQL Server Functions → MySQL Functions

```sql
-- SQL Server
CREATE FUNCTION fn_GetCustomerLifetimeValue(@CustomerID INT)
RETURNS DECIMAL(12,2)
AS
BEGIN
    DECLARE @LifetimeValue DECIMAL(12,2);
    SELECT @LifetimeValue = ISNULL(SUM(TotalAmount), 0)
    FROM Sales.Orders WHERE CustomerID = @CustomerID;
    RETURN @LifetimeValue;
END;

-- Aurora MySQL
DELIMITER //
CREATE FUNCTION fn_GetCustomerLifetimeValue(p_CustomerID INT)
RETURNS DECIMAL(12,2)
READS SQL DATA
DETERMINISTIC
BEGIN
    DECLARE v_LifetimeValue DECIMAL(12,2);
    SELECT IFNULL(SUM(TotalAmount), 0) INTO v_LifetimeValue
    FROM Sales.Orders WHERE CustomerID = p_CustomerID;
    RETURN v_LifetimeValue;
END //
DELIMITER ;
```

### SQL Server Procedures → MySQL Procedures

```sql
-- SQL Server
CREATE PROCEDURE sp_GetCustomerOrderSummary @CustomerID INT
AS
BEGIN
    SELECT c.FirstName + ' ' + c.LastName AS CustomerName,
           COUNT(o.OrderID) AS TotalOrders
    FROM Customer.Customers c
    LEFT JOIN Sales.Orders o ON c.CustomerID = o.CustomerID
    WHERE c.CustomerID = @CustomerID
    GROUP BY c.CustomerID, c.FirstName, c.LastName;
END;

-- Aurora MySQL
DELIMITER //
CREATE PROCEDURE sp_GetCustomerOrderSummary(IN p_CustomerID INT)
BEGIN
    SELECT CONCAT(c.FirstName, ' ', c.LastName) AS CustomerName,
           COUNT(o.OrderID) AS TotalOrders
    FROM Customer.Customers c
    LEFT JOIN Sales.Orders o ON c.CustomerID = o.CustomerID
    WHERE c.CustomerID = p_CustomerID
    GROUP BY c.CustomerID, c.FirstName, c.LastName;
END //
DELIMITER ;
```

## Adding Custom DDL

### 1. Create Custom DDL File

```sql
-- custom_objects.sql
CREATE TABLE Sales.Promotions (
    PromotionID INT IDENTITY(1,1) PRIMARY KEY,
    PromotionName NVARCHAR(100) NOT NULL,
    DiscountPercent DECIMAL(5,2),
    StartDate DATETIME2,
    EndDate DATETIME2
);

CREATE FUNCTION Sales.fn_CalculateDiscount(@Amount DECIMAL(10,2), @DiscountPercent DECIMAL(5,2))
RETURNS DECIMAL(10,2)
AS
BEGIN
    RETURN @Amount * (@DiscountPercent / 100);
END;
```

### 2. Generate Tests for Custom Objects

```bash
python test-generator/test_case_generator.py \
  --inventory ./inventory_output/database_inventory.json \
  --custom-ddl ./custom_objects.sql \
  --output ./validation-tests
```

## Test Categories

### 1. Table Structure Tests
- Table existence validation
- Column count verification
- Data type mapping validation
- Constraint migration verification

### 2. Data Migration Tests
- Row count comparison
- Data integrity checks
- Calculated column validation
- Foreign key relationship verification

### 3. Function and Procedure Tests
- Object existence validation
- Execution success verification
- Result comparison between source and target
- Parameter handling validation

### 4. Performance Tests
- Query execution time comparison
- Index effectiveness validation
- Join performance verification

### 5. Custom DDL Tests
- Custom object existence
- Functionality validation
- Integration testing

## Troubleshooting

### Common Migration Issues

1. **Character Set Issues**
   ```sql
   -- Set proper character set
   ALTER DATABASE your_database CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

2. **Date Format Differences**
   ```sql
   -- SQL Server: GETDATE()
   -- Aurora: NOW()
   ```

3. **String Concatenation**
   ```sql
   -- SQL Server: 'Hello' + ' World'
   -- Aurora: CONCAT('Hello', ' World')
   ```

4. **NULL Handling**
   ```sql
   -- SQL Server: ISNULL(value, default)
   -- Aurora: IFNULL(value, default)
   ```

### Performance Optimization

1. **Index Optimization**
   ```sql
   -- Analyze table statistics
   ANALYZE TABLE your_table;
   
   -- Check index usage
   SHOW INDEX FROM your_table;
   ```

2. **Query Optimization**
   ```sql
   -- Use EXPLAIN to analyze queries
   EXPLAIN SELECT * FROM your_table WHERE condition;
   ```

## Validation Checklist

- [ ] All tables migrated successfully
- [ ] Row counts match between source and target
- [ ] All views are functional
- [ ] Functions return correct results
- [ ] Stored procedures execute without errors
- [ ] Indexes are created and effective
- [ ] Constraints are enforced
- [ ] Performance meets requirements
- [ ] Custom objects are migrated
- [ ] Integration tests pass

## Next Steps

1. **Performance Tuning**
   - Optimize queries for Aurora
   - Adjust buffer pool settings
   - Configure read replicas if needed

2. **Application Updates**
   - Update connection strings
   - Modify application code for MySQL syntax
   - Test application functionality

3. **Monitoring Setup**
   - Configure CloudWatch metrics
   - Set up performance insights
   - Create alerting rules

4. **Backup and Recovery**
   - Configure automated backups
   - Test point-in-time recovery
   - Document recovery procedures