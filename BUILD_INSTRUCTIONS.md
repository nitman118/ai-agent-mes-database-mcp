# MES Database MCP Server - Build Instructions

## Project Overview
Build a Manufacturing Execution System (MES) database with an MCP (Model Context Protocol) server that allows AI agents to query manufacturing data. The database will contain realistic manufacturing operations data and be inspectable using standard SQLite tools.

**KEY CONCEPT**: AI agents will interact with the database ONLY through MCP tools. The MCP server acts as an intelligent interface that:
1. Explains the database schema to agents (so they understand what's available)
2. Provides specialized query tools for common manufacturing questions
3. Allows custom SQL queries for complex analysis
4. Returns results in structured JSON format

---

## How AI Agents Will Use This System

### Flow Example:
```
AI Agent: "Show me workorders for ASML"

Step 1: Agent calls get_schema() to understand database structure
        → Learns about workorders table, columns, relationships

Step 2: Agent calls query_workorders(customer="ASML") 
        → Gets filtered workorder data

Step 3: Agent presents results to user in natural language
```

### Alternative Flow:
```
AI Agent: "Calculate average cycle time for CNC mills"

Step 1: Agent calls get_schema() to understand tables
        → Learns about operations table, machine relationship

Step 2: Agent constructs SQL query
        → SELECT AVG(cycle_time_minutes) FROM operations 
          JOIN machines ON operations.machine_id = machines.machine_id
          WHERE machines.machine_type = 'CNC_MILL'

Step 3: Agent calls execute_custom_query(sql_query=...)
        → Gets aggregated results

Step 4: Agent interprets and explains results
```

---

## Architecture
- **Database**: SQLite (file-based, easily inspectable with DB Browser for SQLite, DBeaver, or command-line)
- **MCP Server**: Python-based server following MCP protocol
- **Schema**: Manufacturing-focused with workorders, operations, machines, tools, quality, and events
- **Introspection**: Built-in schema documentation and query capabilities

---

## File Structure to Create

```
mes-database-mcp/
├── mes_database.db          (generated SQLite database)
├── server.py                (MCP server implementation)
├── db_init.py              (Database initialization and schema creation)
├── requirements.txt         (Python dependencies)
├── README.md               (Usage documentation)
├── test_queries.py         (Test script for validation)
└── schema_docs.json        (Auto-generated schema documentation)
```

---

## Step 1: Create requirements.txt

```txt
mcp>=0.9.0
pydantic>=2.0.0
python-dateutil>=2.8.0
```

Note: sqlite3 is built into Python

---

## Step 2: Create db_init.py

This script creates the MES database schema and populates it with realistic sample data.

### Database Schema Requirements:

#### 1. **machines** table
```sql
CREATE TABLE machines (
    machine_id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_name TEXT NOT NULL,
    machine_type TEXT NOT NULL,  -- 'CNC_MILL', 'CNC_LATHE', 'GRINDING', 'INSPECTION'
    work_center TEXT,
    status TEXT NOT NULL,  -- 'OPERATIONAL', 'MAINTENANCE', 'IDLE', 'DOWN'
    max_spindle_speed_rpm INTEGER,
    max_feed_rate_mm_min INTEGER,
    installation_date TEXT,
    last_maintenance_date TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

#### 2. **tools** table
```sql
CREATE TABLE tools (
    tool_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tool_number TEXT UNIQUE NOT NULL,
    tool_type TEXT NOT NULL,  -- 'END_MILL', 'DRILL', 'BORING_BAR', 'TURNING_INSERT'
    diameter_mm REAL,
    length_mm REAL,
    material TEXT,  -- 'CARBIDE', 'HSS', 'CERAMIC'
    coating TEXT,  -- 'TiN', 'TiAlN', 'DLC', 'UNCOATED'
    max_speed_rpm INTEGER,
    manufacturer TEXT,
    cost_eur REAL,
    current_life_percentage INTEGER,  -- 0-100
    status TEXT NOT NULL,  -- 'AVAILABLE', 'IN_USE', 'WORN', 'BROKEN'
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

#### 3. **workorders** table
```sql
CREATE TABLE workorders (
    workorder_id INTEGER PRIMARY KEY AUTOINCREMENT,
    workorder_number TEXT UNIQUE NOT NULL,
    part_number TEXT NOT NULL,
    part_name TEXT,
    customer TEXT,
    quantity_ordered INTEGER NOT NULL,
    quantity_completed INTEGER DEFAULT 0,
    quantity_scrapped INTEGER DEFAULT 0,
    priority INTEGER,  -- 1-5, where 1 is highest
    status TEXT NOT NULL,  -- 'RELEASED', 'IN_PROGRESS', 'COMPLETED', 'ON_HOLD', 'CANCELLED'
    planned_start_date TEXT,
    planned_end_date TEXT,
    actual_start_date TEXT,
    actual_end_date TEXT,
    material_type TEXT,  -- 'ALUMINUM_7075', 'STEEL_316L', 'TITANIUM_TI6AL4V', etc.
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

#### 4. **operations** table
```sql
CREATE TABLE operations (
    operation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    workorder_id INTEGER NOT NULL,
    operation_sequence INTEGER NOT NULL,
    operation_name TEXT NOT NULL,
    machine_id INTEGER,
    tool_id INTEGER,
    setup_time_minutes REAL,
    cycle_time_minutes REAL,
    planned_quantity INTEGER,
    completed_quantity INTEGER DEFAULT 0,
    status TEXT NOT NULL,  -- 'PENDING', 'SETUP', 'RUNNING', 'COMPLETED', 'PAUSED'
    operator_id TEXT,
    spindle_speed_rpm INTEGER,
    feed_rate_mm_min INTEGER,
    depth_of_cut_mm REAL,
    started_at TEXT,
    completed_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workorder_id) REFERENCES workorders(workorder_id),
    FOREIGN KEY (machine_id) REFERENCES machines(machine_id),
    FOREIGN KEY (tool_id) REFERENCES tools(tool_id)
);
```

#### 5. **quality_checks** table
```sql
CREATE TABLE quality_checks (
    check_id INTEGER PRIMARY KEY AUTOINCREMENT,
    workorder_id INTEGER NOT NULL,
    operation_id INTEGER,
    check_type TEXT NOT NULL,  -- 'DIMENSIONAL', 'VISUAL', 'CMM', 'SURFACE_FINISH'
    dimension_name TEXT,
    nominal_value REAL,
    measured_value REAL,
    tolerance_plus REAL,
    tolerance_minus REAL,
    result TEXT NOT NULL,  -- 'PASS', 'FAIL', 'CONDITIONAL'
    inspector_id TEXT,
    checked_at TEXT,
    notes TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workorder_id) REFERENCES workorders(workorder_id),
    FOREIGN KEY (operation_id) REFERENCES operations(operation_id)
);
```

#### 6. **production_events** table
```sql
CREATE TABLE production_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    workorder_id INTEGER,
    operation_id INTEGER,
    machine_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,  -- 'START', 'STOP', 'PAUSE', 'TOOL_CHANGE', 'ALARM', 'MAINTENANCE', 'QUALITY_HOLD'
    event_timestamp TEXT NOT NULL,
    duration_minutes REAL,
    reason_code TEXT,
    description TEXT,
    operator_id TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workorder_id) REFERENCES workorders(workorder_id),
    FOREIGN KEY (operation_id) REFERENCES operations(operation_id),
    FOREIGN KEY (machine_id) REFERENCES machines(machine_id)
);
```

#### 7. **materials** table
```sql
CREATE TABLE materials (
    material_id INTEGER PRIMARY KEY AUTOINCREMENT,
    material_code TEXT UNIQUE NOT NULL,
    material_name TEXT NOT NULL,
    material_type TEXT,
    supplier TEXT,
    unit_cost_eur REAL,
    stock_quantity REAL,
    minimum_stock REAL,
    location TEXT,
    last_received_date TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

### Indexes to Create:
```sql
CREATE INDEX idx_operations_workorder ON operations(workorder_id);
CREATE INDEX idx_operations_machine ON operations(machine_id);
CREATE INDEX idx_operations_status ON operations(status);
CREATE INDEX idx_quality_workorder ON quality_checks(workorder_id);
CREATE INDEX idx_quality_result ON quality_checks(result);
CREATE INDEX idx_events_machine ON production_events(machine_id);
CREATE INDEX idx_events_timestamp ON production_events(event_timestamp);
CREATE INDEX idx_workorders_status ON workorders(status);
CREATE INDEX idx_workorders_customer ON workorders(customer);
```

### Sample Data Requirements:
- At least 20 machines (mix of CNC mills, lathes, grinders)
- At least 50 tools (various types)
- At least 30 workorders (different statuses)
- At least 100 operations
- At least 80 quality checks
- At least 150 production events
- At least 25 materials

Use realistic manufacturing data:
- Part numbers like "AER-2024-001", "SMC-1234-05"
- Customers like "Airbus", "ASML", "Thales", "Philips", "Safran", "GKN Aerospace"
- Operators with IDs like "OP001", "OP002"
- Realistic spindle speeds (500-8000 RPM)
- Realistic feed rates (50-1500 mm/min)

### Implementation:
```python
import sqlite3
from datetime import datetime, timedelta
import random
import json

def create_database():
    """Create MES database with schema and sample data"""
    # Implementation here
    # 1. Create connection with foreign keys enabled
    # 2. Create all tables with proper schema
    # 3. Insert sample data
    # 4. Create indexes for performance
    # 5. Generate schema_docs.json
    
def generate_schema_docs(conn):
    """Generate JSON documentation of the schema for AI agents"""
    # Query SQLite schema tables (sqlite_master)
    # Extract table names, columns, types, constraints
    # Identify foreign key relationships
    # Create structured documentation
    # Save to schema_docs.json
```

---

## Step 3: Create server.py

MCP Server implementation with the following tools:

### CRITICAL: Schema Introspection Tool (Tool #1)

This is the MOST IMPORTANT tool - it allows AI agents to understand the database structure.

#### 1. **get_schema**
- **Parameters**: None
- **Returns**: Complete database schema with:
  - Table names and descriptions
  - Column names, types, and constraints
  - Primary keys and foreign keys
  - Relationships between tables
  - Example queries for each table
  - Data statistics (row counts)
  
**Implementation Requirements:**
```python
def get_schema():
    """
    Query SQLite system tables to extract complete schema.
    Return structured JSON that AI agents can parse.
    """
    schema = {
        "database": "MES Manufacturing Database",
        "version": "1.0",
        "description": "Manufacturing Execution System for aerospace and semiconductor manufacturing",
        "tables": [],
        "relationships": [],
        "sample_queries": []
    }
    
    # For each table:
    # 1. Get columns from PRAGMA table_info(table_name)
    # 2. Get foreign keys from PRAGMA foreign_key_list(table_name)
    # 3. Get indexes from PRAGMA index_list(table_name)
    # 4. Get row count
    # 5. Add example queries
    
    return json.dumps(schema, indent=2)
```

**Example Return Structure:**
```json
{
  "database": "MES Manufacturing Database",
  "version": "1.0",
  "tables": [
    {
      "name": "workorders",
      "description": "Manufacturing workorders tracking parts through production",
      "row_count": 32,
      "columns": [
        {
          "name": "workorder_id",
          "type": "INTEGER",
          "primary_key": true,
          "nullable": false,
          "description": "Unique identifier for workorder"
        },
        {
          "name": "workorder_number",
          "type": "TEXT",
          "unique": true,
          "nullable": false,
          "description": "Human-readable workorder number"
        },
        {
          "name": "customer",
          "type": "TEXT",
          "nullable": true,
          "description": "Customer name (e.g., Airbus, ASML)"
        }
      ],
      "foreign_keys": [],
      "indexes": ["idx_workorders_status", "idx_workorders_customer"],
      "sample_queries": [
        "SELECT * FROM workorders WHERE status = 'IN_PROGRESS'",
        "SELECT customer, COUNT(*) FROM workorders GROUP BY customer"
      ]
    },
    {
      "name": "operations",
      "description": "Individual manufacturing operations within workorders",
      "row_count": 127,
      "columns": [...],
      "foreign_keys": [
        {
          "column": "workorder_id",
          "references_table": "workorders",
          "references_column": "workorder_id"
        },
        {
          "column": "machine_id",
          "references_table": "machines",
          "references_column": "machine_id"
        }
      ]
    }
  ],
  "relationships": [
    {
      "from_table": "operations",
      "to_table": "workorders",
      "type": "many-to-one",
      "description": "Each operation belongs to one workorder"
    }
  ]
}
```

### Specialized Query Tools (Tools #2-6)

These provide convenient access to common queries:

#### 2. **query_workorders**
- **Parameters**: 
  - `status` (optional): Filter by status
  - `customer` (optional): Filter by customer name
  - `priority` (optional): Filter by priority (1-5)
  - `limit` (default: 50): Max results
- **Returns**: Workorder details with summary statistics
- **Purpose**: Query workorders with filters

#### 3. **query_operations**
- **Parameters**: 
  - `workorder_id` (optional): Filter by workorder
  - `machine_id` (optional): Filter by machine
  - `status` (optional): Filter by status
  - `limit` (default: 50)
- **Returns**: Operation details with timing and progress
- **Purpose**: Query operations with filters

#### 4. **query_quality_checks**
- **Parameters**: 
  - `workorder_id` (optional)
  - `result` (optional): 'PASS', 'FAIL', 'CONDITIONAL'
  - `check_type` (optional)
  - `limit` (default: 50)
- **Returns**: Quality check results
- **Purpose**: Query quality data

#### 5. **query_machine_status**
- **Parameters**: 
  - `machine_id` (optional)
  - `work_center` (optional)
- **Returns**: Current machine status, utilization, and recent events
- **Purpose**: Get machine health and status

#### 6. **query_production_events**
- **Parameters**: 
  - `event_type` (optional)
  - `machine_id` (optional)
  - `start_date` (optional)
  - `end_date` (optional)
  - `limit` (default: 100)
- **Returns**: Production events with timestamps
- **Purpose**: Query event log

### Flexible Query Tool (Tool #7)

#### 7. **execute_custom_query**
- **Parameters**: 
  - `sql_query` (string): SQL SELECT query
- **Returns**: Query results as JSON
- **Purpose**: Allow custom SQL queries (read-only)
- **Safety**: 
  - Validate query starts with SELECT
  - Block DROP, DELETE, UPDATE, INSERT, ALTER
  - Use read-only connection mode
  - Limit results to 1000 rows
  - Add timeout (5 seconds)

**Implementation:**
```python
def execute_custom_query(sql_query: str):
    """
    Execute a custom SQL query (read-only).
    
    Security checks:
    1. Must start with SELECT
    2. No write operations allowed
    3. Result limit enforced
    4. Query timeout
    """
    # Validate query
    query_upper = sql_query.strip().upper()
    forbidden = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'TRUNCATE']
    
    if not query_upper.startswith('SELECT'):
        return {"error": "Only SELECT queries are allowed"}
    
    for keyword in forbidden:
        if keyword in query_upper:
            return {"error": f"Forbidden keyword: {keyword}"}
    
    # Execute with timeout and limit
    try:
        conn = sqlite3.connect(DB_PATH, timeout=5.0, uri=True)
        conn.execute("PRAGMA query_only = ON")  # Read-only mode
        
        cursor = conn.execute(sql_query)
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchmany(1000)  # Limit results
        
        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "query": sql_query
        }
    except Exception as e:
        return {"error": str(e)}
```

### Analytics Tools (Tools #8-10)

#### 8. **get_kpi_summary**
- **Parameters**: 
  - `date_from` (optional)
  - `date_to` (optional)
- **Returns**: Manufacturing KPIs:
  - OEE (Overall Equipment Effectiveness)
  - Quality rate (pass/fail ratio)
  - Throughput (parts per day)
  - Cycle time variance
  - Machine utilization
- **Purpose**: Calculate key performance indicators

#### 9. **get_tool_usage**
- **Parameters**: 
  - `tool_id` (optional)
  - `limit` (default: 20)
- **Returns**: Tool usage statistics and life remaining
- **Purpose**: Monitor tooling

#### 10. **get_material_inventory**
- **Parameters**: 
  - `low_stock_only` (boolean, default: false)
- **Returns**: Material inventory levels with reorder flags
- **Purpose**: Material planning

### Server Structure:
```python
#!/usr/bin/env python3
import asyncio
import sqlite3
import json
import os
from datetime import datetime
from typing import Any
from mcp.server import Server
from mcp.types import Tool, TextContent

# Initialize MCP server
server = Server("mes-database")

# Database path
DB_PATH = os.path.join(os.path.dirname(__file__), "mes_database.db")

@server.list_tools()
async def list_tools() -> list[Tool]:
    """
    List all available MCP tools.
    AI agents call this first to discover capabilities.
    """
    return [
        Tool(
            name="get_schema",
            description="Get complete database schema including tables, columns, relationships, and sample queries. Call this FIRST to understand the database structure.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="query_workorders",
            description="Query manufacturing workorders with optional filters",
            inputSchema={
                "type": "object",
                "properties": {
                    "status": {"type": "string", "description": "Filter by status"},
                    "customer": {"type": "string", "description": "Filter by customer"},
                    "priority": {"type": "integer", "description": "Filter by priority (1-5)"},
                    "limit": {"type": "integer", "default": 50}
                }
            }
        ),
        # ... define all 10 tools
    ]

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """
    Route tool calls to appropriate handlers.
    Returns results as JSON-formatted text.
    """
    try:
        if name == "get_schema":
            result = get_schema()
        elif name == "query_workorders":
            result = query_workorders(**arguments)
        elif name == "execute_custom_query":
            result = execute_custom_query(**arguments)
        # ... handle all tools
        
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}, indent=2))]

async def main():
    """Run the MCP server"""
    from mcp.server.stdio import stdio_server
    
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())
```

---

## Step 4: Create test_queries.py

Test script that validates the entire system:

```python
#!/usr/bin/env python3
"""
Test suite for MES Database MCP Server
Validates database integrity and MCP tool functionality
"""

import sqlite3
import json
import os

DB_PATH = "mes_database.db"

def test_database_structure():
    """Verify all tables and indexes exist"""
    print("=" * 60)
    print("Testing Database Structure")
    print("=" * 60)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check tables
    expected_tables = [
        'machines', 'tools', 'workorders', 'operations',
        'quality_checks', 'production_events', 'materials'
    ]
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    
    for table in expected_tables:
        status = "✓" if table in tables else "✗"
        print(f"{status} Table: {table}")
    
    # Check indexes
    cursor.execute("SELECT name FROM sqlite_master WHERE type='index'")
    indexes = cursor.fetchall()
    print(f"\n✓ Indexes created: {len(indexes)}")
    
    conn.close()

def test_data_counts():
    """Verify sample data was loaded"""
    print("\n" + "=" * 60)
    print("Testing Data Counts")
    print("=" * 60)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    tables = {
        'machines': 20,
        'tools': 50,
        'workorders': 30,
        'operations': 100,
        'quality_checks': 80,
        'production_events': 150,
        'materials': 25
    }
    
    for table, expected_min in tables.items():
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        status = "✓" if count >= expected_min else "✗"
        print(f"{status} {table}: {count} rows (expected >= {expected_min})")
    
    conn.close()

def test_relationships():
    """Verify foreign key relationships"""
    print("\n" + "=" * 60)
    print("Testing Foreign Key Relationships")
    print("=" * 60)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Test operations -> workorders
    cursor.execute("""
        SELECT COUNT(*) FROM operations o
        LEFT JOIN workorders w ON o.workorder_id = w.workorder_id
        WHERE w.workorder_id IS NULL
    """)
    orphaned = cursor.fetchone()[0]
    print(f"{'✓' if orphaned == 0 else '✗'} operations -> workorders: {orphaned} orphaned records")
    
    # Test operations -> machines
    cursor.execute("""
        SELECT COUNT(*) FROM operations o
        LEFT JOIN machines m ON o.machine_id = m.machine_id
        WHERE o.machine_id IS NOT NULL AND m.machine_id IS NULL
    """)
    orphaned = cursor.fetchone()[0]
    print(f"{'✓' if orphaned == 0 else '✗'} operations -> machines: {orphaned} orphaned records")
    
    conn.close()

def test_sample_queries():
    """Run sample queries to verify data quality"""
    print("\n" + "=" * 60)
    print("Testing Sample Queries")
    print("=" * 60)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Test 1: Workorders by customer
    cursor.execute("SELECT customer, COUNT(*) FROM workorders GROUP BY customer")
    customers = cursor.fetchall()
    print(f"✓ Found {len(customers)} unique customers")
    
    # Test 2: Machine utilization
    cursor.execute("""
        SELECT m.machine_name, COUNT(o.operation_id) as op_count
        FROM machines m
        LEFT JOIN operations o ON m.machine_id = o.machine_id
        GROUP BY m.machine_id
        ORDER BY op_count DESC
        LIMIT 5
    """)
    machines = cursor.fetchall()
    print(f"✓ Top utilized machine: {machines[0][0]} ({machines[0][1]} operations)")
    
    # Test 3: Quality pass rate
    cursor.execute("""
        SELECT 
            result,
            COUNT(*) as count,
            ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM quality_checks), 2) as percentage
        FROM quality_checks
        GROUP BY result
    """)
    quality = cursor.fetchall()
    print(f"✓ Quality checks distribution:")
    for result, count, pct in quality:
        print(f"  - {result}: {count} ({pct}%)")
    
    conn.close()

def test_schema_docs():
    """Verify schema_docs.json was generated"""
    print("\n" + "=" * 60)
    print("Testing Schema Documentation")
    print("=" * 60)
    
    if os.path.exists("schema_docs.json"):
        with open("schema_docs.json", "r") as f:
            schema = json.load(f)
        
        print(f"✓ schema_docs.json exists")
        print(f"✓ Database: {schema.get('database')}")
        print(f"✓ Tables documented: {len(schema.get('tables', []))}")
        print(f"✓ Relationships documented: {len(schema.get('relationships', []))}")
    else:
        print("✗ schema_docs.json not found")

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("MES Database Test Suite")
    print("=" * 60 + "\n")
    
    test_database_structure()
    test_data_counts()
    test_relationships()
    test_sample_queries()
    test_schema_docs()
    
    print("\n" + "=" * 60)
    print("Test Suite Complete")
    print("=" * 60 + "\n")
```

---

## Step 5: Create README.md

Should include:
- Project description
- Installation instructions
- How to run the MCP server
- How to inspect the database (tools like DB Browser for SQLite)
- Example queries
- MCP tool documentation
- Schema diagram (ASCII art or description)
- Sample use cases
- How AI agents use the system

---

## Implementation Guidelines

### Code Quality:
- Use type hints throughout
- Add docstrings to all functions
- Handle errors gracefully
- Use parameterized queries (prevent SQL injection)
- Follow PEP 8 style guide

### Database Best Practices:
- Use AUTOINCREMENT for PRIMARY KEYs
- Create indexes on foreign keys and frequently queried columns
- Use appropriate data types (INTEGER, REAL, TEXT, DATETIME)
- Enable foreign key constraints: `PRAGMA foreign_keys = ON`
- Use transactions for data insertion

### MCP Server Best Practices:
- Return structured JSON responses
- Include metadata (record count, query time)
- Provide helpful error messages
- Log all queries for debugging
- Validate all inputs
- Make get_schema comprehensive - this is how AI agents learn!

### Data Realism:
- Use realistic manufacturing scenarios
- Include both successful and failed quality checks (80% pass rate is realistic)
- Show various machine states (70% operational, 20% idle, 10% maintenance)
- Include downtime events
- Realistic timing (setup: 15-60 min, cycle: 2-30 min)
- Appropriate tolerances (e.g., ±0.05mm for precision aerospace parts)

---

## Testing & Validation

After building, verify:
1. ✅ Database file created (mes_database.db)
2. ✅ All tables exist with correct schema
3. ✅ Sample data loaded (check counts)
4. ✅ Foreign key relationships valid
5. ✅ schema_docs.json generated and comprehensive
6. ✅ MCP server starts without errors
7. ✅ All 10 MCP tools callable
8. ✅ Test queries run successfully
9. ✅ Database inspectable in DB Browser for SQLite

---

## Running the System

```bash
# 1. Initialize database
python db_init.py

# 2. Run tests
python test_queries.py

# 3. Start MCP server (for AI agent integration)
python server.py

# 4. Inspect database manually (optional)
sqlite3 mes_database.db
# or use DB Browser for SQLite GUI
```

---

## How AI Agents Will Interact

### Example 1: Discovery
```
Agent → get_schema()
Server → Returns complete schema JSON
Agent → Now understands 7 tables, relationships, columns
```

### Example 2: Filtered Query
```
Agent → query_workorders(customer="ASML", status="IN_PROGRESS")
Server → Returns ASML workorders that are in progress
Agent → Presents results to user
```

### Example 3: Complex Analysis
```
Agent → get_schema() to understand structure
Agent → Constructs SQL:
        SELECT m.machine_name, AVG(o.cycle_time_minutes)
        FROM operations o
        JOIN machines m ON o.machine_id = m.machine_id
        WHERE o.status = 'COMPLETED'
        GROUP BY m.machine_id
Agent → execute_custom_query(sql_query=...)
Server → Returns aggregated results
Agent → Analyzes and explains findings
```

---

## Success Criteria

The project is complete when:
- ✅ Database contains realistic MES data
- ✅ All 10 MCP tools work correctly
- ✅ get_schema returns comprehensive, accurate information
- ✅ execute_custom_query safely handles SQL
- ✅ Schema documentation is accurate and helpful for AI agents
- ✅ Database can be inspected with external tools
- ✅ Test suite passes all checks
- ✅ README provides clear usage instructions
- ✅ AI agents can understand and query the database effectively

---

## Notes for Cursor

- **PRIORITY**: Make get_schema extremely comprehensive - this is how AI agents learn!
- Focus on creating a realistic manufacturing dataset
- Ensure data relationships are consistent
- Make the MCP tools useful for common manufacturing queries
- Prioritize readability and maintainability
- Add comments explaining manufacturing concepts where needed
- Consider aerospace and semiconductor manufacturing contexts (user's industry)
- Test with realistic queries an engineer would ask

Generate all files with production-ready code quality. The database will be used for AI-assisted manufacturing analysis and decision support.
