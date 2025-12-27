#!/usr/bin/env python3
"""
MES Database Initialization Script
Creates SQLite database with comprehensive schema and realistic sample data
for aerospace and semiconductor manufacturing operations.
"""

import sqlite3
from datetime import datetime, timedelta
import random
import json
import os
from typing import Dict, List, Any

DB_PATH = "mes_database.db"
SCHEMA_DOCS_PATH = "schema_docs.json"

# Realistic manufacturing data constants
CUSTOMERS = [
    "Airbus", "ASML", "Thales", "Philips", "Safran", "GKN Aerospace",
    "Boeing", "Lockheed Martin", "Northrop Grumman", "Raytheon",
    "TSMC", "Intel", "Samsung", "Applied Materials", "Lam Research"
]

MATERIAL_TYPES = [
    "ALUMINUM_7075", "ALUMINUM_6061", "STEEL_316L", "STEEL_17-4PH",
    "TITANIUM_TI6AL4V", "INCONEL_718", "STAINLESS_304", "BRASS_C360",
    "SILICON_WAFER_300MM", "SILICON_WAFER_200MM", "GALLIUM_ARSENIDE",
    "SILICON_CARBIDE", "QUARTZ", "CERAMIC_AL2O3"
]

MACHINE_TYPES = ["CNC_MILL", "CNC_LATHE", "GRINDING", "INSPECTION", "EDM", "WATERJET"]
MACHINE_STATUSES = ["OPERATIONAL", "MAINTENANCE", "IDLE", "DOWN"]
TOOL_TYPES = ["END_MILL", "DRILL", "BORING_BAR", "TURNING_INSERT", "REAMER", "TAP", "THREAD_MILL"]
TOOL_MATERIALS = ["CARBIDE", "HSS", "CERAMIC", "DIAMOND"]
TOOL_COATINGS = ["TiN", "TiAlN", "DLC", "UNCOATED", "AlCrN"]
TOOL_STATUSES = ["AVAILABLE", "IN_USE", "WORN", "BROKEN"]

WORKORDER_STATUSES = ["RELEASED", "IN_PROGRESS", "COMPLETED", "ON_HOLD", "CANCELLED"]
OPERATION_STATUSES = ["PENDING", "SETUP", "RUNNING", "COMPLETED", "PAUSED"]
QUALITY_CHECK_TYPES = ["DIMENSIONAL", "VISUAL", "CMM", "SURFACE_FINISH", "HARDNESS", "ROUNDNESS"]
QUALITY_RESULTS = ["PASS", "FAIL", "CONDITIONAL"]
EVENT_TYPES = ["START", "STOP", "PAUSE", "TOOL_CHANGE", "ALARM", "MAINTENANCE", "QUALITY_HOLD"]

OPERATORS = [f"OP{i:03d}" for i in range(1, 21)]
INSPECTORS = [f"QC{i:03d}" for i in range(1, 11)]


def create_database() -> sqlite3.Connection:
    """Create MES database with schema and sample data"""
    # Remove existing database if present
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    
    print("Creating database schema...")
    create_tables(conn)
    create_indexes(conn)
    
    print("Inserting sample data...")
    insert_sample_data(conn)
    
    print("Generating schema documentation...")
    generate_schema_docs(conn)
    
    conn.commit()
    print(f"\n✓ Database created successfully: {DB_PATH}")
    print(f"✓ Schema documentation generated: {SCHEMA_DOCS_PATH}")
    
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create all database tables"""
    
    # Machines table
    conn.execute("""
        CREATE TABLE machines (
            machine_id INTEGER PRIMARY KEY AUTOINCREMENT,
            machine_name TEXT NOT NULL,
            machine_type TEXT NOT NULL,
            work_center TEXT,
            status TEXT NOT NULL,
            max_spindle_speed_rpm INTEGER,
            max_feed_rate_mm_min INTEGER,
            installation_date TEXT,
            last_maintenance_date TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Tools table
    conn.execute("""
        CREATE TABLE tools (
            tool_id INTEGER PRIMARY KEY AUTOINCREMENT,
            tool_number TEXT UNIQUE NOT NULL,
            tool_type TEXT NOT NULL,
            diameter_mm REAL,
            length_mm REAL,
            material TEXT,
            coating TEXT,
            max_speed_rpm INTEGER,
            manufacturer TEXT,
            cost_eur REAL,
            current_life_percentage INTEGER,
            status TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Materials table
    conn.execute("""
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
        )
    """)
    
    # Workorders table
    conn.execute("""
        CREATE TABLE workorders (
            workorder_id INTEGER PRIMARY KEY AUTOINCREMENT,
            workorder_number TEXT UNIQUE NOT NULL,
            part_number TEXT NOT NULL,
            part_name TEXT,
            customer TEXT,
            quantity_ordered INTEGER NOT NULL,
            quantity_completed INTEGER DEFAULT 0,
            quantity_scrapped INTEGER DEFAULT 0,
            priority INTEGER,
            status TEXT NOT NULL,
            planned_start_date TEXT,
            planned_end_date TEXT,
            actual_start_date TEXT,
            actual_end_date TEXT,
            material_type TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Operations table
    conn.execute("""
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
            status TEXT NOT NULL,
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
        )
    """)
    
    # Quality checks table
    conn.execute("""
        CREATE TABLE quality_checks (
            check_id INTEGER PRIMARY KEY AUTOINCREMENT,
            workorder_id INTEGER NOT NULL,
            operation_id INTEGER,
            check_type TEXT NOT NULL,
            dimension_name TEXT,
            nominal_value REAL,
            measured_value REAL,
            tolerance_plus REAL,
            tolerance_minus REAL,
            result TEXT NOT NULL,
            inspector_id TEXT,
            checked_at TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (workorder_id) REFERENCES workorders(workorder_id),
            FOREIGN KEY (operation_id) REFERENCES operations(operation_id)
        )
    """)
    
    # Production events table
    conn.execute("""
        CREATE TABLE production_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            workorder_id INTEGER,
            operation_id INTEGER,
            machine_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            event_timestamp TEXT NOT NULL,
            duration_minutes REAL,
            reason_code TEXT,
            description TEXT,
            operator_id TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (workorder_id) REFERENCES workorders(workorder_id),
            FOREIGN KEY (operation_id) REFERENCES operations(operation_id),
            FOREIGN KEY (machine_id) REFERENCES machines(machine_id)
        )
    """)
    
    print("  ✓ Created 7 tables")


def create_indexes(conn: sqlite3.Connection):
    """Create indexes for performance"""
    indexes = [
        "CREATE INDEX idx_operations_workorder ON operations(workorder_id)",
        "CREATE INDEX idx_operations_machine ON operations(machine_id)",
        "CREATE INDEX idx_operations_status ON operations(status)",
        "CREATE INDEX idx_quality_workorder ON quality_checks(workorder_id)",
        "CREATE INDEX idx_quality_result ON quality_checks(result)",
        "CREATE INDEX idx_events_machine ON production_events(machine_id)",
        "CREATE INDEX idx_events_timestamp ON production_events(event_timestamp)",
        "CREATE INDEX idx_workorders_status ON workorders(status)",
        "CREATE INDEX idx_workorders_customer ON workorders(customer)",
    ]
    
    for idx_sql in indexes:
        conn.execute(idx_sql)
    
    print("  ✓ Created 9 indexes")


def insert_sample_data(conn: sqlite3.Connection):
    """Insert realistic sample data"""
    machines = insert_machines(conn)
    tools = insert_tools(conn)
    materials = insert_materials(conn)
    workorders = insert_workorders(conn, materials)
    operations = insert_operations(conn, workorders, machines, tools)
    insert_quality_checks(conn, workorders, operations)
    insert_production_events(conn, workorders, operations, machines)


def insert_machines(conn: sqlite3.Connection) -> List[int]:
    """Insert 20+ machines"""
    machines_data = []
    work_centers = ["MC-01", "MC-02", "MC-03", "LC-01", "LC-02", "GR-01", "INS-01", "EDM-01"]
    
    machine_names = [
        "HAAS_VF-2", "HAAS_VF-4", "MAZAK_VTC-200", "DMG_MORI_DMU_50",
        "OKUMA_MB-4000", "FANUC_ROBODRILL", "MAKINO_A51", "HERMLE_C42",
        "HAAS_ST-20", "MAZAK_QT-250", "OKUMA_LB3000", "DMG_MORI_NLX2500",
        "JUNG_GRINDER_500", "KAPP_GRINDER", "STUDER_S33",
        "ZEISS_CONTURA", "MITUTOYO_CMM", "RENISHAW_CMM",
        "AGIE_EDM_350", "WATERJET_FLOW_5AX"
    ]
    
    base_date = datetime(2020, 1, 1)
    
    for i, name in enumerate(machine_names):
        machine_type = random.choice(MACHINE_TYPES)
        status = random.choices(
            MACHINE_STATUSES,
            weights=[70, 10, 15, 5]  # 70% operational, 10% maintenance, etc.
        )[0]
        
        # Realistic specs based on machine type
        if "MILL" in machine_type or "LATHE" in machine_type:
            max_spindle = random.randint(3000, 12000)
            max_feed = random.randint(500, 2000)
        elif "GRIND" in machine_type:
            max_spindle = random.randint(1000, 5000)
            max_feed = random.randint(100, 500)
        else:
            max_spindle = None
            max_feed = None
        
        install_date = (base_date + timedelta(days=random.randint(0, 1500))).isoformat()
        last_maint = (datetime.now() - timedelta(days=random.randint(0, 90))).isoformat()
        
        cursor = conn.execute("""
            INSERT INTO machines (
                machine_name, machine_type, work_center, status,
                max_spindle_speed_rpm, max_feed_rate_mm_min,
                installation_date, last_maintenance_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name, machine_type, random.choice(work_centers), status,
            max_spindle, max_feed, install_date, last_maint
        ))
        machines_data.append(cursor.lastrowid)
    
    print(f"  ✓ Inserted {len(machines_data)} machines")
    return machines_data


def insert_tools(conn: sqlite3.Connection) -> List[int]:
    """Insert 50+ tools"""
    tools_data = []
    manufacturers = ["Sandvik", "Kennametal", "Iscar", "Walter", "Seco", "Mitsubishi"]
    
    for i in range(50):
        tool_type = random.choice(TOOL_TYPES)
        tool_number = f"T{random.randint(1000, 9999):04d}"
        
        # Realistic dimensions based on tool type
        if "MILL" in tool_type or "DRILL" in tool_type:
            diameter = round(random.uniform(2.0, 25.0), 2)
            length = round(random.uniform(50.0, 150.0), 2)
        elif "BORING" in tool_type:
            diameter = round(random.uniform(10.0, 50.0), 2)
            length = round(random.uniform(100.0, 300.0), 2)
        else:
            diameter = round(random.uniform(5.0, 20.0), 2)
            length = round(random.uniform(30.0, 100.0), 2)
        
        material = random.choice(TOOL_MATERIALS)
        coating = random.choice(TOOL_COATINGS)
        max_speed = random.randint(500, 8000)
        cost = round(random.uniform(50.0, 500.0), 2)
        life = random.randint(0, 100)
        
        status = random.choices(
            TOOL_STATUSES,
            weights=[60, 20, 15, 5]  # 60% available, 20% in use, etc.
        )[0]
        
        cursor = conn.execute("""
            INSERT INTO tools (
                tool_number, tool_type, diameter_mm, length_mm,
                material, coating, max_speed_rpm, manufacturer,
                cost_eur, current_life_percentage, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            tool_number, tool_type, diameter, length,
            material, coating, max_speed, random.choice(manufacturers),
            cost, life, status
        ))
        tools_data.append(cursor.lastrowid)
    
    print(f"  ✓ Inserted {len(tools_data)} tools")
    return tools_data


def insert_materials(conn: sqlite3.Connection) -> List[int]:
    """Insert 25+ materials"""
    materials_data = []
    suppliers = ["Alcoa", "Arconic", "Carpenter", "ATI", "Sandvik", "TIMET", "VSMPO", "AMG", "Constellium"]
    
    # Add additional material types for variety
    extended_material_types = MATERIAL_TYPES + [
        "ALUMINUM_2024", "STEEL_4340", "STAINLESS_316", "BRONZE_C932",
        "COPPER_C110", "MAGNESIUM_AZ31", "NICKEL_625", "HASTELLOY_C276",
        "SILICON_WAFER_150MM", "GALLIUM_NITRIDE", "INDIUM_PHOSPHIDE"
    ]
    
    for i, mat_type in enumerate(extended_material_types):
        material_code = f"MAT-{i+1:03d}"
        material_name = mat_type.replace("_", " ")
        
        # Realistic costs (EUR per kg or per unit)
        if "WAFER" in mat_type:
            unit_cost = round(random.uniform(100.0, 500.0), 2)
            stock = random.randint(10, 100)
            min_stock = 20
        elif "TITANIUM" in mat_type or "INCONEL" in mat_type or "HASTELLOY" in mat_type:
            unit_cost = round(random.uniform(50.0, 150.0), 2)
            stock = round(random.uniform(100.0, 1000.0), 2)
            min_stock = 200.0
        else:
            unit_cost = round(random.uniform(5.0, 50.0), 2)
            stock = round(random.uniform(500.0, 5000.0), 2)
            min_stock = 500.0
        
        location = f"WH-{random.randint(1, 5)}-A{random.randint(1, 10)}"
        last_received = (datetime.now() - timedelta(days=random.randint(0, 180))).isoformat()
        
        cursor = conn.execute("""
            INSERT INTO materials (
                material_code, material_name, material_type, supplier,
                unit_cost_eur, stock_quantity, minimum_stock,
                location, last_received_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            material_code, material_name, mat_type, random.choice(suppliers),
            unit_cost, stock, min_stock, location, last_received
        ))
        materials_data.append(cursor.lastrowid)
    
    print(f"  ✓ Inserted {len(materials_data)} materials")
    return materials_data


def insert_workorders(conn: sqlite3.Connection, materials: List[int]) -> List[int]:
    """Insert 30+ workorders"""
    workorders_data = []
    base_date = datetime.now() - timedelta(days=180)
    
    part_prefixes = ["AER", "SMC", "AVI", "SEM", "OPT", "MEC"]
    
    for i in range(30):
        wo_number = f"WO-2024-{i+1:04d}"
        prefix = random.choice(part_prefixes)
        part_num = f"{prefix}-{random.randint(1000, 9999)}-{random.randint(1, 99):02d}"
        part_name = f"{prefix} Component {random.randint(1, 50)}"
        
        customer = random.choice(CUSTOMERS)
        qty_ordered = random.randint(10, 500)
        qty_completed = random.randint(0, qty_ordered)
        qty_scrapped = random.randint(0, max(0, qty_ordered - qty_completed))
        
        priority = random.randint(1, 5)
        status = random.choices(
            WORKORDER_STATUSES,
            weights=[20, 30, 30, 10, 10]  # More in progress and completed
        )[0]
        
        planned_start = (base_date + timedelta(days=random.randint(0, 150))).isoformat()
        planned_end = (datetime.fromisoformat(planned_start) + timedelta(days=random.randint(5, 30))).isoformat()
        
        actual_start = None
        actual_end = None
        if status in ["IN_PROGRESS", "COMPLETED"]:
            actual_start = (datetime.fromisoformat(planned_start) + timedelta(days=random.randint(0, 5))).isoformat()
        if status == "COMPLETED":
            actual_end = (datetime.fromisoformat(actual_start) + timedelta(days=random.randint(3, 25))).isoformat()
        
        material_type = random.choice(MATERIAL_TYPES)
        
        cursor = conn.execute("""
            INSERT INTO workorders (
                workorder_number, part_number, part_name, customer,
                quantity_ordered, quantity_completed, quantity_scrapped,
                priority, status, planned_start_date, planned_end_date,
                actual_start_date, actual_end_date, material_type
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            wo_number, part_num, part_name, customer,
            qty_ordered, qty_completed, qty_scrapped,
            priority, status, planned_start, planned_end,
            actual_start, actual_end, material_type
        ))
        workorders_data.append(cursor.lastrowid)
    
    print(f"  ✓ Inserted {len(workorders_data)} workorders")
    return workorders_data


def insert_operations(conn: sqlite3.Connection, workorders: List[int],
                     machines: List[int], tools: List[int]) -> List[int]:
    """Insert 100+ operations"""
    operations_data = []
    operation_names = [
        "Rough Mill", "Finish Mill", "Drill Holes", "Tap Threads",
        "Turn OD", "Turn ID", "Face", "Bore", "Grind Surface",
        "Deburr", "Inspect", "Heat Treat", "Anodize", "Plate"
    ]
    
    for wo_id in workorders:
        num_ops = random.randint(2, 6)  # 2-6 operations per workorder
        
        for seq in range(1, num_ops + 1):
            op_name = random.choice(operation_names)
            machine_id = random.choice(machines) if random.random() > 0.1 else None
            tool_id = random.choice(tools) if random.random() > 0.2 else None
            
            setup_time = round(random.uniform(15.0, 60.0), 2)
            cycle_time = round(random.uniform(2.0, 30.0), 2)
            
            # Get workorder quantity
            cursor = conn.execute("SELECT quantity_ordered FROM workorders WHERE workorder_id = ?", (wo_id,))
            qty_ordered = cursor.fetchone()[0]
            planned_qty = qty_ordered
            completed_qty = random.randint(0, planned_qty)
            
            status = random.choices(
                OPERATION_STATUSES,
                weights=[10, 10, 20, 50, 10]
            )[0]
            
            operator = random.choice(OPERATORS) if status != "PENDING" else None
            
            spindle_speed = random.randint(500, 8000) if machine_id else None
            feed_rate = random.randint(50, 1500) if machine_id else None
            depth_of_cut = round(random.uniform(0.1, 5.0), 2) if machine_id else None
            
            started_at = None
            completed_at = None
            if status in ["SETUP", "RUNNING", "COMPLETED"]:
                started_at = (datetime.now() - timedelta(days=random.randint(0, 30))).isoformat()
            if status == "COMPLETED":
                completed_at = (datetime.fromisoformat(started_at) + timedelta(hours=random.randint(1, 48))).isoformat()
            
            cursor = conn.execute("""
                INSERT INTO operations (
                    workorder_id, operation_sequence, operation_name,
                    machine_id, tool_id, setup_time_minutes, cycle_time_minutes,
                    planned_quantity, completed_quantity, status, operator_id,
                    spindle_speed_rpm, feed_rate_mm_min, depth_of_cut_mm,
                    started_at, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                wo_id, seq, op_name, machine_id, tool_id,
                setup_time, cycle_time, planned_qty, completed_qty,
                status, operator, spindle_speed, feed_rate, depth_of_cut,
                started_at, completed_at
            ))
            operations_data.append(cursor.lastrowid)
    
    print(f"  ✓ Inserted {len(operations_data)} operations")
    return operations_data


def insert_quality_checks(conn: sqlite3.Connection, workorders: List[int],
                          operations: List[int]):
    """Insert 80+ quality checks"""
    dimensions = ["Length", "Width", "Height", "Diameter", "Hole_Diameter",
                  "Surface_Finish", "Roundness", "Flatness", "Parallelism"]
    
    for i in range(80):
        wo_id = random.choice(workorders)
        op_id = random.choice(operations) if random.random() > 0.3 else None
        
        check_type = random.choice(QUALITY_CHECK_TYPES)
        dimension = random.choice(dimensions) if check_type == "DIMENSIONAL" else None
        
        # Realistic tolerances for aerospace/semiconductor
        if dimension:
            nominal = round(random.uniform(10.0, 100.0), 3)
            tolerance = round(random.uniform(0.01, 0.1), 3)  # Tight tolerances
            measured = round(nominal + random.uniform(-tolerance * 1.5, tolerance * 1.5), 3)
            tol_plus = tolerance
            tol_minus = -tolerance
        else:
            nominal = None
            measured = None
            tol_plus = None
            tol_minus = None
        
        # 80% pass rate (realistic)
        result = random.choices(
            QUALITY_RESULTS,
            weights=[80, 15, 5]
        )[0]
        
        # If measured value is out of tolerance, likely fail
        if dimension and measured:
            if measured > nominal + tol_plus or measured < nominal + tol_minus:
                result = random.choices(["FAIL", "CONDITIONAL"], weights=[70, 30])[0]
        
        inspector = random.choice(INSPECTORS)
        checked_at = (datetime.now() - timedelta(days=random.randint(0, 60))).isoformat()
        
        notes = None
        if result == "FAIL":
            notes = f"Out of tolerance: {dimension or check_type}"
        elif result == "CONDITIONAL":
            notes = "Within tolerance but near limit"
        
        conn.execute("""
            INSERT INTO quality_checks (
                workorder_id, operation_id, check_type, dimension_name,
                nominal_value, measured_value, tolerance_plus, tolerance_minus,
                result, inspector_id, checked_at, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            wo_id, op_id, check_type, dimension,
            nominal, measured, tol_plus, tol_minus,
            result, inspector, checked_at, notes
        ))
    
    print(f"  ✓ Inserted 80 quality checks")


def insert_production_events(conn: sqlite3.Connection, workorders: List[int],
                            operations: List[int], machines: List[int]):
    """Insert 150+ production events"""
    base_date = datetime.now() - timedelta(days=90)
    
    for i in range(150):
        machine_id = random.choice(machines)
        wo_id = random.choice(workorders) if random.random() > 0.2 else None
        op_id = random.choice(operations) if random.random() > 0.3 else None
        
        event_type = random.choices(
            EVENT_TYPES,
            weights=[30, 25, 10, 15, 5, 10, 5]  # More starts/stops
        )[0]
        
        event_time = base_date + timedelta(
            days=random.randint(0, 90),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )
        
        duration = None
        if event_type in ["STOP", "PAUSE", "MAINTENANCE", "QUALITY_HOLD"]:
            duration = round(random.uniform(5.0, 480.0), 2)  # 5 min to 8 hours
        
        reason_codes = ["SCHEDULED", "BREAKDOWN", "TOOL_WEAR", "QUALITY", "MATERIAL", "OPERATOR"]
        reason_code = random.choice(reason_codes) if event_type != "START" else None
        
        descriptions = {
            "START": "Production started",
            "STOP": "Production stopped",
            "PAUSE": "Production paused",
            "TOOL_CHANGE": "Tool replacement",
            "ALARM": "Machine alarm triggered",
            "MAINTENANCE": "Scheduled maintenance",
            "QUALITY_HOLD": "Quality inspection hold"
        }
        description = descriptions.get(event_type, "Production event")
        
        operator = random.choice(OPERATORS) if event_type != "ALARM" else None
        
        conn.execute("""
            INSERT INTO production_events (
                workorder_id, operation_id, machine_id, event_type,
                event_timestamp, duration_minutes, reason_code,
                description, operator_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            wo_id, op_id, machine_id, event_type,
            event_time.isoformat(), duration, reason_code,
            description, operator
        ))
    
    print(f"  ✓ Inserted 150 production events")


def generate_schema_docs(conn: sqlite3.Connection):
    """Generate comprehensive schema documentation for AI agents"""
    schema = {
        "database": "MES Manufacturing Database",
        "version": "1.0",
        "description": "Manufacturing Execution System for aerospace and semiconductor manufacturing operations. Tracks workorders, operations, machines, tools, quality checks, materials, and production events.",
        "tables": [],
        "relationships": [],
        "sample_queries": []
    }
    
    # Get all tables
    cursor = conn.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """)
    table_names = [row[0] for row in cursor.fetchall()]
    
    for table_name in table_names:
        table_info = {
            "name": table_name,
            "description": get_table_description(table_name),
            "row_count": get_row_count(conn, table_name),
            "columns": [],
            "primary_keys": [],
            "foreign_keys": [],
            "indexes": [],
            "sample_queries": get_sample_queries(table_name)
        }
        
        # Get column information
        cursor = conn.execute(f"PRAGMA table_info({table_name})")
        for col in cursor.fetchall():
            col_info = {
                "name": col[1],
                "type": col[2],
                "nullable": not col[3],
                "default": col[4],
                "description": get_column_description(table_name, col[1])
            }
            
            # Check if primary key
            if col[5]:
                col_info["primary_key"] = True
                table_info["primary_keys"].append(col[1])
            else:
                col_info["primary_key"] = False
            
            # Check for unique constraint (simplified - would need to check indexes)
            if "UNIQUE" in str(col).upper():
                col_info["unique"] = True
            
            table_info["columns"].append(col_info)
        
        # Get foreign keys
        cursor = conn.execute(f"PRAGMA foreign_key_list({table_name})")
        for fk in cursor.fetchall():
            fk_info = {
                "column": fk[3],
                "references_table": fk[2],
                "references_column": fk[4],
                "description": f"References {fk[2]}.{fk[4]}"
            }
            table_info["foreign_keys"].append(fk_info)
            
            # Add to relationships
            schema["relationships"].append({
                "from_table": table_name,
                "to_table": fk[2],
                "from_column": fk[3],
                "to_column": fk[4],
                "type": "many-to-one",
                "description": f"Each {table_name} record can reference one {fk[2]} record"
            })
        
        # Get indexes
        cursor = conn.execute(f"PRAGMA index_list({table_name})")
        for idx in cursor.fetchall():
            if not idx[1].startswith("sqlite_autoindex"):
                table_info["indexes"].append(idx[1])
        
        schema["tables"].append(table_info)
    
    # Add common sample queries
    schema["sample_queries"] = [
        "SELECT * FROM workorders WHERE status = 'IN_PROGRESS'",
        "SELECT customer, COUNT(*) as order_count FROM workorders GROUP BY customer",
        "SELECT m.machine_name, COUNT(o.operation_id) as operation_count FROM machines m LEFT JOIN operations o ON m.machine_id = o.machine_id GROUP BY m.machine_id",
        "SELECT check_type, result, COUNT(*) FROM quality_checks GROUP BY check_type, result",
        "SELECT event_type, COUNT(*) FROM production_events GROUP BY event_type",
        "SELECT AVG(cycle_time_minutes) as avg_cycle_time FROM operations WHERE status = 'COMPLETED'",
        "SELECT tool_type, AVG(current_life_percentage) as avg_life FROM tools GROUP BY tool_type",
        "SELECT material_type, SUM(stock_quantity) as total_stock FROM materials GROUP BY material_type"
    ]
    
    # Write to file
    with open(SCHEMA_DOCS_PATH, "w") as f:
        json.dump(schema, f, indent=2)


def get_table_description(table_name: str) -> str:
    """Get human-readable description for table"""
    descriptions = {
        "machines": "Manufacturing machines and equipment (CNC mills, lathes, grinders, inspection equipment). Tracks machine capabilities, status, and maintenance history.",
        "tools": "Cutting tools and tooling used in manufacturing operations. Tracks tool specifications, life remaining, and current status.",
        "materials": "Raw materials inventory. Tracks material stock levels, costs, suppliers, and locations.",
        "workorders": "Manufacturing workorders representing production orders for parts. Tracks customer orders, quantities, priorities, and completion status.",
        "operations": "Individual manufacturing operations within workorders. Each operation represents a step in the production process (e.g., rough mill, finish mill, drill). Links to machines, tools, and tracks timing and progress.",
        "quality_checks": "Quality inspection results. Records dimensional measurements, visual inspections, CMM data, and other quality metrics. Tracks pass/fail status and tolerances.",
        "production_events": "Production event log. Records all machine events including starts, stops, tool changes, alarms, maintenance, and quality holds. Used for OEE calculation and downtime analysis."
    }
    return descriptions.get(table_name, f"Table: {table_name}")


def get_column_description(table_name: str, column_name: str) -> str:
    """Get human-readable description for column"""
    # Comprehensive column descriptions
    desc_map = {
        ("machines", "machine_id"): "Unique identifier for machine",
        ("machines", "machine_name"): "Machine name/model (e.g., HAAS_VF-2, MAZAK_VTC-200)",
        ("machines", "machine_type"): "Type of machine: CNC_MILL, CNC_LATHE, GRINDING, INSPECTION, EDM, WATERJET",
        ("machines", "work_center"): "Work center location code (e.g., MC-01, LC-02)",
        ("machines", "status"): "Current machine status: OPERATIONAL, MAINTENANCE, IDLE, DOWN",
        ("machines", "max_spindle_speed_rpm"): "Maximum spindle speed in RPM",
        ("machines", "max_feed_rate_mm_min"): "Maximum feed rate in mm/min",
        ("machines", "installation_date"): "Date machine was installed (ISO format)",
        ("machines", "last_maintenance_date"): "Date of last maintenance (ISO format)",
        
        ("tools", "tool_id"): "Unique identifier for tool",
        ("tools", "tool_number"): "Unique tool number (e.g., T1234)",
        ("tools", "tool_type"): "Type: END_MILL, DRILL, BORING_BAR, TURNING_INSERT, REAMER, TAP, THREAD_MILL",
        ("tools", "diameter_mm"): "Tool diameter in millimeters",
        ("tools", "length_mm"): "Tool length in millimeters",
        ("tools", "material"): "Tool material: CARBIDE, HSS, CERAMIC, DIAMOND",
        ("tools", "coating"): "Tool coating: TiN, TiAlN, DLC, UNCOATED, AlCrN",
        ("tools", "max_speed_rpm"): "Maximum recommended spindle speed in RPM",
        ("tools", "manufacturer"): "Tool manufacturer (e.g., Sandvik, Kennametal)",
        ("tools", "cost_eur"): "Tool cost in EUR",
        ("tools", "current_life_percentage"): "Remaining tool life (0-100%)",
        ("tools", "status"): "Tool status: AVAILABLE, IN_USE, WORN, BROKEN",
        
        ("materials", "material_id"): "Unique identifier for material",
        ("materials", "material_code"): "Unique material code (e.g., MAT-001)",
        ("materials", "material_name"): "Material name",
        ("materials", "material_type"): "Material type (e.g., ALUMINUM_7075, STEEL_316L, SILICON_WAFER_300MM)",
        ("materials", "supplier"): "Material supplier name",
        ("materials", "unit_cost_eur"): "Cost per unit in EUR",
        ("materials", "stock_quantity"): "Current stock quantity",
        ("materials", "minimum_stock"): "Minimum stock level for reorder",
        ("materials", "location"): "Warehouse location (e.g., WH-1-A5)",
        ("materials", "last_received_date"): "Date material was last received (ISO format)",
        
        ("workorders", "workorder_id"): "Unique identifier for workorder",
        ("workorders", "workorder_number"): "Unique workorder number (e.g., WO-2024-0001)",
        ("workorders", "part_number"): "Part number (e.g., AER-2024-001, SMC-1234-05)",
        ("workorders", "part_name"): "Part name/description",
        ("workorders", "customer"): "Customer name (e.g., Airbus, ASML, Thales)",
        ("workorders", "quantity_ordered"): "Total quantity ordered",
        ("workorders", "quantity_completed"): "Quantity completed",
        ("workorders", "quantity_scrapped"): "Quantity scrapped",
        ("workorders", "priority"): "Priority level (1-5, where 1 is highest)",
        ("workorders", "status"): "Workorder status: RELEASED, IN_PROGRESS, COMPLETED, ON_HOLD, CANCELLED",
        ("workorders", "planned_start_date"): "Planned start date (ISO format)",
        ("workorders", "planned_end_date"): "Planned end date (ISO format)",
        ("workorders", "actual_start_date"): "Actual start date (ISO format, nullable)",
        ("workorders", "actual_end_date"): "Actual end date (ISO format, nullable)",
        ("workorders", "material_type"): "Material type for this workorder",
        
        ("operations", "operation_id"): "Unique identifier for operation",
        ("operations", "workorder_id"): "Foreign key to workorders table",
        ("operations", "operation_sequence"): "Sequence number within workorder (1, 2, 3, ...)",
        ("operations", "operation_name"): "Operation name (e.g., Rough Mill, Finish Mill, Drill Holes)",
        ("operations", "machine_id"): "Foreign key to machines table (nullable)",
        ("operations", "tool_id"): "Foreign key to tools table (nullable)",
        ("operations", "setup_time_minutes"): "Setup time in minutes",
        ("operations", "cycle_time_minutes"): "Cycle time per part in minutes",
        ("operations", "planned_quantity"): "Planned quantity for this operation",
        ("operations", "completed_quantity"): "Completed quantity",
        ("operations", "status"): "Operation status: PENDING, SETUP, RUNNING, COMPLETED, PAUSED",
        ("operations", "operator_id"): "Operator ID (e.g., OP001)",
        ("operations", "spindle_speed_rpm"): "Spindle speed in RPM",
        ("operations", "feed_rate_mm_min"): "Feed rate in mm/min",
        ("operations", "depth_of_cut_mm"): "Depth of cut in millimeters",
        ("operations", "started_at"): "Operation start timestamp (ISO format, nullable)",
        ("operations", "completed_at"): "Operation completion timestamp (ISO format, nullable)",
        
        ("quality_checks", "check_id"): "Unique identifier for quality check",
        ("quality_checks", "workorder_id"): "Foreign key to workorders table",
        ("quality_checks", "operation_id"): "Foreign key to operations table (nullable)",
        ("quality_checks", "check_type"): "Type: DIMENSIONAL, VISUAL, CMM, SURFACE_FINISH, HARDNESS, ROUNDNESS",
        ("quality_checks", "dimension_name"): "Dimension name (e.g., Length, Diameter, Surface_Finish)",
        ("quality_checks", "nominal_value"): "Nominal/target value",
        ("quality_checks", "measured_value"): "Actual measured value",
        ("quality_checks", "tolerance_plus"): "Upper tolerance limit",
        ("quality_checks", "tolerance_minus"): "Lower tolerance limit",
        ("quality_checks", "result"): "Check result: PASS, FAIL, CONDITIONAL",
        ("quality_checks", "inspector_id"): "Inspector ID (e.g., QC001)",
        ("quality_checks", "checked_at"): "Check timestamp (ISO format)",
        ("quality_checks", "notes"): "Additional notes or comments",
        
        ("production_events", "event_id"): "Unique identifier for event",
        ("production_events", "workorder_id"): "Foreign key to workorders table (nullable)",
        ("production_events", "operation_id"): "Foreign key to operations table (nullable)",
        ("production_events", "machine_id"): "Foreign key to machines table",
        ("production_events", "event_type"): "Event type: START, STOP, PAUSE, TOOL_CHANGE, ALARM, MAINTENANCE, QUALITY_HOLD",
        ("production_events", "event_timestamp"): "Event timestamp (ISO format)",
        ("production_events", "duration_minutes"): "Event duration in minutes (for stops, pauses, etc.)",
        ("production_events", "reason_code"): "Reason code (e.g., SCHEDULED, BREAKDOWN, TOOL_WEAR, QUALITY)",
        ("production_events", "description"): "Event description",
        ("production_events", "operator_id"): "Operator ID (nullable)"
    }
    
    return desc_map.get((table_name, column_name), f"Column: {column_name}")


def get_row_count(conn: sqlite3.Connection, table_name: str) -> int:
    """Get row count for table"""
    cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
    return cursor.fetchone()[0]


def get_sample_queries(table_name: str) -> List[str]:
    """Get sample queries for table"""
    queries = {
        "machines": [
            "SELECT * FROM machines WHERE status = 'OPERATIONAL'",
            "SELECT machine_type, COUNT(*) FROM machines GROUP BY machine_type",
            "SELECT * FROM machines WHERE machine_type = 'CNC_MILL'"
        ],
        "tools": [
            "SELECT * FROM tools WHERE status = 'AVAILABLE'",
            "SELECT tool_type, AVG(current_life_percentage) FROM tools GROUP BY tool_type",
            "SELECT * FROM tools WHERE current_life_percentage < 20"
        ],
        "materials": [
            "SELECT * FROM materials WHERE stock_quantity < minimum_stock",
            "SELECT material_type, SUM(stock_quantity) FROM materials GROUP BY material_type",
            "SELECT * FROM materials ORDER BY unit_cost_eur DESC"
        ],
        "workorders": [
            "SELECT * FROM workorders WHERE status = 'IN_PROGRESS'",
            "SELECT customer, COUNT(*) FROM workorders GROUP BY customer",
            "SELECT * FROM workorders WHERE priority = 1 ORDER BY planned_start_date"
        ],
        "operations": [
            "SELECT * FROM operations WHERE status = 'RUNNING'",
            "SELECT operation_name, AVG(cycle_time_minutes) FROM operations GROUP BY operation_name",
            "SELECT o.*, w.workorder_number FROM operations o JOIN workorders w ON o.workorder_id = w.workorder_id"
        ],
        "quality_checks": [
            "SELECT * FROM quality_checks WHERE result = 'FAIL'",
            "SELECT check_type, result, COUNT(*) FROM quality_checks GROUP BY check_type, result",
            "SELECT * FROM quality_checks WHERE checked_at > date('now', '-7 days')"
        ],
        "production_events": [
            "SELECT * FROM production_events WHERE event_type = 'ALARM'",
            "SELECT event_type, COUNT(*) FROM production_events GROUP BY event_type",
            "SELECT * FROM production_events WHERE machine_id = 1 ORDER BY event_timestamp DESC"
        ]
    }
    return queries.get(table_name, [])


if __name__ == "__main__":
    print("=" * 60)
    print("MES Database Initialization")
    print("=" * 60 + "\n")
    
    conn = create_database()
    conn.close()
    
    print("\n" + "=" * 60)
    print("Initialization Complete!")
    print("=" * 60)

