# Exercise 01: Basic Queries

Master fundamental SQL operations in both Snowflake and Databricks.

## Learning Objectives

- Write SELECT statements with filtering and sorting
- Use aggregate functions (COUNT, SUM, AVG, MIN, MAX)
- Join multiple tables
- Group and summarize data

---

## Part 1: Setup

### Generate Sample Data

```bash
cd sandbox/data
python load_sample_data.py --output-dir ./sample_data
```

This creates:
- `customers.csv` - 1,000 customer records
- `products.csv` - 100 product records
- `orders.csv` - 5,000 order records
- `events.csv` - 10,000 event records

### Load into Snowflake

```sql
-- Create stage and load
CREATE STAGE learning_stage;
PUT file://sample_data/customers.csv @learning_stage;
PUT file://sample_data/products.csv @learning_stage;
PUT file://sample_data/orders.csv @learning_stage;

-- Create tables and copy
COPY INTO customers FROM @learning_stage/customers.csv
    FILE_FORMAT = (TYPE = CSV SKIP_HEADER = 1);
```

### Load into Databricks

```python
# In a Databricks notebook
customers_df = spark.read.csv("/FileStore/sample_data/customers.csv", header=True, inferSchema=True)
customers_df.write.saveAsTable("learning.customers")
```

---

## Part 2: Basic SELECT Exercises

### Exercise 1.1: Simple Filtering

**Task**: Find all customers in the "Enterprise" segment.

```sql
-- Your solution:

```

<details>
<summary>Solution</summary>

```sql
SELECT *
FROM customers
WHERE segment = 'Enterprise';
```
</details>

### Exercise 1.2: Multiple Conditions

**Task**: Find products in "Electronics" category priced over $100.

```sql
-- Your solution:

```

<details>
<summary>Solution</summary>

```sql
SELECT *
FROM products
WHERE category = 'Electronics'
  AND price > 100;
```
</details>

### Exercise 1.3: Sorting

**Task**: List the top 10 customers by lifetime value, highest first.

```sql
-- Your solution:

```

<details>
<summary>Solution</summary>

```sql
SELECT customer_id, first_name, last_name, lifetime_value
FROM customers
ORDER BY lifetime_value DESC
LIMIT 10;
```
</details>

### Exercise 1.4: Pattern Matching

**Task**: Find all customers whose email contains "gmail".

```sql
-- Your solution:

```

<details>
<summary>Solution</summary>

```sql
SELECT customer_id, first_name, last_name, email
FROM customers
WHERE email LIKE '%gmail%';
```
</details>

---

## Part 3: Aggregation Exercises

### Exercise 2.1: Basic Counts

**Task**: Count the number of customers in each segment.

```sql
-- Your solution:

```

<details>
<summary>Solution</summary>

```sql
SELECT segment, COUNT(*) as customer_count
FROM customers
GROUP BY segment
ORDER BY customer_count DESC;
```
</details>

### Exercise 2.2: Sum and Average

**Task**: For each product category, calculate total revenue and average order quantity.

```sql
-- Your solution:

```

<details>
<summary>Solution</summary>

```sql
SELECT
    p.category,
    SUM(o.total_amount) as total_revenue,
    ROUND(AVG(o.quantity), 2) as avg_quantity
FROM orders o
JOIN products p ON o.product_id = p.product_id
GROUP BY p.category
ORDER BY total_revenue DESC;
```
</details>

### Exercise 2.3: Filtering Groups (HAVING)

**Task**: Find product categories with more than $50,000 in total revenue.

```sql
-- Your solution:

```

<details>
<summary>Solution</summary>

```sql
SELECT
    p.category,
    SUM(o.total_amount) as total_revenue
FROM orders o
JOIN products p ON o.product_id = p.product_id
GROUP BY p.category
HAVING SUM(o.total_amount) > 50000
ORDER BY total_revenue DESC;
```
</details>

---

## Part 4: JOIN Exercises

### Exercise 3.1: Inner Join

**Task**: List all orders with customer names and product names.

```sql
-- Your solution:

```

<details>
<summary>Solution</summary>

```sql
SELECT
    o.order_id,
    c.first_name || ' ' || c.last_name as customer_name,
    p.name as product_name,
    o.quantity,
    o.total_amount,
    o.order_date
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
ORDER BY o.order_date DESC
LIMIT 20;
```
</details>

### Exercise 3.2: Left Join

**Task**: Find customers who have never placed an order.

```sql
-- Your solution:

```

<details>
<summary>Solution</summary>

```sql
SELECT c.customer_id, c.first_name, c.last_name, c.email
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
WHERE o.order_id IS NULL;
```
</details>

### Exercise 3.3: Self-Referential Analysis

**Task**: Find customers who have ordered the same product more than once.

```sql
-- Your solution:

```

<details>
<summary>Solution</summary>

```sql
SELECT
    c.customer_id,
    c.first_name,
    c.last_name,
    p.name as product_name,
    COUNT(*) as times_ordered
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
GROUP BY c.customer_id, c.first_name, c.last_name, p.name
HAVING COUNT(*) > 1
ORDER BY times_ordered DESC;
```
</details>

---

## Part 5: Challenge Exercises

### Challenge 1: Customer Segmentation

**Task**: Create a report showing:
- Customer segment
- Number of customers
- Total orders
- Total revenue
- Average order value

```sql
-- Your solution:

```

### Challenge 2: Product Performance

**Task**: Rank products by:
1. Total units sold
2. Total revenue
3. Number of unique customers

Show top 10 products with all three metrics.

```sql
-- Your solution:

```

### Challenge 3: Time-Based Analysis

**Task**: Show monthly order trends:
- Month
- Order count
- Revenue
- Average order value
- Month-over-month growth percentage

```sql
-- Your solution:

```

---

## Evaluation Criteria

| Level | Criteria |
|-------|----------|
| **Beginner** | Complete Parts 1-2 (basic SELECT and aggregation) |
| **Intermediate** | Complete Parts 1-4 (including JOINs) |
| **Advanced** | Complete all challenges with efficient queries |

---

## Tips

1. **Start simple**: Write the basic query first, then add complexity
2. **Test incrementally**: Run partial queries to verify results
3. **Use aliases**: Make queries readable with meaningful aliases
4. **Check your JOINs**: Verify row counts before and after JOINs
5. **Format your SQL**: Use consistent indentation and capitalization

---

## Next Steps

After completing this exercise:
1. Move to [Exercise 02: Data Pipelines](exercise_02_data_pipeline.md)
2. Try the same queries using Claude with MCP connection
3. Experiment with query optimization (indexes, partitioning)
