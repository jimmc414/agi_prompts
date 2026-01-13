-- ============================================================================
-- SNOWFLAKE LEARNING SANDBOX: 01 - Getting Started
-- ============================================================================
-- Run these commands in Snowflake's web UI (Worksheets)
-- Take your time - read the comments to understand what each command does
-- ============================================================================

-- ============================================================================
-- PART 1: UNDERSTANDING YOUR ACCOUNT
-- ============================================================================

-- See your current context (who you are, what you're connected to)
SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE(), CURRENT_DATABASE();

-- List all warehouses you have access to
SHOW WAREHOUSES;

-- List all databases you can see
SHOW DATABASES;

-- Check your account's cloud provider and region
SELECT CURRENT_ACCOUNT(), CURRENT_REGION();


-- ============================================================================
-- PART 2: CREATE YOUR LEARNING ENVIRONMENT
-- ============================================================================

-- Create a database for your learning exercises
CREATE DATABASE IF NOT EXISTS LEARNING_SANDBOX;

-- Create schemas to organize your work
CREATE SCHEMA IF NOT EXISTS LEARNING_SANDBOX.RAW;        -- Raw/staging data
CREATE SCHEMA IF NOT EXISTS LEARNING_SANDBOX.CURATED;    -- Cleaned/transformed data
CREATE SCHEMA IF NOT EXISTS LEARNING_SANDBOX.ANALYTICS;  -- Analysis-ready tables

-- Switch to your new database
USE DATABASE LEARNING_SANDBOX;
USE SCHEMA RAW;

-- Verify your context changed
SELECT CURRENT_DATABASE(), CURRENT_SCHEMA();


-- ============================================================================
-- PART 3: VIRTUAL WAREHOUSES (COMPUTE)
-- ============================================================================

-- KEY CONCEPT: In Snowflake, storage and compute are SEPARATE
-- Warehouses = compute power for running queries
-- You pay for warehouses only when they're running

-- Create a small warehouse for learning (XS = cheapest)
CREATE WAREHOUSE IF NOT EXISTS LEARNING_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60          -- Suspend after 60 seconds of inactivity
    AUTO_RESUME = TRUE         -- Auto-start when you run a query
    INITIALLY_SUSPENDED = TRUE;

-- Use your warehouse
USE WAREHOUSE LEARNING_WH;

-- Check warehouse status
SHOW WAREHOUSES LIKE 'LEARNING%';

-- See warehouse usage history (good for cost monitoring)
SELECT *
FROM TABLE(INFORMATION_SCHEMA.WAREHOUSE_METERING_HISTORY(
    DATE_RANGE_START => DATEADD('day', -7, CURRENT_DATE()),
    DATE_RANGE_END => CURRENT_DATE()
))
ORDER BY START_TIME DESC
LIMIT 20;


-- ============================================================================
-- PART 4: EXPLORE SAMPLE DATA
-- ============================================================================

-- Snowflake provides free sample data - let's explore it
-- This is the TPC-H benchmark dataset (standard for testing databases)

-- See what's in the sample database
SHOW SCHEMAS IN DATABASE SNOWFLAKE_SAMPLE_DATA;

-- Look at available tables in the 10GB scale factor
SHOW TABLES IN SCHEMA SNOWFLAKE_SAMPLE_DATA.TPCH_SF10;

-- Preview the CUSTOMER table
SELECT * FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF10.CUSTOMER LIMIT 10;

-- Preview the ORDERS table
SELECT * FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF10.ORDERS LIMIT 10;

-- Get table statistics
SELECT
    TABLE_NAME,
    ROW_COUNT,
    BYTES / (1024*1024*1024) AS SIZE_GB
FROM SNOWFLAKE_SAMPLE_DATA.INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = 'TPCH_SF10'
ORDER BY ROW_COUNT DESC;


-- ============================================================================
-- PART 5: YOUR FIRST QUERIES
-- ============================================================================

-- Count customers by market segment
SELECT
    C_MKTSEGMENT AS MARKET_SEGMENT,
    COUNT(*) AS CUSTOMER_COUNT
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF10.CUSTOMER
GROUP BY C_MKTSEGMENT
ORDER BY CUSTOMER_COUNT DESC;

-- Find orders by status
SELECT
    O_ORDERSTATUS AS STATUS,
    COUNT(*) AS ORDER_COUNT,
    SUM(O_TOTALPRICE) AS TOTAL_REVENUE
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF10.ORDERS
GROUP BY O_ORDERSTATUS;

-- Join customers and orders
SELECT
    c.C_MKTSEGMENT AS SEGMENT,
    COUNT(DISTINCT c.C_CUSTKEY) AS CUSTOMERS,
    COUNT(o.O_ORDERKEY) AS ORDERS,
    ROUND(SUM(o.O_TOTALPRICE), 2) AS REVENUE
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF10.CUSTOMER c
LEFT JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF10.ORDERS o
    ON c.C_CUSTKEY = o.O_CUSTKEY
GROUP BY c.C_MKTSEGMENT
ORDER BY REVENUE DESC;


-- ============================================================================
-- PART 6: QUERY HISTORY & PERFORMANCE
-- ============================================================================

-- See your recent queries
SELECT
    QUERY_ID,
    QUERY_TEXT,
    DATABASE_NAME,
    WAREHOUSE_NAME,
    EXECUTION_STATUS,
    TOTAL_ELAPSED_TIME / 1000 AS SECONDS,
    ROWS_PRODUCED,
    START_TIME
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
ORDER BY START_TIME DESC
LIMIT 20;

-- Check warehouse load
SELECT
    WAREHOUSE_NAME,
    AVG(AVG_RUNNING) AS AVG_QUERIES_RUNNING,
    AVG(AVG_QUEUED_LOAD) AS AVG_QUEUED
FROM TABLE(INFORMATION_SCHEMA.WAREHOUSE_LOAD_HISTORY(
    DATE_RANGE_START => DATEADD('hour', -1, CURRENT_TIMESTAMP()),
    DATE_RANGE_END => CURRENT_TIMESTAMP()
))
GROUP BY WAREHOUSE_NAME;


-- ============================================================================
-- EXERCISES
-- ============================================================================

-- EXERCISE 1: Create a new schema called 'EXERCISES' in LEARNING_SANDBOX
-- Your code here:


-- EXERCISE 2: Find the top 10 customers by total order value
-- Hint: Join CUSTOMER and ORDERS, group by customer, sum O_TOTALPRICE
-- Your code here:


-- EXERCISE 3: Calculate the average order value by year
-- Hint: Use YEAR(O_ORDERDATE) and AVG(O_TOTALPRICE)
-- Your code here:


-- EXERCISE 4: Suspend your warehouse to save credits
-- Your code here:


-- ============================================================================
-- CLEANUP (Optional - run when you're done for the day)
-- ============================================================================

-- Suspend warehouse to stop billing
ALTER WAREHOUSE LEARNING_WH SUSPEND;

-- Don't drop your database yet - you'll need it for later exercises!
-- DROP DATABASE LEARNING_SANDBOX; -- Uncomment only if you want to start over
