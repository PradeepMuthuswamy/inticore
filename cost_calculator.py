"""
Cost calculation module using master data from database.
Implements all costing formulas from the Estimation Costing Master Document.
"""

from typing import Dict, Any, Optional
from database import (
    get_melting_loss_rate,
    get_conversion_cost_rate,
    get_machine_rate,
    get_scrap_overhead_rate,
    initialize_database
)
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "estimation_master.db"

class CostCalculator:
    """Calculate costs for foundry quotations using master data."""
    
    def __init__(self):
        """Initialize calculator and ensure database exists."""
        initialize_database()
    
    def calculate_material_cost(self, weight_kg: float, material_grade: str, 
                                base_rate_per_kg: float = 250) -> Dict[str, Any]:
        """
        Calculate raw material cost including melting loss.
        
        Formula: Material Cost = (Weight × (1 + Melting Loss %)) × (Base Rate + Premium)
        """
        melting_loss_pct = get_melting_loss_rate(weight_kg)
        
        # Get material premium from database
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT premium FROM material_rates WHERE grade = ?", (material_grade,))
        result = cursor.fetchone()
        conn.close()
        
        premium = result[0] if result else 15.0
        
        weight_with_loss = weight_kg * (1 + melting_loss_pct / 100)
        rate_per_kg = base_rate_per_kg + premium
        total_material_cost = weight_with_loss * rate_per_kg
        
        return {
            'weight_kg': weight_kg,
            'melting_loss_pct': melting_loss_pct,
            'weight_with_loss_kg': weight_with_loss,
            'base_rate_per_kg': base_rate_per_kg,
            'premium_per_kg': premium,
            'effective_rate_per_kg': rate_per_kg,
            'total_material_cost': total_material_cost
        }
    
    def calculate_conversion_cost(self, weight_kg: float, annual_qty: int) -> Dict[str, Any]:
        """
        Calculate conversion cost based on weight and annual volume.
        
        Formula: Conversion Cost = Weight × Rate/kg (from matrix)
        """
        annual_tonnage = (weight_kg * annual_qty) / 1000  # Convert to tonnes
        rate_per_kg = get_conversion_cost_rate(weight_kg, annual_tonnage)
        total_conversion_cost = weight_kg * rate_per_kg
        
        return {
            'weight_kg': weight_kg,
            'annual_qty': annual_qty,
            'annual_tonnage': annual_tonnage,
            'rate_per_kg': rate_per_kg,
            'total_conversion_cost': total_conversion_cost
        }
    
    def calculate_sand_core_cost(self, core_weight_kg: float, 
                                 volume_category: str = 'Medium') -> Dict[str, Any]:
        """
        Calculate sand core cost.
        
        Formula: Core Cost = Core Weight × Rate/kg
        """
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT rate_per_kg_min, rate_per_kg_max 
            FROM sand_core_rates 
            WHERE volume_category = ?
        """, (volume_category,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            rate_min, rate_max = result
            rate = (rate_min + (rate_max or rate_min)) / 2
        else:
            rate = 25  # Default
        
        total_cost = core_weight_kg * rate
        
        return {
            'core_weight_kg': core_weight_kg,
            'volume_category': volume_category,
            'rate_per_kg': rate,
            'total_core_cost': total_cost
        }
    
    def calculate_heat_treatment_cost(self, weight_kg: float, 
                                      volume_category: str = 'Medium') -> Dict[str, Any]:
        """
        Calculate heat treatment cost.
        
        Formula: HT Cost = Weight × Rate/kg
        """
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT rate_per_kg 
            FROM heat_treatment_rates 
            WHERE volume_category = ?
        """, (volume_category,))
        result = cursor.fetchone()
        conn.close()
        
        rate = result[0] if result else 30  # Default
        total_cost = weight_kg * rate
        
        return {
            'weight_kg': weight_kg,
            'volume_category': volume_category,
            'rate_per_kg': rate,
            'total_heat_treatment_cost': total_cost
        }
    
    def calculate_shot_blasting_cost(self, weight_kg: float, 
                                     volume_category: str = 'Medium') -> Dict[str, Any]:
        """
        Calculate shot blasting cost.
        
        Formula: Shot Blasting Cost = Weight × Rate/kg
        """
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT rate_per_kg_min, rate_per_kg_max 
            FROM shot_blasting_rates 
            WHERE volume_category = ?
        """, (volume_category,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            rate_min, rate_max = result
            rate = (rate_min + (rate_max or rate_min)) / 2
        else:
            rate = 20  # Default
        
        total_cost = weight_kg * rate
        
        return {
            'weight_kg': weight_kg,
            'volume_category': volume_category,
            'rate_per_kg': rate,
            'total_shot_blasting_cost': total_cost
        }
    
    def calculate_machining_cost(self, setup_time_min: float, cycle_time_min: float,
                                 batch_qty: int, part_size_mm: float,
                                 machine_preference: str = None) -> Dict[str, Any]:
        """
        Calculate machining cost.
        
        Formula: Machining Cost = ((Setup Time ÷ Batch Qty) + Cycle Time) × Hourly Rate
        """
        machine_info = get_machine_rate(part_size_mm, machine_preference)
        hourly_rate = machine_info['hourly_rate']
        
        setup_per_part_min = setup_time_min / batch_qty
        total_time_per_part_min = setup_per_part_min + cycle_time_min
        total_time_per_part_hr = total_time_per_part_min / 60
        
        machining_cost_per_part = total_time_per_part_hr * hourly_rate
        
        return {
            'setup_time_min': setup_time_min,
            'cycle_time_min': cycle_time_min,
            'batch_qty': batch_qty,
            'setup_per_part_min': setup_per_part_min,
            'total_time_per_part_min': total_time_per_part_min,
            'machine_type': machine_info['machine_type'],
            'hourly_rate': hourly_rate,
            'machining_cost_per_part': machining_cost_per_part
        }
    
    def calculate_surface_treatment_cost(self, process: str, area: float,
                                        unit: str = 'ft²') -> Dict[str, Any]:
        """
        Calculate surface treatment cost.
        
        Formulas vary by process:
        - Powder Coating: Area (ft²) × (₹40-70)
        - Anodizing: Area (in²) × ₹0.15
        - Hard Anodizing: Area (in²) × ₹0.45
        """
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT rate_min, rate_max, unit 
            FROM surface_treatment_rates 
            WHERE process_name = ?
        """, (process,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            rate_min, rate_max, db_unit = result
            rate = (rate_min + (rate_max or rate_min)) / 2
        else:
            rate = 50  # Default
        
        total_cost = area * rate
        
        return {
            'process': process,
            'area': area,
            'unit': unit,
            'rate': rate,
            'total_surface_treatment_cost': total_cost
        }
    
    def calculate_testing_cost(self, test_type: str, **kwargs) -> Dict[str, Any]:
        """
        Calculate testing and inspection cost.
        
        Formulas:
        - Leak Testing: (₹200/hr ÷ parts/hour) per piece
        - Radiography: Area (in²) × ₹25
        - Dye Penetrant: Area (ft²) × ₹5
        """
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT rate, unit, formula 
            FROM testing_rates 
            WHERE test_type = ?
        """, (test_type,))
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return {'test_type': test_type, 'total_cost': 0, 'error': 'Test type not found'}
        
        rate, unit, formula = result
        
        if test_type == 'Leak Testing':
            parts_per_hour = kwargs.get('parts_per_hour', 10)
            cost_per_part = rate / parts_per_hour
            return {
                'test_type': test_type,
                'rate_per_hour': rate,
                'parts_per_hour': parts_per_hour,
                'cost_per_part': cost_per_part
            }
        elif test_type == 'Radiography':
            area_sqin = kwargs.get('area_sqin', 100)
            frequency_factor = kwargs.get('frequency_factor', 1.0)
            total_cost = area_sqin * rate * frequency_factor
            return {
                'test_type': test_type,
                'area_sqin': area_sqin,
                'rate_per_sqin': rate,
                'frequency_factor': frequency_factor,
                'total_cost': total_cost
            }
        elif test_type == 'Dye Penetrant':
            area_sqft = kwargs.get('area_sqft', 1)
            total_cost = area_sqft * rate
            return {
                'test_type': test_type,
                'area_sqft': area_sqft,
                'rate_per_sqft': rate,
                'total_cost': total_cost
            }
        
        return {'test_type': test_type, 'total_cost': 0}
    
    def calculate_complete_quotation(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate complete quotation with all cost components.
        
        Required params:
        - weight_kg: Component weight
        - material_grade: Material specification
        - annual_qty: Annual quantity
        - dimensions_mm: [L, W, H]
        - criticality: HIGH/MEDIUM/LOW
        - ...other optional parameters
        """
        results = {}
        
        # 1. Material Cost
        results['material'] = self.calculate_material_cost(
            params['weight_kg'],
            params.get('material_grade', 'LM6'),
            params.get('base_rate_per_kg', 250)
        )
        
        # 2. Conversion Cost
        results['conversion'] = self.calculate_conversion_cost(
            params['weight_kg'],
            params['annual_qty']
        )
        
        # 3. Sand Core Cost (if applicable)
        if params.get('has_cores', False):
            results['core'] = self.calculate_sand_core_cost(
                params.get('core_weight_kg', 0),
                params.get('volume_category', 'Medium')
            )
        
        # 4. Heat Treatment Cost (if applicable)
        if params.get('needs_heat_treatment', False):
            results['heat_treatment'] = self.calculate_heat_treatment_cost(
                params['weight_kg'],
                params.get('volume_category', 'Medium')
            )
        
        # 5. Shot Blasting Cost
        if params.get('needs_shot_blasting', True):
            results['shot_blasting'] = self.calculate_shot_blasting_cost(
                params['weight_kg'],
                params.get('volume_category', 'Medium')
            )
        
        # 6. Machining Cost
        if params.get('needs_machining', False):
            max_dimension = max(params.get('dimensions_mm', [0, 0, 0]))
            results['machining'] = self.calculate_machining_cost(
                params.get('setup_time_min', 30),
                params.get('cycle_time_min', 10),
                params.get('batch_qty', params['annual_qty']),
                max_dimension,
                params.get('machine_preference')
            )
        
        # 7. Scrap Allowance
        criticality = params.get('criticality', 'Medium')
        scrap_pct = get_scrap_overhead_rate('Scrap', criticality)
        
        # 8. Overhead
        overhead_pct = get_scrap_overhead_rate('Overhead', 
                                               'High' if params['annual_qty'] > 1000 else 'Low')
        
        # Calculate subtotal (all costs except scrap and overhead)
        subtotal = (
            results['material']['total_material_cost'] +
            results['conversion']['total_conversion_cost'] +
            results.get('core', {}).get('total_core_cost', 0) +
            results.get('heat_treatment', {}).get('total_heat_treatment_cost', 0) +
            results.get('shot_blasting', {}).get('total_shot_blasting_cost', 0) +
            results.get('machining', {}).get('machining_cost_per_part', 0)
        )
        
        scrap_cost = subtotal * (scrap_pct / 100)
        overhead_cost = (subtotal + scrap_cost) * (overhead_pct / 100)
        
        total_per_part = subtotal + scrap_cost + overhead_cost
        
        results['summary'] = {
            'subtotal_per_part': subtotal,
            'scrap_allowance_pct': scrap_pct,
            'scrap_cost': scrap_cost,
            'overhead_pct': overhead_pct,
            'overhead_cost': overhead_cost,
            'total_per_part': total_per_part,
            'total_for_batch': total_per_part * params['annual_qty']
        }
        
        return results

# Convenience function for quick calculations
def calculate_quick_estimate(weight_kg: float, annual_qty: int, 
                            material_grade: str = 'LM6') -> Dict[str, Any]:
    """Quick estimate with default parameters."""
    calculator = CostCalculator()
    
    params = {
        'weight_kg': weight_kg,
        'material_grade': material_grade,
        'annual_qty': annual_qty,
        'dimensions_mm': [300, 200, 150],
        'criticality': 'Medium',
        'volume_category': 'Medium',
        'needs_shot_blasting': True,
        'needs_machining': False,
        'has_cores': False
    }
    
    return calculator.calculate_complete_quotation(params)

if __name__ == "__main__":
    # Test cost calculations
    print("🧪 Testing Cost Calculator\n")
    
    calculator = CostCalculator()
    
    # Test 1: Material cost for 4.1 kg Al-Si12 part
    print("1️⃣ Material Cost Calculation:")
    material_result = calculator.calculate_material_cost(4.1, 'ALSi12', 250)
    print(f"   Weight: {material_result['weight_kg']} kg")
    print(f"   Melting Loss: {material_result['melting_loss_pct']}%")
    print(f"   Weight with loss: {material_result['weight_with_loss_kg']:.3f} kg")
    print(f"   Rate: ₹{material_result['effective_rate_per_kg']}/kg")
    print(f"   Total: ₹{material_result['total_material_cost']:.2f}\n")
    
    # Test 2: Complete quotation
    print("2️⃣ Complete Quotation:")
    params = {
        'weight_kg': 4.1,
        'material_grade': 'ALSi12',
        'annual_qty': 250,
        'dimensions_mm': [362, 220, 171],
        'criticality': 'HIGH',
        'volume_category': 'Low',
        'needs_shot_blasting': True,
        'needs_machining': False,
        'has_cores': True,
        'core_weight_kg': 1.5
    }
    
    quote = calculator.calculate_complete_quotation(params)
    print(f"   Material Cost: ₹{quote['material']['total_material_cost']:.2f}")
    print(f"   Conversion Cost: ₹{quote['conversion']['total_conversion_cost']:.2f}")
    print(f"   Core Cost: ₹{quote['core']['total_core_cost']:.2f}")
    print(f"   Shot Blasting: ₹{quote['shot_blasting']['total_shot_blasting_cost']:.2f}")
    print(f"   Subtotal: ₹{quote['summary']['subtotal_per_part']:.2f}")
    print(f"   Scrap ({quote['summary']['scrap_allowance_pct']}%): ₹{quote['summary']['scrap_cost']:.2f}")
    print(f"   Overhead ({quote['summary']['overhead_pct']}%): ₹{quote['summary']['overhead_cost']:.2f}")
    print(f"   ═══════════════════════════")
    print(f"   TOTAL PER PART: ₹{quote['summary']['total_per_part']:.2f}")
    print(f"   TOTAL FOR {params['annual_qty']} PARTS: ₹{quote['summary']['total_for_batch']:,.2f}")

