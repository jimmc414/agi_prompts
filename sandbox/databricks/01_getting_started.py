# Databricks notebook source
# MAGIC %md
# MAGIC # Databricks Learning Sandbox: 01 - Getting Started
# MAGIC
# MAGIC Welcome to Databricks! This notebook will help you understand the platform basics.
# MAGIC
# MAGIC ## What You'll Learn
# MAGIC - Navigating the Databricks workspace
# MAGIC - Understanding clusters and compute
# MAGIC - Running your first Spark code
# MAGIC - Using magic commands
# MAGIC
# MAGIC ---

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 1: Understanding the Workspace
# MAGIC
# MAGIC Databricks organizes everything into a **Workspace**:
# MAGIC
# MAGIC | Component | Description |
# MAGIC |-----------|-------------|
# MAGIC | **Workspace** | File browser for notebooks, folders, repos |
# MAGIC | **Repos** | Git integration for version control |
# MAGIC | **Data** | Browse databases, tables, and volumes |
# MAGIC | **Compute** | Manage clusters and SQL warehouses |
# MAGIC | **Workflows** | Schedule and orchestrate jobs |
# MAGIC | **Catalog** | Unity Catalog for data governance |

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 2: Clusters (Compute)
# MAGIC
# MAGIC Clusters are the compute resources that run your code.
# MAGIC
# MAGIC **Key Concepts:**
# MAGIC - **Driver**: Coordinates the work
# MAGIC - **Workers**: Execute the tasks in parallel
# MAGIC - **DBU**: Databricks Unit (billing metric)
# MAGIC
# MAGIC **Cluster Types:**
# MAGIC - **All-Purpose**: Interactive development (this notebook)
# MAGIC - **Job Clusters**: Ephemeral, created for scheduled jobs
# MAGIC - **SQL Warehouses**: Optimized for SQL analytics

# COMMAND ----------

# Check your current cluster configuration
print("Cluster Configuration:")
print(f"  Spark Version: {spark.version}")
print(f"  Spark Master: {spark.sparkContext.master}")
print(f"  Default Parallelism: {spark.sparkContext.defaultParallelism}")

# List all configuration settings (first 10)
configs = spark.sparkContext.getConf().getAll()
print("\nSample Spark Configurations:")
for key, value in configs[:10]:
    print(f"  {key}: {value}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 3: Magic Commands
# MAGIC
# MAGIC Databricks notebooks support multiple languages via magic commands:
# MAGIC
# MAGIC | Magic | Purpose |
# MAGIC |-------|---------|
# MAGIC | `%python` | Python code (default in Python notebooks) |
# MAGIC | `%sql` | SQL queries |
# MAGIC | `%scala` | Scala code |
# MAGIC | `%r` | R code |
# MAGIC | `%md` | Markdown documentation |
# MAGIC | `%sh` | Shell commands |
# MAGIC | `%fs` | Databricks filesystem commands |
# MAGIC | `%run` | Run another notebook |

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Run SQL directly in a Python notebook
# MAGIC SELECT 'Hello from SQL!' AS message, current_timestamp() AS timestamp

# COMMAND ----------

# MAGIC %sh
# MAGIC # Run shell commands
# MAGIC echo "Current directory:"
# MAGIC pwd
# MAGIC echo ""
# MAGIC echo "Python version:"
# MAGIC python --version

# COMMAND ----------

# MAGIC %fs
# MAGIC # List files in DBFS (Databricks File System)
# MAGIC ls /databricks-datasets/

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 4: Your First Spark Code
# MAGIC
# MAGIC Spark is the distributed computing engine that powers Databricks.
# MAGIC The main abstraction is the **DataFrame** (like a table in SQL).

# COMMAND ----------

# Create a simple DataFrame from Python data
data = [
    ("Alice", 28, "Engineering"),
    ("Bob", 35, "Marketing"),
    ("Carol", 42, "Engineering"),
    ("David", 31, "Sales"),
    ("Eve", 26, "Marketing")
]

columns = ["name", "age", "department"]

# Create DataFrame
df = spark.createDataFrame(data, columns)

# Display it (Databricks' rich display)
display(df)

# COMMAND ----------

# Basic DataFrame operations
print("Schema:")
df.printSchema()

print(f"\nRow count: {df.count()}")

print("\nFirst 3 rows:")
df.show(3)

# COMMAND ----------

# SQL-like operations on DataFrames
from pyspark.sql.functions import col, avg, count

# Filter
engineers = df.filter(col("department") == "Engineering")
display(engineers)

# COMMAND ----------

# Aggregation
dept_stats = df.groupBy("department").agg(
    count("*").alias("employee_count"),
    avg("age").alias("avg_age")
)
display(dept_stats)

# COMMAND ----------

# Register as a temp view to use SQL
df.createOrReplaceTempView("employees")

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Now query with SQL
# MAGIC SELECT
# MAGIC     department,
# MAGIC     COUNT(*) as count,
# MAGIC     ROUND(AVG(age), 1) as avg_age
# MAGIC FROM employees
# MAGIC GROUP BY department
# MAGIC ORDER BY count DESC

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 5: Working with Sample Datasets
# MAGIC
# MAGIC Databricks provides many sample datasets in `/databricks-datasets/`

# COMMAND ----------

# List available sample datasets
display(dbutils.fs.ls("/databricks-datasets/"))

# COMMAND ----------

# Load a real dataset - NYC Taxi trips (small sample)
taxi_df = spark.read.format("csv") \
    .option("header", "true") \
    .option("inferSchema", "true") \
    .load("/databricks-datasets/nyctaxi/tripdata/yellow/yellow_tripdata_2019-01.csv.gz")

# Show schema
print("NYC Taxi Data Schema:")
taxi_df.printSchema()

# COMMAND ----------

# Preview the data
display(taxi_df.limit(10))

# COMMAND ----------

# Quick analysis
print(f"Total trips: {taxi_df.count():,}")

# Average fare by payment type
fare_analysis = taxi_df.groupBy("payment_type").agg(
    count("*").alias("trip_count"),
    avg("total_amount").alias("avg_total")
)
display(fare_analysis)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 6: Saving Your Work
# MAGIC
# MAGIC Databricks supports multiple storage locations:
# MAGIC
# MAGIC | Location | Description |
# MAGIC |----------|-------------|
# MAGIC | **DBFS** | Databricks File System (cloud storage abstraction) |
# MAGIC | **Unity Catalog** | Governed tables and volumes |
# MAGIC | **External** | Direct cloud storage (S3, ADLS, GCS) |

# COMMAND ----------

# Save DataFrame as a Delta table (recommended format)
# This creates a managed table in your default catalog

# First, let's create a database for our learning exercises
spark.sql("CREATE DATABASE IF NOT EXISTS learning_sandbox")
spark.sql("USE learning_sandbox")

# COMMAND ----------

# Save our employee data as a Delta table
df.write.mode("overwrite").saveAsTable("employees")

# Verify it was saved
spark.sql("SHOW TABLES").show()

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Query the saved table
# MAGIC SELECT * FROM learning_sandbox.employees

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 7: Utilities (dbutils)
# MAGIC
# MAGIC `dbutils` provides helpful utilities for working in Databricks.

# COMMAND ----------

# File system utilities
print("Available dbutils modules:")
print("  dbutils.fs - File system operations")
print("  dbutils.secrets - Access secrets")
print("  dbutils.widgets - Create notebook parameters")
print("  dbutils.notebook - Run other notebooks")

# COMMAND ----------

# Example: List files
files = dbutils.fs.ls("/databricks-datasets/airlines/")
for f in files[:5]:
    print(f"  {f.name} - {f.size:,} bytes")

# COMMAND ----------

# Example: Create widgets for notebook parameters
dbutils.widgets.text("greeting", "Hello", "Enter a greeting")
dbutils.widgets.dropdown("environment", "dev", ["dev", "staging", "prod"], "Select environment")

# Access widget values
greeting = dbutils.widgets.get("greeting")
env = dbutils.widgets.get("environment")
print(f"{greeting} from {env}!")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exercises
# MAGIC
# MAGIC Complete these exercises to practice what you've learned:

# COMMAND ----------

# EXERCISE 1: Create a DataFrame with 5 products (id, name, price, category)
# Then display it and show the schema
# Your code here:



# COMMAND ----------

# EXERCISE 2: Load the airlines dataset and find:
# - Total number of rows
# - Number of unique carriers
# Hint: /databricks-datasets/airlines/part-00000
# Your code here:



# COMMAND ----------

# EXERCISE 3: Using SQL magic, query the employees table
# Find the department with the highest average age
# Your code here:



# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC
# MAGIC You've learned:
# MAGIC - ✅ How to navigate the Databricks workspace
# MAGIC - ✅ What clusters are and how they work
# MAGIC - ✅ Using magic commands for multi-language support
# MAGIC - ✅ Basic Spark DataFrame operations
# MAGIC - ✅ Loading sample datasets
# MAGIC - ✅ Saving data as Delta tables
# MAGIC - ✅ Using dbutils for file operations
# MAGIC
# MAGIC **Next:** Move to `02_spark_basics.py` to dive deeper into Spark!

# COMMAND ----------

# Cleanup widgets (optional)
# dbutils.widgets.removeAll()
