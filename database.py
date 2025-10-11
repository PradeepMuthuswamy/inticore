"""
Database module for foundry estimation master data.
Creates and manages SQLite database with all costing reference tables.
"""

import sqlite3
import os
from pathlib import Path
from typing import Dict, List, Any, Optional

# Database file location
DB_PATH = Path(__file__).parent / "estimation_master.db"

def create_database():
    """Create SQLite database with all master data tables."""
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Material Grades and Rates
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS material_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        grade TEXT UNIQUE NOT NULL,
        base_rate REAL NOT NULL,
        premium REAL DEFAULT 15.0,
        reference_source TEXT DEFAULT 'NALCO',
        notes TEXT,
        updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 2. Melting Loss Rates (weight-based)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS melting_loss_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        weight_min REAL NOT NULL,
        weight_max REAL,
        loss_percentage REAL NOT NULL,
        description TEXT
    )
    """)
    
    # 3. Conversion Cost Matrix (weight + annual tonnage)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS conversion_cost_matrix (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        weight_min REAL NOT NULL,
        weight_max REAL,
        volume_category TEXT NOT NULL,
        annual_tonnage_min REAL,
        annual_tonnage_max REAL,
        rate_per_kg REAL NOT NULL
    )
    """)
    
    # 4. Sand Core Rates
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sand_core_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        volume_category TEXT UNIQUE NOT NULL,
        rate_per_kg_min REAL NOT NULL,
        rate_per_kg_max REAL,
        description TEXT
    )
    """)
    
    # 5. Heat Treatment Rates
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS heat_treatment_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        volume_category TEXT UNIQUE NOT NULL,
        rate_per_kg REAL NOT NULL,
        description TEXT
    )
    """)
    
    # 6. Shot Blasting Rates
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS shot_blasting_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        volume_category TEXT UNIQUE NOT NULL,
        rate_per_kg_min REAL NOT NULL,
        rate_per_kg_max REAL,
        description TEXT
    )
    """)
    
    # 7. Machine Rates (for machining cost calculation)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS machine_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        machine_type TEXT NOT NULL,
        size_range TEXT,
        hourly_rate REAL NOT NULL,
        description TEXT,
        capacity_min REAL,
        capacity_max REAL,
        unit TEXT DEFAULT 'mm'
    )
    """)
    
    # 8. Surface Treatment Rates
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS surface_treatment_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        process_name TEXT UNIQUE NOT NULL,
        cost_formula TEXT NOT NULL,
        rate_min REAL NOT NULL,
        rate_max REAL,
        unit TEXT NOT NULL,
        description TEXT
    )
    """)
    
    # 9. Testing and Inspection Rates
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS testing_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_type TEXT UNIQUE NOT NULL,
        basis_of_costing TEXT NOT NULL,
        rate REAL,
        unit TEXT,
        formula TEXT,
        description TEXT
    )
    """)
    
    # 10. Scrap Allowance and Overhead Rates
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS scrap_overhead_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        criticality_level TEXT NOT NULL,
        percentage REAL NOT NULL,
        description TEXT,
        UNIQUE(category, criticality_level)
    )
    """)
    
    # 11. Inventory Cost Rates
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS inventory_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rate_type TEXT UNIQUE NOT NULL,
        monthly_rate REAL NOT NULL,
        annual_rate REAL NOT NULL,
        description TEXT
    )
    """)
    
    # 12. Casting Methods
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS casting_methods (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        method_code TEXT UNIQUE NOT NULL,
        method_name TEXT NOT NULL,
        description TEXT,
        typical_weight_min REAL,
        typical_weight_max REAL
    )
    """)
    
    conn.commit()
    conn.close()
    print(f"✅ Database created successfully at: {DB_PATH}")

def populate_master_data():
    """Populate database with master data from the document."""
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Material Rates
    materials = [
        ('A356', 0, 15, 'NALCO', 'Common aluminum alloy for casting'),
        ('ALSi7Mg', 0, 15, 'NALCO', 'AlSi7Mg alloy'),
        ('ALSi10Mg', 0, 15, 'NALCO', 'AlSi10Mg alloy'),
        ('ALSi9Mg', 0, 15, 'NALCO', 'AlSi9Mg alloy'),
        ('ALSi12', 0, 15, 'NALCO', 'AlSi12 alloy'),
        ('LM25', 0, 15, 'NALCO', 'LM25 standard'),
        ('LM6', 0, 15, 'NALCO', 'LM6 standard (Al-Si12)'),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO material_rates (grade, base_rate, premium, reference_source, notes)
        VALUES (?, ?, ?, ?, ?)
    """, materials)
    
    # 2. Melting Loss Rates
    melting_loss = [
        (0, 0.5, 8.0, 'Component weight less than 0.5 kg'),
        (0.5, 1.0, 6.5, 'Component weight 0.5 to 1 kg (6-7% average)'),
        (1.0, 10.0, 5.5, 'Component weight 1 to 10 kg'),
        (10.0, None, 5.0, 'Component weight greater than or equal to 10 kg'),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO melting_loss_rates (weight_min, weight_max, loss_percentage, description)
        VALUES (?, ?, ?, ?)
    """, melting_loss)
    
    # 3. Conversion Cost Matrix
    conversion_costs = [
        # Weight < 0.5 kg
        (0, 0.5, 'Low', 0, 2, 200),
        (0, 0.5, 'Moderate', 2, 5, 180),
        (0, 0.5, 'Medium', 5, 10, 160),
        (0, 0.5, 'High', 10, None, 140),
        # Weight 0.5 - 1 kg
        (0.5, 1.0, 'Low', 0, 2, 180),
        (0.5, 1.0, 'Moderate', 2, 5, 160),
        (0.5, 1.0, 'Medium', 5, 10, 140),
        (0.5, 1.0, 'High', 10, None, 120),
        # Weight 1 - 5 kg
        (1.0, 5.0, 'Low', 0, 2, 160),
        (1.0, 5.0, 'Moderate', 2, 5, 140),
        (1.0, 5.0, 'Medium', 5, 10, 120),
        (1.0, 5.0, 'High', 10, None, 100),
        # Weight > 5 kg
        (5.0, None, 'Low', 0, 2, 140),
        (5.0, None, 'Moderate', 2, 5, 120),
        (5.0, None, 'Medium', 5, 10, 100),
        (5.0, None, 'High', 10, None, 90),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO conversion_cost_matrix 
        (weight_min, weight_max, volume_category, annual_tonnage_min, annual_tonnage_max, rate_per_kg)
        VALUES (?, ?, ?, ?, ?, ?)
    """, conversion_costs)
    
    # 4. Sand Core Rates
    sand_core = [
        ('Low', 30, 35, 'Low volume production'),
        ('Moderate', 25, 25, 'Moderate volume'),
        ('Medium', 20, 20, 'Medium volume'),
        ('High', 18, 18, 'High volume production'),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO sand_core_rates (volume_category, rate_per_kg_min, rate_per_kg_max, description)
        VALUES (?, ?, ?, ?)
    """, sand_core)
    
    # 5. Heat Treatment Rates
    heat_treatment = [
        ('High', 20, 'High volume'),
        ('Moderate', 25, 'Moderate volume'),
        ('Medium', 30, 'Medium volume'),
        ('Low', 37.5, 'Low volume (35-40 average)'),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO heat_treatment_rates (volume_category, rate_per_kg, description)
        VALUES (?, ?, ?)
    """, heat_treatment)
    
    # 6. Shot Blasting Rates
    shot_blasting = [
        ('High', 10, 15, 'High volume'),
        ('Medium', 20, 20, 'Medium volume'),
        ('Low', 25, 25, 'Low volume'),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO shot_blasting_rates (volume_category, rate_per_kg_min, rate_per_kg_max, description)
        VALUES (?, ?, ?, ?)
    """, shot_blasting)
    
    # 7. Machine Rates
    machine_rates = [
        ('Turning Center (TC1)', 'Ø ≤ 200 mm', 300, 'Small turning center', 0, 200, 'mm'),
        ('Turning Center (TC2)', 'Ø ≤ 400 mm', 350, 'Medium turning center', 200, 400, 'mm'),
        ('Turning Center (TC3)', 'Ø ≤ 600 mm', 450, 'Large turning center', 400, 600, 'mm'),
        ('VTL1', 'Ø ≤ 500 mm', 600, 'Vertical Turning Lathe 1', 0, 500, 'mm'),
        ('VTL2', 'Ø ≤ 1000 mm', 800, 'Vertical Turning Lathe 2', 500, 1000, 'mm'),
        ('VTL3', 'Ø ≤ 1500 mm', 1000, 'Vertical Turning Lathe 3', 1000, 1500, 'mm'),
        ('VMC (small)', '450×450 mm', 700, 'Small VMC', 0, 450, 'mm'),
        ('VMC (medium)', '800×500 mm', 900, 'Medium VMC', 450, 800, 'mm'),
        ('VMC (large)', '1000×700 mm', 1200, 'Large VMC', 800, 1000, 'mm'),
        ('VMC (extra large)', '2000×1200 mm', 1500, 'Extra large VMC', 1000, 2000, 'mm'),
        ('HMC (300×300)', '300×300 mm', 1500, 'Horizontal Machining Center', 0, 300, 'mm'),
        ('HMC (500×500)', '500×500 mm', 2000, 'Horizontal Machining Center', 300, 500, 'mm'),
        ('HMC (1000×1000)', '1000×1000 mm', 2500, 'Horizontal Machining Center', 500, 1000, 'mm'),
        ('5-Axis Milling', 'Various', 3000, '5-Axis Milling Machine', None, None, 'mm'),
        ('SPM', 'Custom', 0, 'Special Purpose Machine - TBD', None, None, 'custom'),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO machine_rates 
        (machine_type, size_range, hourly_rate, description, capacity_min, capacity_max, unit)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, machine_rates)
    
    # 8. Surface Treatment Rates
    surface_treatment = [
        ('Powder Coating', 'Area (ft²) × Rate', 40, 70, 'ft²', 'Powder coating cost per square foot'),
        ('Anodizing (Normal)', 'Area (in²) × ₹0.15', 0.15, 0.15, 'in²', 'Normal anodizing'),
        ('Hard Anodizing', 'Area (in²) × ₹0.45', 0.45, 0.45, 'in²', 'Hard anodizing'),
        ('Painting', 'Area based', 0, 0, 'ft²', 'To be included under coating'),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO surface_treatment_rates 
        (process_name, cost_formula, rate_min, rate_max, unit, description)
        VALUES (?, ?, ?, ?, ?, ?)
    """, surface_treatment)
    
    # 9. Testing Rates
    testing = [
        ('Leak Testing', '(₹200/hr ÷ parts/hour) per piece', 200, 'per hour', '200 / parts_per_hour', 'Leak testing cost'),
        ('Radiography', 'Area (in²) × ₹25, adjusted by frequency', 25, 'per in²', 'area * 25 * frequency_factor', 'Radiography testing'),
        ('Dye Penetrant', 'Area (ft²) × ₹5', 5, 'per ft²', 'area * 5', 'Dye penetrant test'),
        ('Other NDT', 'Not included unless specified', 0, 'TBD', 'custom', 'Other NDT methods'),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO testing_rates (test_type, basis_of_costing, rate, unit, formula, description)
        VALUES (?, ?, ?, ?, ?, ?)
    """, testing)
    
    # 10. Scrap and Overhead Rates
    scrap_overhead = [
        # Scrap Allowance
        ('Scrap', 'High', 5.0, 'High criticality components'),
        ('Scrap', 'Medium', 4.0, 'Medium criticality components'),
        ('Scrap', 'Low', 3.0, 'Low criticality components'),
        # Overhead
        ('Overhead', 'High', 10.0, 'High volume production'),
        ('Overhead', 'Medium', 12.0, 'Medium volume production'),
        ('Overhead', 'Low', 15.0, 'Low volume production'),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO scrap_overhead_rates (category, criticality_level, percentage, description)
        VALUES (?, ?, ?, ?)
    """, scrap_overhead)
    
    # 11. Inventory Rates
    inventory = [
        ('Standard', 1.5, 18.0, '1.5% per month, approximately 18% per annum'),
        ('WIP', 2.0, 24.0, '2% per month on WIP + raw material value'),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO inventory_rates (rate_type, monthly_rate, annual_rate, description)
        VALUES (?, ?, ?, ?)
    """, inventory)
    
    # 12. Casting Methods
    casting_methods = [
        ('GDC', 'Gravity Die Casting', 'Permanent mold casting using gravity', 0.5, 50),
        ('HPDC', 'High Pressure Die Casting', 'Die casting under high pressure', 0.1, 10),
        ('LPDC', 'Low Pressure Die Casting', 'Die casting under low pressure', 1, 100),
        ('SAND', 'Sand Casting', 'Traditional sand casting', 1, 1000),
        ('INV', 'Investment Casting', 'Precision investment casting', 0.01, 10),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO casting_methods 
        (method_code, method_name, description, typical_weight_min, typical_weight_max)
        VALUES (?, ?, ?, ?, ?)
    """, casting_methods)
    
    conn.commit()
    conn.close()
    print("✅ Master data populated successfully!")

def get_melting_loss_rate(weight_kg: float) -> float:
    """Get melting loss percentage based on component weight."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT loss_percentage FROM melting_loss_rates
        WHERE weight_min <= ? AND (weight_max IS NULL OR weight_max >= ?)
        ORDER BY weight_min DESC
        LIMIT 1
    """, (weight_kg, weight_kg))
    
    result = cursor.fetchone()
    conn.close()
    
    return result[0] if result else 6.0  # Default to 6%

def get_conversion_cost_rate(weight_kg: float, annual_tonnage: float) -> float:
    """Get conversion cost rate per kg based on weight and annual volume."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT rate_per_kg FROM conversion_cost_matrix
        WHERE weight_min <= ? AND (weight_max IS NULL OR weight_max >= ?)
        AND annual_tonnage_min <= ? AND (annual_tonnage_max IS NULL OR annual_tonnage_max >= ?)
        ORDER BY weight_min DESC, annual_tonnage_min DESC
        LIMIT 1
    """, (weight_kg, weight_kg, annual_tonnage, annual_tonnage))
    
    result = cursor.fetchone()
    conn.close()
    
    return result[0] if result else 150.0  # Default rate

def get_machine_rate(part_size_mm: float, machine_preference: str = None) -> Dict[str, Any]:
    """Get appropriate machine and hourly rate based on part size."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    if machine_preference:
        cursor.execute("""
            SELECT machine_type, hourly_rate, size_range
            FROM machine_rates
            WHERE machine_type LIKE ?
            LIMIT 1
        """, (f'%{machine_preference}%',))
    else:
        cursor.execute("""
            SELECT machine_type, hourly_rate, size_range
            FROM machine_rates
            WHERE (capacity_min IS NULL OR capacity_min <= ?)
            AND (capacity_max IS NULL OR capacity_max >= ?)
            ORDER BY hourly_rate ASC
            LIMIT 1
        """, (part_size_mm, part_size_mm))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return {
            'machine_type': result[0],
            'hourly_rate': result[1],
            'size_range': result[2]
        }
    return {'machine_type': 'VMC (medium)', 'hourly_rate': 900, 'size_range': '800×500 mm'}

def get_all_material_grades() -> List[str]:
    """Get list of all available material grades."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT grade FROM material_rates ORDER BY grade")
    results = cursor.fetchall()
    conn.close()
    
    return [row[0] for row in results]

def get_all_casting_methods() -> List[Dict[str, Any]]:
    """Get all casting methods."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT method_code, method_name, description FROM casting_methods")
    results = cursor.fetchall()
    conn.close()
    
    return [{'code': row[0], 'name': row[1], 'description': row[2]} for row in results]

def get_scrap_overhead_rate(category: str, criticality: str) -> float:
    """Get scrap or overhead percentage."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT percentage FROM scrap_overhead_rates
        WHERE category = ? AND criticality_level = ?
    """, (category, criticality))
    
    result = cursor.fetchone()
    conn.close()
    
    return result[0] if result else 10.0

def initialize_database():
    """Initialize database if it doesn't exist."""
    if not DB_PATH.exists():
        print("📦 Creating estimation master database...")
        create_database()
        populate_master_data()
        print("✅ Database initialization complete!")
    else:
        print(f"✅ Database already exists at: {DB_PATH}")

if __name__ == "__main__":
    # Initialize database
    initialize_database()
    
    # Test queries
    print("\n🧪 Testing database queries:")
    print(f"Melting loss for 0.3 kg: {get_melting_loss_rate(0.3)}%")
    print(f"Melting loss for 2.5 kg: {get_melting_loss_rate(2.5)}%")
    print(f"Conversion cost (0.8 kg, 3T): ₹{get_conversion_cost_rate(0.8, 3)}/kg")
    print(f"Machine for 450mm part: {get_machine_rate(450)}")
    print(f"Available materials: {', '.join(get_all_material_grades())}")
    print(f"Scrap allowance (High): {get_scrap_overhead_rate('Scrap', 'High')}%")

