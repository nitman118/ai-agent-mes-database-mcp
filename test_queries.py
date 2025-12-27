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
    
    if not os.path.exists(DB_PATH):
        print(f"✗ Database file not found: {DB_PATH}")
        print("  Run 'python db_init.py' first to create the database")
        return False
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check tables
    expected_tables = [
        'machines', 'tools', 'workorders', 'operations',
        'quality_checks', 'production_events', 'materials'
    ]
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = [row[0] for row in cursor.fetchall()]
    
    all_tables_exist = True
    for table in expected_tables:
        status = "✓" if table in tables else "✗"
        print(f"{status} Table: {table}")
        if table not in tables:
            all_tables_exist = False
    
    # Check indexes
    cursor.execute("SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")
    indexes = cursor.fetchall()
    print(f"\n✓ Indexes created: {len(indexes)}")
    
    conn.close()
    return all_tables_exist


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
    
    all_counts_ok = True
    for table, expected_min in tables.items():
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            status = "✓" if count >= expected_min else "✗"
            print(f"{status} {table}: {count} rows (expected >= {expected_min})")
            if count < expected_min:
                all_counts_ok = False
        except sqlite3.OperationalError as e:
            print(f"✗ {table}: Error - {e}")
            all_counts_ok = False
    
    conn.close()
    return all_counts_ok


def test_relationships():
    """Verify foreign key relationships"""
    print("\n" + "=" * 60)
    print("Testing Foreign Key Relationships")
    print("=" * 60)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    all_relationships_ok = True
    
    # Test operations -> workorders
    cursor.execute("""
        SELECT COUNT(*) FROM operations o
        LEFT JOIN workorders w ON o.workorder_id = w.workorder_id
        WHERE w.workorder_id IS NULL
    """)
    orphaned = cursor.fetchone()[0]
    status = "✓" if orphaned == 0 else "✗"
    print(f"{status} operations -> workorders: {orphaned} orphaned records")
    if orphaned > 0:
        all_relationships_ok = False
    
    # Test operations -> machines
    cursor.execute("""
        SELECT COUNT(*) FROM operations o
        LEFT JOIN machines m ON o.machine_id = m.machine_id
        WHERE o.machine_id IS NOT NULL AND m.machine_id IS NULL
    """)
    orphaned = cursor.fetchone()[0]
    status = "✓" if orphaned == 0 else "✗"
    print(f"{status} operations -> machines: {orphaned} orphaned records")
    if orphaned > 0:
        all_relationships_ok = False
    
    # Test operations -> tools
    cursor.execute("""
        SELECT COUNT(*) FROM operations o
        LEFT JOIN tools t ON o.tool_id = t.tool_id
        WHERE o.tool_id IS NOT NULL AND t.tool_id IS NULL
    """)
    orphaned = cursor.fetchone()[0]
    status = "✓" if orphaned == 0 else "✗"
    print(f"{status} operations -> tools: {orphaned} orphaned records")
    if orphaned > 0:
        all_relationships_ok = False
    
    # Test quality_checks -> workorders
    cursor.execute("""
        SELECT COUNT(*) FROM quality_checks q
        LEFT JOIN workorders w ON q.workorder_id = w.workorder_id
        WHERE w.workorder_id IS NULL
    """)
    orphaned = cursor.fetchone()[0]
    status = "✓" if orphaned == 0 else "✗"
    print(f"{status} quality_checks -> workorders: {orphaned} orphaned records")
    if orphaned > 0:
        all_relationships_ok = False
    
    # Test production_events -> machines
    cursor.execute("""
        SELECT COUNT(*) FROM production_events e
        LEFT JOIN machines m ON e.machine_id = m.machine_id
        WHERE m.machine_id IS NULL
    """)
    orphaned = cursor.fetchone()[0]
    status = "✓" if orphaned == 0 else "✗"
    print(f"{status} production_events -> machines: {orphaned} orphaned records")
    if orphaned > 0:
        all_relationships_ok = False
    
    conn.close()
    return all_relationships_ok


def test_sample_queries():
    """Run sample queries to verify data quality"""
    print("\n" + "=" * 60)
    print("Testing Sample Queries")
    print("=" * 60)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    all_queries_ok = True
    
    try:
        # Test 1: Workorders by customer
        cursor.execute("SELECT customer, COUNT(*) FROM workorders GROUP BY customer")
        customers = cursor.fetchall()
        print(f"✓ Found {len(customers)} unique customers")
        if len(customers) == 0:
            all_queries_ok = False
    except Exception as e:
        print(f"✗ Customer query failed: {e}")
        all_queries_ok = False
    
    try:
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
        if machines:
            print(f"✓ Top utilized machine: {machines[0][0]} ({machines[0][1]} operations)")
        else:
            print("✗ No machine utilization data")
            all_queries_ok = False
    except Exception as e:
        print(f"✗ Machine utilization query failed: {e}")
        all_queries_ok = False
    
    try:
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
    except Exception as e:
        print(f"✗ Quality query failed: {e}")
        all_queries_ok = False
    
    try:
        # Test 4: Material inventory
        cursor.execute("""
            SELECT COUNT(*) as low_stock_count
            FROM materials
            WHERE stock_quantity < minimum_stock
        """)
        low_stock = cursor.fetchone()[0]
        print(f"✓ Materials below minimum stock: {low_stock}")
    except Exception as e:
        print(f"✗ Material inventory query failed: {e}")
        all_queries_ok = False
    
    conn.close()
    return all_queries_ok


def test_schema_docs():
    """Verify schema_docs.json was generated"""
    print("\n" + "=" * 60)
    print("Testing Schema Documentation")
    print("=" * 60)
    
    if os.path.exists("schema_docs.json"):
        try:
            with open("schema_docs.json", "r") as f:
                schema = json.load(f)
            
            print(f"✓ schema_docs.json exists")
            print(f"✓ Database: {schema.get('database')}")
            print(f"✓ Tables documented: {len(schema.get('tables', []))}")
            print(f"✓ Relationships documented: {len(schema.get('relationships', []))}")
            
            # Verify all tables are documented
            expected_tables = [
                'machines', 'tools', 'workorders', 'operations',
                'quality_checks', 'production_events', 'materials'
            ]
            documented_tables = [t['name'] for t in schema.get('tables', [])]
            missing = [t for t in expected_tables if t not in documented_tables]
            if missing:
                print(f"✗ Missing table documentation: {missing}")
                return False
            else:
                print(f"✓ All tables documented")
                return True
        except Exception as e:
            print(f"✗ Error reading schema_docs.json: {e}")
            return False
    else:
        print("✗ schema_docs.json not found")
        return False


def test_data_realism():
    """Verify data is realistic"""
    print("\n" + "=" * 60)
    print("Testing Data Realism")
    print("=" * 60)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    all_realistic = True
    
    # Check customer names
    cursor.execute("SELECT DISTINCT customer FROM workorders WHERE customer IS NOT NULL")
    customers = [row[0] for row in cursor.fetchall()]
    expected_customers = ["Airbus", "ASML", "Thales", "Philips", "Safran", "GKN Aerospace"]
    found_expected = any(c in customers for c in expected_customers)
    status = "✓" if found_expected else "✗"
    print(f"{status} Found realistic customers: {len(customers)} unique")
    if not found_expected:
        all_realistic = False
    
    # Check part numbers
    cursor.execute("SELECT part_number FROM workorders LIMIT 5")
    part_numbers = [row[0] for row in cursor.fetchall()]
    has_prefixes = any(any(pn.startswith(prefix) for prefix in ["AER", "SMC", "AVI", "SEM"]) for pn in part_numbers)
    status = "✓" if has_prefixes else "✗"
    print(f"{status} Part numbers have realistic prefixes")
    if not has_prefixes:
        all_realistic = False
    
    # Check cycle times are realistic (2-30 minutes)
    cursor.execute("""
        SELECT MIN(cycle_time_minutes), MAX(cycle_time_minutes), AVG(cycle_time_minutes)
        FROM operations
        WHERE cycle_time_minutes IS NOT NULL
    """)
    row = cursor.fetchone()
    if row[0]:
        min_ct, max_ct, avg_ct = row
        realistic = 1 <= min_ct <= 5 and 20 <= max_ct <= 40
        status = "✓" if realistic else "✗"
        print(f"{status} Cycle times: min={min_ct:.2f}, max={max_ct:.2f}, avg={avg_ct:.2f} minutes")
        if not realistic:
            all_realistic = False
    
    # Check spindle speeds are realistic (500-8000 RPM)
    cursor.execute("""
        SELECT MIN(spindle_speed_rpm), MAX(spindle_speed_rpm)
        FROM operations
        WHERE spindle_speed_rpm IS NOT NULL
    """)
    row = cursor.fetchone()
    if row[0]:
        min_rpm, max_rpm = row
        realistic = 400 <= min_rpm <= 1000 and 5000 <= max_rpm <= 10000
        status = "✓" if realistic else "✗"
        print(f"{status} Spindle speeds: min={min_rpm}, max={max_rpm} RPM")
        if not realistic:
            all_realistic = False
    
    conn.close()
    return all_realistic


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("MES Database Test Suite")
    print("=" * 60 + "\n")
    
    results = []
    
    results.append(("Database Structure", test_database_structure()))
    results.append(("Data Counts", test_data_counts()))
    results.append(("Relationships", test_relationships()))
    results.append(("Sample Queries", test_sample_queries()))
    results.append(("Schema Documentation", test_schema_docs()))
    results.append(("Data Realism", test_data_realism()))
    
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    all_passed = True
    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status} {test_name}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ All Tests Passed!")
    else:
        print("✗ Some Tests Failed")
    print("=" * 60 + "\n")

