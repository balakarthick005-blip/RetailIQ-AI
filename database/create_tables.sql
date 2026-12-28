-- Execute once, while connected as RETAILIQ.
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
SET DEFINE OFF
CREATE TABLE suppliers (
    supplier_id VARCHAR2(10) PRIMARY KEY,
    supplier_name VARCHAR2(100) NOT NULL,
    city VARCHAR2(50) NOT NULL
);
CREATE TABLE products (
    product_id VARCHAR2(10) PRIMARY KEY,
    product_name VARCHAR2(100) NOT NULL,
    category VARCHAR2(50) NOT NULL,
    pack_size VARCHAR2(20) NOT NULL,
    supplier_id VARCHAR2(10) NOT NULL,
    cost_price NUMBER(10,2) NOT NULL,
    selling_price NUMBER(10,2) NOT NULL,
    reorder_level NUMBER(10) NOT NULL,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id),
    CHECK (cost_price > 0),
    CHECK (selling_price >= cost_price),
    CHECK (reorder_level >= 0)
);
CREATE TABLE sales (
    sale_id VARCHAR2(10) PRIMARY KEY,
    bill_id VARCHAR2(10) NOT NULL,
    sale_date DATE NOT NULL,
    sale_time VARCHAR2(8) NOT NULL,
    product_id VARCHAR2(10) NOT NULL,
    quantity NUMBER(10) NOT NULL,
    unit_price NUMBER(10,2) NOT NULL,
    discount_amount NUMBER(10,2) DEFAULT 0 NOT NULL,
    total_amount NUMBER(12,2) NOT NULL,
    payment_method VARCHAR2(20) NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(product_id),
    CHECK (quantity > 0),
    CHECK (unit_price > 0),
    CHECK (discount_amount >= 0),
    CHECK (total_amount >= 0),
    CHECK (total_amount = quantity * unit_price - discount_amount),
    CHECK (payment_method IN ('UPI', 'Cash', 'Card'))
);
CREATE TABLE inventory (
    inventory_id VARCHAR2(10) PRIMARY KEY,
    product_id VARCHAR2(10) UNIQUE NOT NULL,
    snapshot_date DATE NOT NULL,
    opening_stock NUMBER(10) NOT NULL,
    stock_received NUMBER(10) NOT NULL,
    stock_sold NUMBER(10) NOT NULL,
    current_stock NUMBER(10) NOT NULL,
    reorder_level NUMBER(10) NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(product_id),
    CHECK (opening_stock >= 0),
    CHECK (stock_received >= 0),
    CHECK (stock_sold >= 0),
    CHECK (current_stock >= 0),
    CHECK (reorder_level >= 0),
    CHECK (current_stock = opening_stock + stock_received - stock_sold)
);
SELECT table_name FROM user_tables ORDER BY table_name;
