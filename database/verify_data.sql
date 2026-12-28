SET LINESIZE 140
SELECT 'SUPPLIERS' table_name, COUNT(*) row_count FROM suppliers
UNION ALL SELECT 'PRODUCTS', COUNT(*) FROM products
UNION ALL SELECT 'SALES', COUNT(*) FROM sales
UNION ALL SELECT 'INVENTORY', COUNT(*) FROM inventory;

SELECT SUM(total_amount) AS total_revenue,
       COUNT(DISTINCT bill_id) AS total_bills,
       SUM(quantity) AS units_sold
FROM sales;

SELECT SUM(CASE WHEN current_stock > 0 AND current_stock <= reorder_level THEN 1 ELSE 0 END) AS low_stock,
       SUM(CASE WHEN current_stock = 0 THEN 1 ELSE 0 END) AS out_of_stock
FROM inventory;

SELECT COUNT(*) AS mismatched_stock
FROM inventory i
LEFT JOIN (SELECT product_id, SUM(quantity) units_sold FROM sales GROUP BY product_id) s
ON s.product_id = i.product_id
WHERE i.stock_sold <> NVL(s.units_sold, 0);
