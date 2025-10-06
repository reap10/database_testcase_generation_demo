-- Custom DDL Objects for Migration Testing
-- This file demonstrates how to add additional database objects
-- and automatically generate test cases for them

USE ECommerceDemo;
GO

-- Additional table for promotions
CREATE TABLE Sales.Promotions (
    PromotionID INT IDENTITY(1,1) PRIMARY KEY,
    PromotionName NVARCHAR(100) NOT NULL,
    PromotionCode NVARCHAR(20) UNIQUE NOT NULL,
    DiscountPercent DECIMAL(5,2) NOT NULL CHECK (DiscountPercent BETWEEN 0 AND 100),
    StartDate DATETIME2 NOT NULL,
    EndDate DATETIME2 NOT NULL,
    IsActive BIT DEFAULT 1,
    MaxUses INT DEFAULT NULL,
    CurrentUses INT DEFAULT 0,
    CreatedDate DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT CK_Promotions_DateRange CHECK (EndDate > StartDate)
);

-- Product reviews table
CREATE TABLE Inventory.ProductReviews (
    ReviewID INT IDENTITY(1,1) PRIMARY KEY,
    ProductID INT NOT NULL,
    CustomerID INT NOT NULL,
    Rating TINYINT NOT NULL CHECK (Rating BETWEEN 1 AND 5),
    ReviewTitle NVARCHAR(100),
    ReviewText NVARCHAR(1000),
    ReviewDate DATETIME2 DEFAULT GETDATE(),
    IsVerifiedPurchase BIT DEFAULT 0,
    HelpfulVotes INT DEFAULT 0,
    FOREIGN KEY (ProductID) REFERENCES Inventory.Products(ProductID),
    FOREIGN KEY (CustomerID) REFERENCES Customer.Customers(CustomerID)
);

-- Shipping methods table
CREATE TABLE Sales.ShippingMethods (
    ShippingMethodID INT IDENTITY(1,1) PRIMARY KEY,
    MethodName NVARCHAR(50) NOT NULL,
    BaseRate DECIMAL(8,2) NOT NULL,
    RatePerPound DECIMAL(6,2) DEFAULT 0,
    EstimatedDays INT NOT NULL,
    IsActive BIT DEFAULT 1
);

-- Custom function to calculate shipping cost
CREATE FUNCTION Sales.fn_CalculateShippingCost(
    @ShippingMethodID INT,
    @Weight DECIMAL(8,2),
    @OrderTotal DECIMAL(12,2)
)
RETURNS DECIMAL(10,2)
AS
BEGIN
    DECLARE @ShippingCost DECIMAL(10,2);
    DECLARE @BaseRate DECIMAL(8,2);
    DECLARE @RatePerPound DECIMAL(6,2);
    
    -- Get shipping method rates
    SELECT @BaseRate = BaseRate, @RatePerPound = RatePerPound
    FROM Sales.ShippingMethods
    WHERE ShippingMethodID = @ShippingMethodID AND IsActive = 1;
    
    -- Calculate shipping cost
    SET @ShippingCost = ISNULL(@BaseRate, 0) + (ISNULL(@RatePerPound, 0) * ISNULL(@Weight, 0));
    
    -- Free shipping for orders over $100
    IF @OrderTotal >= 100.00
        SET @ShippingCost = 0;
    
    RETURN @ShippingCost;
END;
GO

-- Function to get average product rating
CREATE FUNCTION Inventory.fn_GetAverageProductRating(@ProductID INT)
RETURNS DECIMAL(3,2)
AS
BEGIN
    DECLARE @AvgRating DECIMAL(3,2);
    
    SELECT @AvgRating = AVG(CAST(Rating AS DECIMAL(3,2)))
    FROM Inventory.ProductReviews
    WHERE ProductID = @ProductID;
    
    RETURN ISNULL(@AvgRating, 0);
END;
GO

-- Stored procedure to apply promotion to order
CREATE PROCEDURE Sales.sp_ApplyPromotion
    @OrderID INT,
    @PromotionCode NVARCHAR(20),
    @DiscountApplied DECIMAL(10,2) OUTPUT,
    @ResultMessage NVARCHAR(255) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    
    DECLARE @PromotionID INT;
    DECLARE @DiscountPercent DECIMAL(5,2);
    DECLARE @OrderTotal DECIMAL(12,2);
    DECLARE @MaxUses INT;
    DECLARE @CurrentUses INT;
    DECLARE @StartDate DATETIME2;
    DECLARE @EndDate DATETIME2;
    DECLARE @IsActive BIT;
    
    SET @DiscountApplied = 0;
    SET @ResultMessage = '';
    
    BEGIN TRANSACTION;
    
    BEGIN TRY
        -- Get promotion details
        SELECT 
            @PromotionID = PromotionID,
            @DiscountPercent = DiscountPercent,
            @MaxUses = MaxUses,
            @CurrentUses = CurrentUses,
            @StartDate = StartDate,
            @EndDate = EndDate,
            @IsActive = IsActive
        FROM Sales.Promotions
        WHERE PromotionCode = @PromotionCode;
        
        -- Validate promotion
        IF @PromotionID IS NULL
        BEGIN
            SET @ResultMessage = 'Invalid promotion code';
            ROLLBACK TRANSACTION;
            RETURN;
        END
        
        IF @IsActive = 0
        BEGIN
            SET @ResultMessage = 'Promotion is not active';
            ROLLBACK TRANSACTION;
            RETURN;
        END
        
        IF GETDATE() < @StartDate OR GETDATE() > @EndDate
        BEGIN
            SET @ResultMessage = 'Promotion is not valid for current date';
            ROLLBACK TRANSACTION;
            RETURN;
        END
        
        IF @MaxUses IS NOT NULL AND @CurrentUses >= @MaxUses
        BEGIN
            SET @ResultMessage = 'Promotion usage limit exceeded';
            ROLLBACK TRANSACTION;
            RETURN;
        END
        
        -- Get order total
        SELECT @OrderTotal = TotalAmount
        FROM Sales.Orders
        WHERE OrderID = @OrderID;
        
        IF @OrderTotal IS NULL
        BEGIN
            SET @ResultMessage = 'Invalid order ID';
            ROLLBACK TRANSACTION;
            RETURN;
        END
        
        -- Calculate discount
        SET @DiscountApplied = @OrderTotal * (@DiscountPercent / 100);
        
        -- Update order with discount
        UPDATE Sales.Orders
        SET DiscountAmount = @DiscountApplied,
            TotalAmount = TotalAmount - @DiscountApplied
        WHERE OrderID = @OrderID;
        
        -- Update promotion usage
        UPDATE Sales.Promotions
        SET CurrentUses = CurrentUses + 1
        WHERE PromotionID = @PromotionID;
        
        SET @ResultMessage = 'Promotion applied successfully';
        
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        ROLLBACK TRANSACTION;
        SET @ResultMessage = 'Error applying promotion: ' + ERROR_MESSAGE();
    END CATCH
END;
GO

-- Stored procedure to get product recommendations
CREATE PROCEDURE Inventory.sp_GetProductRecommendations
    @CustomerID INT,
    @CategoryID INT = NULL,
    @MaxResults INT = 5
AS
BEGIN
    SET NOCOUNT ON;
    
    -- Get product recommendations based on customer's order history
    -- and popular products in the same categories
    
    WITH CustomerCategories AS (
        -- Get categories the customer has purchased from
        SELECT DISTINCT p.CategoryID
        FROM Sales.Orders o
        INNER JOIN Sales.OrderDetails od ON o.OrderID = od.OrderID
        INNER JOIN Inventory.Products p ON od.ProductID = p.ProductID
        WHERE o.CustomerID = @CustomerID
    ),
    PopularProducts AS (
        -- Get popular products in relevant categories
        SELECT 
            p.ProductID,
            p.ProductName,
            p.Price,
            cat.CategoryName,
            COUNT(od.OrderDetailID) as OrderCount,
            Inventory.fn_GetAverageProductRating(p.ProductID) as AvgRating
        FROM Inventory.Products p
        INNER JOIN Inventory.Categories cat ON p.CategoryID = cat.CategoryID
        LEFT JOIN Sales.OrderDetails od ON p.ProductID = od.ProductID
        WHERE p.IsActive = 1
        AND (@CategoryID IS NULL OR p.CategoryID = @CategoryID)
        AND (p.CategoryID IN (SELECT CategoryID FROM CustomerCategories) OR @CategoryID IS NOT NULL)
        GROUP BY p.ProductID, p.ProductName, p.Price, cat.CategoryName
    )
    SELECT TOP (@MaxResults)
        ProductID,
        ProductName,
        Price,
        CategoryName,
        OrderCount,
        AvgRating
    FROM PopularProducts
    ORDER BY OrderCount DESC, AvgRating DESC, ProductName;
END;
GO

-- Insert sample data for new tables
INSERT INTO Sales.ShippingMethods (MethodName, BaseRate, RatePerPound, EstimatedDays) VALUES
('Standard Ground', 5.99, 0.50, 5),
('Express 2-Day', 12.99, 1.00, 2),
('Overnight', 24.99, 2.00, 1),
('Free Standard', 0.00, 0.00, 7);

INSERT INTO Sales.Promotions (PromotionName, PromotionCode, DiscountPercent, StartDate, EndDate, MaxUses) VALUES
('New Customer 10%', 'WELCOME10', 10.00, '2024-01-01', '2024-12-31', 1000),
('Summer Sale', 'SUMMER20', 20.00, '2024-06-01', '2024-08-31', NULL),
('Black Friday', 'BLACKFRIDAY', 25.00, '2024-11-29', '2024-11-29', 500);

INSERT INTO Inventory.ProductReviews (ProductID, CustomerID, Rating, ReviewTitle, ReviewText, IsVerifiedPurchase) VALUES
(1, 1, 5, 'Excellent laptop!', 'Great performance and build quality. Highly recommended.', 1),
(1, 2, 4, 'Good value', 'Nice laptop but battery life could be better.', 1),
(2, 3, 5, 'Love this phone', 'Amazing camera quality and fast performance.', 1),
(3, 4, 4, 'Solid Android phone', 'Good alternative to iPhone with great features.', 1),
(6, 5, 5, 'Perfect fit', 'Great quality shirt, fits perfectly and comfortable.', 1);

-- Create indexes for performance
CREATE INDEX IX_ProductReviews_ProductID ON Inventory.ProductReviews(ProductID);
CREATE INDEX IX_ProductReviews_CustomerID ON Inventory.ProductReviews(CustomerID);
CREATE INDEX IX_ProductReviews_Rating ON Inventory.ProductReviews(Rating);
CREATE INDEX IX_Promotions_Code ON Sales.Promotions(PromotionCode);
CREATE INDEX IX_Promotions_Active ON Sales.Promotions(IsActive, StartDate, EndDate);

PRINT 'Custom objects created successfully!';
PRINT 'Added:';
PRINT '- 3 additional tables (Promotions, ProductReviews, ShippingMethods)';
PRINT '- 2 custom functions (shipping cost, product rating)';
PRINT '- 2 stored procedures (apply promotion, get recommendations)';
PRINT '- Sample data and indexes';
PRINT 'These objects will be included in migration test generation.';