-- Oracle 10g SQL*Plus: run while connected as RETAILIQ.
-- Enter the existing data\processed directory as an absolute path (no quotes).
SET DEFINE ON
ACCEPT output_dir CHAR PROMPT 'Absolute path of data\processed: '
SET ECHO OFF
SET VERIFY OFF
SET FEEDBACK OFF
SET HEADING OFF
SET PAGESIZE 0
SET LINESIZE 32767
SET TRIMSPOOL ON
SET WRAP OFF
ALTER SESSION SET NLS_NUMERIC_CHARACTERS = '.,';
SPOOL "&output_dir.\products.csv"
PROMPT product_id,product_name,category,pack_size,supplier_id,cost_price,selling_price,reorder_level
SELECT product_id||',"'||REPLACE(product_name,'"','""')||'","'||REPLACE(category,'"','""')||'","'||REPLACE(pack_size,'"','""')||'",'||supplier_id||','||TO_CHAR(cost_price,'FM99999990D00')||','||TO_CHAR(selling_price,'FM99999990D00')||','||TO_CHAR(reorder_level,'FM9999999990') FROM products ORDER BY product_id;
SPOOL OFF
SPOOL "&output_dir.\sales.csv"
PROMPT sale_id,bill_id,sale_date,sale_time,product_id,quantity,unit_price,discount_amount,total_amount,payment_method
SELECT sale_id||','||bill_id||','||TO_CHAR(sale_date,'YYYY-MM-DD')||','||sale_time||','||product_id||','||TO_CHAR(quantity,'FM9999999990')||','||TO_CHAR(unit_price,'FM99999990D00')||','||TO_CHAR(discount_amount,'FM99999990D00')||','||TO_CHAR(total_amount,'FM9999999990D00')||','||payment_method FROM sales ORDER BY sale_id;
SPOOL OFF
SPOOL "&output_dir.\inventory.csv"
PROMPT inventory_id,product_id,snapshot_date,opening_stock,stock_received,stock_sold,current_stock,reorder_level
SELECT inventory_id||','||product_id||','||TO_CHAR(snapshot_date,'YYYY-MM-DD')||','||TO_CHAR(opening_stock,'FM9999999990')||','||TO_CHAR(stock_received,'FM9999999990')||','||TO_CHAR(stock_sold,'FM9999999990')||','||TO_CHAR(current_stock,'FM9999999990')||','||TO_CHAR(reorder_level,'FM9999999990') FROM inventory ORDER BY inventory_id;
SPOOL OFF
UNDEFINE output_dir
SET PAGESIZE 14
SET HEADING ON
SET FEEDBACK ON
SET VERIFY ON
PROMPT Export finished. Check the three files for errors before selecting Oracle export in RetailIQ.
