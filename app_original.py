"""
3D File Analyzer - Streamlit Application
Analyze 3D files (STL, STEP, CAD, etc.) and extract volume, surface area, and other properties.
"""

import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
import tempfile
import os
from typing import Dict, Any, Optional, Tuple, List
from enum import Enum
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# 3D processing libraries
try:
    import trimesh
    import open3d as o3d
    import meshio
    TRIMESH_AVAILABLE = True
except ImportError:
    TRIMESH_AVAILABLE = False
    st.error("Required 3D processing libraries not installed. Please install requirements.txt")

# 2D processing libraries
try:
    import cv2
    from PIL import Image, ImageDraw, ImageFont
    import PyPDF2
    from pdf2image import convert_from_path
    import pytesseract
    TWOD_AVAILABLE = True
except ImportError:
    TWOD_AVAILABLE = False
    st.warning("2D processing libraries not fully installed. Some features may be limited.")

# File type detection
try:
    import magic
    MAGIC_AVAILABLE = True
except ImportError:
    MAGIC_AVAILABLE = False
    st.warning("python-magic not available. File type detection will be limited.")

# AI API libraries
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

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

def extract_technical_dimensions(text: str) -> Dict[str, Any]:
    """Extract technical dimensions from OCR text."""
    import re
    
    dimensions = {}
    
    # Common dimension patterns
    patterns = {
        'length': [r'length[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'l[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*length'],
        'breadth': [r'breadth[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'b[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*breadth'],
        'width': [r'width[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'w[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*width'],
        'height': [r'height[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'h[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*height'],
        'depth': [r'depth[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'd[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*depth'],
        'diameter': [r'diameter[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'φ[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*diameter'],
        'radius': [r'radius[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'r[:\s]*([0-9.]+)\s*(mm|cm|m|in|inch)', r'([0-9.]+)\s*(mm|cm|m|in|inch)\s*radius']
    }
    
    # Extract dimensions
    for dimension, pattern_list in patterns.items():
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

# --- AI-Powered Contextual Analysis ---
def get_ai_client(provider: str = "openai"):
    """Get AI client based on provider."""
    if provider == "openai" and OPENAI_AVAILABLE:
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            return openai.OpenAI(api_key=api_key)
    elif provider == "anthropic" and ANTHROPIC_AVAILABLE:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if api_key:
            return anthropic.Anthropic(api_key=api_key)
    return None

def analyze_technical_drawing_with_ai(text: str, image_path: Optional[str] = None, provider: str = "openai") -> Dict[str, Any]:
    """Use AI to contextually analyze technical drawings and extract meaningful data."""
    
    client = get_ai_client(provider)
    if not client:
        return {"error": f"AI client not available for {provider}"}
    
    # Enhanced prompt for technical drawing analysis
    system_prompt = """You are an expert technical drawing analyst. Analyze the provided text from a technical drawing or engineering document and extract:

1. **CRS (Coordinate Reference System) Information**: Look for coordinate systems, datum references, or spatial reference information
2. **Critical Dimensions**: Extract key measurements with their context (what they represent)
3. **Technical Specifications**: Material properties, tolerances, surface finishes
4. **Drawing Information**: Title, revision, scale, projection type
5. **Component Details**: Part numbers, descriptions, quantities
6. **Quality Requirements**: Inspection criteria, testing requirements

Return the analysis as a structured JSON with the following format:
{
    "crs_info": {
        "coordinate_system": "string or null",
        "datum_references": ["list of datums"],
        "units": "string",
        "projection": "string or null"
    },
    "critical_dimensions": [
        {
            "description": "what this dimension represents",
            "value": "numerical value",
            "unit": "unit of measurement",
            "tolerance": "tolerance if specified",
            "context": "additional context"
        }
    ],
    "technical_specs": {
        "material": "string or null",
        "surface_finish": "string or null",
        "tolerances": "string or null",
        "heat_treatment": "string or null"
    },
    "drawing_info": {
        "title": "string or null",
        "revision": "string or null",
        "scale": "string or null",
        "projection": "string or null"
    },
    "components": [
        {
            "part_number": "string",
            "description": "string",
            "quantity": "number or null"
        }
    ],
    "quality_requirements": {
        "inspection": "string or null",
        "testing": "string or null",
        "standards": ["list of standards"]
    },
    "summary": "Brief summary of the technical drawing content"
}"""

    user_prompt = f"""Please analyze this technical drawing text and extract all relevant information:

{text}

Focus especially on:
- Any CRS (Coordinate Reference System) information
- Critical dimensions and their context
- Technical specifications and requirements
- Component details and part numbers

Provide a comprehensive analysis in the requested JSON format."""

    try:
        if provider == "openai":
            response = client.chat.completions.create(
                model=os.getenv("DEFAULT_OPENAI_MODEL", "gpt-4o-mini"),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
                max_tokens=2000
            )
            ai_response = response.choices[0].message.content
        else:  # anthropic
            response = client.messages.create(
                model=os.getenv("DEFAULT_ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022"),
                max_tokens=2000,
                temperature=0.1,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}]
            )
            ai_response = response.content[0].text
        
        # Try to parse JSON response
        try:
            return json.loads(ai_response)
        except json.JSONDecodeError:
            # If JSON parsing fails, return the raw response
            return {"raw_analysis": ai_response, "error": "Could not parse JSON response"}
            
    except Exception as e:
        return {"error": f"AI analysis failed: {str(e)}"}

def compare_technical_data(data1: Dict[str, Any], data2: Dict[str, Any]) -> Dict[str, Any]:
    """Compare two technical datasets and identify differences."""
    
    comparison = {
        "dimension_differences": [],
        "specification_differences": [],
        "crs_differences": [],
        "component_differences": [],
        "summary": ""
    }
    
    # Compare dimensions
    dims1 = data1.get("critical_dimensions", [])
    dims2 = data2.get("critical_dimensions", [])
    
    for dim1 in dims1:
        for dim2 in dims2:
            if dim1.get("description") == dim2.get("description"):
                if dim1.get("value") != dim2.get("value"):
                    comparison["dimension_differences"].append({
                        "description": dim1["description"],
                        "value1": dim1.get("value"),
                        "value2": dim2.get("value"),
                        "unit1": dim1.get("unit"),
                        "unit2": dim2.get("unit")
                    })
    
    # Compare CRS information
    crs1 = data1.get("crs_info", {})
    crs2 = data2.get("crs_info", {})
    
    if crs1.get("coordinate_system") != crs2.get("coordinate_system"):
        comparison["crs_differences"].append({
            "field": "coordinate_system",
            "value1": crs1.get("coordinate_system"),
            "value2": crs2.get("coordinate_system")
        })
    
    # Generate summary
    total_diffs = (len(comparison["dimension_differences"]) + 
                   len(comparison["specification_differences"]) + 
                   len(comparison["crs_differences"]) + 
                   len(comparison["component_differences"]))
    
    if total_diffs == 0:
        comparison["summary"] = "No significant differences found between the technical datasets."
    else:
        comparison["summary"] = f"Found {total_diffs} differences between the technical datasets."
    
    return comparison

def analyze_2d_image(image_path: str) -> Dict[str, Any]:
    """Analyze a 2D image and extract properties."""
    properties = {}
    
    try:
        # Load image with PIL
        image = Image.open(image_path)
        properties['width'] = image.width
        properties['height'] = image.height
        properties['mode'] = image.mode
        properties['format'] = image.format
        properties['size_bytes'] = os.path.getsize(image_path)
        
        # Calculate area in pixels
        properties['area_pixels'] = image.width * image.height
        
        # Get image info
        properties['has_transparency'] = image.mode in ('RGBA', 'LA') or 'transparency' in image.info
        
        # Try to extract text using OCR
        try:
            text = pytesseract.image_to_string(image)
            properties['extracted_text'] = text.strip()
            properties['text_length'] = len(text.strip())
            
            # Extract technical dimensions
            try:
                properties['technical_dimensions'] = extract_technical_dimensions(text)
            except Exception as e:
                st.warning(f"Could not extract technical dimensions: {str(e)}")
                properties['technical_dimensions'] = {}
            
            # AI-powered contextual analysis
            try:
                properties['ai_analysis'] = analyze_technical_drawing_with_ai(text, image_path)
            except Exception as e:
                st.warning(f"AI analysis failed: {str(e)}")
                properties['ai_analysis'] = {}
            
        except Exception:
            properties['extracted_text'] = ""
            properties['text_length'] = 0
            properties['technical_dimensions'] = {}
        
        # Convert to OpenCV for advanced analysis
        cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        # Edge detection
        gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        properties['edge_pixels'] = np.sum(edges > 0)
        
        # Color analysis
        properties['mean_color'] = np.mean(cv_image, axis=(0, 1))
        properties['std_color'] = np.std(cv_image, axis=(0, 1))
        
        # Detect if this is a technical drawing
        properties['is_technical_drawing'] = any(keyword in text.lower() for keyword in [
            'drawing', 'dimension', 'tolerance', 'material', 'scale', 'view', 'section', 'detail'
        ]) if properties.get('extracted_text') else False
        
        return properties
        
    except Exception as e:
        st.error(f"Error analyzing image: {str(e)}")
        return {}

def analyze_pdf(pdf_path: str) -> Dict[str, Any]:
    """Analyze a PDF file and extract properties."""
    properties = {}
    
    try:
        # Get file size
        properties['size_bytes'] = os.path.getsize(pdf_path)
        
        # Extract text and metadata
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            properties['page_count'] = len(pdf_reader.pages)
            properties['is_encrypted'] = pdf_reader.is_encrypted
            
            # Extract text from all pages
            full_text = ""
            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    full_text += page_text + "\n"
                except Exception:
                    pass
            
            properties['extracted_text'] = full_text.strip()
            properties['text_length'] = len(full_text.strip())
            
            # Extract technical dimensions from PDF text
            try:
                properties['technical_dimensions'] = extract_technical_dimensions(full_text)
            except Exception as e:
                st.warning(f"Could not extract technical dimensions: {str(e)}")
                properties['technical_dimensions'] = {}
            
            # AI-powered contextual analysis
            try:
                properties['ai_analysis'] = analyze_technical_drawing_with_ai(full_text)
            except Exception as e:
                st.warning(f"AI analysis failed: {str(e)}")
                properties['ai_analysis'] = {}
            
            # Try to get metadata
            if pdf_reader.metadata:
                properties['title'] = pdf_reader.metadata.get('/Title', '')
                properties['author'] = pdf_reader.metadata.get('/Author', '')
                properties['subject'] = pdf_reader.metadata.get('/Subject', '')
                properties['creator'] = pdf_reader.metadata.get('/Creator', '')
        
        # Convert first page to image for visual analysis
        try:
            images = convert_from_path(pdf_path, first_page=1, last_page=1, dpi=150)
            if images:
                first_page = images[0]
                properties['page_width'] = first_page.width
                properties['page_height'] = first_page.height
                properties['page_area_pixels'] = first_page.width * first_page.height
                
                # Save temporary image for analysis
                temp_image_path = tempfile.mktemp(suffix='.png')
                first_page.save(temp_image_path)
                
                # Analyze the first page as an image
                page_properties = analyze_2d_image(temp_image_path)
                properties.update({f'page_{k}': v for k, v in page_properties.items()})
                
                # Clean up
                if os.path.exists(temp_image_path):
                    os.unlink(temp_image_path)
                    
        except Exception as e:
            st.warning(f"Could not convert PDF page to image: {str(e)}")
        
        return properties
        
    except Exception as e:
        st.error(f"Error analyzing PDF: {str(e)}")
        return {}

def is_2d_file(file_path: str) -> bool:
    """Check if the file is a 2D image or PDF."""
    file_ext = Path(file_path).suffix.lower()
    image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp']
    pdf_extensions = ['.pdf']
    
    return file_ext in image_extensions + pdf_extensions

# Page configuration
st.set_page_config(
    page_title="3D File Analyzer",
    page_icon="📐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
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
""", unsafe_allow_html=True)

def detect_file_type(file_path: str) -> str:
    """Detect the type of 3D file."""
    file_ext = Path(file_path).suffix.lower()
    
    # Map file extensions to types
    type_mapping = {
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
    
    detected_type = type_mapping.get(file_ext, f"Unknown ({file_ext})")
    
    # Try to get MIME type if magic is available
    if MAGIC_AVAILABLE:
        try:
            mime_type = magic.from_file(file_path, mime=True)
            return f"{detected_type} ({mime_type})"
        except Exception:
            pass
    
    return detected_type

def load_3d_file(file_path: str) -> Optional[trimesh.Trimesh]:
    """Load a 3D file using trimesh."""
    file_ext = Path(file_path).suffix.lower()
    
    try:
        # Try to load with trimesh
        mesh = trimesh.load(file_path)
        
        # If it's a scene, extract the first mesh
        if hasattr(mesh, 'geometry'):
            if len(mesh.geometry) > 0:
                mesh = list(mesh.geometry.values())[0]
            else:
                st.error("No geometry found in the file")
                return None
        
        # Check if mesh is valid
        if mesh is None or mesh.is_empty:
            st.error("The file contains no valid 3D geometry")
            return None
            
        return mesh
        
    except ImportError as e:
        if 'cascadio' in str(e):
            st.error("STEP file support requires additional dependencies. Please install: pip install cascadio")
        else:
            st.error(f"Missing dependency: {str(e)}")
        return None
    except Exception as e:
        error_msg = str(e)
        
        # Provide more helpful error messages
        if file_ext in ['.step', '.stp']:
            st.error(f"STEP file loading failed: {error_msg}. STEP files require special handling and may not be fully supported.")
        elif file_ext in ['.iges', '.igs']:
            st.error(f"IGES file loading failed: {error_msg}. IGES files require special handling and may not be fully supported.")
        else:
            st.error(f"Error loading {file_ext} file: {error_msg}")
        
        return None

def calculate_mesh_properties(mesh: trimesh.Trimesh) -> Dict[str, Any]:
    """Calculate various properties of the 3D mesh."""
    properties = {}
    
    try:
        # Basic geometric properties
        properties['volume'] = mesh.volume
        properties['surface_area'] = mesh.area
        properties['bounds'] = mesh.bounds
        properties['centroid'] = mesh.centroid
        properties['extents'] = mesh.extents
        
        # Bounding box dimensions
        bbox = mesh.bounding_box
        properties['bbox_volume'] = bbox.volume
        properties['bbox_extents'] = bbox.extents
        
        # Mesh statistics
        properties['vertex_count'] = len(mesh.vertices)
        properties['face_count'] = len(mesh.faces)
        properties['edge_count'] = len(mesh.edges)
        
        # Quality metrics
        properties['is_watertight'] = mesh.is_watertight
        properties['is_winding_consistent'] = mesh.is_winding_consistent
        properties['is_empty'] = mesh.is_empty
        
        # Convex hull properties
        if not mesh.is_empty:
            convex_hull = mesh.convex_hull
            properties['convex_volume'] = convex_hull.volume
            properties['convex_surface_area'] = convex_hull.area
            properties['convexity'] = mesh.volume / convex_hull.volume if convex_hull.volume > 0 else 0
        
        # Principal moments of inertia
        try:
            inertia = mesh.moment_inertia
            properties['moment_inertia'] = inertia
            properties['principal_moments'] = np.linalg.eigvals(inertia)
        except Exception:
            properties['moment_inertia'] = None
            properties['principal_moments'] = None
            
    except Exception as e:
        st.error(f"Error calculating properties: {str(e)}")
    
    return properties

def create_3d_visualization(mesh: trimesh.Trimesh) -> go.Figure:
    """Create a 3D visualization of the mesh using Plotly."""
    try:
        # Extract vertices and faces
        vertices = mesh.vertices
        faces = mesh.faces
        
        # Create the 3D mesh plot
        fig = go.Figure(data=[
            go.Mesh3d(
                x=vertices[:, 0],
                y=vertices[:, 1],
                z=vertices[:, 2],
                i=faces[:, 0],
                j=faces[:, 1],
                k=faces[:, 2],
                opacity=0.7,
                color='lightblue',
                lighting=dict(ambient=0.3, diffuse=0.8, specular=0.2),
                lightposition=dict(x=100, y=100, z=100)
            )
        ])
        
        # Update layout
        fig.update_layout(
            title="3D Model Visualization",
            scene=dict(
                xaxis_title="X",
                yaxis_title="Y",
                zaxis_title="Z",
                aspectmode="data"
            ),
            width=800,
            height=600
        )
        
        return fig
    except Exception as e:
        st.error(f"Error creating visualization: {str(e)}")
        return go.Figure()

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

def display_2d_analysis(properties: Dict[str, Any], file_type_name: str, selected_unit: Unit, file_path: str, ai_provider: str = "openai"):
    """Display 2D file analysis results."""
    
    # Display results in columns
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 File Properties")
        
        # Basic file info
        st.markdown("""
        <div class="metric-card">
            <h4>Basic Information</h4>
        </div>
        """, unsafe_allow_html=True)
        
        info_col1, info_col2 = st.columns(2)
        
        with info_col1:
            st.metric("File Size", f"{properties.get('size_bytes', 0):,} bytes")
            if 'width' in properties:
                st.metric("Width", f"{properties.get('width', 0):,} pixels")
            if 'height' in properties:
                st.metric("Height", f"{properties.get('height', 0):,} pixels")
        
        with info_col2:
            if 'page_count' in properties:
                st.metric("Pages", f"{properties.get('page_count', 0)}")
            if 'area_pixels' in properties:
                st.metric("Area", f"{properties.get('area_pixels', 0):,} pixels²")
            if 'mode' in properties:
                st.metric("Color Mode", properties.get('mode', 'Unknown'))
        
        # Text analysis
        if properties.get('text_length', 0) > 0:
            st.markdown("""
            <div class="metric-card">
                <h4>Text Analysis</h4>
            </div>
            """, unsafe_allow_html=True)
            
            st.metric("Text Length", f"{properties.get('text_length', 0):,} characters")
            
            # Show extracted text (truncated)
            extracted_text = properties.get('extracted_text', '')
            if extracted_text:
                st.text_area("Extracted Text (Preview)", extracted_text[:500] + "..." if len(extracted_text) > 500 else extracted_text, height=100)
        
        # Technical dimensions analysis
        technical_dims = properties.get('technical_dimensions', {})
        if technical_dims:
            st.markdown("""
            <div class="metric-card">
                <h4>🔧 Technical Dimensions</h4>
            </div>
            """, unsafe_allow_html=True)
            
            # Display specific dimensions
            dim_col1, dim_col2 = st.columns(2)
            
            with dim_col1:
                for dim_name in ['length', 'width', 'breadth', 'height']:
                    if dim_name in technical_dims:
                        dim_data = technical_dims[dim_name]
                        st.metric(dim_name.title(), f"{dim_data['value']} {dim_data['unit']}")
            
            with dim_col2:
                for dim_name in ['depth', 'diameter', 'radius']:
                    if dim_name in technical_dims:
                        dim_data = technical_dims[dim_name]
                        st.metric(dim_name.title(), f"{dim_data['value']} {dim_data['unit']}")
            
            # Show all dimensions found
            if 'all_dimensions' in technical_dims:
                st.subheader("📏 All Dimensions Found")
                all_dims = technical_dims['all_dimensions']
                if all_dims:
                    dims_data = {
                        'Dimension': [f"{dim['value']} {dim['unit']}" for dim in all_dims],
                        'Value': [dim['value'] for dim in all_dims],
                        'Unit': [dim['unit'] for dim in all_dims]
                    }
                    dims_df = pd.DataFrame(dims_data)
                    st.dataframe(dims_df, width='stretch')
        
        # Technical drawing detection
        if properties.get('is_technical_drawing', False):
            st.success("🎯 **Technical Drawing Detected** - This appears to be a technical drawing with dimensions and specifications.")
        
        # AI-powered contextual analysis
        ai_analysis = properties.get('ai_analysis', {})
        if ai_analysis and not ai_analysis.get('error'):
            st.markdown("""
            <div class="metric-card">
                <h4>🤖 AI-Powered Contextual Analysis</h4>
            </div>
            """, unsafe_allow_html=True)
            
            # CRS Information
            crs_info = ai_analysis.get('crs_info', {})
            if crs_info:
                st.subheader("🗺️ Coordinate Reference System (CRS)")
                crs_col1, crs_col2 = st.columns(2)
                with crs_col1:
                    if crs_info.get('coordinate_system'):
                        st.metric("Coordinate System", crs_info['coordinate_system'])
                    if crs_info.get('units'):
                        st.metric("Units", crs_info['units'])
                with crs_col2:
                    if crs_info.get('projection'):
                        st.metric("Projection", crs_info['projection'])
                    if crs_info.get('datum_references'):
                        st.metric("Datum References", ", ".join(crs_info['datum_references']))
            
            # Critical Dimensions with Context
            critical_dims = ai_analysis.get('critical_dimensions', [])
            if critical_dims:
                st.subheader("📏 Critical Dimensions (AI Contextual)")
                for dim in critical_dims:
                    with st.expander(f"{dim.get('description', 'Unknown')} - {dim.get('value', 'N/A')} {dim.get('unit', '')}"):
                        st.write(f"**Value:** {dim.get('value', 'N/A')} {dim.get('unit', '')}")
                        if dim.get('tolerance'):
                            st.write(f"**Tolerance:** {dim['tolerance']}")
                        if dim.get('context'):
                            st.write(f"**Context:** {dim['context']}")
            
            # Technical Specifications
            tech_specs = ai_analysis.get('technical_specs', {})
            if tech_specs:
                st.subheader("⚙️ Technical Specifications")
                spec_col1, spec_col2 = st.columns(2)
                with spec_col1:
                    if tech_specs.get('material'):
                        st.metric("Material", tech_specs['material'])
                    if tech_specs.get('surface_finish'):
                        st.metric("Surface Finish", tech_specs['surface_finish'])
                with spec_col2:
                    if tech_specs.get('tolerances'):
                        st.metric("Tolerances", tech_specs['tolerances'])
                    if tech_specs.get('heat_treatment'):
                        st.metric("Heat Treatment", tech_specs['heat_treatment'])
            
            # Drawing Information
            drawing_info = ai_analysis.get('drawing_info', {})
            if drawing_info:
                st.subheader("📋 Drawing Information")
                draw_col1, draw_col2 = st.columns(2)
                with draw_col1:
                    if drawing_info.get('title'):
                        st.metric("Title", drawing_info['title'])
                    if drawing_info.get('revision'):
                        st.metric("Revision", drawing_info['revision'])
                with draw_col2:
                    if drawing_info.get('scale'):
                        st.metric("Scale", drawing_info['scale'])
                    if drawing_info.get('projection'):
                        st.metric("Projection", drawing_info['projection'])
            
            # Components
            components = ai_analysis.get('components', [])
            if components:
                st.subheader("🔧 Components")
                for comp in components:
                    st.write(f"**{comp.get('part_number', 'Unknown')}**: {comp.get('description', 'No description')} (Qty: {comp.get('quantity', 'N/A')})")
            
            # Summary
            if ai_analysis.get('summary'):
                st.subheader("📝 AI Analysis Summary")
                st.info(ai_analysis['summary'])
        
        elif ai_analysis.get('error'):
            st.warning(f"AI Analysis Error: {ai_analysis['error']}")
    
    with col2:
        st.subheader("🎨 Visual Analysis")
        
        # Image display
        try:
            if file_type_name == "PDF Document":
                # For PDF, show first page
                images = convert_from_path(file_path, first_page=1, last_page=1, dpi=150)
                if images:
                    st.image(images[0], caption="First Page", width='stretch')
            else:
                # For images, show the image
                image = Image.open(file_path)
                st.image(image, caption="Image Preview", width='stretch')
        except Exception as e:
            st.warning(f"Could not display image: {str(e)}")
        
        # Color analysis
        if 'mean_color' in properties:
            st.markdown("""
            <div class="metric-card">
                <h4>Color Analysis</h4>
            </div>
            """, unsafe_allow_html=True)
            
            mean_color = properties.get('mean_color', [0, 0, 0])
            std_color = properties.get('std_color', [0, 0, 0])
            
            col_b, col_g, col_r = st.columns(3)
            with col_b:
                st.metric("Mean Blue", f"{mean_color[0]:.1f}")
            with col_g:
                st.metric("Mean Green", f"{mean_color[1]:.1f}")
            with col_r:
                st.metric("Mean Red", f"{mean_color[2]:.1f}")
    
    # Detailed properties table
    st.subheader("📋 Detailed Properties")
    
    # Create detailed properties DataFrame
    detailed_props = {
        'Property': [],
        'Value': []
    }
    
    # Add properties based on file type
    if file_type_name == "PDF Document":
        detailed_props['Property'].extend([
            'Page Count', 'File Size', 'Is Encrypted', 'Text Length',
            'Title', 'Author', 'Subject', 'Creator'
        ])
        detailed_props['Value'].extend([
            f"{properties.get('page_count', 0)}",
            f"{properties.get('size_bytes', 0):,} bytes",
            "Yes" if properties.get('is_encrypted', False) else "No",
            f"{properties.get('text_length', 0):,}",
            properties.get('title', 'N/A'),
            properties.get('author', 'N/A'),
            properties.get('subject', 'N/A'),
            properties.get('creator', 'N/A')
        ])
    else:
        detailed_props['Property'].extend([
            'Width', 'Height', 'Area (pixels)', 'Color Mode', 'Format',
            'File Size', 'Has Transparency', 'Text Length', 'Edge Pixels'
        ])
        detailed_props['Value'].extend([
            f"{properties.get('width', 0):,}",
            f"{properties.get('height', 0):,}",
            f"{properties.get('area_pixels', 0):,}",
            properties.get('mode', 'N/A'),
            properties.get('format', 'N/A'),
            f"{properties.get('size_bytes', 0):,} bytes",
            "Yes" if properties.get('has_transparency', False) else "No",
            f"{properties.get('text_length', 0):,}",
            f"{properties.get('edge_pixels', 0):,}"
        ])
    
    df = pd.DataFrame(detailed_props)
    st.dataframe(df, width='stretch')

def main():
    """Main Streamlit application."""
    
    # Header
    st.markdown('<h1 class="main-header">📐 3D & 2D File Analyzer</h1>', unsafe_allow_html=True)
    st.markdown("Upload and analyze 3D files (volume, surface area) or 2D files (images, PDFs) to extract geometric and content properties.")
    
    # Create tabs
    tab1, tab2 = st.tabs(["📐 3D Analysis", "📄 2D Analysis"])
    
    # Sidebar
    st.sidebar.header("📁 File Upload")
    
    # File uploader for 3D files
    uploaded_3d_file = st.sidebar.file_uploader(
        "Choose a 3D file",
        type=['stl', 'step', 'stp', 'obj', 'ply', 'off', '3ds', 'dae', 'fbx', 'gltf', 'glb', 'x3d', 'wrl', 'iges', 'igs'],
        help="Supported 3D formats: STL, STEP, OBJ, PLY, OFF, 3DS, DAE, FBX, glTF, X3D, VRML, IGES",
        key="3d_uploader"
    )
    
    # File uploader for 2D files
    uploaded_2d_file = st.sidebar.file_uploader(
        "Choose a 2D file",
        type=['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'tif', 'webp', 'pdf'],
        help="Supported 2D formats: Images (JPG, PNG, GIF, etc.) and PDFs",
        key="2d_uploader"
    )
    
    # Unit selection
    st.sidebar.header("📏 Units")
    unit_options = {
        "Millimeter (mm)": Unit.MILLIMETER,
        "Centimeter (cm)": Unit.CENTIMETER,
        "Meter (m)": Unit.METER,
        "Inch (in)": Unit.INCH,
        "Foot (ft)": Unit.FOOT,
        "Yard (yd)": Unit.YARD
    }
    
    selected_unit_name = st.sidebar.selectbox(
        "Select measurement unit:",
        options=list(unit_options.keys()),
        index=0,  # Default to millimeter
        help="All measurements will be converted to the selected unit"
    )
    selected_unit = unit_options[selected_unit_name]
    
    # AI Provider selection
    st.sidebar.header("🤖 AI Analysis")
    ai_provider = st.sidebar.selectbox(
        "Select AI Provider:",
        options=["openai", "anthropic"],
        format_func=lambda x: "OpenAI GPT" if x == "openai" else "Anthropic Claude",
        index=0,
        key="ai_provider"
    )
    
    # Check API key availability
    if ai_provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            st.sidebar.warning("⚠️ OpenAI API key not found. Set OPENAI_API_KEY in .env file")
        else:
            st.sidebar.success("✅ OpenAI API key configured")
    else:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            st.sidebar.warning("⚠️ Anthropic API key not found. Set ANTHROPIC_API_KEY in .env file")
        else:
            st.sidebar.success("✅ Anthropic API key configured")
    
    # Add note about file format support
    st.sidebar.info("""
    **File Format Support:**
    
    **3D Files:**
    - ✅ **STL, OBJ, PLY**: Full support
    - ⚠️ **STEP, IGES**: Limited support (CAD formats)
    - ✅ **Other 3D formats**: Basic support
    
    **2D Files:**
    - ✅ **Images**: JPG, PNG, GIF, BMP, TIFF, WebP
    - ✅ **PDFs**: Text extraction, page analysis
    """)
    
    # Process files in their respective tabs
    with tab1:
        st.subheader("3D File Analysis")
        if uploaded_3d_file is not None:
            process_3d_file(uploaded_3d_file, selected_unit)
        else:
            st.info("👆 Please upload a 3D file using the file uploader in the sidebar to get started.")
            show_3d_formats()
    
    with tab2:
        st.subheader("2D File Analysis")
        if uploaded_2d_file is not None:
            process_2d_file(uploaded_2d_file, selected_unit)
        else:
            st.info("👆 Please upload a 2D file using the file uploader in the sidebar to get started.")
            show_2d_formats()

def process_3d_file(uploaded_file, selected_unit):
    """Process 3D file upload and analysis."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_file:
        tmp_file.write(uploaded_file.getvalue())
        tmp_file_path = tmp_file.name
    
    try:
        # File information
        file_type = detect_file_type(tmp_file_path)
        
        st.markdown(f"""
        <div class="file-info">
            <h3>📄 File Information</h3>
            <p><strong>Name:</strong> {uploaded_file.name}</p>
            <p><strong>Size:</strong> {uploaded_file.size:,} bytes</p>
            <p><strong>Type:</strong> {file_type}</p>
            <p><strong>Display Units:</strong> {selected_unit.value[2]} ({selected_unit.value[0]})</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Analyze 3D file
        with st.spinner("Loading and analyzing 3D file..."):
            mesh = load_3d_file(tmp_file_path)
            
            if mesh is not None:
                # Calculate properties
                properties = calculate_mesh_properties(mesh)
                
                # Display results in columns
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("📊 Geometric Properties")
                    
                    # Basic metrics
                    st.markdown("""
                    <div class="metric-card">
                        <h4>Basic Measurements</h4>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    metric_col1, metric_col2 = st.columns(2)
                    
                    with metric_col1:
                        st.metric("Volume", format_number(properties.get('volume', 0), "", selected_unit) + "³")
                        st.metric("Surface Area", format_number(properties.get('surface_area', 0), "", selected_unit) + "²")
                        st.metric("Bounding Box Volume", format_number(properties.get('bbox_volume', 0), "", selected_unit) + "³")
                    
                    with metric_col2:
                        st.metric("Convex Volume", format_number(properties.get('convex_volume', 0), "", selected_unit) + "³")
                        st.metric("Convexity", f"{properties.get('convexity', 0):.6f}")
                        st.metric("Is Watertight", "✅ Yes" if properties.get('is_watertight', False) else "❌ No")
                    
                    # Mesh statistics
                    st.markdown("""
                    <div class="metric-card">
                        <h4>Mesh Statistics</h4>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    stats_col1, stats_col2 = st.columns(2)
                    
                    with stats_col1:
                        st.metric("Vertices", f"{properties.get('vertex_count', 0):,}")
                        st.metric("Faces", f"{properties.get('face_count', 0):,}")
                    
                    with stats_col2:
                        st.metric("Edges", f"{properties.get('edge_count', 0):,}")
                        st.metric("Is Empty", "❌ Yes" if properties.get('is_empty', True) else "✅ No")
                
                with col2:
                    st.subheader("📐 Dimensions")
                    
                    # Bounding box dimensions
                    bounds = properties.get('bounds', None)
                    if bounds is not None:
                        extents = properties.get('extents', None)
                        centroid = properties.get('centroid', None)
                        
                        st.markdown("""
                        <div class="metric-card">
                            <h4>Bounding Box</h4>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        dim_col1, dim_col2 = st.columns(2)
                        
                        with dim_col1:
                            st.metric("Width (X)", format_number(extents[0], "", selected_unit))
                            st.metric("Height (Y)", format_number(extents[1], "", selected_unit))
                            st.metric("Depth (Z)", format_number(extents[2], "", selected_unit))
                        
                        with dim_col2:
                            st.metric("Min X", format_number(bounds[0][0], "", selected_unit))
                            st.metric("Min Y", format_number(bounds[0][1], "", selected_unit))
                            st.metric("Min Z", format_number(bounds[0][2], "", selected_unit))
                        
                        if centroid is not None:
                            st.markdown("""
                            <div class="metric-card">
                                <h4>Centroid</h4>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            cent_col1, cent_col2, cent_col3 = st.columns(3)
                            with cent_col1:
                                st.metric("X", format_number(centroid[0], "", selected_unit))
                            with cent_col2:
                                st.metric("Y", format_number(centroid[1], "", selected_unit))
                            with cent_col3:
                                st.metric("Z", format_number(centroid[2], "", selected_unit))
                
                # 3D Visualization
                st.subheader("🎨 3D Visualization")
                fig = create_3d_visualization(mesh)
                st.plotly_chart(fig, width='stretch')
                
                # Detailed properties table
                st.subheader("📋 Detailed Properties")
                
                # Create a detailed properties DataFrame
                detailed_props = {
                    'Property': [
                        'Volume', 'Surface Area', 'Bounding Box Volume', 'Convex Volume',
                        'Convexity', 'Vertex Count', 'Face Count', 'Edge Count',
                        'Is Watertight', 'Is Winding Consistent', 'Is Empty'
                    ],
                    'Value': [
                        format_number(properties.get('volume', 0), "", selected_unit) + "³",
                        format_number(properties.get('surface_area', 0), "", selected_unit) + "²",
                        format_number(properties.get('bbox_volume', 0), "", selected_unit) + "³",
                        format_number(properties.get('convex_volume', 0), "", selected_unit) + "³",
                        f"{properties.get('convexity', 0):.6f}",
                        f"{properties.get('vertex_count', 0):,}",
                        f"{properties.get('face_count', 0):,}",
                        f"{properties.get('edge_count', 0):,}",
                        "Yes" if properties.get('is_watertight', False) else "No",
                        "Yes" if properties.get('is_winding_consistent', False) else "No",
                        "Yes" if properties.get('is_empty', True) else "No"
                    ]
                }
                
                df = pd.DataFrame(detailed_props)
                st.dataframe(df, width='stretch')
            
            else:
                st.error("Failed to load the 3D file. Please check if the file format is supported.")
    
    finally:
        # Clean up temporary file
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)

def process_2d_file(uploaded_file, selected_unit):
    """Process 2D file upload and analysis."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_file:
        tmp_file.write(uploaded_file.getvalue())
        tmp_file_path = tmp_file.name
    
    try:
        # File information
        file_type = detect_file_type(tmp_file_path)
        
        st.markdown(f"""
        <div class="file-info">
            <h3>📄 File Information</h3>
            <p><strong>Name:</strong> {uploaded_file.name}</p>
            <p><strong>Size:</strong> {uploaded_file.size:,} bytes</p>
            <p><strong>Type:</strong> {file_type}</p>
            <p><strong>Display Units:</strong> {selected_unit.value[2]} ({selected_unit.value[0]})</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Analyze 2D file
        with st.spinner("Loading and analyzing 2D file..."):
            file_ext = Path(tmp_file_path).suffix.lower()
            
            if file_ext == '.pdf':
                properties = analyze_pdf(tmp_file_path)
                file_type_name = "PDF Document"
            else:
                properties = analyze_2d_image(tmp_file_path)
                file_type_name = "2D Image"
        
        if properties:
            # Display 2D file analysis
            display_2d_analysis(properties, file_type_name, selected_unit, tmp_file_path, ai_provider)
        else:
            st.error("Failed to analyze the 2D file.")
    
    finally:
        # Clean up temporary file
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)

def show_3d_formats():
    """Show 3D file format information."""
    st.subheader("📋 Supported 3D File Formats")
    
    formats_data = {
        'Format': ['STL', 'STEP/STP', 'OBJ', 'PLY', 'OFF', '3DS', 'DAE', 'FBX', 'glTF/glb', 'X3D', 'VRML', 'IGES/IGS'],
        'Description': [
            'Stereolithography - Most common for 3D printing',
            'Standard for Exchange of Product Data - CAD format',
            'Wavefront OBJ - Simple 3D format',
            'Polygon File Format - Stanford format',
            'Object File Format - Geometry format',
            '3D Studio - Autodesk format',
            'Collada - XML-based format',
            'Filmbox - Autodesk format',
            'GL Transmission Format - Web 3D format',
            'Extensible 3D - Web 3D standard',
            'Virtual Reality Modeling Language',
            'Initial Graphics Exchange Specification'
        ]
    }
    
    formats_df = pd.DataFrame(formats_data)
    st.dataframe(formats_df, width='stretch')

def show_2d_formats():
    """Show 2D file format information."""
    st.subheader("📋 Supported 2D File Formats")
    
    formats_data = {
        'Format': ['JPG/JPEG', 'PNG', 'GIF', 'BMP', 'TIFF', 'WebP', 'PDF'],
        'Description': [
            'JPEG Image - Compressed image format',
            'PNG Image - Lossless image with transparency',
            'GIF Image - Animated or static image',
            'BMP Image - Bitmap image format',
            'TIFF Image - High-quality image format',
            'WebP Image - Modern web image format',
            'PDF Document - Portable Document Format'
        ]
    }
    
    formats_df = pd.DataFrame(formats_data)
    st.dataframe(formats_df, width='stretch')

if __name__ == "__main__":
    main()
