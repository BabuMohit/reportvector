-- Export-ready supplier KPI query for vector ingestion
-- Run this query and export result as CSV (e.g., supplier_kpi_real.csv).

SELECT
  vendor_id,
  vendor_name,
  COUNT(DISTINCT po_number) AS total_purchase_orders,
  COUNT(*) AS total_line_items,
  SUM(quantity_ordered) AS total_qty_ordered,
  SUM(quantity_received) AS total_qty_received,
  ROUND(100 * SUM(quantity_received) / NULLIF(SUM(quantity_ordered), 0), 2) AS delivery_fulfillment_rate,
  SUM(on_time_flag) AS on_time_deliveries,
  ROUND(100 * SUM(on_time_flag) / NULLIF(COUNT(*), 0), 2) AS on_time_delivery_rate,
  ROUND(AVG(days_late), 2) AS avg_days_late,
  MAX(days_late) AS max_days_late,
  MIN(days_late) AS min_days_early,
  SUM(po_line_value) AS total_po_value,
  ROUND(AVG(po_line_value), 2) AS avg_po_line_value,
  ROUND(SUM(po_line_value) / NULLIF(COUNT(*), 0), 2) AS avg_po_line_cost,
  MIN(line_creation_date) AS first_po_date,
  MAX(line_creation_date) AS recent_po_date,
  CASE
    WHEN ROUND(100 * SUM(on_time_flag) / NULLIF(COUNT(*), 0), 2) >= 90
         AND ROUND(100 * SUM(quantity_received) / NULLIF(SUM(quantity_ordered), 0), 2) >= 95 THEN 'Low'
    WHEN ROUND(100 * SUM(on_time_flag) / NULLIF(COUNT(*), 0), 2) < 75
         OR ROUND(100 * SUM(quantity_received) / NULLIF(SUM(quantity_ordered), 0), 2) < 88 THEN 'High'
    ELSE 'Medium'
  END AS risk_level
FROM supplier_orders
GROUP BY
  vendor_id,
  vendor_name
ORDER BY
  on_time_delivery_rate DESC,
  total_po_value DESC;
