"""
Utility functions for the 3D & 2D File Analyzer application.
"""

import numpy as np
import re
from pathlib import Path
from typing import Dict, Any, List
from config import Unit, UNIT_FACTORS, DIMENSION_PATTERNS, TECHNICAL_DRAWING_KEYWORDS

def convert_units(value: float, from_unit: Unit, to_unit: Unit) -> float:
    """Convert a value from one unit to another."""
    if from_unit == to_unit:
        return value
    
    # Convert to meters first, then to target unit
    meters = value / UNIT_FACTORS[from_unit]
    return meters * UNIT_FACTORS[to_unit]

def format_measurement(value: float, unit: Unit, precision: int = 3) -> str:
    """Format a measurement with appropriate precision and unit."""
    if value is None or np.isnan(value):
        return "N/A"
    
    if abs(value) < 1e-6:
        return f"{value:.2e} {unit.value[0]}"
    elif abs(value) < 1:
        return f"{value:.{precision}f} {unit.value[0]}"
    elif abs(value) < 1000:
        return f"{value:.{precision}f} {unit.value[0]}"
    else:
        return f"{value:.2f} {unit.value[0]}"

def format_number(value: float, unit: str = "", selected_unit: Unit = Unit.METER) -> str:
    """Format numbers with appropriate precision and units."""
    if value is None:
        return "N/A"
    
    # Convert from meters to selected unit
    converted_value = convert_units(value, Unit.METER, selected_unit)
    
    if abs(converted_value) < 1e-6:
        return f"{converted_value:.2e} {selected_unit.value[0]}"
    elif abs(converted_value) < 1:
        return f"{converted_value:.6f} {selected_unit.value[0]}"
    elif abs(converted_value) < 1000:
        return f"{converted_value:.3f} {selected_unit.value[0]}"
    else:
        return f"{converted_value:.2f} {selected_unit.value[0]}"

def extract_technical_dimensions(text: str) -> Dict[str, Any]:
    """Extract technical dimensions from OCR text."""
    dimensions = {}
    
    # Extract dimensions
    for dimension, pattern_list in DIMENSION_PATTERNS.items():
        for pattern in pattern_list:
            matches = re.findall(pattern, text.lower())
            if matches:
                value, unit = matches[0]
                try:
                    # Ensure value is not empty and can be converted to float
                    if value and value.strip():
                        dimensions[dimension] = {
                            'value': float(value),
                            'unit': unit,
                            'raw_text': f"{value} {unit}"
                        }
                        break
                except (ValueError, TypeError):
                    # Skip invalid values
                    continue
    
    # Also look for general dimension patterns (e.g., "25.4 mm", "1.5 in")
    general_pattern = r'([0-9.]+)\s*(mm|cm|m|in|inch)'
    all_matches = re.findall(general_pattern, text.lower())
    if all_matches:
        valid_dimensions = []
        for match in all_matches:
            value, unit = match
            try:
                if value and value.strip():
                    valid_dimensions.append({
                        'value': float(value), 
                        'unit': unit, 
                        'raw_text': f"{value} {unit}"
                    })
            except (ValueError, TypeError):
                continue
        if valid_dimensions:
            dimensions['all_dimensions'] = valid_dimensions
    
    return dimensions

def is_2d_file(file_path: str) -> bool:
    """Check if the file is a 2D image or PDF."""
    file_ext = Path(file_path).suffix.lower()
    image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp']
    pdf_extensions = ['.pdf']
    
    return file_ext in image_extensions + pdf_extensions

def detect_technical_drawing(text: str) -> bool:
    """Detect if the text appears to be from a technical drawing."""
    if not text:
        return False
    
    return any(keyword in text.lower() for keyword in TECHNICAL_DRAWING_KEYWORDS)

def parse_unit_string(unit_str: str) -> Unit:
    """Convert a unit string to Unit enum."""
    unit_str = unit_str.lower().strip()
    
    unit_mapping = {
        'mm': Unit.MILLIMETER,
        'millimeter': Unit.MILLIMETER,
        'millimeters': Unit.MILLIMETER,
        'cm': Unit.CENTIMETER,
        'centimeter': Unit.CENTIMETER,
        'centimeters': Unit.CENTIMETER,
        'm': Unit.METER,
        'meter': Unit.METER,
        'meters': Unit.METER,
        'in': Unit.INCH,
        'inch': Unit.INCH,
        'inches': Unit.INCH,
        '"': Unit.INCH,
        'ft': Unit.FOOT,
        'foot': Unit.FOOT,
        'feet': Unit.FOOT,
        "'": Unit.FOOT,
        'yd': Unit.YARD,
        'yard': Unit.YARD,
        'yards': Unit.YARD
    }
    
    return unit_mapping.get(unit_str, Unit.MILLIMETER)  # Default to mm

def convert_dimension_to_unit(value: float, from_unit_str: str, to_unit: Unit) -> float:
    """Convert a dimension value from a string unit to the target unit."""
    from_unit = parse_unit_string(from_unit_str)
    return convert_units(value, from_unit, to_unit)

