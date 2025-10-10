"""
Configuration and constants for the 3D & 2D File Analyzer application.
"""

import os
from enum import Enum
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Unit conversion system
class Unit(Enum):
    MILLIMETER = ("mm", 0.001, "Millimeter")
    CENTIMETER = ("cm", 0.01, "Centimeter") 
    METER = ("m", 1.0, "Meter")
    INCH = ("in", 0.0254, "Inch")
    FOOT = ("ft", 0.3048, "Foot")
    YARD = ("yd", 0.9144, "Yard")

# Unit conversion factors (from meters)
UNIT_FACTORS = {
    Unit.MILLIMETER: 1000,
    Unit.CENTIMETER: 100,
    Unit.METER: 1,
    Unit.INCH: 39.3701,
    Unit.FOOT: 3.28084,
    Unit.YARD: 1.09361
}

# File type mappings
FILE_TYPE_MAPPING = {
    '.stl': 'STL (Stereolithography)',
    '.step': 'STEP (Standard for Exchange of Product Data)',
    '.stp': 'STEP (Standard for Exchange of Product Data)',
    '.obj': 'OBJ (Wavefront OBJ)',
    '.ply': 'PLY (Polygon File Format)',
    '.off': 'OFF (Object File Format)',
    '.3ds': '3DS (3D Studio)',
    '.dae': 'DAE (Collada)',
    '.fbx': 'FBX (Filmbox)',
    '.gltf': 'glTF (GL Transmission Format)',
    '.glb': 'glTF Binary',
    '.x3d': 'X3D (Extensible 3D)',
    '.wrl': 'VRML (Virtual Reality Modeling Language)',
    '.iges': 'IGES (Initial Graphics Exchange Specification)',
    '.igs': 'IGES (Initial Graphics Exchange Specification)'
}

# Supported file extensions
SUPPORTED_3D_EXTENSIONS = [
    'stl', 'step', 'stp', 'obj', 'ply', 'off', '3ds', 'dae', 
    'fbx', 'gltf', 'glb', 'x3d', 'wrl', 'iges', 'igs'
]

SUPPORTED_2D_EXTENSIONS = [
    'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'tif', 'webp', 'pdf'
]

# AI Configuration
AI_PROVIDERS = ["openai", "anthropic"]
DEFAULT_OPENAI_MODEL = os.getenv("DEFAULT_OPENAI_MODEL", "gpt-4o-mini")
DEFAULT_ANTHROPIC_MODEL = os.getenv("DEFAULT_ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")

# Technical drawing keywords for detection
TECHNICAL_DRAWING_KEYWORDS = [
    'drawing', 'dimension', 'tolerance', 'material', 'scale', 
    'view', 'section', 'detail'
]

# Dimension patterns for regex extraction
DIMENSION_PATTERNS = {
    'length': [r'length[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'l[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*length'],
    'breadth': [r'breadth[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'b[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*breadth'],
    'width': [r'width[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'w[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*width'],
    'height': [r'height[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'h[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*height'],
    'depth': [r'depth[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'd[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*depth'],
    'diameter': [r'diameter[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'φ[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*diameter'],
    'radius': [r'radius[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'r[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*radius']
}

# Streamlit page configuration
PAGE_CONFIG = {
    "page_title": "3D File Analyzer",
    "page_icon": "📐",
    "layout": "wide",
    "initial_sidebar_state": "expanded"
}

# Custom CSS styles
CUSTOM_CSS = """
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .file-info {
        background-color: #e8f4fd;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
</style>
"""


