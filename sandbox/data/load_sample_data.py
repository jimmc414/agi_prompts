#!/usr/bin/env python3
"""
Sample Data Loading Script
Loads sample datasets into Snowflake and Databricks for learning exercises.
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime, timedelta
import random


def generate_sample_customers(n=1000):
    """Generate sample customer data."""
    first_names = ["James", "Mary", "John", "Patricia", "Robert", "Jennifer",
                   "Michael", "Linda", "William", "Elizabeth", "David", "Barbara",
                   "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia",
                  "Miller", "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez"]
    domains = ["gmail.com", "yahoo.com", "outlook.com", "company.com"]
    segments = ["Enterprise", "SMB", "Consumer", "Government"]

    customers = []
    for i in range(1, n + 1):
        first = random.choice(first_names)
        last = random.choice(last_names)
        customers.append({
            "customer_id": i,
            "first_name": first,
            "last_name": last,
            "email": f"{first.lower()}.{last.lower()}{i}@{random.choice(domains)}",
            "segment": random.choice(segments),
            "created_date": (datetime.now() - timedelta(days=random.randint(1, 1000))).strftime("%Y-%m-%d"),
            "lifetime_value": round(random.uniform(100, 50000), 2)
        })
    return customers


def generate_sample_products(n=100):
    """Generate sample product data."""
    categories = ["Electronics", "Clothing", "Home & Garden", "Sports", "Books", "Toys"]
    adjectives = ["Premium", "Basic", "Professional", "Compact", "Deluxe", "Essential"]
    nouns = ["Widget", "Gadget", "Device", "Tool", "Kit", "Set", "Pack"]

    products = []
    for i in range(1, n + 1):
        products.append({
            "product_id": i,
            "name": f"{random.choice(adjectives)} {random.choice(nouns)} {i}",
            "category": random.choice(categories),
            "price": round(random.uniform(9.99, 999.99), 2),
            "cost": round(random.uniform(5, 500), 2),
            "stock_quantity": random.randint(0, 1000),
            "is_active": random.random() > 0.1
        })
    return products


def generate_sample_orders(customers, products, n=5000):
    """Generate sample order data."""
    statuses = ["pending", "shipped", "delivered", "cancelled", "returned"]

    orders = []
    for i in range(1, n + 1):
        customer = random.choice(customers)
        product = random.choice(products)
        quantity = random.randint(1, 10)
        orders.append({
            "order_id": i,
            "customer_id": customer["customer_id"],
            "product_id": product["product_id"],
            "quantity": quantity,
            "unit_price": product["price"],
            "total_amount": round(product["price"] * quantity, 2),
            "order_date": (datetime.now() - timedelta(days=random.randint(1, 365))).strftime("%Y-%m-%d"),
            "status": random.choice(statuses)
        })
    return orders


def generate_sample_events(customers, n=10000):
    """Generate sample event/clickstream data."""
    event_types = ["page_view", "click", "add_to_cart", "purchase", "search", "signup"]
    pages = ["/home", "/products", "/cart", "/checkout", "/account", "/search"]

    events = []
    for i in range(1, n + 1):
        customer = random.choice(customers) if random.random() > 0.3 else None
        event_time = datetime.now() - timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )
        events.append({
            "event_id": i,
            "event_type": random.choice(event_types),
            "customer_id": customer["customer_id"] if customer else None,
            "page": random.choice(pages),
            "timestamp": event_time.isoformat(),
            "session_id": f"sess_{random.randint(1, 1000)}",
            "properties": json.dumps({
                "device": random.choice(["desktop", "mobile", "tablet"]),
                "browser": random.choice(["Chrome", "Firefox", "Safari", "Edge"]),
                "country": random.choice(["US", "UK", "CA", "DE", "FR"])
            })
        })
    return events


def save_to_csv(data, filename, output_dir):
    """Save data to CSV file."""
    import csv

    filepath = Path(output_dir) / filename
    filepath.parent.mkdir(parents=True, exist_ok=True)

    if not data:
        print(f"No data to save for {filename}")
        return

    with open(filepath, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)

    print(f"Saved {len(data)} records to {filepath}")


def save_to_json(data, filename, output_dir):
    """Save data to JSON file."""
    filepath = Path(output_dir) / filename
    filepath.parent.mkdir(parents=True, exist_ok=True)

    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"Saved {len(data)} records to {filepath}")


def load_to_snowflake(data, table_name, connection_params):
    """Load data to Snowflake table."""
    try:
        import snowflake.connector
        from snowflake.connector.pandas_tools import write_pandas
        import pandas as pd

        df = pd.DataFrame(data)

        conn = snowflake.connector.connect(
            user=connection_params['user'],
            password=connection_params['password'],
            account=connection_params['account'],
            warehouse=connection_params.get('warehouse', 'LEARNING_WH'),
            database=connection_params.get('database', 'LEARNING_SANDBOX'),
            schema=connection_params.get('schema', 'RAW')
        )

        # Create table and load data
        success, nchunks, nrows, _ = write_pandas(
            conn, df, table_name.upper(),
            auto_create_table=True,
            overwrite=True
        )

        print(f"Loaded {nrows} rows to Snowflake table {table_name}")
        conn.close()

    except ImportError:
        print("snowflake-connector-python not installed. Run: pip install snowflake-connector-python[pandas]")
    except Exception as e:
        print(f"Error loading to Snowflake: {e}")


def load_to_databricks(data, table_name, connection_params):
    """Load data to Databricks table."""
    try:
        from databricks import sql

        with sql.connect(
            server_hostname=connection_params['server_hostname'],
            http_path=connection_params['http_path'],
            access_token=connection_params['access_token']
        ) as conn:
            with conn.cursor() as cursor:
                # This is a simplified example - for production, use proper bulk loading
                print(f"Connected to Databricks. Table: {table_name}")
                # Actual implementation would create table and insert data

    except ImportError:
        print("databricks-sql-connector not installed. Run: pip install databricks-sql-connector")
    except Exception as e:
        print(f"Error loading to Databricks: {e}")


def main():
    parser = argparse.ArgumentParser(description="Generate and load sample data")
    parser.add_argument("--output-dir", default="./sample_data", help="Output directory for CSV/JSON files")
    parser.add_argument("--format", choices=["csv", "json", "both"], default="both", help="Output format")
    parser.add_argument("--snowflake", action="store_true", help="Load to Snowflake")
    parser.add_argument("--databricks", action="store_true", help="Load to Databricks")
    parser.add_argument("--customers", type=int, default=1000, help="Number of customers")
    parser.add_argument("--products", type=int, default=100, help="Number of products")
    parser.add_argument("--orders", type=int, default=5000, help="Number of orders")
    parser.add_argument("--events", type=int, default=10000, help="Number of events")

    args = parser.parse_args()

    print("=" * 60)
    print("Sample Data Generator")
    print("=" * 60)

    # Generate data
    print("\nGenerating sample data...")
    customers = generate_sample_customers(args.customers)
    products = generate_sample_products(args.products)
    orders = generate_sample_orders(customers, products, args.orders)
    events = generate_sample_events(customers, args.events)

    print(f"  Customers: {len(customers)}")
    print(f"  Products: {len(products)}")
    print(f"  Orders: {len(orders)}")
    print(f"  Events: {len(events)}")

    # Save to files
    if args.format in ["csv", "both"]:
        print("\nSaving to CSV files...")
        save_to_csv(customers, "customers.csv", args.output_dir)
        save_to_csv(products, "products.csv", args.output_dir)
        save_to_csv(orders, "orders.csv", args.output_dir)
        save_to_csv(events, "events.csv", args.output_dir)

    if args.format in ["json", "both"]:
        print("\nSaving to JSON files...")
        save_to_json(customers, "customers.json", args.output_dir)
        save_to_json(products, "products.json", args.output_dir)
        save_to_json(orders, "orders.json", args.output_dir)
        save_to_json(events, "events.json", args.output_dir)

    # Load to cloud platforms
    if args.snowflake:
        print("\nLoading to Snowflake...")
        # Get connection params from environment or config
        sf_params = {
            "user": os.getenv("SNOWFLAKE_USER"),
            "password": os.getenv("SNOWFLAKE_PASSWORD"),
            "account": os.getenv("SNOWFLAKE_ACCOUNT"),
            "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "LEARNING_WH"),
            "database": os.getenv("SNOWFLAKE_DATABASE", "LEARNING_SANDBOX"),
            "schema": os.getenv("SNOWFLAKE_SCHEMA", "RAW")
        }

        if all([sf_params["user"], sf_params["password"], sf_params["account"]]):
            load_to_snowflake(customers, "customers", sf_params)
            load_to_snowflake(products, "products", sf_params)
            load_to_snowflake(orders, "orders", sf_params)
            load_to_snowflake(events, "events", sf_params)
        else:
            print("Snowflake credentials not found. Set environment variables:")
            print("  SNOWFLAKE_USER, SNOWFLAKE_PASSWORD, SNOWFLAKE_ACCOUNT")

    if args.databricks:
        print("\nLoading to Databricks...")
        db_params = {
            "server_hostname": os.getenv("DATABRICKS_HOST"),
            "http_path": os.getenv("DATABRICKS_HTTP_PATH"),
            "access_token": os.getenv("DATABRICKS_TOKEN")
        }

        if all(db_params.values()):
            load_to_databricks(customers, "customers", db_params)
            load_to_databricks(products, "products", db_params)
            load_to_databricks(orders, "orders", db_params)
            load_to_databricks(events, "events", db_params)
        else:
            print("Databricks credentials not found. Set environment variables:")
            print("  DATABRICKS_HOST, DATABRICKS_HTTP_PATH, DATABRICKS_TOKEN")

    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)


if __name__ == "__main__":
    main()
