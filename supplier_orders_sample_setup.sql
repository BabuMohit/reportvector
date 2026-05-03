-- Sample database setup for supplier performance reporting (Oracle SQL)
-- Creates supplier_orders table and inserts realistic sample data for 100 suppliers.

BEGIN
  EXECUTE IMMEDIATE 'DROP TABLE supplier_orders';
EXCEPTION
  WHEN OTHERS THEN
    IF SQLCODE != -942 THEN
      RAISE;
    END IF;
END;
/

CREATE TABLE supplier_orders (
  vendor_id           NUMBER         NOT NULL,
  vendor_name         VARCHAR2(100)  NOT NULL,
  po_number           VARCHAR2(40)   NOT NULL,
  line_num            NUMBER         NOT NULL,
  quantity_ordered    NUMBER         NOT NULL,
  quantity_received   NUMBER         NOT NULL,
  on_time_flag        NUMBER(1)      NOT NULL,
  days_late           NUMBER         NOT NULL,
  po_line_value       NUMBER(14,2)   NOT NULL,
  line_creation_date  DATE           NOT NULL
);

INSERT INTO supplier_orders (
  vendor_id,
  vendor_name,
  po_number,
  line_num,
  quantity_ordered,
  quantity_received,
  on_time_flag,
  days_late,
  po_line_value,
  line_creation_date
)
WITH suppliers AS (
  SELECT
    LEVEL AS vendor_id,
    'Supplier ' || LPAD(LEVEL, 3, '0') AS vendor_name
  FROM dual
  CONNECT BY LEVEL <= 100
),
po_headers AS (
  SELECT
    s.vendor_id,
    s.vendor_name,
    seq_num,
    'PO' || LPAD(s.vendor_id, 3, '0') || '-' || LPAD(seq_num, 4, '0') AS po_number,
    TRUNC(ADD_MONTHS(SYSDATE, -12) + DBMS_RANDOM.VALUE(0, 365)) AS po_creation_date
  FROM suppliers s
  CROSS JOIN (
    SELECT LEVEL AS seq_num
    FROM dual
    CONNECT BY LEVEL <= 12
  ) p
),
po_lines AS (
  SELECT
    h.vendor_id,
    h.vendor_name,
    h.po_number,
    l.line_num,
    h.po_creation_date + TRUNC(DBMS_RANDOM.VALUE(0, 8)) AS line_creation_date,
    TRUNC(DBMS_RANDOM.VALUE(15, 260)) AS quantity_ordered,
    ROUND(DBMS_RANDOM.VALUE(25, 450), 2) AS unit_price
  FROM po_headers h
  CROSS JOIN (
    SELECT LEVEL AS line_num
    FROM dual
    CONNECT BY LEVEL <= 4
  ) l
),
enriched AS (
  SELECT
    vendor_id,
    vendor_name,
    po_number,
    line_num,
    line_creation_date,
    quantity_ordered,
    CASE
      WHEN DBMS_RANDOM.VALUE(0, 1) < 0.78 THEN quantity_ordered
      ELSE GREATEST(0, TRUNC(quantity_ordered * DBMS_RANDOM.VALUE(0.72, 0.97)))
    END AS quantity_received,
    CASE
      WHEN DBMS_RANDOM.VALUE(0, 1) < 0.80 THEN 1
      ELSE 0
    END AS on_time_flag,
    CASE
      WHEN DBMS_RANDOM.VALUE(0, 1) < 0.58 THEN 0
      WHEN DBMS_RANDOM.VALUE(0, 1) < 0.22 THEN -TRUNC(DBMS_RANDOM.VALUE(1, 4))
      ELSE TRUNC(DBMS_RANDOM.VALUE(1, 10))
    END AS days_late,
    ROUND(quantity_ordered * unit_price, 2) AS po_line_value
  FROM po_lines
)
SELECT
  vendor_id,
  vendor_name,
  po_number,
  line_num,
  quantity_ordered,
  quantity_received,
  on_time_flag,
  days_late,
  po_line_value,
  line_creation_date
FROM enriched;

COMMIT;

-- Quick sanity checks
SELECT COUNT(*) AS total_rows FROM supplier_orders;
SELECT COUNT(DISTINCT vendor_id) AS total_suppliers FROM supplier_orders;
SELECT MIN(line_creation_date) AS min_date, MAX(line_creation_date) AS max_date FROM supplier_orders;
