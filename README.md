# MES Database MCP Server

A Manufacturing Execution System (MES) database with Model Context Protocol (MCP) server for AI agent interaction. Designed for aerospace and semiconductor manufacturing operations.

## Overview

This project provides a comprehensive MES database that tracks:
- **Workorders**: Production orders from customers (Airbus, ASML, Thales, etc.)
- **Operations**: Individual manufacturing steps (milling, turning, drilling, etc.)
- **Machines**: CNC mills, lathes, grinders, inspection equipment
- **Tools**: Cutting tools with life tracking
- **Quality Checks**: Inspection results with dimensional measurements
- **Production Events**: Machine event log for OEE calculation
- **Materials**: Raw material inventory

The MCP server acts as an intelligent interface, allowing AI agents to:
1. Understand the database schema through comprehensive introspection
2. Query manufacturing data using specialized tools
3. Execute custom SQL queries for complex analysis
4. Calculate KPIs and performance metrics

## Features

- **Comprehensive Schema Introspection**: `get_schema()` provides extremely detailed database information including tables, columns, relationships, constraints, sample queries, and business context
- **10 Specialized MCP Tools**: Query tools for workorders, operations, quality, machines, events, plus analytics tools
- **Realistic Sample Data**: 20+ machines, 50+ tools, 30+ workorders, 100+ operations, 80+ quality checks, 150+ events, 25+ materials
- **SQLite Database**: Easily inspectable with standard tools (DB Browser for SQLite, DBeaver, command-line)
- **Production-Ready**: Error handling, input validation, read-only query safety

## Installation

### Prerequisites

- Python 3.8+
- pip (Python package manager)

### Setup

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Initialize the database:
```bash
python db_init.py
```

This will:
- Create `mes_database.db` SQLite database
- Create all tables with proper schema
- Insert realistic sample data
- Generate `schema_docs.json` for schema documentation

4. (Optional) Run tests to verify:
```bash
python test_queries.py
```

## Usage

### Running the MCP Server

Start the MCP server:
```bash
python server.py
```

The server communicates via stdio (standard input/output) following the MCP protocol. It's designed to be integrated with MCP-compatible AI agents.

### Inspecting the Database

You can inspect the database using standard SQLite tools:

**Command-line:**
```bash
sqlite3 mes_database.db
```

**DB Browser for SQLite (GUI):**
- Download from: https://sqlitebrowser.org/
- Open `mes_database.db`

**DBeaver:**
- Universal database tool with SQLite support
- Download from: https://dbeaver.io/

### Example Queries

**Find workorders for a customer:**
```sql
SELECT * FROM workorders WHERE customer = 'ASML';
```

**Get operations for a workorder:**
```sql
SELECT o.*, m.machine_name, t.tool_number
FROM operations o
LEFT JOIN machines m ON o.machine_id = m.machine_id
LEFT JOIN tools t ON o.tool_id = t.tool_id
WHERE o.workorder_id = 1
ORDER BY o.operation_sequence;
```

**Calculate quality pass rate:**
```sql
SELECT 
    result,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM quality_checks), 2) as percentage
FROM quality_checks
GROUP BY result;
```

**Machine utilization:**
```sql
SELECT 
    m.machine_name,
    m.machine_type,
    COUNT(o.operation_id) as operation_count
FROM machines m
LEFT JOIN operations o ON m.machine_id = o.machine_id
GROUP BY m.machine_id
ORDER BY operation_count DESC;
```

**Calculate downtime:**
```sql
SELECT 
    m.machine_name,
    SUM(e.duration_minutes) as total_downtime_minutes
FROM production_events e
JOIN machines m ON e.machine_id = m.machine_id
WHERE e.event_type IN ('STOP', 'PAUSE', 'MAINTENANCE')
GROUP BY m.machine_id;
```

## MCP Tools Reference

The server provides 10 MCP tools for AI agents:

### 1. `get_schema`
**Most Important Tool** - Returns extremely comprehensive database schema information.

**Parameters:** None

**Returns:** Complete schema with:
- Table descriptions and business purposes
- Column details with types, constraints, descriptions, example values
- Foreign key relationships
- Indexes
- Sample queries
- Data statistics
- Common query patterns

**Usage:** AI agents should call this FIRST to understand the database structure.

### 2. `query_workorders`
Query manufacturing workorders with filters.

**Parameters:**
- `status` (optional): RELEASED, IN_PROGRESS, COMPLETED, ON_HOLD, CANCELLED
- `customer` (optional): Customer name
- `priority` (optional): 1-5 (1 is highest)
- `limit` (optional, default: 50): Max results

### 3. `query_operations`
Query manufacturing operations.

**Parameters:**
- `workorder_id` (optional): Filter by workorder
- `machine_id` (optional): Filter by machine
- `status` (optional): PENDING, SETUP, RUNNING, COMPLETED, PAUSED
- `limit` (optional, default: 50): Max results

### 4. `query_quality_checks`
Query quality inspection results.

**Parameters:**
- `workorder_id` (optional): Filter by workorder
- `result` (optional): PASS, FAIL, CONDITIONAL
- `check_type` (optional): DIMENSIONAL, VISUAL, CMM, SURFACE_FINISH, etc.
- `limit` (optional, default: 50): Max results

### 5. `query_machine_status`
Get machine status and utilization.

**Parameters:**
- `machine_id` (optional): Specific machine
- `work_center` (optional): Filter by work center

### 6. `query_production_events`
Query production event log.

**Parameters:**
- `event_type` (optional): START, STOP, PAUSE, TOOL_CHANGE, ALARM, etc.
- `machine_id` (optional): Filter by machine
- `start_date` (optional): ISO 8601 date
- `end_date` (optional): ISO 8601 date
- `limit` (optional, default: 100): Max results

### 7. `execute_custom_query`
Execute custom SQL SELECT queries (read-only).

**Parameters:**
- `sql_query` (required): SQL SELECT query

**Safety:** Only SELECT queries allowed. Results limited to 1000 rows.

### 8. `get_kpi_summary`
Calculate manufacturing KPIs.

**Parameters:**
- `date_from` (optional): Start date (ISO 8601)
- `date_to` (optional): End date (ISO 8601)

**Returns:** Quality rate, machine utilization, throughput, cycle time, downtime

### 9. `get_tool_usage`
Get tool usage statistics and life remaining.

**Parameters:**
- `tool_id` (optional): Specific tool
- `limit` (optional, default: 20): Max results

### 10. `get_material_inventory`
Get material inventory levels.

**Parameters:**
- `low_stock_only` (optional, default: false): Only return low stock items

## Database Schema

### Entity Relationship Diagram

```
workorders (1) ──< (N) operations
                    │
                    ├──> (N) machines
                    └──> (N) tools

workorders (1) ──< (N) quality_checks
                    │
                    └──> (N) operations (optional)

machines (1) ──< (N) production_events
                    │
                    ├──> (N) workorders (optional)
                    └──> (N) operations (optional)

materials (standalone inventory table)
```

### Tables

1. **machines**: Manufacturing equipment (CNC mills, lathes, grinders, etc.)
2. **tools**: Cutting tools with specifications and life tracking
3. **materials**: Raw material inventory
4. **workorders**: Production orders from customers
5. **operations**: Individual manufacturing steps within workorders
6. **quality_checks**: Inspection results and measurements
7. **production_events**: Machine event log (start, stop, alarms, maintenance)

See `schema_docs.json` for complete schema documentation.

## How AI Agents Use This System

### Example Flow 1: Simple Query

```
User: "Show me workorders for ASML"

Agent:
1. Calls get_schema() → Learns about workorders table, customer column
2. Calls query_workorders(customer="ASML") → Gets filtered results
3. Presents results to user in natural language
```

### Example Flow 2: Complex Analysis

```
User: "Calculate average cycle time for CNC mills"

Agent:
1. Calls get_schema() → Learns about operations, machines, relationships
2. Constructs SQL:
   SELECT AVG(o.cycle_time_minutes)
   FROM operations o
   JOIN machines m ON o.machine_id = m.machine_id
   WHERE m.machine_type = 'CNC_MILL'
   AND o.status = 'COMPLETED'
3. Calls execute_custom_query(sql_query=...)
4. Interprets results and explains to user
```

### Example Flow 3: Quality Analysis

```
User: "What's the quality pass rate for Airbus parts?"

Agent:
1. Calls get_schema() → Learns about quality_checks, workorders, relationships
2. Constructs SQL:
   SELECT 
     COUNT(CASE WHEN q.result = 'PASS' THEN 1 END) * 100.0 / COUNT(*) as pass_rate
   FROM quality_checks q
   JOIN workorders w ON q.workorder_id = w.workorder_id
   WHERE w.customer = 'Airbus'
3. Calls execute_custom_query(sql_query=...)
4. Presents pass rate percentage to user
```

## Sample Data

The database includes realistic manufacturing data:

- **Customers**: Airbus, ASML, Thales, Philips, Safran, GKN Aerospace, Boeing, TSMC, etc.
- **Part Numbers**: AER-2024-001, SMC-1234-05, etc.
- **Machine Types**: CNC_MILL, CNC_LATHE, GRINDING, INSPECTION, EDM, WATERJET
- **Tool Types**: END_MILL, DRILL, BORING_BAR, TURNING_INSERT, etc.
- **Material Types**: ALUMINUM_7075, STEEL_316L, TITANIUM_TI6AL4V, SILICON_WAFER_300MM, etc.
- **Realistic Parameters**: Spindle speeds (500-8000 RPM), feed rates (50-1500 mm/min), cycle times (2-30 min)

## Project Structure

```
mes-database-mcp/
├── mes_database.db          # SQLite database (generated)
├── schema_docs.json         # Auto-generated schema documentation
├── server.py                # MCP server implementation
├── db_init.py              # Database initialization script
├── test_queries.py         # Test suite
├── requirements.txt         # Python dependencies
├── README.md               # This file
└── BUILD_INSTRUCTIONS.md   # Detailed build instructions
```

## Development

### Adding New Data

To add more sample data, edit `db_init.py` and run:
```bash
python db_init.py
```

**Note:** This will recreate the database, so existing data will be lost.

### Extending the Schema

1. Add table creation SQL in `db_init.py` `create_tables()`
2. Add sample data insertion in `db_init.py`
3. Update `get_schema()` in `server.py` to include new table documentation
4. Add new MCP tools in `server.py` if needed
5. Run `db_init.py` to regenerate database

### Testing

Run the test suite:
```bash
python test_queries.py
```

Tests verify:
- Database structure (tables, indexes)
- Data counts meet minimums
- Foreign key relationships are valid
- Sample queries execute successfully
- Schema documentation exists
- Data is realistic

## License

This project is provided as-is for demonstration and educational purposes.

## Support

For issues or questions, refer to `BUILD_INSTRUCTIONS.md` for detailed implementation notes.

---

**Built for AI-assisted manufacturing analysis and decision support.**

