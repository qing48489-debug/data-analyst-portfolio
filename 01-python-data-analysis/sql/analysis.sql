-- SQLite queries. Import outputs/clean_transactions.csv as table: transactions.
-- Expected columns: InvoiceNo, CustomerID, InvoiceDate, Country, Description, Sales.

-- Monthly revenue
SELECT substr(InvoiceDate, 1, 7) AS month,
       ROUND(SUM(Sales), 2) AS revenue_gbp
FROM transactions
GROUP BY substr(InvoiceDate, 1, 7)
ORDER BY month;

-- Top countries
SELECT Country, ROUND(SUM(Sales), 2) AS revenue_gbp
FROM transactions
GROUP BY Country
ORDER BY revenue_gbp DESC
LIMIT 10;

-- Customer RFM base
SELECT CustomerID,
       CAST(julianday((SELECT MAX(InvoiceDate) FROM transactions)) -
            julianday(MAX(InvoiceDate)) AS INTEGER) AS recency_days,
       COUNT(DISTINCT InvoiceNo) AS frequency,
       ROUND(SUM(Sales), 2) AS monetary_gbp
FROM transactions
GROUP BY CustomerID
ORDER BY monetary_gbp DESC;

-- Average order value by country
WITH invoice_value AS (
    SELECT InvoiceNo, Country, SUM(Sales) AS order_value
    FROM transactions
    GROUP BY InvoiceNo, Country
)
SELECT Country, COUNT(*) AS orders,
       ROUND(AVG(order_value), 2) AS avg_order_value_gbp
FROM invoice_value
GROUP BY Country
HAVING COUNT(*) >= 20
ORDER BY avg_order_value_gbp DESC;
