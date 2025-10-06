-- SQL Server Sample E-commerce Database for Aurora Migration Demo
-- This creates a comprehensive database with tables, relationships, functions, and procedures

USE master;
GO

-- Create the sample database
IF EXISTS (SELECT name FROM sys.databases WHERE name = 'ECommerceDemo')
    DROP DATABASE ECommerceDemo;
GO

CREATE DATABASE ECommerceDemo;
GO

USE ECommerceDemo;
GO

-- Create schemas
CREATE SCHEMA Sales;
GO
CREATE SCHEMA Inventory;
GO
CREATE SCHEMA Customer;
GO

-- 1. TABLES WITH RELATIONSHIPS

-- Customers table
CREATE TABLE Customer.Customers (
    CustomerID INT IDENTITY(1,1) PRIMARY KEY,
    FirstName NVARCHAR(50) NOT NULL,
    LastName NVARCHAR(50) NOT NULL,
    Email NVARCHAR(100) UNIQUE NOT NULL,
    Phone NVARCHAR(20),
    DateOfBirth DATE,
    CreatedDate DATETIME2 DEFAULT GETDATE(),
    IsActive BIT DEFAULT 1,
    CustomerType NVARCHAR(20) DEFAULT 'Regular'
);

-- Categories table
CREATE TABLE Inventory.Categories (
    CategoryID INT IDENTITY(1,1) PRIMARY KEY,
    CategoryName NVARCHAR(50) NOT NULL,
    Description NVARCHAR(255),
    ParentCategoryID INT NULL,
    IsActive BIT DEFAULT 1,
    FOREIGN KEY (ParentCategoryID) REFERENCES Inventory.Categories(CategoryID)
);

-- Products table
CREATE TABLE Inventory.Products (
    ProductID INT IDENTITY(1,1) PRIMARY KEY,
    ProductName NVARCHAR(100) NOT NULL,
    CategoryID INT NOT NULL,
    Price DECIMAL(10,2) NOT NULL,
    Cost DECIMAL(10,2) NOT NULL,
    StockQuantity INT DEFAULT 0,
    MinStockLevel INT DEFAULT 10,
    Description NVARCHAR(500),
    IsActive BIT DEFAULT 1,
    CreatedDate DATETIME2 DEFAULT GETDATE(),
    LastUpdated DATETIME2 DEFAULT GETDATE(),
    FOREIGN KEY (CategoryID) REFERENCES Inventory.Categories(CategoryID)
);

-- Orders table
CREATE TABLE Sales.Orders (
    OrderID INT IDENTITY(1,1) PRIMARY KEY,
    CustomerID INT NOT NULL,
    OrderDate DATETIME2 DEFAULT GETDATE(),
    ShippingDate DATETIME2 NULL,
    OrderStatus NVARCHAR(20) DEFAULT 'Pending',
    TotalAmount DECIMAL(12,2) NOT NULL,
    ShippingAddress NVARCHAR(255),
    PaymentMethod NVARCHAR(50),
    DiscountAmount DECIMAL(10,2) DEFAULT 0,
    TaxAmount DECIMAL(10,2) DEFAULT 0,
    FOREIGN KEY (CustomerID) REFERENCES Customer.Customers(CustomerID)
);

-- Order Details table
CREATE TABLE Sales.OrderDetails (
    OrderDetailID INT IDENTITY(1,1) PRIMARY KEY,
    OrderID INT NOT NULL,
    ProductID INT NOT NULL,
    Quantity INT NOT NULL,
    UnitPrice DECIMAL(10,2) NOT NULL,
    Discount DECIMAL(5,2) DEFAULT 0,
    LineTotal AS (Quantity * UnitPrice * (1 - Discount/100)) PERSISTED,
    FOREIGN KEY (OrderID) REFERENCES Sales.Orders(OrderID),
    FOREIGN KEY (ProductID) REFERENCES Inventory.Products(ProductID)
);

-- Customer Addresses table
CREATE TABLE Customer.Addresses (
    AddressID INT IDENTITY(1,1) PRIMARY KEY,
    CustomerID INT NOT NULL,
    AddressType NVARCHAR(20) NOT NULL, -- 'Billing', 'Shipping'
    Street NVARCHAR(100) NOT NULL,
    City NVARCHAR(50) NOT NULL,
    State NVARCHAR(50) NOT NULL,
    ZipCode NVARCHAR(10) NOT NULL,
    Country NVARCHAR(50) DEFAULT 'USA',
    IsDefault BIT DEFAULT 0,
    FOREIGN KEY (CustomerID) REFERENCES Customer.Customers(CustomerID)
);

-- Inventory Transactions table
CREATE TABLE Inventory.StockTransactions (
    TransactionID INT IDENTITY(1,1) PRIMARY KEY,
    ProductID INT NOT NULL,
    TransactionType NVARCHAR(20) NOT NULL, -- 'IN', 'OUT', 'ADJUSTMENT'
    Quantity INT NOT NULL,
    TransactionDate DATETIME2 DEFAULT GETDATE(),
    Reference NVARCHAR(100), -- Order ID or other reference
    Notes NVARCHAR(255),
    FOREIGN KEY (ProductID) REFERENCES Inventory.Products(ProductID)
);

-- 2. INDEXES FOR PERFORMANCE
CREATE INDEX IX_Orders_CustomerID ON Sales.Orders(CustomerID);
CREATE INDEX IX_Orders_OrderDate ON Sales.Orders(OrderDate);
CREATE INDEX IX_OrderDetails_OrderID ON Sales.OrderDetails(OrderID);
CREATE INDEX IX_OrderDetails_ProductID ON Sales.OrderDetails(ProductID);
CREATE INDEX IX_Products_CategoryID ON Inventory.Products(CategoryID);
CREATE INDEX IX_Customers_Email ON Customer.Customers(Email);
CREATE INDEX IX_StockTransactions_ProductID ON Inventory.StockTransactions(ProductID);

-- 3. FUNCTIONS

-- Calculate customer lifetime value
CREATE FUNCTION Customer.fn_GetCustomerLifetimeValue(@CustomerID INT)
RETURNS DECIMAL(12,2)
AS
BEGIN
    DECLARE @LifetimeValue DECIMAL(12,2);
    
    SELECT @LifetimeValue = ISNULL(SUM(TotalAmount), 0)
    FROM Sales.Orders
    WHERE CustomerID = @CustomerID;
    
    RETURN @LifetimeValue;
END;
GO

-- Calculate product profit margin
CREATE FUNCTION Inventory.fn_GetProductProfitMargin(@ProductID INT)
RETURNS DECIMAL(5,2)
AS
BEGIN
    DECLARE @ProfitMargin DECIMAL(5,2);
    
    SELECT @ProfitMargin = CASE 
        WHEN Price > 0 THEN ((Price - Cost) / Price) * 100
        ELSE 0
    END
    FROM Inventory.Products
    WHERE ProductID = @ProductID;
    
    RETURN ISNULL(@ProfitMargin, 0);
END;
GO

-- Get order total with tax
CREATE FUNCTION Sales.fn_CalculateOrderTotal(@OrderID INT, @TaxRate DECIMAL(5,4) = 0.0825)
RETURNS DECIMAL(12,2)
AS
BEGIN
    DECLARE @SubTotal DECIMAL(12,2);
    DECLARE @Total DECIMAL(12,2);
    
    SELECT @SubTotal = SUM(LineTotal)
    FROM Sales.OrderDetails
    WHERE OrderID = @OrderID;
    
    SET @Total = @SubTotal * (1 + @TaxRate);
    
    RETURN ISNULL(@Total, 0);
END;
GO

-- 4. STORED PROCEDURES

-- Add new customer with address
CREATE PROCEDURE Customer.sp_AddCustomerWithAddress
    @FirstName NVARCHAR(50),
    @LastName NVARCHAR(50),
    @Email NVARCHAR(100),
    @Phone NVARCHAR(20),
    @Street NVARCHAR(100),
    @City NVARCHAR(50),
    @State NVARCHAR(50),
    @ZipCode NVARCHAR(10),
    @CustomerID INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    
    BEGIN TRANSACTION;
    
    BEGIN TRY
        -- Insert customer
        INSERT INTO Customer.Customers (FirstName, LastName, Email, Phone)
        VALUES (@FirstName, @LastName, @Email, @Phone);
        
        SET @CustomerID = SCOPE_IDENTITY();
        
        -- Insert address
        INSERT INTO Customer.Addresses (CustomerID, AddressType, Street, City, State, ZipCode, IsDefault)
        VALUES (@CustomerID, 'Billing', @Street, @City, @State, @ZipCode, 1);
        
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

-- Process order with inventory update
CREATE PROCEDURE Sales.sp_ProcessOrder
    @CustomerID INT,
    @OrderItems NVARCHAR(MAX), -- JSON format: [{"ProductID":1,"Quantity":2,"UnitPrice":10.00}]
    @ShippingAddress NVARCHAR(255),
    @PaymentMethod NVARCHAR(50),
    @OrderID INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    
    DECLARE @TotalAmount DECIMAL(12,2) = 0;
    
    BEGIN TRANSACTION;
    
    BEGIN TRY
        -- Create order
        INSERT INTO Sales.Orders (CustomerID, ShippingAddress, PaymentMethod, TotalAmount)
        VALUES (@CustomerID, @ShippingAddress, @PaymentMethod, 0);
        
        SET @OrderID = SCOPE_IDENTITY();
        
        -- Parse JSON and insert order details
        INSERT INTO Sales.OrderDetails (OrderID, ProductID, Quantity, UnitPrice)
        SELECT 
            @OrderID,
            JSON_VALUE(value, '$.ProductID'),
            JSON_VALUE(value, '$.Quantity'),
            JSON_VALUE(value, '$.UnitPrice')
        FROM OPENJSON(@OrderItems);
        
        -- Update inventory
        INSERT INTO Inventory.StockTransactions (ProductID, TransactionType, Quantity, Reference)
        SELECT 
            od.ProductID,
            'OUT',
            -od.Quantity,
            'Order-' + CAST(@OrderID AS NVARCHAR(10))
        FROM Sales.OrderDetails od
        WHERE od.OrderID = @OrderID;
        
        -- Update product stock
        UPDATE p
        SET StockQuantity = p.StockQuantity - od.Quantity
        FROM Inventory.Products p
        INNER JOIN Sales.OrderDetails od ON p.ProductID = od.ProductID
        WHERE od.OrderID = @OrderID;
        
        -- Calculate and update total
        SELECT @TotalAmount = SUM(LineTotal)
        FROM Sales.OrderDetails
        WHERE OrderID = @OrderID;
        
        UPDATE Sales.Orders
        SET TotalAmount = @TotalAmount
        WHERE OrderID = @OrderID;
        
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

-- Get customer order summary
CREATE PROCEDURE Customer.sp_GetCustomerOrderSummary
    @CustomerID INT
AS
BEGIN
    SET NOCOUNT ON;
    
    SELECT 
        c.FirstName + ' ' + c.LastName AS CustomerName,
        c.Email,
        COUNT(o.OrderID) AS TotalOrders,
        SUM(o.TotalAmount) AS TotalSpent,
        AVG(o.TotalAmount) AS AverageOrderValue,
        MAX(o.OrderDate) AS LastOrderDate,
        Customer.fn_GetCustomerLifetimeValue(@CustomerID) AS LifetimeValue
    FROM Customer.Customers c
    LEFT JOIN Sales.Orders o ON c.CustomerID = o.CustomerID
    WHERE c.CustomerID = @CustomerID
    GROUP BY c.CustomerID, c.FirstName, c.LastName, c.Email;
END;
GO

-- 5. VIEWS

-- Customer order history view
CREATE VIEW Sales.vw_CustomerOrderHistory AS
SELECT 
    c.CustomerID,
    c.FirstName + ' ' + c.LastName AS CustomerName,
    o.OrderID,
    o.OrderDate,
    o.OrderStatus,
    o.TotalAmount,
    COUNT(od.OrderDetailID) AS ItemCount
FROM Customer.Customers c
INNER JOIN Sales.Orders o ON c.CustomerID = o.CustomerID
INNER JOIN Sales.OrderDetails od ON o.OrderID = od.OrderID
GROUP BY c.CustomerID, c.FirstName, c.LastName, o.OrderID, o.OrderDate, o.OrderStatus, o.TotalAmount;
GO

-- Product sales summary view
CREATE VIEW Inventory.vw_ProductSalesSummary AS
SELECT 
    p.ProductID,
    p.ProductName,
    cat.CategoryName,
    p.Price,
    p.StockQuantity,
    ISNULL(SUM(od.Quantity), 0) AS TotalSold,
    ISNULL(SUM(od.LineTotal), 0) AS TotalRevenue,
    Inventory.fn_GetProductProfitMargin(p.ProductID) AS ProfitMargin
FROM Inventory.Products p
INNER JOIN Inventory.Categories cat ON p.CategoryID = cat.CategoryID
LEFT JOIN Sales.OrderDetails od ON p.ProductID = od.ProductID
GROUP BY p.ProductID, p.ProductName, cat.CategoryName, p.Price, p.StockQuantity;
GO

PRINT 'Sample database created successfully!';
PRINT 'Database includes:';
PRINT '- 7 tables with relationships';
PRINT '- 3 user-defined functions';
PRINT '- 3 stored procedures';
PRINT '- 2 views';
PRINT '- Multiple indexes';
PRINT 'Ready for migration to Aurora!';