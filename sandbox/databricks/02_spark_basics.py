# Databricks notebook source
# MAGIC %md
# MAGIC # Databricks Learning Sandbox: 02 - Spark Basics
# MAGIC
# MAGIC Deep dive into Apache Spark - the distributed computing engine.
# MAGIC
# MAGIC ## What You'll Learn
# MAGIC - DataFrames and Datasets
# MAGIC - Transformations vs Actions
# MAGIC - Common operations (filter, select, join, aggregate)
# MAGIC - User Defined Functions (UDFs)
# MAGIC - Performance optimization basics

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 1: Understanding Spark Architecture
# MAGIC
# MAGIC ```
# MAGIC ┌─────────────────────────────────────────────────────────┐
# MAGIC │                    Driver Program                        │
# MAGIC │  ┌─────────────────────────────────────────────────────┐│
# MAGIC │  │              SparkContext / SparkSession            ││
# MAGIC │  └─────────────────────────────────────────────────────┘│
# MAGIC └─────────────────────────────────────────────────────────┘
# MAGIC                            │
# MAGIC              ┌─────────────┼─────────────┐
# MAGIC              ▼             ▼             ▼
# MAGIC        ┌──────────┐ ┌──────────┐ ┌──────────┐
# MAGIC        │ Worker 1 │ │ Worker 2 │ │ Worker 3 │
# MAGIC        │ ┌──────┐ │ │ ┌──────┐ │ │ ┌──────┐ │
# MAGIC        │ │ Task │ │ │ │ Task │ │ │ │ Task │ │
# MAGIC        │ └──────┘ │ │ └──────┘ │ │ └──────┘ │
# MAGIC        └──────────┘ └──────────┘ └──────────┘
# MAGIC ```
# MAGIC
# MAGIC **Key Concepts:**
# MAGIC - **SparkSession**: Entry point to Spark (pre-configured in Databricks as `spark`)
# MAGIC - **Transformations**: Lazy operations that define computation (filter, select, join)
# MAGIC - **Actions**: Trigger actual computation (count, collect, show, write)

# COMMAND ----------

# SparkSession is already available as 'spark'
print(f"SparkSession: {spark}")
print(f"Spark Version: {spark.version}")
print(f"App Name: {spark.sparkContext.appName}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 2: Creating DataFrames

# COMMAND ----------

# Method 1: From Python collections
from pyspark.sql import Row
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, DoubleType, DateType

# Simple creation
data = [
    (1, "Laptop", 999.99, "Electronics"),
    (2, "Desk Chair", 299.99, "Furniture"),
    (3, "Monitor", 449.99, "Electronics"),
    (4, "Keyboard", 149.99, "Electronics"),
    (5, "Desk", 599.99, "Furniture")
]

products_df = spark.createDataFrame(data, ["id", "name", "price", "category"])
display(products_df)

# COMMAND ----------

# Method 2: With explicit schema (recommended for production)
schema = StructType([
    StructField("order_id", IntegerType(), False),
    StructField("customer_id", IntegerType(), False),
    StructField("product_id", IntegerType(), False),
    StructField("quantity", IntegerType(), False),
    StructField("unit_price", DoubleType(), False),
    StructField("order_date", StringType(), True)
])

order_data = [
    (1001, 1, 1, 2, 999.99, "2024-01-15"),
    (1002, 2, 2, 1, 299.99, "2024-01-16"),
    (1003, 1, 3, 1, 449.99, "2024-01-17"),
    (1004, 3, 4, 3, 149.99, "2024-01-18"),
    (1005, 2, 5, 1, 599.99, "2024-01-19")
]

orders_df = spark.createDataFrame(order_data, schema)
orders_df.printSchema()

# COMMAND ----------

# Method 3: From files
# CSV
# df = spark.read.csv("/path/to/file.csv", header=True, inferSchema=True)

# JSON
# df = spark.read.json("/path/to/file.json")

# Parquet (columnar, efficient)
# df = spark.read.parquet("/path/to/file.parquet")

# Delta (Databricks' preferred format)
# df = spark.read.format("delta").load("/path/to/delta/table")

# Load sample data for practice
flights_df = spark.read.format("csv") \
    .option("header", "true") \
    .option("inferSchema", "true") \
    .load("/databricks-datasets/flights/departuredelays.csv")

print(f"Flights data: {flights_df.count():,} rows")
display(flights_df.limit(5))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 3: Transformations (Lazy Operations)
# MAGIC
# MAGIC Transformations define what to do but don't execute until an action is called.

# COMMAND ----------

from pyspark.sql.functions import col, lit, when, upper, lower, concat, coalesce
from pyspark.sql.functions import year, month, dayofmonth, to_date, datediff, current_date

# SELECT: Choose columns
selected = products_df.select("name", "price")
selected = products_df.select(col("name"), col("price") * 1.1)  # With transformation

# FILTER/WHERE: Filter rows
electronics = products_df.filter(col("category") == "Electronics")
expensive = products_df.where(col("price") > 300)

# Multiple conditions
filtered = products_df.filter(
    (col("category") == "Electronics") &
    (col("price") > 200)
)

# COMMAND ----------

# Adding and modifying columns
enhanced_df = products_df \
    .withColumn("price_with_tax", col("price") * 1.08) \
    .withColumn("discounted_price", col("price") * 0.9) \
    .withColumn("name_upper", upper(col("name"))) \
    .withColumn("is_expensive", when(col("price") > 400, True).otherwise(False))

display(enhanced_df)

# COMMAND ----------

# Renaming and dropping columns
renamed = products_df.withColumnRenamed("name", "product_name")
dropped = products_df.drop("category")

# Multiple renames using alias
aliased = products_df.select(
    col("id").alias("product_id"),
    col("name").alias("product_name"),
    col("price").alias("unit_price"),
    col("category")
)
display(aliased)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 4: Actions (Trigger Computation)

# COMMAND ----------

# count() - Count rows
print(f"Total products: {products_df.count()}")

# collect() - Return all rows as Python list (be careful with large data!)
rows = products_df.filter(col("category") == "Furniture").collect()
for row in rows:
    print(f"  {row['name']}: ${row['price']}")

# first() / head() - Get first row(s)
first_product = products_df.first()
print(f"\nFirst product: {first_product}")

# take() - Get n rows as list
top_3 = products_df.take(3)
print(f"\nTop 3: {len(top_3)} rows")

# show() - Print rows to console
products_df.show(3)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 5: Aggregations

# COMMAND ----------

from pyspark.sql.functions import sum, avg, min, max, count, countDistinct
from pyspark.sql.functions import round as spark_round

# Basic aggregations
products_df.select(
    count("*").alias("total_products"),
    countDistinct("category").alias("unique_categories"),
    spark_round(avg("price"), 2).alias("avg_price"),
    min("price").alias("min_price"),
    max("price").alias("max_price"),
    sum("price").alias("total_value")
).show()

# COMMAND ----------

# Group by aggregations
category_stats = products_df.groupBy("category").agg(
    count("*").alias("product_count"),
    spark_round(avg("price"), 2).alias("avg_price"),
    spark_round(sum("price"), 2).alias("total_value")
)
display(category_stats)

# COMMAND ----------

# Multiple grouping levels
# Using flights data
flights_df.groupBy("origin", "destination").agg(
    count("*").alias("flight_count"),
    spark_round(avg("delay"), 2).alias("avg_delay")
).orderBy(col("flight_count").desc()).show(10)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 6: Joins

# COMMAND ----------

# Create customer data for joining
customers_data = [
    (1, "Alice Johnson", "alice@email.com"),
    (2, "Bob Smith", "bob@email.com"),
    (3, "Carol Davis", "carol@email.com"),
    (4, "Dan Wilson", "dan@email.com")
]
customers_df = spark.createDataFrame(customers_data, ["customer_id", "name", "email"])

display(customers_df)

# COMMAND ----------

# INNER JOIN - Only matching records
inner_joined = orders_df.join(
    customers_df,
    orders_df.customer_id == customers_df.customer_id,
    "inner"
).select(
    orders_df.order_id,
    customers_df.name.alias("customer_name"),
    orders_df.quantity,
    orders_df.unit_price
)
display(inner_joined)

# COMMAND ----------

# LEFT JOIN - All orders, even without matching customer
left_joined = orders_df.join(
    customers_df,
    orders_df.customer_id == customers_df.customer_id,
    "left"
)
display(left_joined)

# COMMAND ----------

# Multiple joins - Orders with customers AND products
full_order_details = orders_df \
    .join(customers_df, orders_df.customer_id == customers_df.customer_id, "left") \
    .join(products_df, orders_df.product_id == products_df.id, "left") \
    .select(
        orders_df.order_id,
        customers_df.name.alias("customer_name"),
        products_df.name.alias("product_name"),
        orders_df.quantity,
        orders_df.unit_price,
        (orders_df.quantity * orders_df.unit_price).alias("total_amount")
    )

display(full_order_details)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 7: Window Functions

# COMMAND ----------

from pyspark.sql.window import Window
from pyspark.sql.functions import row_number, rank, dense_rank, lag, lead
from pyspark.sql.functions import sum as spark_sum

# Define window specification
window_by_category = Window.partitionBy("category").orderBy(col("price").desc())

# Add ranking within each category
ranked_products = products_df.withColumn(
    "rank_in_category",
    row_number().over(window_by_category)
)
display(ranked_products)

# COMMAND ----------

# Running totals
window_running = Window.partitionBy("category").orderBy("price").rowsBetween(Window.unboundedPreceding, Window.currentRow)

running_totals = products_df.withColumn(
    "running_total",
    spark_sum("price").over(window_running)
)
display(running_totals)

# COMMAND ----------

# Lag/Lead - Access previous/next rows
window_ordered = Window.partitionBy("category").orderBy("price")

with_neighbors = products_df \
    .withColumn("prev_price", lag("price", 1).over(window_ordered)) \
    .withColumn("next_price", lead("price", 1).over(window_ordered)) \
    .withColumn("price_diff_from_prev", col("price") - col("prev_price"))

display(with_neighbors)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 8: User Defined Functions (UDFs)

# COMMAND ----------

from pyspark.sql.functions import udf
from pyspark.sql.types import StringType, DoubleType

# Python UDF
def price_category(price):
    if price > 500:
        return "Premium"
    elif price > 200:
        return "Mid-Range"
    else:
        return "Budget"

# Register UDF
price_category_udf = udf(price_category, StringType())

# Apply UDF
categorized = products_df.withColumn(
    "price_tier",
    price_category_udf(col("price"))
)
display(categorized)

# COMMAND ----------

# Pandas UDF (more efficient for large datasets)
import pandas as pd
from pyspark.sql.functions import pandas_udf

@pandas_udf(DoubleType())
def apply_discount(prices: pd.Series) -> pd.Series:
    return prices * 0.85  # 15% discount

discounted = products_df.withColumn(
    "discounted_price",
    apply_discount(col("price"))
)
display(discounted)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 9: SQL Integration

# COMMAND ----------

# Register DataFrames as temp views
products_df.createOrReplaceTempView("products")
orders_df.createOrReplaceTempView("orders")
customers_df.createOrReplaceTempView("customers")

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Full SQL support
# MAGIC SELECT
# MAGIC     c.name AS customer_name,
# MAGIC     p.name AS product_name,
# MAGIC     o.quantity,
# MAGIC     o.unit_price,
# MAGIC     (o.quantity * o.unit_price) AS total
# MAGIC FROM orders o
# MAGIC LEFT JOIN customers c ON o.customer_id = c.customer_id
# MAGIC LEFT JOIN products p ON o.product_id = p.id
# MAGIC ORDER BY total DESC

# COMMAND ----------

# Run SQL from Python and get DataFrame back
result_df = spark.sql("""
    SELECT
        category,
        COUNT(*) as count,
        ROUND(AVG(price), 2) as avg_price
    FROM products
    GROUP BY category
""")
display(result_df)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 10: Performance Tips
# MAGIC
# MAGIC 1. **Avoid collect() on large data** - Brings all data to driver
# MAGIC 2. **Use broadcast joins for small tables** - Reduces shuffle
# MAGIC 3. **Partition data appropriately** - Enables parallel processing
# MAGIC 4. **Cache intermediate results** - Avoid recomputation
# MAGIC 5. **Use Pandas UDFs over Python UDFs** - Vectorized, faster

# COMMAND ----------

from pyspark.sql.functions import broadcast

# Broadcast join (when one table is small)
# The small table is sent to all workers
result = orders_df.join(
    broadcast(customers_df),  # Small table broadcasted
    orders_df.customer_id == customers_df.customer_id
)

# COMMAND ----------

# Caching (for reused DataFrames)
products_df.cache()  # Cache in memory
products_df.count()  # Trigger caching

# Check if cached
print(f"Is cached: {products_df.is_cached}")

# Unpersist when done
products_df.unpersist()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exercises

# COMMAND ----------

# EXERCISE 1: Load the flights data and find:
# - Top 10 routes (origin-destination pairs) by number of flights
# - Average delay for each route
# Your code here:



# COMMAND ----------

# EXERCISE 2: Create a UDF that categorizes delays:
# - "On Time" if delay <= 0
# - "Minor Delay" if delay 1-30
# - "Major Delay" if delay > 30
# Apply it to the flights data
# Your code here:



# COMMAND ----------

# EXERCISE 3: Using window functions, find:
# - For each origin airport, rank destinations by average delay
# - Show the top 3 most-delayed destinations per origin
# Your code here:



# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC
# MAGIC You've learned:
# MAGIC - ✅ How Spark distributes computation
# MAGIC - ✅ Creating DataFrames from various sources
# MAGIC - ✅ Transformations (lazy) vs Actions (eager)
# MAGIC - ✅ Filtering, selecting, and modifying data
# MAGIC - ✅ Aggregations and grouping
# MAGIC - ✅ Joining multiple DataFrames
# MAGIC - ✅ Window functions for advanced analytics
# MAGIC - ✅ User Defined Functions (UDFs)
# MAGIC - ✅ SQL integration
# MAGIC - ✅ Basic performance optimization
# MAGIC
# MAGIC **Next:** Move to `03_delta_lake.py` to learn about Delta Lake!
