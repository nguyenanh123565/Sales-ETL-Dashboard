-- Đảm bảo bạn đang sử dụng Database của mình
USE SalesDW; 
GO

----------------------------------------------------
-- THÊM CÁC LỆNH DROP TRƯỚC KHI TẠO LẠI (Quan trọng)
----------------------------------------------------

-- 1. Xóa bảng FactSales trước vì nó có Khóa ngoại (Foreign Key) tham chiếu đến DimProduct
IF OBJECT_ID('dbo.FactSales', 'U') IS NOT NULL 
    DROP TABLE dbo.FactSales;
GO

-- 2. Xóa bảng Staging_SalesData
IF OBJECT_ID('dbo.Staging_SalesData', 'U') IS NOT NULL 
    DROP TABLE dbo.Staging_SalesData;
GO

-- 3. Xóa bảng DimProduct (Sau cùng, vì FactSales đã bị xóa)
IF OBJECT_ID('dbo.DimProduct', 'U') IS NOT NULL 
    DROP TABLE dbo.DimProduct;
GO

----------------------------------------------------
-- TẠO LẠI CÁC BẢNG SAU KHI ĐÃ XÓA
----------------------------------------------------

-- 1. TẠO BẢNG DIMENSION (CHIỀU) - DimProduct
CREATE TABLE DimProduct (
    ProductSK INT IDENTITY(1,1) PRIMARY KEY,     
    ProductID NVARCHAR(50) UNIQUE,              
    ProductName NVARCHAR(255),
    Category NVARCHAR(50)
);
GO

-- 2. TẠO BẢNG FACT (THỰC TẾ) - FactSales
CREATE TABLE FactSales (
    SalesKey INT IDENTITY(1,1) PRIMARY KEY,
    OrderDate DATE,
    ProductSK INT FOREIGN KEY REFERENCES DimProduct(ProductSK), 
    TotalQuantity INT,
    TotalRevenue FLOAT,
);
GO

-- 3. BẢNG STAGING (TẠM)
CREATE TABLE Staging_SalesData (
    OrderID NVARCHAR(50),
    OrderDate DATE,
    ProductID NVARCHAR(50),
    Quantity INT,
    SalesAmount FLOAT,
    CustomerName NVARCHAR(255)
);
GO