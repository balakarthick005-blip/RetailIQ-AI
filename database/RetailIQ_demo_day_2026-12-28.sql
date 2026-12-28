-- SYNTHETIC RETAILIQ DEMO ONLY. Not for a real store database.
-- Run as RETAILIQ in a fresh SQL*Plus session. No COMMIT in this script.
SET AUTOCOMMIT OFF
SET SERVEROUTPUT ON
SET SQLBLANKLINES ON
DECLARE
    v_count NUMBER;
    v_date DATE;
    v_sold NUMBER;
    v_received NUMBER;
    v_lines NUMBER;
    v_updated NUMBER := 0;
BEGIN
    SAVEPOINT before_demo_day;
    IF SYS_CONTEXT('USERENV','SESSION_USER') <> 'RETAILIQ' THEN
        RAISE_APPLICATION_ERROR(-20001, 'Connect as RETAILIQ');
    END IF;
    SELECT COUNT(*), MAX(TRUNC(sale_date))
      INTO v_count, v_date FROM sales;
    IF v_count <> 10000 OR v_date <> DATE '2026-12-27' THEN
        RAISE_APPLICATION_ERROR(-20002, 'Expected original 10000-line demo; no changes made');
    END IF;
    SELECT COUNT(*) INTO v_count FROM inventory;
    IF v_count <> 200 THEN
        RAISE_APPLICATION_ERROR(-20003, 'Expected 200 inventory rows');
    END IF;
    SELECT COUNT(*) INTO v_count FROM inventory
      WHERE TRUNC(snapshot_date) = DATE '2026-12-27';
    IF v_count <> 200 THEN
        RAISE_APPLICATION_ERROR(-20004, 'Expected 27-Dec inventory snapshot');
    END IF;
    SELECT COUNT(*) INTO v_count FROM sales
      WHERE TRUNC(sale_date) = DATE '2026-12-27';
    IF v_count <> 140 THEN
        RAISE_APPLICATION_ERROR(-20005, 'Expected 140 source sales lines');
    END IF;
    -- Copy the existing synthetic day's bill structure and amounts under new IDs.
    INSERT INTO sales (sale_id,bill_id,sale_date,sale_time,product_id,
                      quantity,unit_price,discount_amount,total_amount,payment_method)
    SELECT 'D28'||sale_id,'D28'||bill_id,DATE '2026-12-28',sale_time,
           product_id,quantity,unit_price,discount_amount,total_amount,payment_method
      FROM sales WHERE TRUNC(sale_date) = DATE '2026-12-27';
    v_lines := SQL%ROWCOUNT;
    -- Treat 27-Dec closing inventory as 28-Dec opening inventory.
    -- Simulate enough receipts to cover the copied sales and leave stock above reorder level.
    FOR r IN (SELECT inventory_id,product_id,current_stock,reorder_level FROM inventory) LOOP
        SELECT NVL(SUM(quantity),0) INTO v_sold
          FROM sales WHERE product_id=r.product_id
            AND TRUNC(sale_date)=DATE '2026-12-28';
        v_received := GREATEST(0, r.reorder_level+5+v_sold-r.current_stock);
        UPDATE inventory
          SET opening_stock=r.current_stock,
              stock_received=v_received,
              stock_sold=v_sold,
              current_stock=r.current_stock+v_received-v_sold,
              snapshot_date=DATE '2026-12-28'
          WHERE inventory_id=r.inventory_id;
        v_updated := v_updated + SQL%ROWCOUNT;
    END LOOP;
    SELECT COUNT(*) INTO v_count FROM inventory
      WHERE current_stock <= reorder_level
         OR opening_stock+stock_received-stock_sold <> current_stock;
    IF v_count <> 0 OR v_lines <> 140 OR v_updated <> 200 THEN
        RAISE_APPLICATION_ERROR(-20006, 'Demo validation failed');
    END IF;
    DBMS_OUTPUT.PUT_LINE('Added '||v_lines||' synthetic sales lines; updated '||v_updated||' inventory rows.');
    DBMS_OUTPUT.PUT_LINE('NOT COMMITTED. Verify query results, then COMMIT or ROLLBACK.');
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK TO before_demo_day;
        RAISE;
END;
/
SELECT COUNT(*) AS sales_lines FROM sales;
SELECT TO_CHAR(MAX(sale_date),'YYYY-MM-DD') AS latest_day FROM sales;
SELECT COUNT(*) AS new_lines, COUNT(DISTINCT bill_id) AS new_bills,
       SUM(quantity) AS new_units, SUM(total_amount) AS net_sales
  FROM sales WHERE TRUNC(sale_date)=DATE '2026-12-28';
SELECT TO_CHAR(snapshot_date,'YYYY-MM-DD') AS snapshot_day, COUNT(*) AS products
  FROM inventory GROUP BY snapshot_date;
SELECT COUNT(*) AS stock_alerts FROM inventory WHERE current_stock <= reorder_level;
PROMPT Review results. Run COMMIT; only if expected, otherwise ROLLBACK;
