# Connecting Claude to Databricks via MCP

This guide explains how to connect Claude (Desktop or Code) to your Databricks workspace using the Model Context Protocol (MCP).

## What You Can Do

With Claude connected to Databricks, you can:

- Query data in Unity Catalog tables
- Execute Unity Catalog functions
- Perform semantic search with Vector Search
- Use Genie for natural language to SQL
- Manage Databricks objects

---

## Prerequisites

- Databricks workspace (AWS, Azure, or GCP)
- Personal Access Token or OAuth configured
- Claude Desktop or Claude Code CLI

---

## Databricks MCP Servers

Databricks provides three MCP servers:

| Server | Purpose | Use Cases |
|--------|---------|-----------|
| **Unity Catalog Functions** | Execute catalog functions | Business logic, calculations, transformations |
| **Vector Search** | Semantic search | RAG applications, document search |
| **Genie** | Natural language to SQL | Ad-hoc analytics, data exploration |

---

## Option 1: Claude Desktop (OAuth)

### Step 1: Create OAuth App in Databricks

1. Go to your Databricks workspace
2. Navigate to **Settings > Developer > OAuth Applications**
3. Click **Add OAuth Application**
4. Configure:
   - **Name**: `Claude MCP`
   - **Redirect URLs**:
     - `https://claude.ai/api/mcp/auth_callback`
     - `https://claude.com/api/mcp/auth_callback`
   - **Scopes**: `all-apis` (or specific scopes)
5. Save and note the **Client ID**

### Step 2: Add Connector in Claude Desktop

1. Open **Claude Desktop**
2. Go to **Settings > Connectors**
3. Click **"Add custom connector"**
4. Enter:
   - **Name**: Databricks
   - **MCP Server URL**: `https://your-workspace.cloud.databricks.com/api/2.0/mcp`
   - **Client ID**: From Step 1
5. Click **"Add"**
6. Complete the OAuth flow

### Step 3: Verify Connection

Ask Claude:
```
"What catalogs are available in my Databricks workspace?"
"List tables in the learning_sandbox database"
```

---

## Option 2: Claude Code CLI

### Step 1: Get Your Credentials

1. **Workspace URL**: `https://your-workspace.cloud.databricks.com`
2. **Personal Access Token**:
   - Go to **User Settings > Developer > Access tokens**
   - Click **Generate new token**
   - Copy the token (it won't be shown again)
3. **HTTP Path** (for SQL Warehouse):
   - Go to **SQL > SQL Warehouses**
   - Click your warehouse
   - Copy the **HTTP Path** from Connection details

### Step 2: Configure Claude Code

#### Method A: Using CLI Command

```bash
# Add Databricks MCP server
claude mcp add --transport http databricks \
  "https://your-workspace.cloud.databricks.com/api/2.0/mcp/unity-catalog/functions"
```

#### Method B: Edit Settings File

Add to `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "databricks-functions": {
      "command": "npx",
      "args": ["-y", "@anthropic/mcp-server-databricks"],
      "env": {
        "DATABRICKS_HOST": "https://your-workspace.cloud.databricks.com",
        "DATABRICKS_TOKEN": "your-personal-access-token"
      }
    }
  }
}
```

#### Method C: Using Environment Variables

```bash
# Set environment variables
export DATABRICKS_HOST="https://your-workspace.cloud.databricks.com"
export DATABRICKS_TOKEN="your-personal-access-token"

# Add the MCP server
claude mcp add databricks
```

### Step 3: Verify Connection

```bash
# List MCP servers
claude mcp list

# Test with a query
claude "List all catalogs in my Databricks workspace"
```

---

## Configuring Multiple MCP Servers

To use all Databricks MCP capabilities:

```json
{
  "mcpServers": {
    "databricks-functions": {
      "url": "https://your-workspace.cloud.databricks.com/api/2.0/mcp/unity-catalog/functions",
      "transport": "http",
      "headers": {
        "Authorization": "Bearer ${DATABRICKS_TOKEN}"
      }
    },
    "databricks-vector-search": {
      "url": "https://your-workspace.cloud.databricks.com/api/2.0/mcp/vector-search",
      "transport": "http",
      "headers": {
        "Authorization": "Bearer ${DATABRICKS_TOKEN}"
      }
    },
    "databricks-genie": {
      "url": "https://your-workspace.cloud.databricks.com/api/2.0/mcp/genie",
      "transport": "http",
      "headers": {
        "Authorization": "Bearer ${DATABRICKS_TOKEN}"
      }
    }
  }
}
```

---

## Available Tools

### Unity Catalog Functions Server

| Tool | Description |
|------|-------------|
| `list_catalogs` | List available catalogs |
| `list_schemas` | List schemas in a catalog |
| `list_tables` | List tables in a schema |
| `describe_table` | Get table schema |
| `execute_function` | Run a Unity Catalog function |
| `query_table` | Query table data |

### Vector Search Server

| Tool | Description |
|------|-------------|
| `list_indexes` | List vector search indexes |
| `search` | Semantic search query |
| `get_index_schema` | Get index metadata |

### Genie Server

| Tool | Description |
|------|-------------|
| `ask` | Natural language query |
| `explain` | Explain a query result |
| `suggest` | Get query suggestions |

---

## Security Configuration

### Create a Service Principal (Recommended for Production)

```bash
# Using Databricks CLI
databricks service-principals create \
  --display-name "Claude MCP Service" \
  --application-id "claude-mcp-app"
```

### Limit Permissions

1. **Create a dedicated group** for Claude access
2. **Grant specific catalog/schema permissions**:

```sql
-- Grant read access to specific catalog
GRANT USE CATALOG ON CATALOG learning_catalog TO `claude-mcp-group`;
GRANT USE SCHEMA ON SCHEMA learning_catalog.production TO `claude-mcp-group`;
GRANT SELECT ON SCHEMA learning_catalog.production TO `claude-mcp-group`;

-- Deny access to sensitive data
DENY SELECT ON TABLE learning_catalog.production.pii_data TO `claude-mcp-group`;
```

### Row/Column Level Security

```sql
-- Create a row filter
CREATE FUNCTION row_filter_region(region STRING)
RETURNS BOOLEAN
RETURN region IN ('US', 'EU');

-- Apply to table
ALTER TABLE sales SET ROW FILTER row_filter_region ON (region);

-- Create column mask
CREATE FUNCTION mask_ssn(ssn STRING)
RETURNS STRING
RETURN CONCAT('***-**-', RIGHT(ssn, 4));

ALTER TABLE customers ALTER COLUMN ssn SET MASK mask_ssn;
```

---

## Example Workflows

### Data Exploration

```
You: "What tables contain customer data?"
Claude: [Uses list_tables to find relevant tables]

You: "Show me the schema of the customers table"
Claude: [Uses describe_table to get schema]

You: "Find customers who signed up last month"
Claude: [Generates and executes SQL query]
```

### RAG with Vector Search

```
You: "Search our documentation for information about API rate limits"
Claude: [Uses vector_search to find relevant documents]
Claude: [Summarizes findings with citations]
```

### Natural Language Analytics (Genie)

```
You: "What were our top selling products last quarter?"
Claude: [Uses Genie to translate to SQL]
Claude: [Executes query and presents results]
```

---

## Troubleshooting

### "Unauthorized" Error

1. Check token hasn't expired
2. Verify token has correct scopes
3. Confirm workspace URL is correct (no trailing slash)

### "Warehouse Not Found"

1. Verify warehouse is running
2. Check warehouse name/ID is correct
3. Ensure user has USAGE permission on warehouse

### "Catalog Not Found"

1. Check catalog exists: `SHOW CATALOGS`
2. Verify permissions: `SHOW GRANTS ON CATALOG your_catalog`
3. Ensure Unity Catalog is enabled

### Slow Queries

1. Check warehouse size (scale up if needed)
2. Review query plan with `EXPLAIN`
3. Add appropriate filters to reduce data scanned

### Connection Timeout

1. Check network connectivity to Databricks
2. Verify no firewall blocking outbound HTTPS
3. Try increasing timeout settings

---

## Advanced: Custom MCP Proxy

For complex setups, you can run a local proxy:

```python
# databricks_mcp_proxy.py
from flask import Flask, request, jsonify
from databricks import sql
import os

app = Flask(__name__)

@app.route('/mcp/query', methods=['POST'])
def query():
    data = request.json
    query_text = data.get('query')

    with sql.connect(
        server_hostname=os.getenv('DATABRICKS_HOST'),
        http_path=os.getenv('DATABRICKS_HTTP_PATH'),
        access_token=os.getenv('DATABRICKS_TOKEN')
    ) as conn:
        with conn.cursor() as cursor:
            cursor.execute(query_text)
            results = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]

    return jsonify({
        'columns': columns,
        'data': results
    })

if __name__ == '__main__':
    app.run(port=8080)
```

---

## Resources

- [Databricks MCP Documentation](https://docs.databricks.com/aws/en/generative-ai/mcp/connect-external-services)
- [Unity Catalog Documentation](https://docs.databricks.com/data-governance/unity-catalog/index.html)
- [Databricks Vector Search](https://docs.databricks.com/generative-ai/vector-search.html)
- [MCP Specification](https://modelcontextprotocol.io/)
- [Claude MCP Guide](https://docs.anthropic.com/claude/docs/model-context-protocol)
