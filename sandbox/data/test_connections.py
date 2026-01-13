#!/usr/bin/env python3
"""
Test connections to Snowflake and Databricks.
Verifies that credentials and connectivity are working.
"""

import os
import sys
import argparse


def test_snowflake_connection():
    """Test Snowflake connectivity."""
    print("\n" + "=" * 50)
    print("Testing Snowflake Connection")
    print("=" * 50)

    try:
        import snowflake.connector
    except ImportError:
        print("ERROR: snowflake-connector-python not installed")
        print("Run: pip install snowflake-connector-python")
        return False

    # Get credentials from environment
    user = os.getenv("SNOWFLAKE_USER")
    password = os.getenv("SNOWFLAKE_PASSWORD")
    account = os.getenv("SNOWFLAKE_ACCOUNT")

    if not all([user, password, account]):
        print("ERROR: Missing Snowflake credentials")
        print("Set environment variables:")
        print("  export SNOWFLAKE_USER='your_username'")
        print("  export SNOWFLAKE_PASSWORD='your_password'")
        print("  export SNOWFLAKE_ACCOUNT='your_account'  # e.g., abc12345.us-east-1")
        return False

    try:
        print(f"Connecting to account: {account}")
        print(f"User: {user}")

        conn = snowflake.connector.connect(
            user=user,
            password=password,
            account=account
        )

        cursor = conn.cursor()

        # Test basic query
        cursor.execute("SELECT CURRENT_VERSION()")
        version = cursor.fetchone()[0]
        print(f"SUCCESS: Connected to Snowflake version {version}")

        # Show account info
        cursor.execute("SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_ACCOUNT()")
        user_info = cursor.fetchone()
        print(f"  User: {user_info[0]}")
        print(f"  Role: {user_info[1]}")
        print(f"  Account: {user_info[2]}")

        # List warehouses
        cursor.execute("SHOW WAREHOUSES")
        warehouses = cursor.fetchall()
        print(f"  Available warehouses: {len(warehouses)}")
        for wh in warehouses[:3]:
            print(f"    - {wh[0]}")

        cursor.close()
        conn.close()
        return True

    except Exception as e:
        print(f"ERROR: Failed to connect to Snowflake")
        print(f"  {e}")
        return False


def test_databricks_connection():
    """Test Databricks connectivity."""
    print("\n" + "=" * 50)
    print("Testing Databricks Connection")
    print("=" * 50)

    try:
        from databricks import sql
    except ImportError:
        print("ERROR: databricks-sql-connector not installed")
        print("Run: pip install databricks-sql-connector")
        return False

    # Get credentials from environment
    host = os.getenv("DATABRICKS_HOST")
    http_path = os.getenv("DATABRICKS_HTTP_PATH")
    token = os.getenv("DATABRICKS_TOKEN")

    if not all([host, http_path, token]):
        print("ERROR: Missing Databricks credentials")
        print("Set environment variables:")
        print("  export DATABRICKS_HOST='your-workspace.cloud.databricks.com'")
        print("  export DATABRICKS_HTTP_PATH='/sql/1.0/warehouses/your-warehouse-id'")
        print("  export DATABRICKS_TOKEN='your-personal-access-token'")
        print("\nTo get these values:")
        print("1. Go to your Databricks workspace")
        print("2. SQL > SQL Warehouses > Your Warehouse > Connection details")
        print("3. For token: User Settings > Developer > Access tokens")
        return False

    try:
        print(f"Connecting to: {host}")
        print(f"HTTP Path: {http_path}")

        with sql.connect(
            server_hostname=host,
            http_path=http_path,
            access_token=token
        ) as conn:
            with conn.cursor() as cursor:
                # Test basic query
                cursor.execute("SELECT current_version()")
                version = cursor.fetchone()[0]
                print(f"SUCCESS: Connected to Databricks (Spark {version})")

                # Show catalogs
                cursor.execute("SHOW CATALOGS")
                catalogs = cursor.fetchall()
                print(f"  Available catalogs: {len(catalogs)}")
                for cat in catalogs[:5]:
                    print(f"    - {cat[0]}")

        return True

    except Exception as e:
        print(f"ERROR: Failed to connect to Databricks")
        print(f"  {e}")
        return False


def test_presidio():
    """Test Presidio installation."""
    print("\n" + "=" * 50)
    print("Testing Presidio Installation")
    print("=" * 50)

    try:
        from presidio_analyzer import AnalyzerEngine
        from presidio_anonymizer import AnonymizerEngine

        # Test analyzer
        analyzer = AnalyzerEngine()
        results = analyzer.analyze(
            text="John Smith's phone is 555-123-4567 and email is john@example.com",
            language="en"
        )

        print("SUCCESS: Presidio is installed and working")
        print(f"  Detected {len(results)} PII entities in test text:")
        for result in results:
            print(f"    - {result.entity_type}: score {result.score:.2f}")

        # Test anonymizer
        anonymizer = AnonymizerEngine()
        anonymized = anonymizer.anonymize(
            text="John Smith's phone is 555-123-4567",
            analyzer_results=analyzer.analyze(
                text="John Smith's phone is 555-123-4567",
                language="en"
            )
        )
        print(f"  Anonymized text: {anonymized.text}")

        return True

    except ImportError as e:
        print("ERROR: Presidio not installed")
        print("Run: pip install presidio-analyzer presidio-anonymizer")
        print("Also need: python -m spacy download en_core_web_lg")
        return False
    except Exception as e:
        print(f"ERROR: Presidio test failed")
        print(f"  {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Test platform connections")
    parser.add_argument("--snowflake", action="store_true", help="Test Snowflake connection")
    parser.add_argument("--databricks", action="store_true", help="Test Databricks connection")
    parser.add_argument("--presidio", action="store_true", help="Test Presidio installation")
    parser.add_argument("--all", action="store_true", help="Test all connections")

    args = parser.parse_args()

    # If no specific flags, test all
    if not any([args.snowflake, args.databricks, args.presidio, args.all]):
        args.all = True

    results = {}

    if args.all or args.snowflake:
        results['Snowflake'] = test_snowflake_connection()

    if args.all or args.databricks:
        results['Databricks'] = test_databricks_connection()

    if args.all or args.presidio:
        results['Presidio'] = test_presidio()

    # Summary
    print("\n" + "=" * 50)
    print("Connection Test Summary")
    print("=" * 50)

    all_passed = True
    for name, passed in results.items():
        status = "PASS" if passed else "FAIL"
        symbol = "✓" if passed else "✗"
        print(f"  {symbol} {name}: {status}")
        if not passed:
            all_passed = False

    print()
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
