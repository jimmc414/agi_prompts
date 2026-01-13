-- ============================================================================
-- SNOWFLAKE LEARNING SANDBOX: 03 - Querying & SQL Patterns
-- ============================================================================
-- Master SQL patterns commonly used in analytics and data engineering
-- ============================================================================

USE DATABASE LEARNING_SANDBOX;
USE SCHEMA RAW;
USE WAREHOUSE LEARNING_WH;

-- We'll use the TPCH sample data for these exercises
-- This is industry-standard benchmark data for analytical databases


-- ============================================================================
-- PART 1: AGGREGATIONS & GROUPING
-- ============================================================================

-- Basic aggregation: Revenue by year
SELECT
    YEAR(O_ORDERDATE) AS ORDER_YEAR,
    COUNT(*) AS ORDER_COUNT,
    SUM(O_TOTALPRICE) AS TOTAL_REVENUE,
    AVG(O_TOTALPRICE) AS AVG_ORDER_VALUE,
    MIN(O_TOTALPRICE) AS MIN_ORDER,
    MAX(O_TOTALPRICE) AS MAX_ORDER
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS
GROUP BY YEAR(O_ORDERDATE)
ORDER BY ORDER_YEAR;

-- Multiple grouping dimensions
SELECT
    YEAR(O_ORDERDATE) AS ORDER_YEAR,
    O_ORDERPRIORITY AS PRIORITY,
    O_ORDERSTATUS AS STATUS,
    COUNT(*) AS ORDER_COUNT,
    SUM(O_TOTALPRICE) AS REVENUE
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS
GROUP BY ORDER_YEAR, O_ORDERPRIORITY, O_ORDERSTATUS
ORDER BY ORDER_YEAR, PRIORITY, STATUS;

-- HAVING: Filter aggregated results
SELECT
    C_MKTSEGMENT AS SEGMENT,
    COUNT(*) AS CUSTOMER_COUNT
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER
GROUP BY C_MKTSEGMENT
HAVING COUNT(*) > 29000
ORDER BY CUSTOMER_COUNT DESC;

-- GROUPING SETS: Multiple grouping levels in one query
SELECT
    YEAR(O_ORDERDATE) AS ORDER_YEAR,
    O_ORDERSTATUS AS STATUS,
    SUM(O_TOTALPRICE) AS REVENUE
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS
GROUP BY GROUPING SETS (
    (YEAR(O_ORDERDATE), O_ORDERSTATUS),  -- Year + Status
    (YEAR(O_ORDERDATE)),                   -- Year only
    ()                                      -- Grand total
)
ORDER BY ORDER_YEAR NULLS LAST, STATUS NULLS LAST;


-- ============================================================================
-- PART 2: WINDOW FUNCTIONS (Critical for Analytics!)
-- ============================================================================

-- ROW_NUMBER: Assign sequential numbers
SELECT
    O_ORDERKEY,
    O_CUSTKEY,
    O_TOTALPRICE,
    O_ORDERDATE,
    ROW_NUMBER() OVER (ORDER BY O_TOTALPRICE DESC) AS REVENUE_RANK
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS
LIMIT 20;

-- ROW_NUMBER with PARTITION: Rank within groups
SELECT * FROM (
    SELECT
        O_ORDERKEY,
        O_CUSTKEY,
        O_TOTALPRICE,
        O_ORDERDATE,
        ROW_NUMBER() OVER (
            PARTITION BY O_CUSTKEY
            ORDER BY O_TOTALPRICE DESC
        ) AS CUSTOMER_ORDER_RANK
    FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS
)
WHERE CUSTOMER_ORDER_RANK <= 3  -- Top 3 orders per customer
LIMIT 30;

-- Running totals with SUM() OVER
SELECT
    O_ORDERDATE,
    O_TOTALPRICE,
    SUM(O_TOTALPRICE) OVER (
        ORDER BY O_ORDERDATE
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS RUNNING_TOTAL
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS
WHERE O_ORDERDATE BETWEEN '1995-01-01' AND '1995-01-31'
ORDER BY O_ORDERDATE
LIMIT 20;

-- LAG/LEAD: Access previous/next rows
SELECT
    O_ORDERDATE,
    O_TOTALPRICE,
    LAG(O_TOTALPRICE, 1) OVER (ORDER BY O_ORDERDATE) AS PREV_ORDER_VALUE,
    LEAD(O_TOTALPRICE, 1) OVER (ORDER BY O_ORDERDATE) AS NEXT_ORDER_VALUE,
    O_TOTALPRICE - LAG(O_TOTALPRICE, 1) OVER (ORDER BY O_ORDERDATE) AS CHANGE_FROM_PREV
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS
WHERE O_ORDERDATE BETWEEN '1995-01-01' AND '1995-01-31'
ORDER BY O_ORDERDATE
LIMIT 20;

-- Moving averages (common in time series)
SELECT
    O_ORDERDATE,
    O_TOTALPRICE,
    AVG(O_TOTALPRICE) OVER (
        ORDER BY O_ORDERDATE
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) AS MOVING_AVG_7DAY
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS
WHERE O_ORDERDATE BETWEEN '1995-01-01' AND '1995-03-31'
ORDER BY O_ORDERDATE
LIMIT 30;

-- PERCENT_RANK and NTILE for distribution analysis
SELECT
    C_CUSTKEY,
    C_NAME,
    C_ACCTBAL,
    PERCENT_RANK() OVER (ORDER BY C_ACCTBAL) AS PERCENTILE,
    NTILE(10) OVER (ORDER BY C_ACCTBAL) AS DECILE
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER
ORDER BY C_ACCTBAL DESC
LIMIT 20;


-- ============================================================================
-- PART 3: JOINS
-- ============================================================================

-- INNER JOIN: Only matching records
SELECT
    c.C_CUSTKEY,
    c.C_NAME,
    COUNT(o.O_ORDERKEY) AS ORDER_COUNT,
    SUM(o.O_TOTALPRICE) AS TOTAL_SPENT
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER c
INNER JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS o
    ON c.C_CUSTKEY = o.O_CUSTKEY
GROUP BY c.C_CUSTKEY, c.C_NAME
ORDER BY TOTAL_SPENT DESC
LIMIT 20;

-- LEFT JOIN: All customers, even without orders
SELECT
    c.C_CUSTKEY,
    c.C_NAME,
    COALESCE(COUNT(o.O_ORDERKEY), 0) AS ORDER_COUNT,
    COALESCE(SUM(o.O_TOTALPRICE), 0) AS TOTAL_SPENT
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER c
LEFT JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS o
    ON c.C_CUSTKEY = o.O_CUSTKEY
GROUP BY c.C_CUSTKEY, c.C_NAME
ORDER BY ORDER_COUNT ASC
LIMIT 20;

-- Multi-table JOIN: Orders with line items and parts
SELECT
    o.O_ORDERKEY,
    o.O_ORDERDATE,
    l.L_LINENUMBER,
    p.P_NAME AS PART_NAME,
    l.L_QUANTITY,
    l.L_EXTENDEDPRICE
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS o
JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.LINEITEM l
    ON o.O_ORDERKEY = l.L_ORDERKEY
JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.PART p
    ON l.L_PARTKEY = p.P_PARTKEY
WHERE o.O_ORDERDATE = '1995-01-01'
LIMIT 20;


-- ============================================================================
-- PART 4: COMMON TABLE EXPRESSIONS (CTEs)
-- ============================================================================

-- CTEs make complex queries readable and reusable
WITH customer_totals AS (
    SELECT
        O_CUSTKEY,
        COUNT(*) AS ORDER_COUNT,
        SUM(O_TOTALPRICE) AS TOTAL_REVENUE
    FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS
    GROUP BY O_CUSTKEY
),
customer_segments AS (
    SELECT
        O_CUSTKEY,
        TOTAL_REVENUE,
        CASE
            WHEN TOTAL_REVENUE > 500000 THEN 'High Value'
            WHEN TOTAL_REVENUE > 100000 THEN 'Medium Value'
            ELSE 'Low Value'
        END AS VALUE_SEGMENT
    FROM customer_totals
)
SELECT
    VALUE_SEGMENT,
    COUNT(*) AS CUSTOMER_COUNT,
    ROUND(AVG(TOTAL_REVENUE), 2) AS AVG_REVENUE
FROM customer_segments
GROUP BY VALUE_SEGMENT
ORDER BY AVG_REVENUE DESC;

-- Recursive CTE: Generate date series
WITH RECURSIVE date_series AS (
    SELECT DATE '1995-01-01' AS dt
    UNION ALL
    SELECT DATEADD(day, 1, dt)
    FROM date_series
    WHERE dt < DATE '1995-01-31'
)
SELECT dt FROM date_series;


-- ============================================================================
-- PART 5: SUBQUERIES
-- ============================================================================

-- Subquery in WHERE
SELECT *
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER
WHERE C_CUSTKEY IN (
    SELECT DISTINCT O_CUSTKEY
    FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS
    WHERE O_TOTALPRICE > 400000
)
LIMIT 20;

-- Correlated subquery: Orders above customer's average
SELECT
    O_ORDERKEY,
    O_CUSTKEY,
    O_TOTALPRICE,
    (
        SELECT AVG(O2.O_TOTALPRICE)
        FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS O2
        WHERE O2.O_CUSTKEY = O.O_CUSTKEY
    ) AS CUSTOMER_AVG
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS O
WHERE O_TOTALPRICE > (
    SELECT AVG(O2.O_TOTALPRICE)
    FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS O2
    WHERE O2.O_CUSTKEY = O.O_CUSTKEY
)
LIMIT 20;


-- ============================================================================
-- PART 6: USEFUL FUNCTIONS
-- ============================================================================

-- Date functions
SELECT
    CURRENT_DATE() AS TODAY,
    CURRENT_TIMESTAMP() AS NOW,
    DATEADD(day, 30, CURRENT_DATE()) AS IN_30_DAYS,
    DATEDIFF(day, '2024-01-01', CURRENT_DATE()) AS DAYS_SINCE_JAN1,
    DATE_TRUNC('month', CURRENT_DATE()) AS MONTH_START,
    LAST_DAY(CURRENT_DATE()) AS MONTH_END,
    DAYNAME(CURRENT_DATE()) AS DAY_NAME,
    WEEKOFYEAR(CURRENT_DATE()) AS WEEK_NUM;

-- String functions
SELECT
    'hello world' AS ORIGINAL,
    UPPER('hello world') AS UPPER_CASE,
    INITCAP('hello world') AS TITLE_CASE,
    LENGTH('hello world') AS LENGTH,
    SUBSTRING('hello world', 1, 5) AS FIRST_5,
    REPLACE('hello world', 'world', 'snowflake') AS REPLACED,
    SPLIT('a,b,c,d', ',') AS SPLIT_ARRAY,
    ARRAY_TO_STRING(SPLIT('a,b,c,d', ','), '-') AS REJOINED;

-- NULL handling
SELECT
    COALESCE(NULL, 'default') AS COALESCE_EXAMPLE,
    NVL(NULL, 'default') AS NVL_EXAMPLE,
    NULLIF('same', 'same') AS NULLIF_EXAMPLE,  -- Returns NULL if equal
    IFF(1 > 0, 'yes', 'no') AS IFF_EXAMPLE,
    DECODE(1, 1, 'one', 2, 'two', 'other') AS DECODE_EXAMPLE;

-- Conditional aggregation
SELECT
    COUNT(*) AS TOTAL_ORDERS,
    COUNT(IFF(O_ORDERSTATUS = 'F', 1, NULL)) AS FULFILLED_ORDERS,
    COUNT(IFF(O_ORDERSTATUS = 'O', 1, NULL)) AS OPEN_ORDERS,
    COUNT(IFF(O_ORDERSTATUS = 'P', 1, NULL)) AS PENDING_ORDERS,
    SUM(IFF(O_ORDERPRIORITY = '1-URGENT', O_TOTALPRICE, 0)) AS URGENT_REVENUE
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS;


-- ============================================================================
-- EXERCISES
-- ============================================================================

-- EXERCISE 1: Find the month-over-month revenue growth
-- Calculate total revenue by month, then use LAG to find the previous month's revenue
-- Your code here:


-- EXERCISE 2: Rank suppliers by total parts supplied
-- Use the PARTSUPP and SUPPLIER tables, rank by PS_AVAILQTY
-- Your code here:


-- EXERCISE 3: Using CTEs, find customers who have placed orders
-- in every year from 1993 to 1997
-- Your code here:


-- EXERCISE 4: Calculate the percentage of total revenue each customer represents
-- Use window functions: customer_revenue / SUM(revenue) OVER ()
-- Your code here:
