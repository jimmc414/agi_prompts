# Connecting Claude to Snowflake via MCP

This guide explains how to connect Claude (Desktop or Code) to your Snowflake account using the Model Context Protocol (MCP).

## What is MCP?

MCP (Model Context Protocol) is an open standard that allows AI assistants like Claude to securely connect to external data sources. With MCP, Claude can:

- Query your Snowflake data directly
- Generate SQL based on your schema
- Analyze results and provide insights
- Execute queries (with proper permissions)

## Prerequisites

- Snowflake account with appropriate permissions
- Claude Desktop or Claude Code CLI
- For Claude Code: Node.js installed

---

## Option 1: Native Snowflake Connector (Recommended)

As of late 2025, Snowflake provides native MCP support.

### Claude Desktop Setup

1. **Open Claude Desktop**
2. **Go to Settings** (gear icon)
3. **Click "Connectors"**
4. **Find "Snowflake"** in the list
5. **Click "Connect"**
6. **Authenticate** with your Snowflake credentials (OAuth)
7. **Select** the warehouses and databases to expose

### What You Can Do

Once connected, ask Claude:

```
"What tables are in my SALES database?"
"Show me the top 10 customers by revenue"
"Write a query to find orders from last month"
"Analyze the CUSTOMERS table and suggest data quality improvements"
```

---

## Option 2: Manual MCP Server Setup

For more control or custom configurations.

### Step 1: Install the Snowflake MCP Server

```bash
# Clone the official Snowflake MCP server
git clone https://github.com/Snowflake-Labs/mcp.git
cd mcp

# Install dependencies
npm install

# Or use pip for Python-based server
pip install mcp-snowflake-server
```

### Step 2: Configure Authentication

Create a configuration file `~/.snowflake/mcp_config.json`:

```json
{
  "account": "your-account.region",
  "user": "your_username",
  "authenticator": "externalbrowser",
  "warehouse": "LEARNING_WH",
  "database": "LEARNING_SANDBOX",
  "schema": "RAW",
  "role": "SYSADMIN"
}
```

**Authentication Options:**

| Method | Config | Use Case |
|--------|--------|----------|
| External Browser (SSO) | `"authenticator": "externalbrowser"` | Interactive use |
| Username/Password | `"password": "xxx"` | Automated scripts |
| Key Pair | `"private_key_path": "/path/to/key.p8"` | Service accounts |
| OAuth | `"authenticator": "oauth", "token": "xxx"` | Enterprise SSO |

### Step 3: Configure Claude Code

Add to your Claude Code settings (`~/.claude/settings.json`):

```json
{
  "mcpServers": {
    "snowflake": {
      "command": "npx",
      "args": ["-y", "@anthropic/mcp-server-snowflake"],
      "env": {
        "SNOWFLAKE_ACCOUNT": "your-account.region",
        "SNOWFLAKE_USER": "your_username",
        "SNOWFLAKE_WAREHOUSE": "LEARNING_WH",
        "SNOWFLAKE_DATABASE": "LEARNING_SANDBOX"
      }
    }
  }
}
```

Or use the CLI:

```bash
claude mcp add snowflake
```

### Step 4: Verify Connection

```bash
# List configured MCP servers
claude mcp list

# Test the connection
claude "List all tables in LEARNING_SANDBOX.RAW"
```

---

## Option 3: Claude Desktop with Custom MCP

### Step 1: Create OAuth App in Snowflake

```sql
-- Run as ACCOUNTADMIN
CREATE SECURITY INTEGRATION claude_mcp_oauth
    TYPE = OAUTH
    ENABLED = TRUE
    OAUTH_CLIENT = CUSTOM
    OAUTH_CLIENT_TYPE = 'CONFIDENTIAL'
    OAUTH_REDIRECT_URI = 'https://claude.ai/api/mcp/auth_callback'
    OAUTH_ISSUE_REFRESH_TOKENS = TRUE
    OAUTH_REFRESH_TOKEN_VALIDITY = 86400;

-- Get the client ID and secret
DESCRIBE SECURITY INTEGRATION claude_mcp_oauth;
```

### Step 2: Add Custom Connector in Claude Desktop

1. Go to **Settings > Connectors**
2. Click **"Add custom connector"**
3. Enter:
   - **Name**: Snowflake
   - **MCP Server URL**: Your Snowflake MCP endpoint
   - **Client ID**: From the OAuth integration
4. Click **"Add"**
5. Complete OAuth flow when prompted

---

## Available MCP Tools

Once connected, Claude has access to these Snowflake tools:

| Tool | Description |
|------|-------------|
| `list_databases` | List all databases |
| `list_schemas` | List schemas in a database |
| `list_tables` | List tables in a schema |
| `describe_table` | Get table schema and stats |
| `execute_query` | Run SELECT queries |
| `get_sample_data` | Preview table data |

---

## Security Best Practices

### 1. Use Read-Only Roles

Create a dedicated role for Claude:

```sql
-- Create a read-only role for Claude
CREATE ROLE CLAUDE_READER;

-- Grant read access to specific schemas
GRANT USAGE ON DATABASE LEARNING_SANDBOX TO ROLE CLAUDE_READER;
GRANT USAGE ON SCHEMA LEARNING_SANDBOX.RAW TO ROLE CLAUDE_READER;
GRANT SELECT ON ALL TABLES IN SCHEMA LEARNING_SANDBOX.RAW TO ROLE CLAUDE_READER;

-- Assign to user
GRANT ROLE CLAUDE_READER TO USER claude_service_account;
```

### 2. Limit Warehouse Size

```sql
-- Create a small, auto-suspending warehouse for Claude
CREATE WAREHOUSE CLAUDE_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    MAX_CLUSTER_COUNT = 1;

GRANT USAGE ON WAREHOUSE CLAUDE_WH TO ROLE CLAUDE_READER;
```

### 3. Use Query Tags for Auditing

```sql
-- Track Claude's queries
ALTER SESSION SET QUERY_TAG = 'claude_mcp';
```

### 4. Row-Level Security (Optional)

```sql
-- Mask sensitive columns
CREATE MASKING POLICY mask_email AS (val STRING)
RETURNS STRING ->
    CASE
        WHEN CURRENT_ROLE() = 'CLAUDE_READER' THEN '***@***.***'
        ELSE val
    END;

ALTER TABLE CUSTOMERS MODIFY COLUMN EMAIL
    SET MASKING POLICY mask_email;
```

---

## Troubleshooting

### Connection Fails

1. Check account identifier format: `account-name.region.cloud`
2. Verify network access (VPN, firewall)
3. Confirm user has `USAGE` on warehouse

### Authentication Errors

1. For SSO: Ensure browser can complete OAuth flow
2. For key pair: Check key file permissions (`chmod 600`)
3. For password: Check for special characters (may need escaping)

### Query Timeouts

1. Increase warehouse size
2. Add `LIMIT` to large queries
3. Check query history for blocking queries

### Permission Denied

1. Verify role grants: `SHOW GRANTS TO USER your_user`
2. Check object permissions: `SHOW GRANTS ON TABLE your_table`
3. Ensure role is active: `USE ROLE your_role`

---

## Example Conversations

Once connected, try these prompts:

```
"What's the schema of the CUSTOMERS table?"

"Write a query to find customers who haven't ordered in 90 days"

"Analyze the ORDERS table and tell me about data quality issues"

"Create a summary of monthly revenue by product category"

"What are the most common values in the STATUS column?"
```

---

## Resources

- [Snowflake MCP Server (GitHub)](https://github.com/Snowflake-Labs/mcp)
- [Snowflake Documentation](https://docs.snowflake.com/)
- [MCP Specification](https://modelcontextprotocol.io/)
- [Claude MCP Guide](https://docs.anthropic.com/claude/docs/model-context-protocol)
