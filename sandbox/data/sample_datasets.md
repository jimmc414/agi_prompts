# Sample Datasets Guide

Overview of sample data available for learning exercises.

## Generated Sample Data

Use `load_sample_data.py` to generate practice datasets:

```bash
python load_sample_data.py --output-dir ./sample_data
```

### Customers Dataset

| Column | Type | Description |
|--------|------|-------------|
| customer_id | INT | Unique customer identifier |
| first_name | STRING | Customer's first name |
| last_name | STRING | Customer's last name |
| email | STRING | Email address |
| segment | STRING | Business segment (Enterprise, SMB, Consumer, Government) |
| created_date | DATE | Account creation date |
| lifetime_value | DECIMAL | Total customer value |

**Record count**: 1,000 (default)

### Products Dataset

| Column | Type | Description |
|--------|------|-------------|
| product_id | INT | Unique product identifier |
| name | STRING | Product name |
| category | STRING | Product category |
| price | DECIMAL | Retail price |
| cost | DECIMAL | Product cost |
| stock_quantity | INT | Current inventory |
| is_active | BOOLEAN | Active/inactive status |

**Record count**: 100 (default)

### Orders Dataset

| Column | Type | Description |
|--------|------|-------------|
| order_id | INT | Unique order identifier |
| customer_id | INT | Foreign key to customers |
| product_id | INT | Foreign key to products |
| quantity | INT | Units ordered |
| unit_price | DECIMAL | Price per unit at time of order |
| total_amount | DECIMAL | Order total (quantity × unit_price) |
| order_date | DATE | Order date |
| status | STRING | Order status (pending, shipped, delivered, cancelled, returned) |

**Record count**: 5,000 (default)

### Events Dataset

| Column | Type | Description |
|--------|------|-------------|
| event_id | INT | Unique event identifier |
| event_type | STRING | Type of event (page_view, click, add_to_cart, purchase, search, signup) |
| customer_id | INT | Foreign key to customers (nullable for anonymous) |
| page | STRING | Page URL |
| timestamp | TIMESTAMP | Event timestamp |
| session_id | STRING | Session identifier |
| properties | JSON | Additional event properties |

**Record count**: 10,000 (default)

---

## Built-in Sample Data

### Snowflake Sample Data

Access via `SNOWFLAKE_SAMPLE_DATA` database:

```sql
-- TPC-H benchmark data (multiple scale factors)
SELECT * FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.CUSTOMER LIMIT 10;
SELECT * FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.ORDERS LIMIT 10;
SELECT * FROM SNOWFLAKE_SAMPLE_DATA.TPCH_SF1.LINEITEM LIMIT 10;

-- Weather data
SELECT * FROM SNOWFLAKE_SAMPLE_DATA.WEATHER.DAILY_14_TOTAL LIMIT 10;
```

**Available schemas**:
- `TPCH_SF1` - 1GB scale (6M orders)
- `TPCH_SF10` - 10GB scale (60M orders)
- `TPCH_SF100` - 100GB scale (600M orders)
- `TPCH_SF1000` - 1TB scale (6B orders)

### Databricks Sample Data

Access via `/databricks-datasets/`:

```python
# NYC Taxi trips
taxi_df = spark.read.csv("/databricks-datasets/nyctaxi/tripdata/yellow/yellow_tripdata_2019-01.csv.gz", header=True)

# Airlines data
airlines_df = spark.read.csv("/databricks-datasets/airlines/", header=True)

# IoT sensor data
iot_df = spark.read.json("/databricks-datasets/iot/")

# Wikipedia clickstream
wiki_df = spark.read.parquet("/databricks-datasets/wikipedia-datasets/data-001/clickstream/")
```

**Available datasets**:
- `airlines/` - Flight delay data
- `nyctaxi/` - NYC taxi trip records
- `iot/` - IoT sensor readings
- `wikipedia-datasets/` - Wikipedia clickstream
- `retail-org/` - Retail sales data
- `learning-spark-v2/` - Examples from Learning Spark book

---

## Data Relationships

```
┌─────────────┐       ┌─────────────┐
│  CUSTOMERS  │       │  PRODUCTS   │
│─────────────│       │─────────────│
│ customer_id │───┐   │ product_id  │───┐
│ first_name  │   │   │ name        │   │
│ last_name   │   │   │ category    │   │
│ email       │   │   │ price       │   │
│ segment     │   │   │ cost        │   │
└─────────────┘   │   └─────────────┘   │
                  │                      │
                  │   ┌─────────────┐    │
                  └──►│   ORDERS    │◄───┘
                      │─────────────│
                      │ order_id    │
                      │ customer_id │ FK
                      │ product_id  │ FK
                      │ quantity    │
                      │ total_amount│
                      │ order_date  │
                      │ status      │
                      └─────────────┘
                             │
                             │
┌─────────────┐              │
│   EVENTS    │◄─────────────┘ (optional FK)
│─────────────│
│ event_id    │
│ event_type  │
│ customer_id │
│ page        │
│ timestamp   │
│ session_id  │
│ properties  │
└─────────────┘
```

---

## Customizing Data Generation

```bash
# Generate more data
python load_sample_data.py \
  --customers 10000 \
  --products 500 \
  --orders 50000 \
  --events 100000 \
  --output-dir ./large_sample_data

# Generate only CSV
python load_sample_data.py --format csv

# Generate only JSON
python load_sample_data.py --format json
```

---

## Loading Data

### Into Snowflake

```sql
-- 1. Create a file format
CREATE FILE FORMAT csv_format
    TYPE = CSV
    SKIP_HEADER = 1
    FIELD_OPTIONALLY_ENCLOSED_BY = '"';

-- 2. Create internal stage
CREATE STAGE learning_stage FILE_FORMAT = csv_format;

-- 3. Upload files (via SnowSQL or Web UI)
-- PUT file:///path/to/customers.csv @learning_stage;

-- 4. Create table and load
CREATE TABLE customers (
    customer_id INT,
    first_name VARCHAR,
    last_name VARCHAR,
    email VARCHAR,
    segment VARCHAR,
    created_date DATE,
    lifetime_value DECIMAL(10,2)
);

COPY INTO customers FROM @learning_stage/customers.csv;
```

### Into Databricks

```python
# Read CSV files
customers_df = spark.read \
    .option("header", "true") \
    .option("inferSchema", "true") \
    .csv("/FileStore/sample_data/customers.csv")

# Save as Delta table
customers_df.write \
    .format("delta") \
    .mode("overwrite") \
    .saveAsTable("learning_sandbox.customers")
```

---

## Data Quality Notes

The generated sample data has:
- **No NULL values** in required fields
- **Referential integrity** between tables
- **Realistic distributions** for dates and amounts
- **Synthetic PII** (emails, names) - safe for learning

For PII redaction practice, use the Presidio scripts in `/presidio/`.
