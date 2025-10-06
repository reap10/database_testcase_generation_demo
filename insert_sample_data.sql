-- Insert sample data for the E-commerce database
USE ECommerceDemo;
GO

-- Insert Categories
INSERT INTO Inventory.Categories (CategoryName, Description, ParentCategoryID) VALUES
('Electronics', 'Electronic devices and accessories', NULL),
('Computers', 'Desktop and laptop computers', 1),
('Mobile Devices', 'Smartphones and tablets', 1),
('Clothing', 'Apparel and accessories', NULL),
('Men''s Clothing', 'Clothing for men', 4),
('Women''s Clothing', 'Clothing for women', 4),
('Books', 'Physical and digital books', NULL),
('Fiction', 'Fiction books', 7),
('Non-Fiction', 'Non-fiction books', 7),
('Home & Garden', 'Home improvement and garden supplies', NULL);

-- Insert Products
INSERT INTO Inventory.Products (ProductName, CategoryID, Price, Cost, StockQuantity, Description) VALUES
('Dell Laptop XPS 13', 2, 1299.99, 899.99, 25, 'High-performance ultrabook with Intel i7 processor'),
('iPhone 14 Pro', 3, 999.99, 699.99, 50, 'Latest iPhone with advanced camera system'),
('Samsung Galaxy S23', 3, 899.99, 629.99, 30, 'Premium Android smartphone'),
('MacBook Air M2', 2, 1199.99, 849.99, 20, 'Apple laptop with M2 chip'),
('iPad Pro 12.9"', 3, 1099.99, 769.99, 15, 'Professional tablet for creative work'),
('Men''s Casual Shirt', 5, 49.99, 24.99, 100, 'Cotton casual shirt in various colors'),
('Women''s Summer Dress', 6, 79.99, 39.99, 75, 'Lightweight summer dress'),
('The Great Gatsby', 8, 12.99, 6.99, 200, 'Classic American novel by F. Scott Fitzgerald'),
('Atomic Habits', 9, 18.99, 9.99, 150, 'Self-help book about building good habits'),
('Garden Tool Set', 10, 89.99, 44.99, 40, 'Complete set of essential garden tools');

-- Insert Customers
INSERT INTO Customer.Customers (FirstName, LastName, Email, Phone, DateOfBirth, CustomerType) VALUES
('John', 'Smith', 'john.smith@email.com', '555-0101', '1985-03-15', 'Premium'),
('Sarah', 'Johnson', 'sarah.johnson@email.com', '555-0102', '1990-07-22', 'Regular'),
('Michael', 'Brown', 'michael.brown@email.com', '555-0103', '1982-11-08', 'Regular'),
('Emily', 'Davis', 'emily.davis@email.com', '555-0104', '1988-05-30', 'Premium'),
('David', 'Wilson', 'david.wilson@email.com', '555-0105', '1975-12-12', 'Regular'),
('Lisa', 'Anderson', 'lisa.anderson@email.com', '555-0106', '1993-09-18', 'Regular'),
('Robert', 'Taylor', 'robert.taylor@email.com', '555-0107', '1980-01-25', 'Premium'),
('Jennifer', 'Martinez', 'jennifer.martinez@email.com', '555-0108', '1987-04-14', 'Regular'),
('William', 'Garcia', 'william.garcia@email.com', '555-0109', '1979-08-03', 'Regular'),
('Amanda', 'Rodriguez', 'amanda.rodriguez@email.com', '555-0110', '1991-06-27', 'Premium');

-- Insert Customer Addresses
INSERT INTO Customer.Addresses (CustomerID, AddressType, Street, City, State, ZipCode, IsDefault) VALUES
(1, 'Billing', '123 Main St', 'New York', 'NY', '10001', 1),
(1, 'Shipping', '456 Oak Ave', 'New York', 'NY', '10002', 0),
(2, 'Billing', '789 Pine Rd', 'Los Angeles', 'CA', '90210', 1),
(3, 'Billing', '321 Elm St', 'Chicago', 'IL', '60601', 1),
(4, 'Billing', '654 Maple Dr', 'Houston', 'TX', '77001', 1),
(5, 'Billing', '987 Cedar Ln', 'Phoenix', 'AZ', '85001', 1),
(6, 'Billing', '147 Birch Way', 'Philadelphia', 'PA', '19101', 1),
(7, 'Billing', '258 Spruce St', 'San Antonio', 'TX', '78201', 1),
(8, 'Billing', '369 Willow Ave', 'San Diego', 'CA', '92101', 1),
(9, 'Billing', '741 Poplar Rd', 'Dallas', 'TX', '75201', 1),
(10, 'Billing', '852 Ash Blvd', 'San Jose', 'CA', '95101', 1);

-- Insert Orders
INSERT INTO Sales.Orders (CustomerID, OrderDate, OrderStatus, TotalAmount, ShippingAddress, PaymentMethod) VALUES
(1, '2024-01-15 10:30:00', 'Completed', 1349.98, '123 Main St, New York, NY 10001', 'Credit Card'),
(2, '2024-01-16 14:22:00', 'Completed', 999.99, '789 Pine Rd, Los Angeles, CA 90210', 'PayPal'),
(3, '2024-01-17 09:15:00', 'Shipped', 62.98, '321 Elm St, Chicago, IL 60601', 'Credit Card'),
(4, '2024-01-18 16:45:00', 'Processing', 1199.99, '654 Maple Dr, Houston, TX 77001', 'Credit Card'),
(5, '2024-01-19 11:30:00', 'Completed', 89.99, '987 Cedar Ln, Phoenix, AZ 85001', 'Debit Card'),
(6, '2024-01-20 13:20:00', 'Completed', 129.98, '147 Birch Way, Philadelphia, PA 19101', 'Credit Card'),
(7, '2024-01-21 15:10:00', 'Shipped', 1099.99, '258 Spruce St, San Antonio, TX 78201', 'PayPal'),
(8, '2024-01-22 08:45:00', 'Processing', 79.99, '369 Willow Ave, San Diego, CA 92101', 'Credit Card'),
(9, '2024-01-23 12:00:00', 'Completed', 31.98, '741 Poplar Rd, Dallas, TX 75201', 'Credit Card'),
(10, '2024-01-24 17:30:00', 'Pending', 899.99, '852 Ash Blvd, San Jose, CA 95101', 'Credit Card');

-- Insert Order Details
INSERT INTO Sales.OrderDetails (OrderID, ProductID, Quantity, UnitPrice, Discount) VALUES
-- Order 1: Dell Laptop + iPhone
(1, 1, 1, 1299.99, 0),
(1, 2, 1, 999.99, 5), -- 5% discount
-- Order 2: iPhone 14 Pro
(2, 2, 1, 999.99, 0),
-- Order 3: Shirt + Book
(3, 6, 1, 49.99, 0),
(3, 8, 1, 12.99, 0),
-- Order 4: MacBook Air
(4, 4, 1, 1199.99, 0),
-- Order 5: Garden Tools
(5, 10, 1, 89.99, 0),
-- Order 6: Books
(6, 8, 5, 12.99, 10), -- Bulk discount
(6, 9, 3, 18.99, 0),
-- Order 7: iPad Pro
(7, 5, 1, 1099.99, 0),
-- Order 8: Summer Dress
(8, 7, 1, 79.99, 0),
-- Order 9: Books
(9, 8, 1, 12.99, 0),
(9, 9, 1, 18.99, 0),
-- Order 10: Samsung Galaxy
(10, 3, 1, 899.99, 0);

-- Insert Stock Transactions
INSERT INTO Inventory.StockTransactions (ProductID, TransactionType, Quantity, TransactionDate, Reference, Notes) VALUES
-- Initial stock receipts
(1, 'IN', 50, '2024-01-01', 'PO-001', 'Initial inventory'),
(2, 'IN', 100, '2024-01-01', 'PO-002', 'Initial inventory'),
(3, 'IN', 75, '2024-01-01', 'PO-003', 'Initial inventory'),
(4, 'IN', 40, '2024-01-01', 'PO-004', 'Initial inventory'),
(5, 'IN', 30, '2024-01-01', 'PO-005', 'Initial inventory'),
-- Sales transactions (these would be auto-generated by the stored procedure)
(1, 'OUT', -1, '2024-01-15', 'Order-1', 'Sale'),
(2, 'OUT', -2, '2024-01-15', 'Order-1', 'Sale'),
(6, 'OUT', -1, '2024-01-17', 'Order-3', 'Sale'),
(8, 'OUT', -6, '2024-01-20', 'Order-6', 'Sale'),
(10, 'OUT', -1, '2024-01-19', 'Order-5', 'Sale');

-- Update TotalAmount in Orders based on OrderDetails
UPDATE o
SET TotalAmount = od.OrderTotal
FROM Sales.Orders o
INNER JOIN (
    SELECT 
        OrderID,
        SUM(Quantity * UnitPrice * (1 - Discount/100)) AS OrderTotal
    FROM Sales.OrderDetails
    GROUP BY OrderID
) od ON o.OrderID = od.OrderID;

PRINT 'Sample data inserted successfully!';
PRINT 'Data includes:';
PRINT '- 10 product categories';
PRINT '- 10 products across different categories';
PRINT '- 10 customers with addresses';
PRINT '- 10 orders with order details';
PRINT '- Stock transaction history';
PRINT 'Database is ready for migration testing!';