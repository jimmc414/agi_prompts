# Data Platform Learning Sandbox

A hands-on learning environment for Databricks and Snowflake, designed to build professional experience.

## Learning Path

```
Week 1-2: Foundations
├── Snowflake basics (SQL, warehouses, data loading)
├── Databricks basics (notebooks, Spark, Delta Lake)
└── Loading and querying sample data

Week 3-4: Intermediate
├── Data transformations and ETL patterns
├── Performance optimization
└── Security and governance basics

Week 5-6: Advanced + AI Integration
├── Snowflake Cortex AI features
├── Databricks ML workflows
└── Claude MCP integration for AI-powered analytics
```

## Directory Structure

```
sandbox/
├── snowflake/
│   ├── 01_getting_started.sql      # Account setup, warehouses, basics
│   ├── 02_data_loading.sql         # Loading data into Snowflake
│   ├── 03_querying.sql             # SQL patterns and best practices
│   ├── 04_advanced_features.sql    # Time travel, cloning, streams
│   └── 05_cortex_ai.sql            # AI/ML features
├── databricks/
│   ├── 01_getting_started.py       # Workspace navigation, notebooks
│   ├── 02_spark_basics.py          # DataFrames, transformations
│   ├── 03_delta_lake.py            # ACID transactions, time travel
│   ├── 04_sql_warehouses.py        # SQL analytics
│   └── 05_mlflow_basics.py         # ML experiment tracking
├── data/
│   ├── load_sample_data.py         # Scripts to load practice data
│   └── sample_datasets.md          # Available datasets guide
├── presidio/
│   ├── redact_csv.py               # Batch redact CSV files
│   └── redact_json.py              # Batch redact JSON files
├── mcp_setup/
│   ├── snowflake_mcp.md            # Connect Claude to Snowflake
│   └── databricks_mcp.md           # Connect Claude to Databricks
└── exercises/
    ├── exercise_01_basic_queries.md
    ├── exercise_02_data_pipeline.md
    └── exercise_03_ai_analytics.md
```

## Quick Start

### 1. Verify Your Accounts

```bash
# Test Snowflake connection
python sandbox/data/test_connections.py --snowflake

# Test Databricks connection
python sandbox/data/test_connections.py --databricks
```

### 2. Load Sample Data

```bash
# This loads the practice datasets into both platforms
python sandbox/data/load_sample_data.py
```

### 3. Start Learning

- **Snowflake**: Open `snowflake/01_getting_started.sql` in Snowflake's web UI
- **Databricks**: Import `databricks/01_getting_started.py` as a notebook

## Key Concepts to Master

### Snowflake

| Concept | What It Is | Why It Matters |
|---------|------------|----------------|
| Virtual Warehouses | Compute clusters for queries | Pay only when running queries |
| Databases/Schemas | Logical organization | Multi-tenant data isolation |
| Stages | Landing zones for files | Load data from S3, Azure, GCS |
| Time Travel | Query historical data | Recover from mistakes, audit changes |
| Zero-Copy Cloning | Instant data copies | Dev/test environments without storage cost |
| Cortex AI | Built-in ML functions | LLMs, embeddings, sentiment without MLOps |

### Databricks

| Concept | What It Is | Why It Matters |
|---------|------------|----------------|
| Workspaces | Collaborative environments | Notebooks, repos, jobs in one place |
| Clusters | Spark compute resources | Autoscaling, spot instances |
| Delta Lake | ACID storage layer | Reliable data lakes with transactions |
| Unity Catalog | Governance layer | Fine-grained access control |
| MLflow | ML lifecycle management | Track experiments, deploy models |
| SQL Warehouses | Serverless SQL compute | BI tool connectivity |

## Professional Skills Checklist

### Beginner
- [ ] Create and manage virtual warehouses (Snowflake)
- [ ] Create and manage clusters (Databricks)
- [ ] Load CSV/JSON data into tables
- [ ] Write basic SELECT, JOIN, GROUP BY queries
- [ ] Understand storage vs compute separation

### Intermediate
- [ ] Design efficient table schemas (clustering, partitioning)
- [ ] Build incremental data pipelines
- [ ] Use window functions for analytics
- [ ] Implement role-based access control
- [ ] Monitor query performance and costs

### Advanced
- [ ] Implement Change Data Capture (CDC)
- [ ] Use Snowflake Streams and Tasks for automation
- [ ] Build ML pipelines with MLflow
- [ ] Optimize for cost (warehouse sizing, caching)
- [ ] Connect Claude via MCP for AI-powered queries

## Resources

- [Snowflake Documentation](https://docs.snowflake.com/)
- [Databricks Documentation](https://docs.databricks.com/)
- [Snowflake Free Trial](https://signup.snowflake.com/)
- [Databricks Community Edition](https://community.cloud.databricks.com/)
