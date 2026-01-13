-- ============================================================================
-- SNOWFLAKE LEARNING SANDBOX: 02 - Data Loading
-- ============================================================================
-- Learn how to load data from various sources into Snowflake
-- ============================================================================

USE DATABASE LEARNING_SANDBOX;
USE SCHEMA RAW;
USE WAREHOUSE LEARNING_WH;

-- ============================================================================
-- PART 1: UNDERSTANDING STAGES
-- ============================================================================

-- Stages are "landing zones" for files before loading into tables
-- Three types:
--   1. Table stages: Built-in, tied to a specific table (@%tablename)
--   2. User stages: Built-in, tied to your user (@~)
--   3. Named stages: Custom stages pointing to cloud storage

-- List your available stages
SHOW STAGES;

-- Create a named internal stage (stores files in Snowflake)
CREATE STAGE IF NOT EXISTS MY_INTERNAL_STAGE
    FILE_FORMAT = (TYPE = CSV FIELD_OPTIONALLY_ENCLOSED_BY = '"');

-- View files in a stage (empty for now)
LIST @MY_INTERNAL_STAGE;


-- ============================================================================
-- PART 2: FILE FORMATS
-- ============================================================================

-- File formats define how to parse incoming files

-- CSV format with common options
CREATE FILE FORMAT IF NOT EXISTS CSV_FORMAT
    TYPE = CSV
    FIELD_DELIMITER = ','
    RECORD_DELIMITER = '\n'
    SKIP_HEADER = 1
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    NULL_IF = ('NULL', 'null', '')
    EMPTY_FIELD_AS_NULL = TRUE;

-- JSON format
CREATE FILE FORMAT IF NOT EXISTS JSON_FORMAT
    TYPE = JSON
    STRIP_OUTER_ARRAY = TRUE;

-- Parquet format (columnar, efficient for analytics)
CREATE FILE FORMAT IF NOT EXISTS PARQUET_FORMAT
    TYPE = PARQUET;

-- View your file formats
SHOW FILE FORMATS;


-- ============================================================================
-- PART 3: LOADING DATA FROM CSV (Using Sample Data)
-- ============================================================================

-- First, create a table to receive data
CREATE OR REPLACE TABLE CUSTOMERS (
    CUSTOMER_ID INTEGER,
    FIRST_NAME VARCHAR(50),
    LAST_NAME VARCHAR(50),
    EMAIL VARCHAR(100),
    COMPANY VARCHAR(100),
    CREATED_DATE DATE
);

-- Method 1: Copy from another table (easiest way to practice)
INSERT INTO CUSTOMERS
SELECT
    C_CUSTKEY,
    SPLIT_PART(C_NAME, '#', 1),
    SPLIT_PART(C_NAME, '#', 2),
    C_CUSTKEY || '@example.com',  -- Synthetic email
    C_NAME,
    CURRENT_DATE()
FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER
LIMIT 1000;

-- Verify the load
SELECT COUNT(*) FROM CUSTOMERS;
SELECT * FROM CUSTOMERS LIMIT 10;


-- ============================================================================
-- PART 4: COPY INTO COMMAND
-- ============================================================================

-- The COPY INTO command is the primary way to bulk load data
-- Syntax: COPY INTO <table> FROM <stage> FILE_FORMAT = <format>

-- Example: Loading from an external S3 bucket (public data)
-- Note: This uses a public Snowflake sample bucket

-- First, create the target table
CREATE OR REPLACE TABLE TRIPS (
    TRIPDURATION INTEGER,
    STARTTIME TIMESTAMP,
    STOPTIME TIMESTAMP,
    START_STATION_ID INTEGER,
    START_STATION_NAME VARCHAR(100),
    START_STATION_LATITUDE FLOAT,
    START_STATION_LONGITUDE FLOAT,
    END_STATION_ID INTEGER,
    END_STATION_NAME VARCHAR(100),
    END_STATION_LATITUDE FLOAT,
    END_STATION_LONGITUDE FLOAT,
    BIKEID INTEGER,
    USERTYPE VARCHAR(50),
    BIRTH_YEAR INTEGER,
    GENDER INTEGER
);

-- Create an external stage pointing to public sample data
CREATE OR REPLACE STAGE CITIBIKE_STAGE
    URL = 's3://snowflake-workshop-lab/citibike-trips/'
    FILE_FORMAT = (TYPE = CSV SKIP_HEADER = 1);

-- See what files are available
LIST @CITIBIKE_STAGE;

-- Load a subset of files (pattern matching)
COPY INTO TRIPS
FROM @CITIBIKE_STAGE
PATTERN = '.*csv.*'
ON_ERROR = 'CONTINUE'
FORCE = TRUE;

-- Check how many rows loaded
SELECT COUNT(*) FROM TRIPS;

-- See the load history
SELECT *
FROM TABLE(INFORMATION_SCHEMA.COPY_HISTORY(
    TABLE_NAME => 'TRIPS',
    START_TIME => DATEADD('hour', -1, CURRENT_TIMESTAMP())
));


-- ============================================================================
-- PART 5: LOADING JSON DATA
-- ============================================================================

-- Create a table with a VARIANT column (stores semi-structured data)
CREATE OR REPLACE TABLE EVENTS_RAW (
    RAW_DATA VARIANT,
    LOAD_TIME TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

-- Insert sample JSON directly (for learning purposes)
INSERT INTO EVENTS_RAW (RAW_DATA)
SELECT PARSE_JSON(column1) FROM VALUES
    ('{"event_type": "page_view", "user_id": 123, "page": "/home", "timestamp": "2024-01-15T10:30:00Z"}'),
    ('{"event_type": "click", "user_id": 123, "element": "buy_button", "timestamp": "2024-01-15T10:31:00Z"}'),
    ('{"event_type": "purchase", "user_id": 123, "amount": 99.99, "items": ["SKU001", "SKU002"], "timestamp": "2024-01-15T10:32:00Z"}');

-- Query JSON data using dot notation
SELECT
    RAW_DATA:event_type::STRING AS EVENT_TYPE,
    RAW_DATA:user_id::INTEGER AS USER_ID,
    RAW_DATA:timestamp::TIMESTAMP AS EVENT_TIME,
    RAW_DATA:amount::FLOAT AS AMOUNT
FROM EVENTS_RAW;

-- Flatten arrays in JSON
SELECT
    RAW_DATA:user_id::INTEGER AS USER_ID,
    f.VALUE::STRING AS ITEM_SKU
FROM EVENTS_RAW,
LATERAL FLATTEN(INPUT => RAW_DATA:items) f
WHERE RAW_DATA:event_type = 'purchase';


-- ============================================================================
-- PART 6: DATA VALIDATION
-- ============================================================================

-- Validate files before loading
CREATE OR REPLACE TABLE VALIDATION_TEST (
    ID INTEGER,
    NAME VARCHAR(50),
    VALUE FLOAT
);

-- Use VALIDATION_MODE to check files without loading
-- COPY INTO VALIDATION_TEST
-- FROM @MY_STAGE
-- FILE_FORMAT = CSV_FORMAT
-- VALIDATION_MODE = 'RETURN_ERRORS';

-- Check for data quality issues after loading
SELECT
    'NULL customer IDs' AS ISSUE,
    COUNT(*) AS COUNT
FROM CUSTOMERS
WHERE CUSTOMER_ID IS NULL

UNION ALL

SELECT
    'Empty emails' AS ISSUE,
    COUNT(*) AS COUNT
FROM CUSTOMERS
WHERE EMAIL IS NULL OR EMAIL = ''

UNION ALL

SELECT
    'Duplicate customer IDs' AS ISSUE,
    COUNT(*) AS COUNT
FROM (
    SELECT CUSTOMER_ID
    FROM CUSTOMERS
    GROUP BY CUSTOMER_ID
    HAVING COUNT(*) > 1
);


-- ============================================================================
-- PART 7: LOADING FROM YOUR LOCAL MACHINE
-- ============================================================================

-- Option 1: Use SnowSQL CLI
-- snowsql -a <account> -u <user>
-- PUT file:///path/to/your/file.csv @MY_INTERNAL_STAGE;
-- COPY INTO my_table FROM @MY_INTERNAL_STAGE;

-- Option 2: Use the Web UI
-- 1. Go to Databases > your database > your schema > Stages
-- 2. Click on your stage
-- 3. Click "Upload" button
-- 4. Select your file

-- Option 3: Use Python (see load_sample_data.py)


-- ============================================================================
-- EXERCISES
-- ============================================================================

-- EXERCISE 1: Create a new table and load data from TPCH ORDERS
-- Load only orders from 1995 with status 'F' (fulfilled)
-- Your code here:


-- EXERCISE 2: Create a JSON table and insert 3 sample product records
-- Include: product_id, name, price, categories (array)
-- Then query to extract each field
-- Your code here:


-- EXERCISE 3: Check the data quality of the TRIPS table
-- Find: NULL values in key columns, trips with negative duration
-- Your code here:


-- ============================================================================
-- CLEANUP
-- ============================================================================

-- Drop tables if you want to start fresh
-- DROP TABLE IF EXISTS CUSTOMERS;
-- DROP TABLE IF EXISTS TRIPS;
-- DROP TABLE IF EXISTS EVENTS_RAW;
