-- Đảm bảo bạn đang sử dụng Database của mình
USE SalesDW; 
GO

-- Tạo hoặc sửa đổi Stored Procedure để thực hiện Biến đổi (Transformation)
CREATE PROCEDURE ETL_Transform_SalesData
AS
BEGIN
    SET NOCOUNT ON;

    PRINT 'Bắt đầu quá trình Biến đổi và Nạp dữ liệu...';

    -- 1. Tải Dữ liệu mới vào DimProduct (Xử lý các ID sản phẩm mới)
    INSERT INTO DimProduct (ProductID, ProductName, Category)
    SELECT 
        s.ProductID, 
        'Unknown Product', 
        'Unknown'
    FROM Staging_SalesData s
    LEFT JOIN DimProduct dp ON s.ProductID = dp.ProductID
    WHERE dp.ProductID IS NULL
    GROUP BY s.ProductID;
    
    PRINT 'Đã cập nhật bảng DimProduct.';

    -- 2. Tổng hợp dữ liệu giao dịch và nạp vào FactSales
    -- LƯU Ý: Bạn có thể thêm TRUNCATE TABLE FactSales; nếu muốn nạp toàn bộ (full load)
    
    INSERT INTO FactSales (OrderDate, ProductSK, TotalQuantity, TotalRevenue)
    SELECT
        s.OrderDate,
        dp.ProductSK,
        SUM(s.Quantity) AS TotalQuantity,
        SUM(s.SalesAmount) AS TotalRevenue
    FROM Staging_SalesData s
    JOIN DimProduct dp ON s.ProductID = dp.ProductID -- Kết nối để lấy ProductSK
    GROUP BY s.OrderDate, dp.ProductSK
    ORDER BY s.OrderDate;
    
    PRINT 'Dữ liệu giao dịch đã được tổng hợp và nạp vào FactSales.';
    
    -- 3. Xóa dữ liệu Staging (Tùy chọn, sau khi đã hoàn thành)
    TRUNCATE TABLE Staging_SalesData;
    PRINT 'Đã làm sạch bảng Staging.';
    
    PRINT 'Quá trình ETL Transform hoàn tất.';
END
GO

-- CHẠY Stored Procedure để thực thi
EXEC ETL_Transform_SalesData;
GO