# Databricks notebook source
# MAGIC %md
# MAGIC # Databricks Learning Sandbox: 03 - Delta Lake
# MAGIC
# MAGIC Delta Lake is an open-source storage layer that brings reliability to data lakes.
# MAGIC
# MAGIC ## What You'll Learn
# MAGIC - What Delta Lake is and why it matters
# MAGIC - ACID transactions on data lakes
# MAGIC - Time Travel (query historical data)
# MAGIC - Schema enforcement and evolution
# MAGIC - Optimizations (OPTIMIZE, Z-ORDER, VACUUM)
# MAGIC - Change Data Capture with Delta

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 1: Why Delta Lake?
# MAGIC
# MAGIC **Traditional Data Lake Problems:**
# MAGIC - No ACID transactions (partial writes, corruption)
# MAGIC - No schema enforcement (bad data gets in)
# MAGIC - Difficult to handle updates/deletes
# MAGIC - Poor performance on large datasets
# MAGIC - No data versioning
# MAGIC
# MAGIC **Delta Lake Solutions:**
# MAGIC - ✅ ACID transactions
# MAGIC - ✅ Schema enforcement
# MAGIC - ✅ Full DML support (UPDATE, DELETE, MERGE)
# MAGIC - ✅ Optimized file layout
# MAGIC - ✅ Time Travel (data versioning)
# MAGIC
# MAGIC Delta is the **default format** in Databricks.

# COMMAND ----------

# Setup - create a database for our exercises
spark.sql("CREATE DATABASE IF NOT EXISTS delta_learning")
spark.sql("USE delta_learning")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 2: Creating Delta Tables

# COMMAND ----------

# Method 1: Create from DataFrame
data = [
    (1, "Alice", "Engineering", 95000, "2020-01-15"),
    (2, "Bob", "Marketing", 75000, "2019-06-01"),
    (3, "Carol", "Engineering", 110000, "2018-03-20"),
    (4, "David", "Sales", 85000, "2021-02-10"),
    (5, "Eve", "Marketing", 72000, "2022-08-05")
]

employees_df = spark.createDataFrame(
    data,
    ["emp_id", "name", "department", "salary", "hire_date"]
)

# Save as Delta table (this is a MANAGED table - Databricks manages the files)
employees_df.write.format("delta").mode("overwrite").saveAsTable("employees")

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Method 2: Create with SQL
# MAGIC CREATE TABLE IF NOT EXISTS products (
# MAGIC     product_id INT,
# MAGIC     name STRING,
# MAGIC     category STRING,
# MAGIC     price DECIMAL(10, 2),
# MAGIC     stock INT
# MAGIC )
# MAGIC USING DELTA;
# MAGIC
# MAGIC -- Insert some data
# MAGIC INSERT INTO products VALUES
# MAGIC     (1, 'Laptop', 'Electronics', 999.99, 50),
# MAGIC     (2, 'Desk Chair', 'Furniture', 299.99, 100),
# MAGIC     (3, 'Monitor', 'Electronics', 449.99, 75),
# MAGIC     (4, 'Keyboard', 'Electronics', 149.99, 200);

# COMMAND ----------

# MAGIC %sql
# MAGIC -- View table details
# MAGIC DESCRIBE EXTENDED employees

# COMMAND ----------

# MAGIC %sql
# MAGIC -- View Delta-specific information
# MAGIC DESCRIBE HISTORY employees

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 3: ACID Transactions - UPDATE, DELETE, MERGE

# COMMAND ----------

# MAGIC %sql
# MAGIC -- UPDATE: Give Engineering a 10% raise
# MAGIC UPDATE employees
# MAGIC SET salary = salary * 1.10
# MAGIC WHERE department = 'Engineering';
# MAGIC
# MAGIC -- View the changes
# MAGIC SELECT * FROM employees;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- DELETE: Remove an employee
# MAGIC DELETE FROM employees WHERE emp_id = 5;
# MAGIC
# MAGIC SELECT * FROM employees;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- MERGE (Upsert): Insert or update based on condition
# MAGIC -- This is extremely powerful for incremental data loading
# MAGIC
# MAGIC -- Create source data (new/updated records)
# MAGIC CREATE OR REPLACE TEMP VIEW employee_updates AS
# MAGIC SELECT * FROM VALUES
# MAGIC     (2, 'Bob', 'Marketing', 80000, '2019-06-01'),   -- Update: Bob gets raise
# MAGIC     (5, 'Eve', 'Marketing', 72000, '2022-08-05'),   -- Insert: Eve is back
# MAGIC     (6, 'Frank', 'Sales', 90000, '2023-01-10')      -- Insert: New employee
# MAGIC AS t(emp_id, name, department, salary, hire_date);

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Perform the MERGE
# MAGIC MERGE INTO employees AS target
# MAGIC USING employee_updates AS source
# MAGIC ON target.emp_id = source.emp_id
# MAGIC WHEN MATCHED THEN
# MAGIC     UPDATE SET
# MAGIC         target.name = source.name,
# MAGIC         target.department = source.department,
# MAGIC         target.salary = source.salary,
# MAGIC         target.hire_date = source.hire_date
# MAGIC WHEN NOT MATCHED THEN
# MAGIC     INSERT (emp_id, name, department, salary, hire_date)
# MAGIC     VALUES (source.emp_id, source.name, source.department, source.salary, source.hire_date);

# COMMAND ----------

# MAGIC %sql
# MAGIC -- See the results
# MAGIC SELECT * FROM employees ORDER BY emp_id;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 4: Time Travel

# COMMAND ----------

# MAGIC %sql
# MAGIC -- View table history
# MAGIC DESCRIBE HISTORY employees

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Query a specific version
# MAGIC SELECT * FROM employees VERSION AS OF 0  -- Original version

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Query as of a specific timestamp
# MAGIC -- Replace with an actual timestamp from your history
# MAGIC -- SELECT * FROM employees TIMESTAMP AS OF '2024-01-15T10:30:00'

# COMMAND ----------

# Compare current vs historical
from delta.tables import DeltaTable

# Get current data
current_df = spark.table("employees")

# Get historical data (version 0)
historical_df = spark.read.format("delta").option("versionAsOf", 0).table("employees")

print("Current data:")
current_df.show()

print("\nOriginal data (version 0):")
historical_df.show()

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Restore to a previous version
# MAGIC -- RESTORE employees TO VERSION AS OF 0;  -- Uncomment to restore

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 5: Schema Enforcement & Evolution

# COMMAND ----------

# Schema ENFORCEMENT: Delta rejects data that doesn't match schema
try:
    bad_data = [(7, "Grace", "HR", "not_a_number", "2023-05-01")]  # salary is string
    bad_df = spark.createDataFrame(bad_data, ["emp_id", "name", "department", "salary", "hire_date"])
    bad_df.write.format("delta").mode("append").saveAsTable("employees")
except Exception as e:
    print(f"Schema enforcement caught the error:\n{e}")

# COMMAND ----------

# Schema EVOLUTION: Add new columns when needed
from pyspark.sql.functions import lit

# Add a new column to the DataFrame
updated_df = spark.table("employees").withColumn("email", lit(None).cast("string"))

# Enable schema evolution and write
updated_df.write \
    .format("delta") \
    .mode("overwrite") \
    .option("mergeSchema", "true") \
    .saveAsTable("employees")

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Verify new column was added
# MAGIC DESCRIBE employees

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Add column with ALTER TABLE
# MAGIC ALTER TABLE employees ADD COLUMNS (phone STRING);
# MAGIC
# MAGIC DESCRIBE employees

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 6: Optimizations

# COMMAND ----------

# MAGIC %sql
# MAGIC -- OPTIMIZE: Compact small files into larger ones
# MAGIC -- This improves read performance
# MAGIC OPTIMIZE employees

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Z-ORDER: Co-locate related data for faster queries
# MAGIC -- Great for columns you frequently filter on
# MAGIC OPTIMIZE employees ZORDER BY (department)

# COMMAND ----------

# MAGIC %sql
# MAGIC -- VACUUM: Remove old files no longer needed
# MAGIC -- Frees up storage, but removes Time Travel ability for vacuumed versions
# MAGIC
# MAGIC -- Check what would be deleted (dry run)
# MAGIC -- VACUUM employees DRY RUN
# MAGIC
# MAGIC -- Actually delete files older than 7 days (default retention)
# MAGIC -- VACUUM employees

# COMMAND ----------

# MAGIC %sql
# MAGIC -- View table statistics
# MAGIC DESCRIBE DETAIL employees

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 7: Change Data Capture (CDC)

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Enable Change Data Feed on a table
# MAGIC ALTER TABLE employees SET TBLPROPERTIES (delta.enableChangeDataFeed = true)

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Make some changes to capture
# MAGIC UPDATE employees SET salary = salary * 1.05 WHERE department = 'Sales';
# MAGIC INSERT INTO employees VALUES (7, 'Grace', 'HR', 70000, '2023-05-01', NULL, NULL);

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Read the change data feed
# MAGIC SELECT *
# MAGIC FROM table_changes('employees', 1)  -- Starting from version 1
# MAGIC ORDER BY _commit_version, _change_type

# COMMAND ----------

# Read CDC programmatically
changes_df = spark.read.format("delta") \
    .option("readChangeFeed", "true") \
    .option("startingVersion", 1) \
    .table("employees")

display(changes_df)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 8: Delta Lake with Python API

# COMMAND ----------

from delta.tables import DeltaTable

# Get Delta table reference
delta_table = DeltaTable.forName(spark, "employees")

# Perform operations
print("Table path:", delta_table.detail().select("location").first()[0])

# COMMAND ----------

# Conditional update with Python API
delta_table.update(
    condition="department = 'Marketing'",
    set={"salary": "salary * 1.03"}
)

# COMMAND ----------

# Merge with Python API
from pyspark.sql.functions import current_timestamp

new_employees = spark.createDataFrame([
    (8, "Henry", "Engineering", 105000, "2023-07-15", None, None)
], ["emp_id", "name", "department", "salary", "hire_date", "email", "phone"])

delta_table.alias("target") \
    .merge(
        new_employees.alias("source"),
        "target.emp_id = source.emp_id"
    ) \
    .whenMatchedUpdateAll() \
    .whenNotMatchedInsertAll() \
    .execute()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 9: Best Practices
# MAGIC
# MAGIC | Practice | Why |
# MAGIC |----------|-----|
# MAGIC | Use Delta as default format | ACID, Time Travel, better performance |
# MAGIC | OPTIMIZE regularly | Prevents "small file problem" |
# MAGIC | Z-ORDER on filter columns | Faster queries |
# MAGIC | Set appropriate VACUUM retention | Balance storage vs Time Travel needs |
# MAGIC | Use MERGE for upserts | Atomic, efficient incremental loads |
# MAGIC | Enable Change Data Feed | Track changes for downstream systems |
# MAGIC | Partition large tables | Better parallelism (but don't over-partition) |

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exercises

# COMMAND ----------

# MAGIC %sql
# MAGIC -- EXERCISE 1: Create a Delta table called 'orders' with columns:
# MAGIC -- order_id (INT), customer_id (INT), amount (DECIMAL), order_date (DATE), status (STRING)
# MAGIC -- Insert 5 sample records
# MAGIC -- Your code here:

# COMMAND ----------

# MAGIC %sql
# MAGIC -- EXERCISE 2: Update all orders with status 'pending' to 'shipped'
# MAGIC -- Then use Time Travel to see what the data looked like before the update
# MAGIC -- Your code here:

# COMMAND ----------

# EXERCISE 3: Create a MERGE statement that:
# - Updates existing orders if amount changed
# - Inserts new orders if they don't exist
# Your code here:



# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC
# MAGIC You've learned:
# MAGIC - ✅ Why Delta Lake matters for reliable data lakes
# MAGIC - ✅ Creating and managing Delta tables
# MAGIC - ✅ ACID transactions (UPDATE, DELETE, MERGE)
# MAGIC - ✅ Time Travel for data versioning
# MAGIC - ✅ Schema enforcement and evolution
# MAGIC - ✅ Performance optimizations (OPTIMIZE, Z-ORDER, VACUUM)
# MAGIC - ✅ Change Data Capture for tracking changes
# MAGIC - ✅ Python API for Delta operations
# MAGIC
# MAGIC **Next:** Move to `04_sql_warehouses.py` to learn about SQL analytics!

# COMMAND ----------

# Cleanup (optional)
# spark.sql("DROP TABLE IF EXISTS employees")
# spark.sql("DROP TABLE IF EXISTS products")
# spark.sql("DROP DATABASE IF EXISTS delta_learning CASCADE")
