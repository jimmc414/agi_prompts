# Databricks notebook source
# MAGIC %md
# MAGIC # Databricks Learning Sandbox: 04 - SQL Warehouses
# MAGIC
# MAGIC SQL Warehouses provide serverless SQL compute optimized for BI and analytics.
# MAGIC
# MAGIC ## What You'll Learn
# MAGIC - SQL Warehouse vs Clusters
# MAGIC - Creating and managing SQL Warehouses
# MAGIC - Connecting BI tools
# MAGIC - Query optimization
# MAGIC - Dashboards and visualizations

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 1: SQL Warehouses vs Clusters
# MAGIC
# MAGIC | Feature | All-Purpose Cluster | SQL Warehouse |
# MAGIC |---------|--------------------:|---------------:|
# MAGIC | **Best For** | Notebooks, ML, ETL | SQL queries, BI |
# MAGIC | **Languages** | Python, Scala, R, SQL | SQL only |
# MAGIC | **Startup** | 5-10 minutes | ~10 seconds (serverless) |
# MAGIC | **Scaling** | Manual or autoscale | Automatic |
# MAGIC | **Cost** | DBUs + VM cost | DBUs only (serverless) |
# MAGIC | **BI Tools** | Limited | Native connectors |
# MAGIC
# MAGIC **When to use SQL Warehouses:**
# MAGIC - Connecting Tableau, Power BI, Looker
# MAGIC - Ad-hoc SQL queries
# MAGIC - Dashboards and reports
# MAGIC - SQL-based analytics

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 2: Creating a SQL Warehouse
# MAGIC
# MAGIC ### Via UI:
# MAGIC 1. Go to **SQL** in the left sidebar
# MAGIC 2. Click **SQL Warehouses**
# MAGIC 3. Click **Create SQL Warehouse**
# MAGIC 4. Configure:
# MAGIC    - Name: `learning_warehouse`
# MAGIC    - Size: `2X-Small` (for learning)
# MAGIC    - Auto stop: `10 minutes`
# MAGIC    - Type: `Serverless` (if available)
# MAGIC
# MAGIC ### Via SQL:
# MAGIC ```sql
# MAGIC -- Note: SQL Warehouse creation via SQL requires admin privileges
# MAGIC -- Usually done through UI or REST API
# MAGIC ```

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 3: SQL Warehouse Features
# MAGIC
# MAGIC ### Query Editor
# MAGIC The SQL Editor provides:
# MAGIC - Syntax highlighting
# MAGIC - Auto-complete
# MAGIC - Query history
# MAGIC - Result caching
# MAGIC - Export options
# MAGIC
# MAGIC ### Query Profile
# MAGIC Analyze query performance:
# MAGIC - Execution plan
# MAGIC - Time spent in each stage
# MAGIC - Data scanned
# MAGIC - Rows processed

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Let's create some data to work with
# MAGIC USE delta_learning;
# MAGIC
# MAGIC -- Create a sales table
# MAGIC CREATE OR REPLACE TABLE sales (
# MAGIC     sale_id INT,
# MAGIC     sale_date DATE,
# MAGIC     product_id INT,
# MAGIC     customer_id INT,
# MAGIC     quantity INT,
# MAGIC     unit_price DECIMAL(10, 2),
# MAGIC     region STRING
# MAGIC );
# MAGIC
# MAGIC -- Generate sample data
# MAGIC INSERT INTO sales
# MAGIC SELECT
# MAGIC     ROW_NUMBER() OVER (ORDER BY rand()) AS sale_id,
# MAGIC     DATE_ADD('2023-01-01', CAST(rand() * 365 AS INT)) AS sale_date,
# MAGIC     CAST(rand() * 100 AS INT) + 1 AS product_id,
# MAGIC     CAST(rand() * 1000 AS INT) + 1 AS customer_id,
# MAGIC     CAST(rand() * 10 AS INT) + 1 AS quantity,
# MAGIC     ROUND(rand() * 500 + 10, 2) AS unit_price,
# MAGIC     CASE CAST(rand() * 4 AS INT)
# MAGIC         WHEN 0 THEN 'North'
# MAGIC         WHEN 1 THEN 'South'
# MAGIC         WHEN 2 THEN 'East'
# MAGIC         ELSE 'West'
# MAGIC     END AS region
# MAGIC FROM range(10000);

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Sample query for SQL Warehouse
# MAGIC SELECT
# MAGIC     region,
# MAGIC     DATE_TRUNC('month', sale_date) AS month,
# MAGIC     COUNT(*) AS num_sales,
# MAGIC     SUM(quantity) AS total_quantity,
# MAGIC     ROUND(SUM(quantity * unit_price), 2) AS total_revenue,
# MAGIC     ROUND(AVG(quantity * unit_price), 2) AS avg_sale_value
# MAGIC FROM sales
# MAGIC GROUP BY region, DATE_TRUNC('month', sale_date)
# MAGIC ORDER BY region, month

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 4: Query Optimization
# MAGIC
# MAGIC ### Best Practices for Fast Queries

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 1. Use predicates to filter early
# MAGIC -- GOOD: Filter in WHERE clause
# MAGIC SELECT * FROM sales WHERE sale_date >= '2023-06-01';
# MAGIC
# MAGIC -- BAD: Filter after scanning all data
# MAGIC -- SELECT * FROM (SELECT * FROM sales) WHERE sale_date >= '2023-06-01';

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 2. Select only needed columns
# MAGIC -- GOOD
# MAGIC SELECT sale_id, sale_date, quantity * unit_price AS amount FROM sales;
# MAGIC
# MAGIC -- BAD
# MAGIC -- SELECT * FROM sales;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 3. Use EXPLAIN to understand query plan
# MAGIC EXPLAIN SELECT
# MAGIC     region,
# MAGIC     SUM(quantity * unit_price) AS revenue
# MAGIC FROM sales
# MAGIC WHERE sale_date >= '2023-06-01'
# MAGIC GROUP BY region

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 4. Optimize with Z-ORDER for common filter columns
# MAGIC OPTIMIZE sales ZORDER BY (region, sale_date)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 5: Connecting BI Tools
# MAGIC
# MAGIC ### Connection Methods
# MAGIC
# MAGIC 1. **Native Connectors**: Tableau, Power BI, Looker have built-in Databricks connectors
# MAGIC 2. **JDBC/ODBC**: For other tools
# MAGIC 3. **Partner Connect**: One-click setup for supported partners
# MAGIC
# MAGIC ### Getting Connection Details
# MAGIC
# MAGIC 1. Go to **SQL Warehouses**
# MAGIC 2. Click on your warehouse
# MAGIC 3. Click **Connection details**
# MAGIC 4. Copy:
# MAGIC    - Server hostname
# MAGIC    - Port (443)
# MAGIC    - HTTP Path
# MAGIC    - Personal Access Token (for auth)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Example: Power BI Connection
# MAGIC
# MAGIC ```
# MAGIC 1. In Power BI Desktop, click "Get Data"
# MAGIC 2. Search for "Azure Databricks"
# MAGIC 3. Enter:
# MAGIC    - Server Hostname: <your-workspace>.cloud.databricks.com
# MAGIC    - HTTP Path: /sql/1.0/warehouses/<warehouse-id>
# MAGIC 4. Choose "Personal Access Token" authentication
# MAGIC 5. Enter your token
# MAGIC 6. Select tables to import
# MAGIC ```

# COMMAND ----------

# MAGIC %md
# MAGIC ### Example: Tableau Connection
# MAGIC
# MAGIC ```
# MAGIC 1. In Tableau, click "Connect to a Server"
# MAGIC 2. Select "Databricks"
# MAGIC 3. Enter:
# MAGIC    - Server: <your-workspace>.cloud.databricks.com
# MAGIC    - HTTP Path: /sql/1.0/warehouses/<warehouse-id>
# MAGIC    - Authentication: Personal Access Token
# MAGIC 4. Sign in and select your catalog/schema
# MAGIC ```

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 6: Dashboards
# MAGIC
# MAGIC Databricks includes built-in dashboarding capabilities.
# MAGIC
# MAGIC ### Creating a Dashboard:
# MAGIC 1. Go to **SQL** > **Dashboards**
# MAGIC 2. Click **Create Dashboard**
# MAGIC 3. Add visualizations:
# MAGIC    - Click **Add** > **Visualization**
# MAGIC    - Write your query
# MAGIC    - Choose chart type
# MAGIC    - Configure axes, colors, etc.
# MAGIC
# MAGIC ### Supported Visualizations:
# MAGIC - Line, Bar, Area charts
# MAGIC - Pie, Donut charts
# MAGIC - Scatter plots
# MAGIC - Tables
# MAGIC - Maps
# MAGIC - Counters, Gauges

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Example queries for dashboard visualizations
# MAGIC
# MAGIC -- Revenue by Region (Pie Chart)
# MAGIC SELECT
# MAGIC     region,
# MAGIC     ROUND(SUM(quantity * unit_price), 2) AS revenue
# MAGIC FROM sales
# MAGIC GROUP BY region

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Monthly Revenue Trend (Line Chart)
# MAGIC SELECT
# MAGIC     DATE_TRUNC('month', sale_date) AS month,
# MAGIC     ROUND(SUM(quantity * unit_price), 2) AS revenue
# MAGIC FROM sales
# MAGIC GROUP BY DATE_TRUNC('month', sale_date)
# MAGIC ORDER BY month

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Top Products by Revenue (Bar Chart)
# MAGIC SELECT
# MAGIC     product_id,
# MAGIC     ROUND(SUM(quantity * unit_price), 2) AS revenue
# MAGIC FROM sales
# MAGIC GROUP BY product_id
# MAGIC ORDER BY revenue DESC
# MAGIC LIMIT 10

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 7: Alerts
# MAGIC
# MAGIC Set up alerts to monitor your data:
# MAGIC
# MAGIC 1. Create a query that returns a single value
# MAGIC 2. Go to **SQL** > **Alerts**
# MAGIC 3. Click **Create Alert**
# MAGIC 4. Configure:
# MAGIC    - Query to monitor
# MAGIC    - Condition (>, <, =, etc.)
# MAGIC    - Threshold value
# MAGIC    - Notification channel (email, Slack, etc.)
# MAGIC    - Check frequency

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Example alert query: Daily revenue below threshold
# MAGIC SELECT ROUND(SUM(quantity * unit_price), 2) AS daily_revenue
# MAGIC FROM sales
# MAGIC WHERE sale_date = CURRENT_DATE()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 8: Query Scheduling
# MAGIC
# MAGIC Schedule queries to run automatically:
# MAGIC
# MAGIC 1. Save your query
# MAGIC 2. Click **Schedule** button
# MAGIC 3. Configure:
# MAGIC    - Frequency (every N minutes/hours/days)
# MAGIC    - SQL Warehouse to use
# MAGIC    - Notification on failure

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exercises

# COMMAND ----------

# MAGIC %sql
# MAGIC -- EXERCISE 1: Write a query that shows:
# MAGIC -- - Top 5 customers by total spending
# MAGIC -- - Include customer_id, total_orders, total_revenue
# MAGIC -- Your code here:

# COMMAND ----------

# MAGIC %sql
# MAGIC -- EXERCISE 2: Create a query for a time-series visualization showing:
# MAGIC -- - Weekly revenue trend
# MAGIC -- - Broken down by region (for multi-line chart)
# MAGIC -- Your code here:

# COMMAND ----------

# MAGIC %sql
# MAGIC -- EXERCISE 3: Write an alert query that returns:
# MAGIC -- - TRUE if yesterday's revenue was below $10,000
# MAGIC -- - FALSE otherwise
# MAGIC -- Your code here:

# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC
# MAGIC You've learned:
# MAGIC - ✅ When to use SQL Warehouses vs Clusters
# MAGIC - ✅ Creating and configuring SQL Warehouses
# MAGIC - ✅ Query optimization techniques
# MAGIC - ✅ Connecting BI tools (Power BI, Tableau)
# MAGIC - ✅ Creating dashboards and visualizations
# MAGIC - ✅ Setting up alerts and scheduled queries
# MAGIC
# MAGIC **Next:** Move to `05_mlflow_basics.py` to learn about ML workflows!
