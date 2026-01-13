-- ============================================================================
-- SNOWFLAKE LEARNING SANDBOX: 04 - Advanced Features
-- ============================================================================
-- Time Travel, Zero-Copy Cloning, Streams, Tasks, and more
-- These features make Snowflake unique and powerful
-- ============================================================================

USE DATABASE LEARNING_SANDBOX;
USE SCHEMA RAW;
USE WAREHOUSE LEARNING_WH;


-- ============================================================================
-- PART 1: TIME TRAVEL
-- ============================================================================

-- Time Travel lets you query historical data and recover from mistakes
-- Default retention: 1 day (Enterprise: up to 90 days)

-- Create a table to experiment with
CREATE OR REPLACE TABLE TIME_TRAVEL_DEMO (
    ID INTEGER,
    NAME VARCHAR(50),
    VALUE DECIMAL(10,2),
    UPDATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

-- Insert initial data
INSERT INTO TIME_TRAVEL_DEMO (ID, NAME, VALUE)
VALUES (1, 'Alpha', 100.00),
       (2, 'Beta', 200.00),
       (3, 'Gamma', 300.00);

-- Check the data
SELECT * FROM TIME_TRAVEL_DEMO;

-- Note the current time for later reference
SELECT CURRENT_TIMESTAMP();

-- Wait a few seconds, then make changes
-- (In real scenarios, this would be an accidental DELETE or bad UPDATE)

UPDATE TIME_TRAVEL_DEMO SET VALUE = VALUE * 2;

-- Oops! Let's see what it looked like before
-- Method 1: Query as of a specific time (within last minute)
SELECT * FROM TIME_TRAVEL_DEMO AT(OFFSET => -60);

-- Method 2: Query as of a specific timestamp
-- SELECT * FROM TIME_TRAVEL_DEMO AT(TIMESTAMP => '2024-01-15 10:30:00'::TIMESTAMP);

-- Method 3: Query as of a specific statement
-- SELECT * FROM TIME_TRAVEL_DEMO BEFORE(STATEMENT => '<query_id>');

-- Restore the table to a previous state
CREATE OR REPLACE TABLE TIME_TRAVEL_DEMO AS
SELECT * FROM TIME_TRAVEL_DEMO AT(OFFSET => -60);

-- Verify restoration
SELECT * FROM TIME_TRAVEL_DEMO;

-- UNDROP: Recover a dropped table (within retention period)
DROP TABLE TIME_TRAVEL_DEMO;

-- Oops! Bring it back
UNDROP TABLE TIME_TRAVEL_DEMO;

-- It's back!
SELECT * FROM TIME_TRAVEL_DEMO;


-- ============================================================================
-- PART 2: ZERO-COPY CLONING
-- ============================================================================

-- Cloning creates instant copies without duplicating storage
-- Perfect for: dev/test environments, experimentation, backups

-- Clone a table (instant, no additional storage until changes are made)
CREATE TABLE TIME_TRAVEL_DEMO_CLONE CLONE TIME_TRAVEL_DEMO;

-- Verify it's identical
SELECT * FROM TIME_TRAVEL_DEMO_CLONE;

-- Make changes to the clone (only changed data uses new storage)
UPDATE TIME_TRAVEL_DEMO_CLONE SET VALUE = 999 WHERE ID = 1;

-- Original is unchanged
SELECT * FROM TIME_TRAVEL_DEMO;

-- Clone is modified
SELECT * FROM TIME_TRAVEL_DEMO_CLONE;

-- Clone entire schemas or databases!
CREATE SCHEMA CURATED_CLONE CLONE CURATED;

-- Clone at a point in time (combine with Time Travel)
CREATE TABLE HISTORICAL_SNAPSHOT CLONE TIME_TRAVEL_DEMO AT(OFFSET => -120);


-- ============================================================================
-- PART 3: STREAMS (Change Data Capture)
-- ============================================================================

-- Streams track changes to tables (inserts, updates, deletes)
-- Essential for incremental data pipelines

-- Create a source table
CREATE OR REPLACE TABLE ORDERS_SOURCE (
    ORDER_ID INTEGER,
    CUSTOMER_ID INTEGER,
    AMOUNT DECIMAL(10,2),
    ORDER_DATE DATE,
    STATUS VARCHAR(20)
);

-- Create a stream on the source table
CREATE OR REPLACE STREAM ORDERS_STREAM ON TABLE ORDERS_SOURCE;

-- Insert some data
INSERT INTO ORDERS_SOURCE VALUES
    (1, 100, 150.00, '2024-01-01', 'NEW'),
    (2, 101, 250.00, '2024-01-01', 'NEW'),
    (3, 102, 350.00, '2024-01-02', 'NEW');

-- Check the stream - shows all changes since last consumption
SELECT * FROM ORDERS_STREAM;

-- Notice the metadata columns:
-- METADATA$ACTION: INSERT, DELETE
-- METADATA$ISUPDATE: TRUE if this is part of an UPDATE
-- METADATA$ROW_ID: Unique row identifier

-- Create a target table for processed orders
CREATE OR REPLACE TABLE ORDERS_PROCESSED (
    ORDER_ID INTEGER,
    CUSTOMER_ID INTEGER,
    AMOUNT DECIMAL(10,2),
    ORDER_DATE DATE,
    STATUS VARCHAR(20),
    PROCESSED_AT TIMESTAMP
);

-- Process the stream (consume the changes)
INSERT INTO ORDERS_PROCESSED
SELECT
    ORDER_ID,
    CUSTOMER_ID,
    AMOUNT,
    ORDER_DATE,
    STATUS,
    CURRENT_TIMESTAMP()
FROM ORDERS_STREAM
WHERE METADATA$ACTION = 'INSERT';

-- Stream is now empty (changes were consumed)
SELECT * FROM ORDERS_STREAM;

-- Make more changes to the source
INSERT INTO ORDERS_SOURCE VALUES (4, 103, 450.00, '2024-01-03', 'NEW');
UPDATE ORDERS_SOURCE SET STATUS = 'SHIPPED' WHERE ORDER_ID = 1;
DELETE FROM ORDERS_SOURCE WHERE ORDER_ID = 2;

-- Stream shows only new changes
SELECT * FROM ORDERS_STREAM;


-- ============================================================================
-- PART 4: TASKS (Scheduled Jobs)
-- ============================================================================

-- Tasks let you schedule SQL statements to run automatically
-- Perfect for: incremental loads, data refresh, aggregations

-- Create a simple task that runs every hour
CREATE OR REPLACE TASK PROCESS_NEW_ORDERS
    WAREHOUSE = LEARNING_WH
    SCHEDULE = 'USING CRON 0 * * * * America/New_York'  -- Every hour
AS
    INSERT INTO ORDERS_PROCESSED
    SELECT
        ORDER_ID,
        CUSTOMER_ID,
        AMOUNT,
        ORDER_DATE,
        STATUS,
        CURRENT_TIMESTAMP()
    FROM ORDERS_STREAM
    WHERE METADATA$ACTION = 'INSERT';

-- Task is created but not running - need to resume it
ALTER TASK PROCESS_NEW_ORDERS RESUME;

-- Check task status
SHOW TASKS;

-- View task history
SELECT *
FROM TABLE(INFORMATION_SCHEMA.TASK_HISTORY())
WHERE NAME = 'PROCESS_NEW_ORDERS'
ORDER BY SCHEDULED_TIME DESC
LIMIT 10;

-- Suspend the task when not needed
ALTER TASK PROCESS_NEW_ORDERS SUSPEND;

-- Task DAGs: Chain tasks together
CREATE OR REPLACE TASK AGGREGATE_DAILY_ORDERS
    WAREHOUSE = LEARNING_WH
    AFTER PROCESS_NEW_ORDERS  -- Runs after the first task completes
AS
    MERGE INTO DAILY_ORDER_SUMMARY tgt
    USING (
        SELECT ORDER_DATE, COUNT(*) AS ORDER_COUNT, SUM(AMOUNT) AS TOTAL_AMOUNT
        FROM ORDERS_PROCESSED
        WHERE PROCESSED_AT > DATEADD(hour, -1, CURRENT_TIMESTAMP())
        GROUP BY ORDER_DATE
    ) src
    ON tgt.ORDER_DATE = src.ORDER_DATE
    WHEN MATCHED THEN UPDATE SET
        ORDER_COUNT = tgt.ORDER_COUNT + src.ORDER_COUNT,
        TOTAL_AMOUNT = tgt.TOTAL_AMOUNT + src.TOTAL_AMOUNT
    WHEN NOT MATCHED THEN INSERT (ORDER_DATE, ORDER_COUNT, TOTAL_AMOUNT)
        VALUES (src.ORDER_DATE, src.ORDER_COUNT, src.TOTAL_AMOUNT);


-- ============================================================================
-- PART 5: MATERIALIZED VIEWS
-- ============================================================================

-- Materialized Views pre-compute query results for faster access
-- Snowflake automatically keeps them up to date

-- Note: Requires Enterprise Edition
-- CREATE MATERIALIZED VIEW CUSTOMER_ORDER_SUMMARY AS
-- SELECT
--     C_CUSTKEY,
--     C_NAME,
--     COUNT(O_ORDERKEY) AS ORDER_COUNT,
--     SUM(O_TOTALPRICE) AS TOTAL_REVENUE
-- FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER c
-- LEFT JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS o
--     ON c.C_CUSTKEY = o.O_CUSTKEY
-- GROUP BY C_CUSTKEY, C_NAME;

-- Alternative: Use regular views for logic reuse
CREATE OR REPLACE VIEW V_CUSTOMER_ORDER_SUMMARY AS
SELECT
    c.C_CUSTKEY,
    c.C_NAME,
    c.C_MKTSEGMENT,
    COUNT(o.O_ORDERKEY) AS ORDER_COUNT,
    COALESCE(SUM(o.O_TOTALPRICE), 0) AS TOTAL_REVENUE
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER c
LEFT JOIN SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS o
    ON c.C_CUSTKEY = o.O_CUSTKEY
GROUP BY c.C_CUSTKEY, c.C_NAME, c.C_MKTSEGMENT;

-- Query the view
SELECT * FROM V_CUSTOMER_ORDER_SUMMARY ORDER BY TOTAL_REVENUE DESC LIMIT 10;


-- ============================================================================
-- PART 6: DATA SHARING (Preview)
-- ============================================================================

-- Snowflake lets you share data with other accounts without copying
-- The consumer sees live data, always up to date

-- Create a share (you'd do this to share data with partners)
-- CREATE SHARE PARTNER_DATA_SHARE;
-- GRANT USAGE ON DATABASE LEARNING_SANDBOX TO SHARE PARTNER_DATA_SHARE;
-- GRANT USAGE ON SCHEMA LEARNING_SANDBOX.CURATED TO SHARE PARTNER_DATA_SHARE;
-- GRANT SELECT ON TABLE LEARNING_SANDBOX.CURATED.SUMMARY_TABLE TO SHARE PARTNER_DATA_SHARE;
-- ALTER SHARE PARTNER_DATA_SHARE ADD ACCOUNTS = <partner_account>;


-- ============================================================================
-- EXERCISES
-- ============================================================================

-- EXERCISE 1: Create a table, insert data, then "accidentally" delete all rows
-- Use Time Travel to recover the data
-- Your code here:


-- EXERCISE 2: Create a stream on the CUSTOMERS table (from lesson 2)
-- Insert 3 new customers, then query the stream to see the changes
-- Your code here:


-- EXERCISE 3: Create a task that runs every 5 minutes and inserts
-- the current timestamp and row count of ORDERS_SOURCE into a log table
-- Your code here:


-- ============================================================================
-- CLEANUP
-- ============================================================================

-- Suspend tasks to avoid charges
ALTER TASK PROCESS_NEW_ORDERS SUSPEND;
-- ALTER TASK AGGREGATE_DAILY_ORDERS SUSPEND;

-- Drop demo objects
-- DROP TABLE TIME_TRAVEL_DEMO;
-- DROP TABLE TIME_TRAVEL_DEMO_CLONE;
-- DROP STREAM ORDERS_STREAM;
-- DROP TASK PROCESS_NEW_ORDERS;
