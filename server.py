#!/usr/bin/env python3
"""
MES Database MCP Server
Provides AI agents with tools to query and analyze manufacturing data.
"""

import asyncio
import sqlite3
import json
import os
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from mcp.server import Server
from mcp.types import Tool, TextContent

# Initialize MCP server
server = Server("mes-database")

# Database path
DB_PATH = os.path.join(os.path.dirname(__file__), "mes_database.db")


def get_db_connection() -> sqlite3.Connection:
    """Get database connection with foreign keys enabled"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row  # Return rows as dict-like objects
    return conn


def get_schema() -> Dict[str, Any]:
    """
    Get EXTREMELY comprehensive database schema information.
    This is the PRIMARY tool AI agents use to understand the database structure.
    Returns complete schema with tables, columns, relationships, constraints, indexes,
    data types, descriptions, sample queries, and statistics.
    """
    conn = get_db_connection()
    try:
        schema = {
            "database": "MES Manufacturing Database",
            "version": "1.0",
            "description": (
                "Manufacturing Execution System (MES) database for aerospace and semiconductor "
                "manufacturing operations. Tracks complete production lifecycle from workorders "
                "through operations, quality checks, machine utilization, tool management, "
                "material inventory, and production events. Designed for real-time monitoring, "
                "OEE calculation, quality analysis, and production planning."
            ),
            "domain_context": {
                "industry": "Aerospace and Semiconductor Manufacturing",
                "use_cases": [
                    "Production monitoring and tracking",
                    "Quality control and inspection management",
                    "Machine utilization and OEE calculation",
                    "Tool life and maintenance tracking",
                    "Material inventory management",
                    "Workorder scheduling and prioritization",
                    "Downtime analysis and root cause investigation",
                    "Performance metrics and KPI calculation"
                ],
                "key_concepts": {
                    "workorder": "A manufacturing order for producing parts. Contains customer info, quantities, priorities, and dates.",
                    "operation": "A single manufacturing step within a workorder (e.g., rough mill, finish mill, drill). Each operation can use a machine and tool.",
                    "cycle_time": "Time required to complete one part in an operation (minutes). Used for capacity planning.",
                    "setup_time": "Time required to prepare machine/tooling before starting production (minutes).",
                    "OEE": "Overall Equipment Effectiveness = Availability × Performance × Quality",
                    "quality_check": "Inspection result with dimensional measurements, tolerances, and pass/fail status.",
                    "production_event": "Machine event log entry (start, stop, pause, tool change, alarm, maintenance). Used for OEE and downtime analysis."
                }
            },
            "tables": [],
            "relationships": [],
            "data_statistics": {},
            "common_query_patterns": [],
            "sample_queries": []
        }
        
        # Get all tables
        cursor = conn.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)
        table_names = [row[0] for row in cursor.fetchall()]
        
        # Process each table
        for table_name in table_names:
            table_info = get_table_info(conn, table_name)
            schema["tables"].append(table_info)
            
            # Add to statistics
            schema["data_statistics"][table_name] = {
                "row_count": table_info["row_count"],
                "columns_count": len(table_info["columns"]),
                "foreign_keys_count": len(table_info["foreign_keys"]),
                "indexes_count": len(table_info["indexes"])
            }
        
        # Build relationship graph
        schema["relationships"] = build_relationship_graph(conn, table_names)
        
        # Add common query patterns
        schema["common_query_patterns"] = get_common_query_patterns()
        
        # Add comprehensive sample queries
        schema["sample_queries"] = get_comprehensive_sample_queries()
        
        # Add data quality notes
        schema["data_quality"] = {
            "note": "All timestamps are in ISO 8601 format (YYYY-MM-DDTHH:MM:SS)",
            "date_ranges": get_date_ranges(conn),
            "value_ranges": get_value_ranges(conn)
        }
        
        return schema
    finally:
        conn.close()


def get_table_info(conn: sqlite3.Connection, table_name: str) -> Dict[str, Any]:
    """Get comprehensive information about a table"""
    table_info = {
        "name": table_name,
        "description": get_table_description(table_name),
        "business_purpose": get_business_purpose(table_name),
        "row_count": get_row_count(conn, table_name),
        "columns": [],
        "primary_keys": [],
        "foreign_keys": [],
        "indexes": [],
        "constraints": [],
        "sample_data": [],
        "typical_queries": get_typical_queries(table_name),
        "data_relationships": []
    }
    
    # Get column information
    cursor = conn.execute(f"PRAGMA table_info({table_name})")
    columns_data = cursor.fetchall()
    
    for col in columns_data:
        col_id, col_name, col_type, not_null, default_val, pk = col
        
        col_info = {
            "name": col_name,
            "type": col_type,
            "sqlite_type": col_type,
            "nullable": not not_null,
            "default": default_val,
            "primary_key": bool(pk),
            "description": get_column_description(table_name, col_name),
            "business_meaning": get_column_business_meaning(table_name, col_name),
            "example_values": get_example_values(conn, table_name, col_name),
            "value_constraints": get_value_constraints(table_name, col_name)
        }
        
        if pk:
            table_info["primary_keys"].append(col_name)
        
        table_info["columns"].append(col_info)
    
    # Get foreign keys
    cursor = conn.execute(f"PRAGMA foreign_key_list({table_name})")
    for fk in cursor.fetchall():
        fk_info = {
            "from_column": fk[3],
            "to_table": fk[2],
            "to_column": fk[4],
            "on_update": fk[5] or "NO ACTION",
            "on_delete": fk[6] or "NO ACTION",
            "description": f"References {fk[2]}.{fk[4]} - {get_relationship_description(table_name, fk[2], fk[3], fk[4])}"
        }
        table_info["foreign_keys"].append(fk_info)
        
        # Add to relationships list
        table_info["data_relationships"].append({
            "relationship_type": "foreign_key",
            "related_table": fk[2],
            "related_column": fk[4],
            "cardinality": "many-to-one",
            "description": f"Each {table_name} record can reference one {fk[2]} record via {fk[3]}"
        })
    
    # Get indexes
    cursor = conn.execute(f"PRAGMA index_list({table_name})")
    for idx in cursor.fetchall():
        idx_name = idx[1]
        if not idx_name.startswith("sqlite_autoindex"):
            # Get index columns
            idx_cursor = conn.execute(f"PRAGMA index_info({idx_name})")
            idx_cols = [row[2] for row in idx_cursor.fetchall()]
            
            table_info["indexes"].append({
                "name": idx_name,
                "columns": idx_cols,
                "unique": bool(idx[2]),
                "description": f"Index on {', '.join(idx_cols)} for query performance"
            })
    
    # Get sample data (first 3 rows)
    try:
        cursor = conn.execute(f"SELECT * FROM {table_name} LIMIT 3")
        rows = cursor.fetchall()
        if rows:
            columns = [desc[0] for desc in cursor.description]
            table_info["sample_data"] = [
                {col: str(row[col]) for col in columns} for row in rows
            ]
    except:
        pass
    
    return table_info


def build_relationship_graph(conn: sqlite3.Connection, table_names: List[str]) -> List[Dict[str, Any]]:
    """Build comprehensive relationship graph"""
    relationships = []
    
    for table_name in table_names:
        cursor = conn.execute(f"PRAGMA foreign_key_list({table_name})")
        for fk in cursor.fetchall():
            relationships.append({
                "from_table": table_name,
                "from_column": fk[3],
                "to_table": fk[2],
                "to_column": fk[4],
                "type": "many-to-one",
                "cardinality": "N:1",
                "description": get_relationship_description(table_name, fk[2], fk[3], fk[4]),
                "query_example": f"SELECT * FROM {table_name} t1 JOIN {fk[2]} t2 ON t1.{fk[3]} = t2.{fk[4]}"
            })
    
    return relationships


def get_table_description(table_name: str) -> str:
    """Get detailed table description"""
    descriptions = {
        "machines": (
            "Manufacturing machines and equipment used in production. Includes CNC mills, lathes, "
            "grinders, inspection equipment (CMM), EDM machines, and waterjet cutters. Tracks "
            "machine capabilities (spindle speed, feed rate), current status (operational, maintenance, "
            "idle, down), work center location, installation date, and maintenance history. "
            "Essential for capacity planning, machine utilization analysis, and OEE calculation."
        ),
        "tools": (
            "Cutting tools and tooling inventory used in manufacturing operations. Tracks tool "
            "specifications (diameter, length, material, coating), manufacturer information, cost, "
            "current life percentage (0-100%), and status (available, in use, worn, broken). "
            "Used for tool life management, cost tracking, and tool change scheduling."
        ),
        "materials": (
            "Raw materials inventory and stock management. Tracks material codes, types (aluminum, "
            "steel, titanium, silicon wafers, etc.), suppliers, unit costs, current stock quantities, "
            "minimum stock levels for reorder alerts, warehouse locations, and last received dates. "
            "Critical for material planning and inventory control."
        ),
        "workorders": (
            "Manufacturing workorders representing production orders for parts. Each workorder contains "
            "part information (part number, name), customer details (Airbus, ASML, etc.), quantities "
            "(ordered, completed, scrapped), priority (1-5, where 1 is highest), status (released, "
            "in progress, completed, on hold, cancelled), planned and actual dates, and material type. "
            "Central entity that links to operations, quality checks, and production events."
        ),
        "operations": (
            "Individual manufacturing operations within workorders. Each operation represents a step in "
            "the production process (e.g., rough mill, finish mill, drill holes, tap threads, turn OD, "
            "grind surface). Links to machines (which machine performs the operation) and tools (which "
            "tool is used). Tracks timing (setup time, cycle time per part), quantities (planned, "
            "completed), status (pending, setup, running, completed, paused), operator assignment, "
            "cutting parameters (spindle speed, feed rate, depth of cut), and timestamps (started, "
            "completed). Used for operation sequencing, capacity planning, and cycle time analysis."
        ),
        "quality_checks": (
            "Quality inspection results and measurements. Records various check types: dimensional "
            "measurements (with nominal values, measured values, and tolerances), visual inspections, "
            "CMM (Coordinate Measuring Machine) data, surface finish measurements, hardness tests, "
            "and roundness checks. Each check has a result (pass, fail, conditional), inspector ID, "
            "timestamp, and optional notes. Links to workorders and optionally to specific operations. "
            "Used for quality rate calculation, defect analysis, and process capability studies."
        ),
        "production_events": (
            "Production event log recording all machine events. Event types include: START (production "
            "started), STOP (production stopped), PAUSE (temporary pause), TOOL_CHANGE (tool replacement), "
            "ALARM (machine alarm triggered), MAINTENANCE (scheduled or unscheduled maintenance), "
            "QUALITY_HOLD (production held for quality inspection). Each event has a timestamp, "
            "duration (for stops/pauses/maintenance), reason code, description, and operator ID. "
            "Links to machines (required), and optionally to workorders and operations. Essential for "
            "OEE calculation, downtime analysis, and production monitoring."
        )
    }
    return descriptions.get(table_name, f"Table: {table_name}")


def get_business_purpose(table_name: str) -> str:
    """Get business purpose of table"""
    purposes = {
        "machines": "Track machine assets, capabilities, and availability for production planning",
        "tools": "Manage tooling inventory, track tool life, and optimize tool change schedules",
        "materials": "Monitor raw material stock levels and trigger reorder alerts",
        "workorders": "Manage production orders from customer request through completion",
        "operations": "Plan and track individual manufacturing steps within workorders",
        "quality_checks": "Ensure product quality meets specifications and track defect rates",
        "production_events": "Monitor machine activity, calculate OEE, and analyze downtime"
    }
    return purposes.get(table_name, "")


def get_column_description(table_name: str, column_name: str) -> str:
    """Get detailed column description"""
    desc_map = {
        # Machines
        ("machines", "machine_id"): "Unique auto-incrementing identifier for each machine",
        ("machines", "machine_name"): "Machine name/model identifier (e.g., HAAS_VF-2, MAZAK_VTC-200, DMG_MORI_DMU_50)",
        ("machines", "machine_type"): "Machine category: CNC_MILL (milling machines), CNC_LATHE (turning machines), GRINDING (surface/cylindrical grinders), INSPECTION (CMM/measuring equipment), EDM (electrical discharge machining), WATERJET (waterjet cutting)",
        ("machines", "work_center"): "Physical location/work center code where machine is located (e.g., MC-01, LC-02, GR-01)",
        ("machines", "status"): "Current operational status: OPERATIONAL (ready for production), MAINTENANCE (under maintenance), IDLE (available but not in use), DOWN (broken/unavailable)",
        ("machines", "max_spindle_speed_rpm"): "Maximum spindle speed capability in revolutions per minute (RPM). Higher values allow faster cutting speeds for smaller tools",
        ("machines", "max_feed_rate_mm_min"): "Maximum feed rate capability in millimeters per minute. Higher values allow faster material removal",
        ("machines", "installation_date"): "Date when machine was installed in ISO 8601 format (YYYY-MM-DD)",
        ("machines", "last_maintenance_date"): "Date of last maintenance performed in ISO 8601 format",
        
        # Tools
        ("tools", "tool_id"): "Unique auto-incrementing identifier for each tool",
        ("tools", "tool_number"): "Unique tool number/identifier (e.g., T1234). Used for tool tracking and management",
        ("tools", "tool_type"): "Tool category: END_MILL (milling cutters), DRILL (drilling tools), BORING_BAR (boring tools), TURNING_INSERT (lathe inserts), REAMER (reaming tools), TAP (tapping tools), THREAD_MILL (thread milling tools)",
        ("tools", "diameter_mm"): "Tool diameter in millimeters. Critical for determining cutting parameters and clearance",
        ("tools", "length_mm"): "Tool length in millimeters. Includes shank and cutting length",
        ("tools", "material"): "Tool material: CARBIDE (tungsten carbide, most common), HSS (high-speed steel), CERAMIC (ceramic inserts), DIAMOND (diamond-coated tools)",
        ("tools", "coating"): "Tool coating: TiN (titanium nitride, gold color), TiAlN (titanium aluminum nitride, purple), DLC (diamond-like carbon, black), AlCrN (aluminum chromium nitride), UNCOATED (no coating)",
        ("tools", "max_speed_rpm"): "Maximum recommended spindle speed in RPM for this tool. Exceeding may cause tool failure",
        ("tools", "manufacturer"): "Tool manufacturer name (e.g., Sandvik, Kennametal, Iscar, Walter)",
        ("tools", "cost_eur"): "Tool cost in EUR. Used for cost tracking and tool life economics",
        ("tools", "current_life_percentage"): "Remaining tool life as percentage (0-100). 0% = tool is worn out, 100% = new tool. Used to schedule tool changes",
        ("tools", "status"): "Tool status: AVAILABLE (ready for use), IN_USE (currently in a machine), WORN (worn out, needs replacement), BROKEN (damaged, unusable)",
        
        # Materials
        ("materials", "material_id"): "Unique auto-incrementing identifier for each material",
        ("materials", "material_code"): "Unique material code (e.g., MAT-001). Used for material tracking and ordering",
        ("materials", "material_name"): "Human-readable material name",
        ("materials", "material_type"): "Material specification: ALUMINUM_7075 (high-strength aluminum), ALUMINUM_6061 (general-purpose aluminum), STEEL_316L (stainless steel), STEEL_17-4PH (precipitation-hardening steel), TITANIUM_TI6AL4V (titanium alloy), INCONEL_718 (nickel superalloy), SILICON_WAFER_300MM (semiconductor wafer), etc.",
        ("materials", "supplier"): "Material supplier name (e.g., Alcoa, Arconic, Carpenter, ATI)",
        ("materials", "unit_cost_eur"): "Cost per unit in EUR. For metals: cost per kg. For wafers: cost per wafer",
        ("materials", "stock_quantity"): "Current stock quantity available. Compare with minimum_stock to determine reorder need",
        ("materials", "minimum_stock"): "Minimum stock level threshold. When stock_quantity falls below this, reorder is needed",
        ("materials", "location"): "Warehouse location code (e.g., WH-1-A5 = Warehouse 1, Aisle 5)",
        ("materials", "last_received_date"): "Date when material was last received in ISO 8601 format",
        
        # Workorders
        ("workorders", "workorder_id"): "Unique auto-incrementing identifier for each workorder",
        ("workorders", "workorder_number"): "Unique workorder number (e.g., WO-2024-0001). Used for workorder tracking and reporting",
        ("workorders", "part_number"): "Part number/identifier (e.g., AER-2024-001, SMC-1234-05). May follow customer or internal numbering schemes",
        ("workorders", "part_name"): "Human-readable part name/description",
        ("workorders", "customer"): "Customer name (e.g., Airbus, ASML, Thales, Philips, Safran, GKN Aerospace, Boeing, TSMC)",
        ("workorders", "quantity_ordered"): "Total quantity of parts ordered in this workorder",
        ("workorders", "quantity_completed"): "Quantity of parts successfully completed",
        ("workorders", "quantity_scrapped"): "Quantity of parts scrapped due to defects or errors",
        ("workorders", "priority"): "Workorder priority level (1-5). 1 = highest priority (urgent), 5 = lowest priority. Used for scheduling",
        ("workorders", "status"): "Current workorder status: RELEASED (approved for production), IN_PROGRESS (actively being manufactured), COMPLETED (all parts finished), ON_HOLD (temporarily paused), CANCELLED (order cancelled)",
        ("workorders", "planned_start_date"): "Planned start date in ISO 8601 format. Used for production scheduling",
        ("workorders", "planned_end_date"): "Planned completion date in ISO 8601 format",
        ("workorders", "actual_start_date"): "Actual start date when production began (ISO 8601, nullable if not started)",
        ("workorders", "actual_end_date"): "Actual completion date when all parts were finished (ISO 8601, nullable if not completed)",
        ("workorders", "material_type"): "Material type required for this workorder (matches materials.material_type)",
        
        # Operations
        ("operations", "operation_id"): "Unique auto-incrementing identifier for each operation",
        ("operations", "workorder_id"): "Foreign key to workorders table. Each operation belongs to one workorder",
        ("operations", "operation_sequence"): "Sequence number within workorder (1, 2, 3, ...). Operations are performed in sequence order",
        ("operations", "operation_name"): "Operation name/description (e.g., Rough Mill, Finish Mill, Drill Holes, Tap Threads, Turn OD, Turn ID, Face, Bore, Grind Surface, Deburr, Inspect)",
        ("operations", "machine_id"): "Foreign key to machines table. Machine that performs this operation (nullable if operation not yet assigned)",
        ("operations", "tool_id"): "Foreign key to tools table. Tool used for this operation (nullable if tool not yet assigned)",
        ("operations", "setup_time_minutes"): "Setup time in minutes. Time required to prepare machine, load tooling, set fixtures, and perform first-part inspection before starting production",
        ("operations", "cycle_time_minutes"): "Cycle time in minutes per part. Time required to complete one part in this operation. Used for capacity planning and scheduling",
        ("operations", "planned_quantity"): "Planned quantity for this operation (typically equals workorder quantity_ordered)",
        ("operations", "completed_quantity"): "Quantity of parts completed in this operation",
        ("operations", "status"): "Operation status: PENDING (not started), SETUP (machine being set up), RUNNING (actively producing parts), COMPLETED (operation finished), PAUSED (temporarily stopped)",
        ("operations", "operator_id"): "Operator ID assigned to this operation (e.g., OP001, OP002). Nullable if not yet assigned",
        ("operations", "spindle_speed_rpm"): "Spindle speed in RPM used for this operation. Must be within machine and tool limits",
        ("operations", "feed_rate_mm_min"): "Feed rate in mm/min (millimeters per minute) used for this operation. Determines material removal rate",
        ("operations", "depth_of_cut_mm"): "Depth of cut in millimeters. How deep the tool cuts into material per pass",
        ("operations", "started_at"): "Operation start timestamp in ISO 8601 format (nullable if not started)",
        ("operations", "completed_at"): "Operation completion timestamp in ISO 8601 format (nullable if not completed)",
        
        # Quality Checks
        ("quality_checks", "check_id"): "Unique auto-incrementing identifier for each quality check",
        ("quality_checks", "workorder_id"): "Foreign key to workorders table. Quality check belongs to a workorder",
        ("quality_checks", "operation_id"): "Foreign key to operations table. Quality check may be associated with specific operation (nullable)",
        ("quality_checks", "check_type"): "Type of quality check: DIMENSIONAL (dimensional measurement), VISUAL (visual inspection), CMM (Coordinate Measuring Machine measurement), SURFACE_FINISH (surface roughness measurement), HARDNESS (hardness test), ROUNDNESS (roundness measurement)",
        ("quality_checks", "dimension_name"): "Name of dimension being measured (e.g., Length, Width, Height, Diameter, Hole_Diameter, Surface_Finish, Roundness, Flatness, Parallelism). Nullable for non-dimensional checks",
        ("quality_checks", "nominal_value"): "Nominal/target value for the dimension. The ideal value that should be achieved",
        ("quality_checks", "measured_value"): "Actual measured value from inspection. Compared against nominal_value and tolerances",
        ("quality_checks", "tolerance_plus"): "Upper tolerance limit. Maximum allowed deviation above nominal_value (e.g., +0.05mm)",
        ("quality_checks", "tolerance_minus"): "Lower tolerance limit. Maximum allowed deviation below nominal_value (e.g., -0.05mm). Typically negative value",
        ("quality_checks", "result"): "Check result: PASS (within tolerance), FAIL (out of tolerance), CONDITIONAL (within tolerance but near limit, may need review)",
        ("quality_checks", "inspector_id"): "Inspector ID who performed the check (e.g., QC001, QC002). Nullable if not assigned",
        ("quality_checks", "checked_at"): "Timestamp when quality check was performed in ISO 8601 format",
        ("quality_checks", "notes"): "Additional notes or comments about the quality check. Often contains failure reasons or observations",
        
        # Production Events
        ("production_events", "event_id"): "Unique auto-incrementing identifier for each production event",
        ("production_events", "workorder_id"): "Foreign key to workorders table. Event may be associated with a workorder (nullable)",
        ("production_events", "operation_id"): "Foreign key to operations table. Event may be associated with a specific operation (nullable)",
        ("production_events", "machine_id"): "Foreign key to machines table. Machine where event occurred (required)",
        ("production_events", "event_type"): "Event type: START (production started), STOP (production stopped), PAUSE (temporary pause), TOOL_CHANGE (tool replacement), ALARM (machine alarm triggered), MAINTENANCE (maintenance activity), QUALITY_HOLD (production held for quality inspection)",
        ("production_events", "event_timestamp"): "Timestamp when event occurred in ISO 8601 format",
        ("production_events", "duration_minutes"): "Event duration in minutes. Populated for STOP, PAUSE, MAINTENANCE, QUALITY_HOLD events. Used for downtime calculation",
        ("production_events", "reason_code"): "Reason code for event: SCHEDULED (planned), BREAKDOWN (machine failure), TOOL_WEAR (tool replacement needed), QUALITY (quality issue), MATERIAL (material problem), OPERATOR (operator-related). Nullable for START events",
        ("production_events", "description"): "Human-readable description of the event",
        ("production_events", "operator_id"): "Operator ID associated with event (nullable for automated events like alarms)"
    }
    return desc_map.get((table_name, column_name), f"Column: {column_name}")


def get_column_business_meaning(table_name: str, column_name: str) -> str:
    """Get business meaning of column"""
    # Add specific business meanings for key columns
    meanings = {
        ("workorders", "priority"): "Higher priority workorders are scheduled first. Priority 1 = urgent customer orders, Priority 5 = standard orders",
        ("workorders", "quantity_scrapped"): "Parts that failed quality inspection or were damaged during production. Affects yield and cost",
        ("operations", "cycle_time_minutes"): "Critical for capacity planning. Total operation time = setup_time + (cycle_time × quantity)",
        ("quality_checks", "result"): "PASS rate is key quality metric. Typical manufacturing targets: >95% pass rate",
        ("production_events", "duration_minutes"): "Downtime duration. Sum of STOP/PAUSE/MAINTENANCE durations = total downtime for OEE calculation"
    }
    return meanings.get((table_name, column_name), "")


def get_example_values(conn: sqlite3.Connection, table_name: str, column_name: str) -> List[str]:
    """Get example values from database"""
    try:
        cursor = conn.execute(f"SELECT DISTINCT {column_name} FROM {table_name} WHERE {column_name} IS NOT NULL LIMIT 5")
        values = [str(row[0]) for row in cursor.fetchall()]
        return values
    except:
        return []


def get_value_constraints(table_name: str, column_name: str) -> Dict[str, Any]:
    """Get value constraints and valid values"""
    constraints = {}
    
    # Status columns
    status_columns = {
        ("machines", "status"): ["OPERATIONAL", "MAINTENANCE", "IDLE", "DOWN"],
        ("tools", "status"): ["AVAILABLE", "IN_USE", "WORN", "BROKEN"],
        ("workorders", "status"): ["RELEASED", "IN_PROGRESS", "COMPLETED", "ON_HOLD", "CANCELLED"],
        ("operations", "status"): ["PENDING", "SETUP", "RUNNING", "COMPLETED", "PAUSED"],
        ("quality_checks", "result"): ["PASS", "FAIL", "CONDITIONAL"]
    }
    
    if (table_name, column_name) in status_columns:
        constraints["valid_values"] = status_columns[(table_name, column_name)]
        constraints["type"] = "enum"
    
    # Type columns
    type_columns = {
        ("machines", "machine_type"): ["CNC_MILL", "CNC_LATHE", "GRINDING", "INSPECTION", "EDM", "WATERJET"],
        ("tools", "tool_type"): ["END_MILL", "DRILL", "BORING_BAR", "TURNING_INSERT", "REAMER", "TAP", "THREAD_MILL"],
        ("quality_checks", "check_type"): ["DIMENSIONAL", "VISUAL", "CMM", "SURFACE_FINISH", "HARDNESS", "ROUNDNESS"],
        ("production_events", "event_type"): ["START", "STOP", "PAUSE", "TOOL_CHANGE", "ALARM", "MAINTENANCE", "QUALITY_HOLD"]
    }
    
    if (table_name, column_name) in type_columns:
        constraints["valid_values"] = type_columns[(table_name, column_name)]
        constraints["type"] = "enum"
    
    # Numeric ranges
    if column_name == "priority":
        constraints["min"] = 1
        constraints["max"] = 5
        constraints["description"] = "1 = highest priority, 5 = lowest priority"
    
    if column_name == "current_life_percentage":
        constraints["min"] = 0
        constraints["max"] = 100
        constraints["description"] = "Percentage of tool life remaining"
    
    return constraints


def get_relationship_description(from_table: str, to_table: str, from_col: str, to_col: str) -> str:
    """Get description of relationship"""
    rel_descriptions = {
        ("operations", "workorders"): "Each operation is part of one workorder. A workorder typically has multiple operations performed in sequence",
        ("operations", "machines"): "Each operation is performed on one machine. A machine can perform many operations over time",
        ("operations", "tools"): "Each operation uses one tool. A tool can be used in many operations until it wears out",
        ("quality_checks", "workorders"): "Quality checks are performed on parts from workorders. A workorder typically has multiple quality checks",
        ("quality_checks", "operations"): "Quality checks may be associated with specific operations to track operation-level quality",
        ("production_events", "machines"): "Production events occur on machines. Each machine generates many events over time",
        ("production_events", "workorders"): "Production events may be associated with workorders when event is workorder-specific",
        ("production_events", "operations"): "Production events may be associated with operations when event is operation-specific"
    }
    return rel_descriptions.get((from_table, to_table), f"{from_table} references {to_table}")


def get_row_count(conn: sqlite3.Connection, table_name: str) -> int:
    """Get row count"""
    cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
    return cursor.fetchone()[0]


def get_typical_queries(table_name: str) -> List[str]:
    """Get typical queries for table"""
    queries = {
        "machines": [
            "SELECT * FROM machines WHERE status = 'OPERATIONAL'",
            "SELECT machine_type, COUNT(*) FROM machines GROUP BY machine_type",
            "SELECT * FROM machines WHERE last_maintenance_date < date('now', '-90 days')"
        ],
        "workorders": [
            "SELECT * FROM workorders WHERE status = 'IN_PROGRESS'",
            "SELECT customer, COUNT(*) as order_count, SUM(quantity_ordered) as total_quantity FROM workorders GROUP BY customer",
            "SELECT * FROM workorders WHERE priority = 1 ORDER BY planned_start_date"
        ],
        "operations": [
            "SELECT o.*, w.workorder_number, m.machine_name FROM operations o JOIN workorders w ON o.workorder_id = w.workorder_id LEFT JOIN machines m ON o.machine_id = m.machine_id WHERE o.status = 'RUNNING'",
            "SELECT operation_name, AVG(cycle_time_minutes) as avg_cycle_time FROM operations WHERE status = 'COMPLETED' GROUP BY operation_name"
        ]
    }
    return queries.get(table_name, [])


def get_common_query_patterns() -> List[Dict[str, Any]]:
    """Get common query patterns for AI agents"""
    return [
        {
            "pattern": "Find workorders by customer",
            "query": "SELECT * FROM workorders WHERE customer = ?",
            "description": "Filter workorders by customer name"
        },
        {
            "pattern": "Find operations for a workorder",
            "query": "SELECT * FROM operations WHERE workorder_id = ? ORDER BY operation_sequence",
            "description": "Get all operations for a specific workorder in sequence order"
        },
        {
            "pattern": "Calculate OEE components",
            "query": "SELECT machine_id, COUNT(CASE WHEN event_type = 'START' THEN 1 END) as starts, SUM(CASE WHEN event_type IN ('STOP', 'PAUSE', 'MAINTENANCE') THEN duration_minutes ELSE 0 END) as downtime FROM production_events GROUP BY machine_id",
            "description": "Calculate machine availability and downtime for OEE"
        },
        {
            "pattern": "Quality pass rate",
            "query": "SELECT result, COUNT(*) as count, ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM quality_checks), 2) as percentage FROM quality_checks GROUP BY result",
            "description": "Calculate quality pass/fail rates"
        },
        {
            "pattern": "Machine utilization",
            "query": "SELECT m.machine_name, COUNT(o.operation_id) as operation_count FROM machines m LEFT JOIN operations o ON m.machine_id = o.machine_id GROUP BY m.machine_id",
            "description": "Count operations per machine to measure utilization"
        }
    ]


def get_comprehensive_sample_queries() -> List[Dict[str, Any]]:
    """Get comprehensive sample queries"""
    return [
        {
            "category": "Workorder Queries",
            "queries": [
                "SELECT * FROM workorders WHERE status = 'IN_PROGRESS'",
                "SELECT customer, COUNT(*) as order_count FROM workorders GROUP BY customer",
                "SELECT * FROM workorders WHERE priority = 1 ORDER BY planned_start_date",
                "SELECT customer, SUM(quantity_ordered) as total_quantity, SUM(quantity_completed) as completed FROM workorders GROUP BY customer"
            ]
        },
        {
            "category": "Operation Analysis",
            "queries": [
                "SELECT operation_name, AVG(cycle_time_minutes) as avg_cycle_time FROM operations WHERE status = 'COMPLETED' GROUP BY operation_name",
                "SELECT o.*, w.workorder_number, m.machine_name FROM operations o JOIN workorders w ON o.workorder_id = w.workorder_id LEFT JOIN machines m ON o.machine_id = m.machine_id WHERE o.status = 'RUNNING'",
                "SELECT m.machine_type, AVG(o.cycle_time_minutes) as avg_cycle_time FROM operations o JOIN machines m ON o.machine_id = m.machine_id WHERE o.status = 'COMPLETED' GROUP BY m.machine_type"
            ]
        },
        {
            "category": "Quality Analysis",
            "queries": [
                "SELECT check_type, result, COUNT(*) FROM quality_checks GROUP BY check_type, result",
                "SELECT * FROM quality_checks WHERE result = 'FAIL'",
                "SELECT w.customer, COUNT(CASE WHEN q.result = 'FAIL' THEN 1 END) as failures, COUNT(*) as total_checks FROM quality_checks q JOIN workorders w ON q.workorder_id = w.workorder_id GROUP BY w.customer"
            ]
        },
        {
            "category": "Machine and Tool Management",
            "queries": [
                "SELECT * FROM machines WHERE status = 'OPERATIONAL'",
                "SELECT * FROM tools WHERE current_life_percentage < 20",
                "SELECT tool_type, AVG(current_life_percentage) as avg_life FROM tools GROUP BY tool_type",
                "SELECT m.machine_name, COUNT(o.operation_id) as operation_count FROM machines m LEFT JOIN operations o ON m.machine_id = o.machine_id GROUP BY m.machine_id"
            ]
        },
        {
            "category": "Production Events and OEE",
            "queries": [
                "SELECT event_type, COUNT(*) FROM production_events GROUP BY event_type",
                "SELECT machine_id, SUM(CASE WHEN event_type IN ('STOP', 'PAUSE', 'MAINTENANCE') THEN duration_minutes ELSE 0 END) as total_downtime FROM production_events GROUP BY machine_id",
                "SELECT * FROM production_events WHERE event_type = 'ALARM' ORDER BY event_timestamp DESC"
            ]
        },
        {
            "category": "Material Inventory",
            "queries": [
                "SELECT * FROM materials WHERE stock_quantity < minimum_stock",
                "SELECT material_type, SUM(stock_quantity) as total_stock FROM materials GROUP BY material_type"
            ]
        }
    ]


def get_date_ranges(conn: sqlite3.Connection) -> Dict[str, Any]:
    """Get date ranges in database"""
    ranges = {}
    try:
        # Workorder dates
        cursor = conn.execute("SELECT MIN(planned_start_date), MAX(planned_start_date) FROM workorders WHERE planned_start_date IS NOT NULL")
        row = cursor.fetchone()
        if row[0]:
            ranges["workorders_planned_dates"] = {"min": row[0], "max": row[1]}
        
        # Production events
        cursor = conn.execute("SELECT MIN(event_timestamp), MAX(event_timestamp) FROM production_events")
        row = cursor.fetchone()
        if row[0]:
            ranges["production_events"] = {"min": row[0], "max": row[1]}
    except:
        pass
    return ranges


def get_value_ranges(conn: sqlite3.Connection) -> Dict[str, Any]:
    """Get value ranges for numeric columns"""
    ranges = {}
    try:
        cursor = conn.execute("SELECT MIN(cycle_time_minutes), MAX(cycle_time_minutes), AVG(cycle_time_minutes) FROM operations WHERE cycle_time_minutes IS NOT NULL")
        row = cursor.fetchone()
        if row[0]:
            ranges["operations_cycle_time"] = {"min": row[0], "max": row[1], "avg": row[2]}
    except:
        pass
    return ranges


# Tool implementations
def query_workorders(status: Optional[str] = None, customer: Optional[str] = None,
                     priority: Optional[int] = None, limit: int = 50) -> Dict[str, Any]:
    """Query workorders with optional filters"""
    conn = get_db_connection()
    try:
        query = "SELECT * FROM workorders WHERE 1=1"
        params = []
        
        if status:
            query += " AND status = ?"
            params.append(status)
        if customer:
            query += " AND customer = ?"
            params.append(customer)
        if priority:
            query += " AND priority = ?"
            params.append(priority)
        
        query += " ORDER BY workorder_id LIMIT ?"
        params.append(limit)
        
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()
        
        workorders = [dict(row) for row in rows]
        
        # Get summary statistics
        cursor = conn.execute("SELECT COUNT(*) as total, COUNT(CASE WHEN status = 'IN_PROGRESS' THEN 1 END) as in_progress FROM workorders")
        stats = dict(cursor.fetchone())
        
        return {
            "workorders": workorders,
            "count": len(workorders),
            "statistics": stats
        }
    finally:
        conn.close()


def query_operations(workorder_id: Optional[int] = None, machine_id: Optional[int] = None,
                     status: Optional[str] = None, limit: int = 50) -> Dict[str, Any]:
    """Query operations with optional filters"""
    conn = get_db_connection()
    try:
        query = """
            SELECT o.*, w.workorder_number, m.machine_name, t.tool_number
            FROM operations o
            LEFT JOIN workorders w ON o.workorder_id = w.workorder_id
            LEFT JOIN machines m ON o.machine_id = m.machine_id
            LEFT JOIN tools t ON o.tool_id = t.tool_id
            WHERE 1=1
        """
        params = []
        
        if workorder_id:
            query += " AND o.workorder_id = ?"
            params.append(workorder_id)
        if machine_id:
            query += " AND o.machine_id = ?"
            params.append(machine_id)
        if status:
            query += " AND o.status = ?"
            params.append(status)
        
        query += " ORDER BY o.workorder_id, o.operation_sequence LIMIT ?"
        params.append(limit)
        
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()
        
        operations = [dict(row) for row in rows]
        
        return {
            "operations": operations,
            "count": len(operations)
        }
    finally:
        conn.close()


def query_quality_checks(workorder_id: Optional[int] = None, result: Optional[str] = None,
                         check_type: Optional[str] = None, limit: int = 50) -> Dict[str, Any]:
    """Query quality checks with optional filters"""
    conn = get_db_connection()
    try:
        query = """
            SELECT q.*, w.workorder_number, o.operation_name
            FROM quality_checks q
            LEFT JOIN workorders w ON q.workorder_id = w.workorder_id
            LEFT JOIN operations o ON q.operation_id = o.operation_id
            WHERE 1=1
        """
        params = []
        
        if workorder_id:
            query += " AND q.workorder_id = ?"
            params.append(workorder_id)
        if result:
            query += " AND q.result = ?"
            params.append(result)
        if check_type:
            query += " AND q.check_type = ?"
            params.append(check_type)
        
        query += " ORDER BY q.checked_at DESC LIMIT ?"
        params.append(limit)
        
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()
        
        checks = [dict(row) for row in rows]
        
        # Get pass rate
        cursor = conn.execute("""
            SELECT result, COUNT(*) as count 
            FROM quality_checks 
            WHERE 1=1
        """ + (" AND workorder_id = ?" if workorder_id else ""), 
        ([workorder_id] if workorder_id else []))
        pass_rates = {row[0]: row[1] for row in cursor.fetchall()}
        
        return {
            "quality_checks": checks,
            "count": len(checks),
            "pass_rates": pass_rates
        }
    finally:
        conn.close()


def query_machine_status(machine_id: Optional[int] = None,
                         work_center: Optional[str] = None) -> Dict[str, Any]:
    """Query machine status and utilization"""
    conn = get_db_connection()
    try:
        query = "SELECT * FROM machines WHERE 1=1"
        params = []
        
        if machine_id:
            query += " AND machine_id = ?"
            params.append(machine_id)
        if work_center:
            query += " AND work_center = ?"
            params.append(work_center)
        
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()
        
        machines = []
        for row in rows:
            machine = dict(row)
            machine_id = machine["machine_id"]
            
            # Get recent events
            cursor2 = conn.execute("""
                SELECT event_type, event_timestamp, duration_minutes
                FROM production_events
                WHERE machine_id = ?
                ORDER BY event_timestamp DESC
                LIMIT 10
            """, (machine_id,))
            machine["recent_events"] = [dict(e) for e in cursor2.fetchall()]
            
            # Get operation count
            cursor2 = conn.execute("""
                SELECT COUNT(*) as operation_count
                FROM operations
                WHERE machine_id = ?
            """, (machine_id,))
            machine["operation_count"] = cursor2.fetchone()[0]
            
            machines.append(machine)
        
        return {
            "machines": machines,
            "count": len(machines)
        }
    finally:
        conn.close()


def query_production_events(event_type: Optional[str] = None, machine_id: Optional[int] = None,
                            start_date: Optional[str] = None, end_date: Optional[str] = None,
                            limit: int = 100) -> Dict[str, Any]:
    """Query production events with optional filters"""
    conn = get_db_connection()
    try:
        query = """
            SELECT e.*, m.machine_name, w.workorder_number
            FROM production_events e
            LEFT JOIN machines m ON e.machine_id = m.machine_id
            LEFT JOIN workorders w ON e.workorder_id = w.workorder_id
            WHERE 1=1
        """
        params = []
        
        if event_type:
            query += " AND e.event_type = ?"
            params.append(event_type)
        if machine_id:
            query += " AND e.machine_id = ?"
            params.append(machine_id)
        if start_date:
            query += " AND e.event_timestamp >= ?"
            params.append(start_date)
        if end_date:
            query += " AND e.event_timestamp <= ?"
            params.append(end_date)
        
        query += " ORDER BY e.event_timestamp DESC LIMIT ?"
        params.append(limit)
        
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()
        
        events = [dict(row) for row in rows]
        
        return {
            "events": events,
            "count": len(events)
        }
    finally:
        conn.close()


def execute_custom_query(sql_query: str) -> Dict[str, Any]:
    """Execute a custom SQL query (read-only, SELECT only)"""
    # Security validation
    query_upper = sql_query.strip().upper()
    
    # Must start with SELECT
    if not query_upper.startswith("SELECT"):
        return {"error": "Only SELECT queries are allowed. Query must start with SELECT."}
    
    # Block write operations
    forbidden_keywords = [
        "DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE",
        "TRUNCATE", "REPLACE", "EXEC", "EXECUTE", "CALL"
    ]
    
    for keyword in forbidden_keywords:
        if keyword in query_upper:
            return {"error": f"Forbidden keyword detected: {keyword}. Only SELECT queries are allowed."}
    
    # Limit query complexity (basic check)
    if query_upper.count("SELECT") > 5:
        return {"error": "Query too complex. Maximum 5 SELECT statements allowed."}
    
    conn = get_db_connection()
    try:
        # Set read-only mode
        conn.execute("PRAGMA query_only = ON")
        
        # Execute with timeout (SQLite doesn't support timeout directly, but we can use a simple approach)
        cursor = conn.execute(sql_query)
        columns = [desc[0] for desc in cursor.description]
        
        # Limit results to 1000 rows
        rows = cursor.fetchmany(1000)
        
        return {
            "columns": columns,
            "rows": [list(row) for row in rows],
            "row_count": len(rows),
            "query": sql_query,
            "note": "Results limited to 1000 rows. Use WHERE clauses to filter if needed."
        }
    except sqlite3.Error as e:
        return {"error": f"SQL error: {str(e)}"}
    except Exception as e:
        return {"error": f"Error executing query: {str(e)}"}
    finally:
        conn.close()


def get_kpi_summary(date_from: Optional[str] = None,
                    date_to: Optional[str] = None) -> Dict[str, Any]:
    """Calculate manufacturing KPIs"""
    conn = get_db_connection()
    try:
        kpis = {}
        
        # Quality rate
        cursor = conn.execute("""
            SELECT 
                COUNT(*) as total,
                COUNT(CASE WHEN result = 'PASS' THEN 1 END) as passed
            FROM quality_checks
        """)
        row = cursor.fetchone()
        if row[0] > 0:
            kpis["quality_rate"] = {
                "pass_rate_percent": round((row[1] / row[0]) * 100, 2),
                "total_checks": row[0],
                "passed": row[1],
                "failed": row[0] - row[1]
            }
        
        # Machine utilization
        cursor = conn.execute("""
            SELECT 
                COUNT(DISTINCT m.machine_id) as total_machines,
                COUNT(DISTINCT o.machine_id) as machines_in_use
            FROM machines m
            LEFT JOIN operations o ON m.machine_id = o.machine_id AND o.status = 'RUNNING'
        """)
        row = cursor.fetchone()
        if row[0] > 0:
            kpis["machine_utilization"] = {
                "utilization_percent": round((row[1] / row[0]) * 100, 2),
                "total_machines": row[0],
                "machines_in_use": row[1]
            }
        
        # Throughput (parts per day approximation)
        cursor = conn.execute("""
            SELECT SUM(quantity_completed) as total_completed
            FROM workorders
            WHERE status = 'COMPLETED'
        """)
        row = cursor.fetchone()
        kpis["throughput"] = {
            "total_parts_completed": row[0] or 0
        }
        
        # Average cycle time
        cursor = conn.execute("""
            SELECT AVG(cycle_time_minutes) as avg_cycle_time
            FROM operations
            WHERE status = 'COMPLETED' AND cycle_time_minutes IS NOT NULL
        """)
        row = cursor.fetchone()
        if row[0]:
            kpis["average_cycle_time"] = {
                "minutes": round(row[0], 2)
            }
        
        # Downtime
        cursor = conn.execute("""
            SELECT SUM(duration_minutes) as total_downtime
            FROM production_events
            WHERE event_type IN ('STOP', 'PAUSE', 'MAINTENANCE')
        """)
        row = cursor.fetchone()
        kpis["downtime"] = {
            "total_minutes": round(row[0] or 0, 2),
            "total_hours": round((row[0] or 0) / 60, 2)
        }
        
        return {
            "kpis": kpis,
            "calculated_at": datetime.now().isoformat()
        }
    finally:
        conn.close()


def get_tool_usage(tool_id: Optional[int] = None, limit: int = 20) -> Dict[str, Any]:
    """Get tool usage statistics"""
    conn = get_db_connection()
    try:
        if tool_id:
            query = "SELECT * FROM tools WHERE tool_id = ?"
            cursor = conn.execute(query, (tool_id,))
            tools = [dict(row) for row in cursor.fetchall()]
        else:
            query = "SELECT * FROM tools ORDER BY current_life_percentage LIMIT ?"
            cursor = conn.execute(query, (limit,))
            tools = [dict(row) for row in cursor.fetchall()]
        
        # Get usage statistics
        for tool in tools:
            tool_id = tool["tool_id"]
            cursor2 = conn.execute("""
                SELECT COUNT(*) as usage_count
                FROM operations
                WHERE tool_id = ?
            """, (tool_id,))
            tool["usage_count"] = cursor2.fetchone()[0]
        
        return {
            "tools": tools,
            "count": len(tools)
        }
    finally:
        conn.close()


def get_material_inventory(low_stock_only: bool = False) -> Dict[str, Any]:
    """Get material inventory levels"""
    conn = get_db_connection()
    try:
        if low_stock_only:
            query = """
                SELECT * FROM materials
                WHERE stock_quantity < minimum_stock
                ORDER BY (stock_quantity / minimum_stock) ASC
            """
        else:
            query = "SELECT * FROM materials ORDER BY material_code"
        
        cursor = conn.execute(query)
        materials = [dict(row) for row in cursor.fetchall()]
        
        # Add reorder flag
        for material in materials:
            material["needs_reorder"] = material["stock_quantity"] < material["minimum_stock"]
        
        return {
            "materials": materials,
            "count": len(materials),
            "low_stock_count": sum(1 for m in materials if m["needs_reorder"])
        }
    finally:
        conn.close()


# MCP Server Handlers
@server.list_tools()
async def list_tools() -> List[Tool]:
    """List all available MCP tools"""
    return [
        Tool(
            name="get_schema",
            description=(
                "Get EXTREMELY comprehensive database schema including all tables, columns, "
                "data types, constraints, relationships, foreign keys, indexes, sample queries, "
                "value constraints, example values, and business context. "
                "THIS IS THE PRIMARY TOOL - Call this FIRST to understand the database structure. "
                "Returns detailed information that AI agents need to effectively query the database."
            ),
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="query_workorders",
            description="Query manufacturing workorders with optional filters for status, customer, and priority",
            inputSchema={
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "description": "Filter by workorder status: RELEASED, IN_PROGRESS, COMPLETED, ON_HOLD, CANCELLED"
                    },
                    "customer": {
                        "type": "string",
                        "description": "Filter by customer name (e.g., Airbus, ASML, Thales)"
                    },
                    "priority": {
                        "type": "integer",
                        "description": "Filter by priority level (1-5, where 1 is highest)"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results to return",
                        "default": 50
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="query_operations",
            description="Query manufacturing operations with optional filters for workorder, machine, and status",
            inputSchema={
                "type": "object",
                "properties": {
                    "workorder_id": {
                        "type": "integer",
                        "description": "Filter by workorder ID"
                    },
                    "machine_id": {
                        "type": "integer",
                        "description": "Filter by machine ID"
                    },
                    "status": {
                        "type": "string",
                        "description": "Filter by operation status: PENDING, SETUP, RUNNING, COMPLETED, PAUSED"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results to return",
                        "default": 50
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="query_quality_checks",
            description="Query quality inspection results with optional filters",
            inputSchema={
                "type": "object",
                "properties": {
                    "workorder_id": {
                        "type": "integer",
                        "description": "Filter by workorder ID"
                    },
                    "result": {
                        "type": "string",
                        "description": "Filter by result: PASS, FAIL, CONDITIONAL"
                    },
                    "check_type": {
                        "type": "string",
                        "description": "Filter by check type: DIMENSIONAL, VISUAL, CMM, SURFACE_FINISH, HARDNESS, ROUNDNESS"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results to return",
                        "default": 50
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="query_machine_status",
            description="Query machine status, utilization, and recent events",
            inputSchema={
                "type": "object",
                "properties": {
                    "machine_id": {
                        "type": "integer",
                        "description": "Filter by specific machine ID"
                    },
                    "work_center": {
                        "type": "string",
                        "description": "Filter by work center code"
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="query_production_events",
            description="Query production event log with optional filters",
            inputSchema={
                "type": "object",
                "properties": {
                    "event_type": {
                        "type": "string",
                        "description": "Filter by event type: START, STOP, PAUSE, TOOL_CHANGE, ALARM, MAINTENANCE, QUALITY_HOLD"
                    },
                    "machine_id": {
                        "type": "integer",
                        "description": "Filter by machine ID"
                    },
                    "start_date": {
                        "type": "string",
                        "description": "Filter events from this date (ISO 8601 format)"
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Filter events until this date (ISO 8601 format)"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results to return",
                        "default": 100
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="execute_custom_query",
            description=(
                "Execute a custom SQL SELECT query. Read-only mode. "
                "Useful for complex analysis, aggregations, and joins. "
                "Only SELECT queries are allowed. Results limited to 1000 rows."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "sql_query": {
                        "type": "string",
                        "description": "SQL SELECT query to execute"
                    }
                },
                "required": ["sql_query"]
            }
        ),
        Tool(
            name="get_kpi_summary",
            description="Calculate key performance indicators: quality rate, machine utilization, throughput, cycle time, downtime",
            inputSchema={
                "type": "object",
                "properties": {
                    "date_from": {
                        "type": "string",
                        "description": "Start date for KPI calculation (ISO 8601, optional)"
                    },
                    "date_to": {
                        "type": "string",
                        "description": "End date for KPI calculation (ISO 8601, optional)"
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="get_tool_usage",
            description="Get tool usage statistics and life remaining",
            inputSchema={
                "type": "object",
                "properties": {
                    "tool_id": {
                        "type": "integer",
                        "description": "Filter by specific tool ID"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results to return",
                        "default": 20
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="get_material_inventory",
            description="Get material inventory levels with reorder alerts",
            inputSchema={
                "type": "object",
                "properties": {
                    "low_stock_only": {
                        "type": "boolean",
                        "description": "Only return materials below minimum stock level",
                        "default": False
                    }
                },
                "required": []
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> List[TextContent]:
    """Route tool calls to appropriate handlers"""
    try:
        if name == "get_schema":
            result = get_schema()
        elif name == "query_workorders":
            result = query_workorders(**arguments)
        elif name == "query_operations":
            result = query_operations(**arguments)
        elif name == "query_quality_checks":
            result = query_quality_checks(**arguments)
        elif name == "query_machine_status":
            result = query_machine_status(**arguments)
        elif name == "query_production_events":
            result = query_production_events(**arguments)
        elif name == "execute_custom_query":
            result = execute_custom_query(**arguments)
        elif name == "get_kpi_summary":
            result = get_kpi_summary(**arguments)
        elif name == "get_tool_usage":
            result = get_tool_usage(**arguments)
        elif name == "get_material_inventory":
            result = get_material_inventory(**arguments)
        else:
            result = {"error": f"Unknown tool: {name}"}
        
        return [TextContent(type="text", text=json.dumps(result, indent=2, default=str))]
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

