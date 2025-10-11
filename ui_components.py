"""
UI components and display functions for the Streamlit application.
"""

import streamlit as st
import pandas as pd
from typing import Dict, Any
from config import Unit, CUSTOM_CSS
from utils import format_number, convert_dimension_to_unit, convert_units
from analysis_2d import analyze_2d_image, analyze_pdf
from analysis_3d import load_3d_file, calculate_mesh_properties, create_3d_visualization

# 2D processing libraries
try:
    from PIL import Image
    from pdf2image import convert_from_path
    TWOD_AVAILABLE = True
except ImportError:
    TWOD_AVAILABLE = False

def display_2d_analysis(properties: Dict[str, Any], file_type_name: str, selected_unit: Unit, file_path: str, ai_provider: str = "openai"):
    """Display 2D file analysis results - focused on foundry quoting."""
    
    # Small file info card at top
    file_name = file_path.split('/')[-1]
    file_size_kb = properties.get('size_bytes', 0) / 1024
    st.markdown(f"""
        <div style="background: #f0f0f0; padding: 8px 12px; border-radius: 5px; margin-bottom: 15px; font-size: 0.85em;">
            <strong>{file_name}</strong> • {file_size_kb:.1f} KB • {properties.get('page_count', 1)} page(s)
        </div>
    """, unsafe_allow_html=True)
    
    # MAIN FOCUS: Drawing display - full width, prominent
    st.markdown("### 📐 Technical Drawing")
    try:
        if file_type_name == "PDF Document" and TWOD_AVAILABLE:
            images = convert_from_path(file_path, first_page=1, last_page=1, dpi=200)
            if images:
                st.image(images[0], use_container_width=True)
        elif TWOD_AVAILABLE:
            image = Image.open(file_path)
            st.image(image, use_container_width=True)
    except Exception as e:
        st.error(f"Could not display drawing: {str(e)}")
    
    st.markdown("---")
    
    # AI Analysis - Foundry Quoting Data
    ai_analysis = properties.get('ai_analysis', {})
    
    if ai_analysis and not ai_analysis.get('error'):
        # Show analysis method
        analysis_method = ai_analysis.get('_analysis_method', 'unknown')
        ai_provider = ai_analysis.get('_ai_provider', 'unknown')
        
        if analysis_method == 'vision_ai':
            method_badge = "🤖 Vision AI (analyzing drawing image directly)"
        else:
            method_badge = "📝 Text-based AI (OCR text only)"
        
        st.markdown(f"### 💰 Quoting Analysis ({method_badge})")
        
        # Quoting Summary - Most Important
        if ai_analysis.get('quoting_summary'):
            st.info(f"**📋 Summary:** {ai_analysis['quoting_summary']}")
        
        # Two column layout for key data
        col1, col2 = st.columns(2)
        
        with col1:
            # Part Information
            part_info = ai_analysis.get('part_info', {})
            if part_info and any(part_info.values()):
                st.markdown("#### 🏷️ Part Information")
                if part_info.get('part_number'):
                    st.metric("Part Number", part_info['part_number'])
                if part_info.get('part_name'):
                    st.write(f"**Name:** {part_info['part_name']}")
                if part_info.get('revision'):
                    st.write(f"**Revision:** {part_info['revision']}")
                if part_info.get('quantity'):
                    st.metric("Quantity", f"{part_info['quantity']}")
            
            # Material Specs
            material = ai_analysis.get('material', {})
            if material and any(material.values()):
                st.markdown("#### 🔩 Material Specification")
                if material.get('specification'):
                    st.write(f"**Material:** {material['specification']}")
                if material.get('heat_treatment'):
                    st.write(f"**Heat Treatment:** {material['heat_treatment']}")
                if material.get('hardness'):
                    st.write(f"**Hardness:** {material['hardness']}")
        
        with col2:
            # Tolerances
            tolerances = ai_analysis.get('tolerances', {})
            if tolerances and any(tolerances.values()):
                st.markdown("#### 📏 Tolerances & Finish")
                if tolerances.get('general_tolerance'):
                    st.write(f"**General Tolerance:** {tolerances['general_tolerance']}")
                if tolerances.get('surface_finish'):
                    st.write(f"**Surface Finish:** {tolerances['surface_finish']}")
                if tolerances.get('critical_tolerances'):
                    st.write("**Critical Tolerances:**")
                    for tol in tolerances['critical_tolerances']:
                        st.write(f"  • {tol}")
            
            # Casting Complexity
            complexity = ai_analysis.get('casting_complexity', {})
            if complexity and any(complexity.values()):
                st.markdown("#### ⚙️ Casting Complexity")
                if complexity.get('min_wall_thickness'):
                    st.write(f"**Min Wall Thickness:** {complexity['min_wall_thickness']}")
                if complexity.get('has_cores'):
                    st.write(f"**Requires Cores:** {complexity['has_cores']}")
                if complexity.get('has_undercuts'):
                    st.write(f"**Has Undercuts:** {complexity['has_undercuts']}")
                if complexity.get('complexity_notes'):
                    st.write(f"*{complexity['complexity_notes']}*")
        
        # Dimensions - Full width table
        dimensions = ai_analysis.get('dimensions', [])
        if dimensions:
            st.markdown("#### 📐 Dimensions for Quoting")
            dims_data = []
            for dim in dimensions:
                dims_data.append({
                    'Type': dim.get('type', 'unknown').replace('_', ' ').title(),
                    'Value': f"{dim.get('value', '')} {dim.get('unit', '')}",
                    'Tolerance': dim.get('tolerance', '-'),
                    'Description': dim.get('description', '-')
                })
            
            if dims_data:
                dims_df = pd.DataFrame(dims_data)
                st.dataframe(dims_df, use_container_width=True, hide_index=True)
    
    elif ai_analysis.get('error'):
        st.warning(f"⚠️ AI Analysis Error: {ai_analysis['error']}")
        st.info("💡 Make sure your OpenAI or Anthropic API key is configured in the .env file")
    
    else:
        st.info("🤖 No AI analysis available. Upload a technical drawing with visible text/dimensions for automatic extraction.")
    
    # Optional: Show raw extracted text in expandable section
    extracted_text = properties.get('extracted_text', '')
    if extracted_text and len(extracted_text) > 50:
        with st.expander("📄 View Extracted Text (Raw OCR)"):
            st.text_area("", extracted_text, height=200, label_visibility="collapsed")

def display_3d_analysis(properties: Dict[str, Any], mesh, selected_unit: Unit, model_source_unit: Unit = Unit.MILLIMETER):
    """Display 3D file analysis results with proper unit conversion.
    
    Args:
        properties: Mesh properties dictionary
        mesh: The trimesh object
        selected_unit: Unit to display measurements in
        model_source_unit: Unit the 3D model was created in
    """
    
    # Convert all dimensional properties from source unit to display unit
    def convert_value(value, dimension_power=1):
        """Convert a value from source unit to display unit.
        dimension_power: 1 for length, 2 for area, 3 for volume
        """
        if value is None:
            return 0
        conversion_factor = convert_units(1.0, model_source_unit, selected_unit)
        return value * (conversion_factor ** dimension_power)
    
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
            st.metric("Volume", f"{convert_value(properties.get('volume', 0), 3):.3f} {selected_unit.value[0]}³")
            st.metric("Surface Area", f"{convert_value(properties.get('surface_area', 0), 2):.3f} {selected_unit.value[0]}²")
            st.metric("Bounding Box Volume", f"{convert_value(properties.get('bbox_volume', 0), 3):.3f} {selected_unit.value[0]}³")
        
        with metric_col2:
            st.metric("Convex Volume", f"{convert_value(properties.get('convex_volume', 0), 3):.3f} {selected_unit.value[0]}³")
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
            
            # Check if dimensions seem too small (possible unit mismatch)
            max_extent = max(extents) if extents is not None else 0
            if max_extent < 1.0 and model_source_unit == Unit.MILLIMETER:
                st.warning(f"⚠️ **Dimensions are very small ({max_extent:.3f} mm)!** Your STEP file may be in METERS, not mm. Try changing '3D Model Source Unit' to 'Meter (m)' in the sidebar.")
            elif max_extent > 10000 and model_source_unit != Unit.MILLIMETER:
                st.warning(f"⚠️ **Dimensions are very large ({max_extent:.1f})!** Your model may actually be in MILLIMETERS. Try changing '3D Model Source Unit' to 'Millimeter (mm)' in the sidebar.")
            
            st.markdown("""
            <div class="metric-card">
                <h4>Bounding Box</h4>
            </div>
            """, unsafe_allow_html=True)
            
            dim_col1, dim_col2 = st.columns(2)
            
            with dim_col1:
                st.metric("Width (X)", f"{convert_value(extents[0]):.3f} {selected_unit.value[0]}")
                st.metric("Height (Y)", f"{convert_value(extents[1]):.3f} {selected_unit.value[0]}")
                st.metric("Depth (Z)", f"{convert_value(extents[2]):.3f} {selected_unit.value[0]}")
            
            with dim_col2:
                st.metric("Min X", f"{convert_value(bounds[0][0]):.3f} {selected_unit.value[0]}")
                st.metric("Min Y", f"{convert_value(bounds[0][1]):.3f} {selected_unit.value[0]}")
                st.metric("Min Z", f"{convert_value(bounds[0][2]):.3f} {selected_unit.value[0]}")
            
            if centroid is not None:
                st.markdown("""
                <div class="metric-card">
                    <h4>Centroid</h4>
                </div>
                """, unsafe_allow_html=True)
                
                cent_col1, cent_col2, cent_col3 = st.columns(3)
                with cent_col1:
                    st.metric("X", f"{convert_value(centroid[0]):.3f} {selected_unit.value[0]}")
                with cent_col2:
                    st.metric("Y", f"{convert_value(centroid[1]):.3f} {selected_unit.value[0]}")
                with cent_col3:
                    st.metric("Z", f"{convert_value(centroid[2]):.3f} {selected_unit.value[0]}")
    
    # 3D Visualization
    st.subheader("🎨 3D Visualization")
    fig = create_3d_visualization(mesh)
    st.plotly_chart(fig, width='stretch')
    
    # Detailed properties table
    st.subheader("📋 Detailed Properties")
    
    # Add note about unit conversion
    st.info(f"ℹ️ Model created in: **{model_source_unit.value[2]}**, displayed in: **{selected_unit.value[2]}**")
    
    # Create a detailed properties DataFrame
    detailed_props = {
        'Property': [
            'Volume', 'Surface Area', 'Bounding Box Volume', 'Convex Volume',
            'Convexity', 'Vertex Count', 'Face Count', 'Edge Count',
            'Is Watertight', 'Is Winding Consistent', 'Is Empty'
        ],
        'Value': [
            f"{convert_value(properties.get('volume', 0), 3):.3f} {selected_unit.value[0]}³",
            f"{convert_value(properties.get('surface_area', 0), 2):.3f} {selected_unit.value[0]}²",
            f"{convert_value(properties.get('bbox_volume', 0), 3):.3f} {selected_unit.value[0]}³",
            f"{convert_value(properties.get('convex_volume', 0), 3):.3f} {selected_unit.value[0]}³",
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

def display_comparison_tab(drawing_properties: Dict[str, Any], model_properties: Dict[str, Any], 
                           drawing_path: str, model_mesh, selected_unit: Unit, model_source_unit: Unit = Unit.MILLIMETER):
    """Display comparison between 2D drawing and 3D model for quality control.
    
    Args:
        drawing_properties: Properties extracted from 2D drawing
        model_properties: Properties extracted from 3D model
        drawing_path: Path to the 2D drawing file
        model_mesh: The 3D mesh object
        selected_unit: Unit to display measurements in
        model_source_unit: Unit the 3D model was created in
    """
    
    st.markdown("### 📊 Comparison Overview")
    
    # Unit conversion helper
    def convert_3d_dimension(value, dimension_power=1):
        """Convert 3D model dimension from source unit to display unit."""
        if value is None:
            return 0
        conversion_factor = convert_units(1.0, model_source_unit, selected_unit)
        return value * (conversion_factor ** dimension_power)
    
    # Side-by-side display
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 📄 Technical Drawing")
        try:
            if drawing_path.endswith('.pdf') and TWOD_AVAILABLE:
                images = convert_from_path(drawing_path, first_page=1, last_page=1, dpi=150)
                if images:
                    st.image(images[0], width='stretch')
            elif TWOD_AVAILABLE:
                image = Image.open(drawing_path)
                st.image(image, width='stretch')
        except Exception as e:
            st.error(f"Could not display drawing: {str(e)}")
    
    with col2:
        st.markdown("#### 📦 3D Model")
        fig = create_3d_visualization(model_mesh)
        st.plotly_chart(fig, width='stretch', key="comparison_3d_view")
    
    st.markdown("---")
    
    # Dimension comparison
    st.markdown("### 📐 Dimension Comparison")
    
    ai_analysis = drawing_properties.get('ai_analysis', {})
    dimensions_2d = ai_analysis.get('dimensions', [])
    
    if dimensions_2d and model_properties:
        # Get 3D dimensions in source units, convert to display units
        extents_source = model_properties.get('extents', [0, 0, 0])
        extents_display = [convert_3d_dimension(e) for e in extents_source]
        
        # Sort 3D extents to identify largest, middle, smallest
        extents_sorted = sorted(extents_display, reverse=True)  # [largest, middle, smallest]
        
        # Debug: Show what we're working with
        st.info(f"🔍 **Debug Info:** 3D Model extents = [{extents_display[0]:.2f}, {extents_display[1]:.2f}, {extents_display[2]:.2f}] {selected_unit.value[0]} (X, Y, Z)\n\n"
                f"Sorted (L→W→H): [{extents_sorted[0]:.2f}, {extents_sorted[1]:.2f}, {extents_sorted[2]:.2f}] {selected_unit.value[0]}")
        
        # Collect 2D dimensions and sort them to match with 3D
        dims_2d_collected = {}
        for dim in dimensions_2d:
            dim_type = dim.get('type', '').lower()
            dim_value_raw = dim.get('value')
            dim_unit_raw = dim.get('unit', 'mm')
            dim_description = dim.get('description', '')
            
            if dim_value_raw:
                try:
                    # Convert 2D dimension to selected unit
                    dim_value_converted = convert_dimension_to_unit(
                        float(dim_value_raw), 
                        dim_unit_raw, 
                        selected_unit
                    )
                    
                    # Categorize the dimension
                    if 'length' in dim_type or 'overall_length' in dim_type:
                        dims_2d_collected['length'] = dim_value_converted
                    elif 'width' in dim_type or 'overall_width' in dim_type:
                        dims_2d_collected['width'] = dim_value_converted
                    elif 'height' in dim_type or 'overall_height' in dim_type:
                        dims_2d_collected['height'] = dim_value_converted
                    elif 'depth' in dim_type or 'bore' in dim_type:
                        if 'depth' not in dims_2d_collected:  # Avoid overwriting
                            dims_2d_collected['depth'] = dim_value_converted
                    
                except (ValueError, TypeError):
                    continue
        
        # Smart matching: Match 2D dimensions to 3D by size similarity
        comparison_data = []
        used_3d_indices = set()
        
        # Helper function to find best matching 3D dimension
        def find_best_3d_match(target_2d_value, exclude_indices=set()):
            best_idx = None
            best_diff = float('inf')
            for idx, val_3d in enumerate(extents_display):
                if idx in exclude_indices:
                    continue
                diff = abs(target_2d_value - val_3d)
                if diff < best_diff:
                    best_diff = diff
                    best_idx = idx
            return best_idx
        
        # Process 2D dimensions and match with 3D
        for dim_name, dim_2d_value in sorted(dims_2d_collected.items(), key=lambda x: x[1], reverse=True):
            # Find the best matching 3D dimension
            best_3d_idx = find_best_3d_match(dim_2d_value, used_3d_indices)
            
            if best_3d_idx is not None:
                used_3d_indices.add(best_3d_idx)
                dim_3d_value = extents_display[best_3d_idx]
                
                # Calculate match
                diff_abs = abs(dim_2d_value - dim_3d_value)
                diff_percent = (diff_abs / dim_3d_value * 100) if dim_3d_value > 0 else 0
                
                # Tolerance check (within 2% or 5 units for good match)
                if diff_percent < 1 or diff_abs < 2:
                    match_icon = '✅'
                elif diff_percent < 5 or diff_abs < 10:
                    match_icon = '⚠️'
                else:
                    match_icon = '❌'
                
                difference = f"±{diff_abs:.2f} ({diff_percent:.1f}%)"
                
                # Create dimension label
                axis_label = {0: 'X', 1: 'Y', 2: 'Z'}[best_3d_idx]
                dim_label = f"{dim_name.replace('_', ' ').title()} ({axis_label})"
                
                comparison_data.append({
                    'Dimension': dim_label,
                    '2D Drawing': f"{dim_2d_value:.3f} {selected_unit.value[0]}",
                    '3D Model': f"{dim_3d_value:.3f} {selected_unit.value[0]}",
                    'Difference': difference,
                    'Match': match_icon
                })
        
        # Add any unused 3D dimensions
        for idx in range(3):
            if idx not in used_3d_indices:
                axis_label = {0: 'X', 1: 'Y', 2: 'Z'}[idx]
                comparison_data.append({
                    'Dimension': f'Dimension ({axis_label}) - 3D Only',
                    '2D Drawing': '-',
                    '3D Model': f"{extents_display[idx]:.3f} {selected_unit.value[0]}",
                    'Difference': '-',
                    'Match': '-'
                })
        
        if comparison_data:
            df = pd.DataFrame(comparison_data)
            st.dataframe(df, width='stretch', hide_index=True)
            
            # Count matches and mismatches
            matches = sum(1 for d in comparison_data if d['Match'] == '✅')
            warnings = sum(1 for d in comparison_data if d['Match'] == '⚠️')
            errors = sum(1 for d in comparison_data if d['Match'] == '❌')
            
            # Show match summary
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.metric("✅ Exact Matches", matches)
            with col_b:
                st.metric("⚠️ Close Matches", warnings)
            with col_c:
                st.metric("❌ Mismatches", errors)
            
            # Add alert if there are significant mismatches
            if errors > 0:
                st.error(f"⚠️ **QUALITY ALERT:** Found {errors} significant dimension mismatch(es) between 2D drawing and 3D model! "
                        "This could indicate:\n"
                        "- Wrong 3D model source unit selected (check if STEP file should be in Meters)\n"
                        "- 2D drawing shows different part or revision\n"
                        "- AI extracted incorrect dimensions from drawing (try uploading higher quality image)")
            elif warnings > 0:
                st.warning(f"⚠️ Found {warnings} dimension(s) with minor differences. Verify these are within acceptable tolerances.")
            else:
                st.success("✅ All dimensions match! 2D drawing and 3D model are consistent.")
            
            # Add note about units and conversion
            st.info(f"ℹ️ All dimensions displayed in **{selected_unit.value[2]} ({selected_unit.value[0]})**.\n\n"
                   f"📐 3D Model created in **{model_source_unit.value[2]}**, 2D Drawing units auto-detected and converted.")
        else:
            st.warning("No comparable dimensions found in the 2D drawing.")
    else:
        st.info("Unable to extract dimensions from 2D drawing for comparison.")
    
    # Model properties summary
    st.markdown("### 📊 3D Model Properties")
    metric_col1, metric_col2, metric_col3 = st.columns(3)
    
    with metric_col1:
        st.metric("Volume", f"{convert_3d_dimension(model_properties.get('volume', 0), 3):.3f} {selected_unit.value[0]}³")
    
    with metric_col2:
        st.metric("Surface Area", f"{convert_3d_dimension(model_properties.get('surface_area', 0), 2):.3f} {selected_unit.value[0]}²")
    
    with metric_col3:
        st.metric("Is Watertight", "✅ Yes" if model_properties.get('is_watertight', False) else "❌ No")

def display_quotation_tab(drawing_properties: Dict[str, Any], model_properties: Dict[str, Any],
                          selected_unit: Unit, model_source_unit: Unit,
                          uploaded_2d_filename: str, uploaded_3d_filename: str):
    """Display quotation generation tab with auto-populated data from 2D and 3D analysis."""
    
    import datetime
    from requirements_rules import suggest_requirements
    from database import get_all_material_grades
    from cost_calculator import CostCalculator
    
    # Unit conversion helper
    def convert_3d_dimension(value, dimension_power=1):
        """Convert 3D model dimension from source unit to display unit."""
        if value is None:
            return 0
        conversion_factor = convert_units(1.0, model_source_unit, selected_unit)
        return value * (conversion_factor ** dimension_power)
    
    # Extract data from analyses
    ai_analysis = drawing_properties.get('ai_analysis', {})
    part_info = ai_analysis.get('part_info', {})
    material = ai_analysis.get('material', {})
    dimensions_2d = ai_analysis.get('dimensions', [])
    casting_complexity = ai_analysis.get('casting_complexity', {})
    
    # Get 3D dimensions
    extents_source = model_properties.get('extents', [0, 0, 0])
    extents_display = [convert_3d_dimension(e) for e in extents_source]
    extents_sorted = sorted(extents_display, reverse=True)  # [L, W, H]
    
    volume_mm3 = convert_3d_dimension(model_properties.get('volume', 0), 3)
    surface_area_mm2 = convert_3d_dimension(model_properties.get('surface_area', 0), 2)
    
    # Material density (kg/m³) - common casting materials
    material_densities = {
        'aluminum': 2700,
        'steel': 7850,
        'cast iron': 7200,
        'brass': 8500,
        'bronze': 8800
    }
    
    # Estimate material type from AI analysis
    material_spec = material.get('specification', '').lower()
    density = 2700  # Default to aluminum
    for mat_type, mat_density in material_densities.items():
        if mat_type in material_spec:
            density = mat_density
            break
    
    # Calculate weight (volume in mm³ to kg)
    volume_m3 = volume_mm3 / 1e9  # Convert mm³ to m³
    weight_kg = volume_m3 * density
    
    # Header with date
    col_header1, col_header2 = st.columns([3, 1])
    with col_header1:
        st.markdown("# 📄 Quotation Break-up")
    with col_header2:
        current_date = datetime.datetime.now().strftime("%d.%m.%Y")
        st.markdown(f"**Date:** {current_date}")
        st.markdown(f"**Rev. No:** 0")
    
    st.markdown("---")
    
    # Prepare defaults from AI + rules
    ai_defaults = {
        'material_grade': material.get('specification', 'Al-Si12(LM6)'),
        'heat_treatment': material.get('heat_treatment', ''),
        'hardness': material.get('hardness', ''),
        'surface_finish': ai_analysis.get('tolerances', {}).get('surface_finish', ''),
        'tolerance': ai_analysis.get('tolerances', {}).get('general_tolerance', ''),
        'quantity': int(part_info.get('quantity') or 250),
    }
    initial_finishes = []
    sf_text = str(ai_defaults['surface_finish']).lower()
    if 'anod' in sf_text:
        initial_finishes.append('Anodizing')
    if 'powder' in sf_text:
        initial_finishes.append('Powder Coating')

    rule_suggestions = suggest_requirements(ai_defaults['material_grade'], initial_finishes)

    # Initialize session state bucket
    if 'quotation' not in st.session_state:
        st.session_state['quotation'] = {}

    qstate = st.session_state['quotation']

    # Basic Information Section
    st.markdown("### 📋 Basic Information")
    col1, col2 = st.columns(2)
    
    with col1:
        customer_name = st.text_input("Customer Name", value="", key="cust_name")
        drawing_no = st.text_input("Drawing No", value=part_info.get('part_number', uploaded_2d_filename), key="draw_no")
        part_name = st.text_input("Part Name", value=part_info.get('part_name', ''), key="part_name")
        
    with col2:
        material_choices = get_all_material_grades() or [ai_defaults['material_grade']]
        try:
            material_index = max(material_choices.index(ai_defaults['material_grade']), 0)
        except ValueError:
            material_index = 0
        material_grade = st.selectbox("Material grade", options=material_choices, index=material_index, key="mat_grade_select")
        as_cast_weight = st.number_input("As cast weight (15% extra)", value=float(weight_kg * 1.15), format="%.3f", key="as_cast_wt")
        finished_weight = st.number_input("Finished Weight (kg)", value=float(weight_kg), format="%.3f", key="fin_wt")
    
    # Dimensions and Criticality with source selector
    col3, col4, col5 = st.columns([2, 1, 1])
    with col3:
        st.markdown("**Overall dim (LxBxH)**")
        
        # Add dimension source selector
        dim_source = st.radio(
            "Dimension Source:",
            options=["3D Model", "2D Drawing"],
            horizontal=True,
            key="dim_source",
            help="Select whether to use dimensions from 3D model or 2D drawing"
        )
        
        # Get dimensions based on source
        if dim_source == "2D Drawing":
            # Extract 2D dimensions - try to find overall dimensions
            dims_2d = [0, 0, 0]
            for i, dim in enumerate(dimensions_2d[:3]):
                try:
                    dims_2d[i] = float(dim.get('value', 0))
                except (ValueError, TypeError):
                    dims_2d[i] = 0
            dims_2d.sort(reverse=True)
            default_dims = dims_2d if any(dims_2d) else extents_sorted
        else:
            default_dims = extents_sorted
        
        dim_col1, dim_col2, dim_col3 = st.columns(3)
        with dim_col1:
            length = st.number_input("L", value=float(default_dims[0]), format="%.1f", key="dim_l", label_visibility="collapsed")
        with dim_col2:
            width = st.number_input("W", value=float(default_dims[1]), format="%.1f", key="dim_w", label_visibility="collapsed")
        with dim_col3:
            height = st.number_input("H", value=float(default_dims[2]), format="%.1f", key="dim_h", label_visibility="collapsed")
        st.caption(f"Dimensions in {selected_unit.value[0]} (Source: {dim_source})")
    
    with col4:
        annual_qty = st.number_input("Annual / Batch qty", value=ai_defaults['quantity'], key="annual_qty")
    
    with col5:
        casting_criticality = st.selectbox("Casting Criticality", ["HIGH", "MEDIUM", "LOW"], index=0, key="cast_crit")
        machining_criticality = st.selectbox("Machining Criticality", ["HIGH", "MEDIUM", "LOW"], index=0, key="mach_crit")
    
    # Requirements Section
    st.markdown("### ✅ Requirements (Editable)")
    req_col1, req_col2, req_col3 = st.columns(3)

    with req_col1:
        heat_treatment = st.text_input("Heat Treatment", value=(ai_defaults['heat_treatment'] or rule_suggestions.get('heat_treatment', '')), key="req_ht")
        hardness = st.text_input("Hardness (HB)", value=str(ai_defaults['hardness'] or rule_suggestions.get('hardness_hb') or ''), key="req_hardness")

    with req_col2:
        tolerance_std = st.text_input("Tolerance Standard", value=(ai_defaults['tolerance'] or rule_suggestions.get('tolerance_standard', 'ISO 2768-m')), key="req_tol")
        surface_finish_ra = st.number_input("Surface Finish Ra (µm)", value=float(rule_suggestions.get('surface_finish_ra_um', 3.2)), key="req_ra")

    with req_col3:
        finishes_selected = st.multiselect("Surface Treatments", options=["Powder Coating", "Anodizing", "Hard Anodizing", "Painting"], default=initial_finishes, key="req_finishes")

    # Per-finish parameters
    finish_params: Dict[str, Any] = {}
    for proc in finishes_selected:
        st.markdown(f"#### {proc}")
        defaults = rule_suggestions.get('finish_params', {}).get(proc, {})
        if proc == 'Powder Coating':
            col_a, col_b = st.columns(2)
            with col_a:
                pc_color = st.text_input("Color (RAL)", value=str(defaults.get('color', 'RAL 7035')), key=f"pc_color_{proc}")
            with col_b:
                pc_rate = st.number_input("Rate (₹/ft²)", value=float(defaults.get('coat_rate_rs_per_ft2', 55.0)), key=f"pc_rate_{proc}")
            finish_params[proc] = {"color": pc_color, "rate_rs_per_ft2": pc_rate}
        elif proc == 'Anodizing':
            col_a, col_b = st.columns(2)
            with col_a:
                an_thk = st.number_input("Thickness (µm)", value=float(defaults.get('thickness_um', 12.0)), key=f"an_thk_{proc}")
            with col_b:
                an_color = st.text_input("Color", value=str(defaults.get('color', 'Natural')), key=f"an_color_{proc}")
            finish_params[proc] = {"thickness_um": an_thk, "color": an_color}
        elif proc == 'Hard Anodizing':
            col_a, col_b = st.columns(2)
            with col_a:
                han_thk = st.number_input("Thickness (µm)", value=float(defaults.get('thickness_um', 35.0)), key=f"han_thk_{proc}")
            with col_b:
                han_color = st.text_input("Color", value=str(defaults.get('color', 'Natural')), key=f"han_color_{proc}")
            finish_params[proc] = {"thickness_um": han_thk, "color": han_color}
        elif proc == 'Painting':
            paint_sys = st.text_input("System", value=str(defaults.get('system', 'Epoxy-polyester')), key=f"pt_sys_{proc}")
            finish_params[proc] = {"system": paint_sys}

    # Testing & Inspection
    st.markdown("### 🔎 Testing & Inspection")
    tcol1, tcol2, tcol3 = st.columns(3)
    with tcol1:
        leak_test_enabled = st.checkbox("Leak Testing", value=False, key="t_leak")
        parts_per_hour = st.number_input("Leak Test Parts/hour", value=10, key="t_leak_pph") if leak_test_enabled else 10
    with tcol2:
        radiography_enabled = st.checkbox("Radiography", value=False, key="t_radio")
        radio_freq = st.selectbox("Radiography Frequency", ["100%", "10%", "Sample"], index=2, key="t_radio_freq") if radiography_enabled else "Sample"
    with tcol3:
        dp_enabled = st.checkbox("Dye Penetrant", value=False, key="t_dp")
        dp_area = st.number_input("DP Area (ft²)", value=1.0, key="t_dp_area") if dp_enabled else 1.0

    # Persist selection in session
    qstate.update({
        'material_grade': material_grade,
        'annual_qty': annual_qty,
        'heat_treatment': heat_treatment,
        'hardness': hardness,
        'tolerance_std': tolerance_std,
        'surface_finish_ra': surface_finish_ra,
        'finishes': finishes_selected,
        'finish_params': finish_params,
        'testing': {
            'leak_testing': leak_test_enabled,
            'parts_per_hour': parts_per_hour,
            'radiography': radiography_enabled,
            'radiography_frequency': radio_freq,
            'dye_penetrant': dp_enabled,
            'dp_area_ft2': dp_area,
        }
    })

    st.markdown("---")
    
    # Two column layout for Casting and Machining Details
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.markdown("### 🏭 Casting Details")
        
        casting_method = st.selectbox("1) Casting Method", ["GDC", "HPDC", "LPDC", "Sand Casting", "Investment Casting"], key="cast_method")
        die_pattern_cost = st.number_input("2) Die / Pattern cost", value=290004, key="die_cost")
        num_cavity = st.number_input("3) No of cavity", value=1, min_value=1, key="num_cavity")
        mechanism_cost = st.number_input("4) Mechanism Cost", value=0, key="mech_cost")
        
        core_type = st.text_input("5) Core Type", value="AMINE CORE", key="core_type")
        core_weight = st.number_input("6) Core weight", value=14.5, format="%.1f", key="core_wt")
        core_day_output = st.number_input("7) Core / day out put", value=0, key="core_day_out")
        
        mould_type = st.selectbox("8) Mould Type", ["GDC", "Permanent", "Sand"], key="mould_type")
        mould_weight = st.number_input("9) Mould Weight", value=0, key="mould_wt")
        mould_day_output = st.number_input("10) Mould / day out put", value=0, key="mould_day_out")
        
        casting_trial_cost = st.number_input("11) Casting Trial Cost (for 25 No)", value=106087.5, format="%.1f", key="cast_trial")
        cutting_fixture = st.number_input("12) Cutting Fixture", value=0, key="cut_fix")
        bend_checking_fixture = st.number_input("13) Bend Checking Fixture", value=0, key="bend_check")
        raw_material_cost = st.number_input("14) Raw Material Cost", value=0, key="raw_mat")
        
        st.markdown("**Overall dim (LxBxH)**")
        dim_col1, dim_col2, dim_col3 = st.columns(3)
        with dim_col1:
            cast_l = st.number_input("L", value=450, key="cast_dim_l", label_visibility="collapsed")
        with dim_col2:
            cast_w = st.number_input("W", value=300, key="cast_dim_w", label_visibility="collapsed")
        with dim_col3:
            cast_h = st.number_input("H", value=200, key="cast_dim_h", label_visibility="collapsed")
        
        core_box_cost = st.number_input("CORE BOX COST", value=75161, key="core_box")
    
    with col_right:
        st.markdown("### ⚙️ Machining Details")
        
        machining_fixture_cost = st.number_input("14) Machining Fixture Cost", value=175000, key="mach_fix")
        tools_gauges_cost = st.number_input("15) Tools & Gauges Cost", value=80000, key="tools_gauges")
        mc_trial_cost = st.number_input("16) M/C Trial Cost", value=65000, key="mc_trial")
        machining_cost = st.number_input("17) Machining Cost", value=354, key="mach_cost")
        
        st.markdown("#### Machine Operations")
        
        # Operation headers
        op_cols = st.columns([2, 1, 1, 1, 1, 1, 1])
        op_cols[0].markdown("**Operation**")
        op_cols[1].markdown("**OPN**")
        op_cols[2].markdown("**OP10**")
        op_cols[3].markdown("**OP20**")
        op_cols[4].markdown("**OP30**")
        op_cols[5].markdown("**OP40**")
        op_cols[6].markdown("**OP50**")
        
        # Machine Type
        machine_cols = st.columns([2, 1, 1, 1, 1, 1, 1])
        machine_cols[0].markdown("**Machine**")
        m1 = machine_cols[1].text_input("", value="VMC", key="m1", label_visibility="collapsed")
        m2 = machine_cols[2].text_input("", value="VMC", key="m2", label_visibility="collapsed")
        m3 = machine_cols[3].text_input("", value="VMC", key="m3", label_visibility="collapsed")
        m4 = machine_cols[4].text_input("", value="", key="m4", label_visibility="collapsed")
        m5 = machine_cols[5].text_input("", value="", key="m5", label_visibility="collapsed")
        m6 = machine_cols[6].text_input("", value="", key="m6", label_visibility="collapsed")
        
        # Hour Rate
        hr_cols = st.columns([2, 1, 1, 1, 1, 1, 1])
        hr_cols[0].markdown("**Hour Rate**")
        hr1 = hr_cols[1].number_input("", value=450, key="hr1", label_visibility="collapsed")
        hr2 = hr_cols[2].number_input("", value=450, key="hr2", label_visibility="collapsed")
        hr3 = hr_cols[3].number_input("", value=450, key="hr3", label_visibility="collapsed")
        hr4 = hr_cols[4].number_input("", value=0, key="hr4", label_visibility="collapsed")
        hr5 = hr_cols[5].number_input("", value=0, key="hr5", label_visibility="collapsed")
        hr6 = hr_cols[6].number_input("", value=0, key="hr6", label_visibility="collapsed")
        
        # Fixture Cost
        fix_cols = st.columns([2, 1, 1, 1, 1, 1, 1])
        fix_cols[0].markdown("**Fixture Cost**")
        fc1 = fix_cols[1].number_input("", value=175000, key="fc1", label_visibility="collapsed")
        fc2 = fix_cols[2].number_input("", value=175000, key="fc2", label_visibility="collapsed")
        fc3 = fix_cols[3].number_input("", value=175000, key="fc3", label_visibility="collapsed")
        fc4 = fix_cols[4].number_input("", value=0, key="fc4", label_visibility="collapsed")
        fc5 = fix_cols[5].number_input("", value=0, key="fc5", label_visibility="collapsed")
        fc6 = fix_cols[6].number_input("", value=0, key="fc6", label_visibility="collapsed")
        
        # Tools & Gauge Cost
        tg_cols = st.columns([2, 1, 1, 1, 1, 1, 1])
        tg_cols[0].markdown("**Tools & Gauge Cost**")
        tg1 = tg_cols[1].number_input("", value=80000, key="tg1", label_visibility="collapsed")
        tg2 = tg_cols[2].number_input("", value=80000, key="tg2", label_visibility="collapsed")
        tg3 = tg_cols[3].number_input("", value=80000, key="tg3", label_visibility="collapsed")
        tg4 = tg_cols[4].number_input("", value=0, key="tg4", label_visibility="collapsed")
        tg5 = tg_cols[5].number_input("", value=0, key="tg5", label_visibility="collapsed")
        tg6 = tg_cols[6].number_input("", value=0, key="tg6", label_visibility="collapsed")
        
        # Setting Time
        st_cols = st.columns([2, 1, 1, 1, 1, 1, 1])
        st_cols[0].markdown("**Setting Time**")
        st1 = st_cols[1].number_input("", value=3, key="st1", label_visibility="collapsed")
        st2 = st_cols[2].number_input("", value=3, key="st2", label_visibility="collapsed")
        st3 = st_cols[3].number_input("", value=12, key="st3", label_visibility="collapsed")
        st4 = st_cols[4].number_input("", value=0, key="st4", label_visibility="collapsed")
        st5 = st_cols[5].number_input("", value=0, key="st5", label_visibility="collapsed")
        st6 = st_cols[6].number_input("", value=0, key="st6", label_visibility="collapsed")
        
        # Additional costs
        leak_test_fixture = st.number_input("18) Leak test Fixture Cost/HYTRO", value=65000, key="leak_fix")
        leak_test_cost = st.number_input("19) Leak test Cost", value=100, key="leak_cost")
        inspection_cost = st.number_input("20) Inspection Cost", value=50000, key="insp_cost")
        ndt_cost = st.number_input("21) NDT Cost", value=0, key="ndt_cost")
        spl_proc_cost = st.number_input("22) SPL Proc Cost - Radio Graphy", value=0, key="spl_proc")
    
    st.markdown("---")
    
    # Additional Information
    col_add1, col_add2 = st.columns(2)
    
    with col_add1:
        packing = st.text_input("Packing per", value="1.2x0.8x0.8m Pallet", key="packing")
        total_box_weight = st.number_input("Total box weight (kg)", value=0.0, key="box_wt")
        recommended_die_life = st.number_input("Recommended Die Life", value=10000, key="die_life")
        dev_lead_time = st.text_input("Development Lead time", value="2 Months", key="dev_time")
    
    with col_add2:
        recommended_fixture_life = st.text_input("Recommended Fixture Life", value="", key="fix_life")
    
    # Remarks
    st.markdown("### 📝 Remarks")
    remarks = st.text_area("Additional notes", value="", height=100, key="remarks")
    
    st.markdown("---")
    
    # Calculate Total Cost using Excel template formula
    # Formula: =B9+B18+B20+B21+F8+F9+F10+F27+B11+F29+B26+F31
    total_tooling_cost = (
        die_pattern_cost +        # B9: Die/Pattern cost
        casting_trial_cost +      # B18: Casting Trial Cost
        bend_checking_fixture +   # B20: Bend Checking Fixture
        raw_material_cost +       # B21: Raw Material Cost
        machining_fixture_cost +  # F8: Machining Fixture Cost
        tools_gauges_cost +       # F9: Tools & Gauges Cost
        mc_trial_cost +           # F10: M/C Trial Cost
        leak_test_fixture +       # F27: Leak test Fixture Cost
        mechanism_cost +          # B11: Mechanism Cost
        inspection_cost +         # F29: Inspection Cost
        core_box_cost +           # B26: Core Box Cost
        spl_proc_cost             # F31: SPL Proc Cost
    )
    
    # Display Total Cost prominently
    st.markdown(f"""
    <div style="background-color: #FFD700; padding: 20px; border-radius: 10px; text-align: center; margin: 20px 0;">
        <h2 style="color: #000; margin: 0;">💰 Total Tooling & Setup Cost</h2>
        <h1 style="color: #000; margin: 10px 0; font-size: 48px;">₹ {total_tooling_cost:,.2f}</h1>
        <p style="color: #333; margin: 0; font-size: 14px;">One-time investment for dies, fixtures, trials & setup</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Action buttons
    col_btn1, col_btn2, col_btn3 = st.columns(3)
    
    with col_btn1:
        if st.button("📊 Calculate Per-Part Cost", type="primary"):
            calculator = CostCalculator()
            params = {
                'weight_kg': float(finished_weight),
                'material_grade': material_grade,
                'annual_qty': int(annual_qty),
                'dimensions_mm': [float(length), float(width), float(height)],
                'criticality': str(casting_criticality).title(),
                'volume_category': 'Low' if int(annual_qty) < 100 else ('Medium' if int(annual_qty) < 500 else 'High'),
                'needs_shot_blasting': True,
                'needs_machining': True,
                'has_cores': bool(core_weight and core_weight > 0),
                'core_weight_kg': float(core_weight or 0),
            }
            quote = calculator.calculate_complete_quotation(params)
            per_part_cost = quote['summary']['total_per_part']
            total_order_cost = per_part_cost * annual_qty
            
            st.success("✅ Per-Part Cost Calculated!")
            st.markdown(f"""
            **Cost Breakdown:**
            - **Per Part Cost:** ₹ {per_part_cost:,.2f}
            - **Total Order Cost ({annual_qty} units):** ₹ {total_order_cost:,.2f}
            - **Tooling & Setup (one-time):** ₹ {total_tooling_cost:,.2f}
            - **Grand Total (including tooling):** ₹ {(total_order_cost + total_tooling_cost):,.2f}
            """)
    
    with col_btn2:
        if st.button("💾 Save Quotation"):
            st.info("Save functionality coming soon!")
    
    with col_btn3:
        if st.button("📥 Export to Excel"):
            # Generate Excel file
            import pandas as pd
            import io
            from datetime import datetime
            
            # Prepare data for Excel export
            quotation_data = {
                'Basic Information': {
                    'Customer Name': customer_name,
                    'Drawing No': drawing_no,
                    'Part Name': part_name,
                    'Material Grade': material_grade,
                    'As Cast Weight (kg)': as_cast_weight,
                    'Finished Weight (kg)': finished_weight,
                    'Annual/Batch Qty': annual_qty,
                    'Date': datetime.now().strftime("%d.%m.%Y"),
                    'Rev. No': 0,
                    'TOTAL TOOLING COST': f"₹ {total_tooling_cost:,.2f}"
                },
                'Dimensions': {
                    'Length (mm)': length,
                    'Width (mm)': width,
                    'Height (mm)': height,
                    'Source': dim_source
                },
                'Requirements': {
                    'Heat Treatment': heat_treatment,
                    'Hardness (HB)': hardness,
                    'Tolerance Standard': tolerance_std,
                    'Surface Finish Ra (µm)': surface_finish_ra,
                    'Surface Treatments': ', '.join(finishes_selected),
                    'Casting Criticality': casting_criticality,
                    'Machining Criticality': machining_criticality
                },
                'Casting Details': {
                    'Casting Method': casting_method,
                    'Die/Pattern Cost': die_pattern_cost,
                    'No of Cavity': num_cavity,
                    'Mechanism Cost': mechanism_cost,
                    'Core Type': core_type,
                    'Core Weight': core_weight,
                    'Core/Day Output': core_day_output,
                    'Mould Type': mould_type,
                    'Mould Weight': mould_weight,
                    'Mould/Day Output': mould_day_output,
                    'Casting Trial Cost': casting_trial_cost,
                    'Core Box Cost': core_box_cost
                },
                'Machining Details': {
                    'Machining Fixture Cost': machining_fixture_cost,
                    'Tools & Gauges Cost': tools_gauges_cost,
                    'M/C Trial Cost': mc_trial_cost,
                    'Machining Cost': machining_cost,
                    'Leak Test Fixture Cost': leak_test_fixture,
                    'Leak Test Cost': leak_test_cost,
                    'Inspection Cost': inspection_cost,
                    'NDT Cost': ndt_cost,
                    'SPL Proc Cost': spl_proc_cost
                },
                'Additional Info': {
                    'Packing': packing,
                    'Total Box Weight (kg)': total_box_weight,
                    'Recommended Die Life': recommended_die_life,
                    'Development Lead Time': dev_lead_time,
                    'Recommended Fixture Life': recommended_fixture_life,
                    'Remarks': remarks
                },
                'Cost Summary': {
                    'Die/Pattern Cost': die_pattern_cost,
                    'Mechanism Cost': mechanism_cost,
                    'Casting Trial Cost': casting_trial_cost,
                    'Bend Checking Fixture': bend_checking_fixture,
                    'Raw Material Cost': raw_material_cost,
                    'Core Box Cost': core_box_cost,
                    'Machining Fixture Cost': machining_fixture_cost,
                    'Tools & Gauges Cost': tools_gauges_cost,
                    'M/C Trial Cost': mc_trial_cost,
                    'Leak Test Fixture': leak_test_fixture,
                    'Inspection Cost': inspection_cost,
                    'SPL Proc Cost': spl_proc_cost,
                    '': '',  # Empty row for separation
                    'TOTAL TOOLING & SETUP COST': f"₹ {total_tooling_cost:,.2f}"
                }
            }
            
            # Create Excel file in memory
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                for sheet_name, data in quotation_data.items():
                    df = pd.DataFrame(list(data.items()), columns=['Parameter', 'Value'])
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            output.seek(0)
            
            # Download button
            st.download_button(
                label="💾 Download Excel File",
                data=output,
                file_name=f"Quotation_{drawing_no}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

def display_master_data_tab():
    """Display master data management interface."""
    
    import sqlite3
    from pathlib import Path
    from database import DB_PATH
    
    # Check if database exists
    if not DB_PATH.exists():
        st.error("❌ Master database not found. Please run the database initialization first.")
        if st.button("Initialize Database"):
            from database import initialize_database
            initialize_database()
            st.success("✅ Database initialized successfully!")
            st.rerun()
        return
    
    # Master data tables from Estimation Costing Master Document
    tables = {
        "Material Rates": "material_rates",
        "Melting Loss Rates": "melting_loss_rates", 
        "Conversion Cost Matrix": "conversion_cost_matrix",
        "Sand Core Rates": "sand_core_rates",
        "Heat Treatment Rates": "heat_treatment_rates",
        "Shot Blasting Rates": "shot_blasting_rates",
        "Machine Rates": "machine_rates",
        "Surface Treatment Rates": "surface_treatment_rates",
        "Testing & Inspection Rates": "testing_rates",
        "Scrap & Overhead Rates": "scrap_overhead_rates",
        "Inventory Rates": "inventory_rates",
        "Casting Methods": "casting_methods"
    }
    
    # Sidebar for table selection
    st.sidebar.markdown("### 🗂️ Master Data Tables")
    selected_table = st.sidebar.selectbox(
        "Select Table to Manage:",
        options=list(tables.keys()),
        key="master_data_table"
    )
    
    table_name = tables[selected_table]
    
    # Main content area
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown(f"### 📊 {selected_table}")
    
    with col2:
        if st.button("🔄 Refresh Data", key="refresh_master"):
            st.rerun()
    
    # Connect to database
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Get table structure
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        # Get all data
        cursor.execute(f"SELECT * FROM {table_name}")
        data = cursor.fetchall()
        
        if data:
            # Convert to DataFrame for display
            import pandas as pd
            df = pd.DataFrame(data, columns=column_names)
            
            # Display data
            st.dataframe(df, use_container_width=True, hide_index=True)
            
            # Statistics
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            with col_stat1:
                st.metric("Total Records", len(df))
            with col_stat2:
                st.metric("Columns", len(column_names))
            with col_stat3:
                last_updated = df.get('updated_date', pd.Series(['N/A'])).iloc[-1] if 'updated_date' in df.columns else 'N/A'
                st.metric("Last Updated", str(last_updated)[:10])
            
        else:
            st.info("No data found in this table.")
        
        conn.close()
        
    except Exception as e:
        st.error(f"❌ Database error: {str(e)}")
        return
    
    st.markdown("---")
    
    # Data Management Actions
    st.markdown("### ✏️ Data Management")
    
    action_tabs = st.tabs(["📝 Add Record", "✏️ Edit Record", "🗑️ Delete Record", "📊 View Details"])
    
    with action_tabs[0]:
        st.markdown("#### Add New Record")
        
        if selected_table == "Material Rates":
            with st.form("add_material"):
                col1, col2 = st.columns(2)
                with col1:
                    grade = st.text_input("Material Grade", key="add_grade")
                    base_rate = st.number_input("Base Rate (₹/kg)", value=0.0, key="add_base_rate")
                with col2:
                    premium = st.number_input("Premium (₹/kg)", value=15.0, key="add_premium")
                    reference = st.text_input("Reference Source", value="NALCO", key="add_reference")
                
                notes = st.text_area("Notes", key="add_notes")
                
                if st.form_submit_button("➕ Add Material"):
                    if grade:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO material_rates (grade, base_rate, premium, reference_source, notes)
                                VALUES (?, ?, ?, ?, ?)
                            """, (grade, base_rate, premium, reference, notes))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added material grade: {grade}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding material: {str(e)}")
                    else:
                        st.error("Please enter a material grade.")
        
        elif selected_table == "Melting Loss Rates":
            with st.form("add_melting_loss"):
                col1, col2 = st.columns(2)
                with col1:
                    weight_min = st.number_input("Min Weight (kg)", value=0.0, key="add_weight_min")
                    weight_max = st.number_input("Max Weight (kg)", value=None, key="add_weight_max")
                with col2:
                    loss_percentage = st.number_input("Loss Percentage (%)", value=5.0, key="add_loss_pct")
                
                description = st.text_area("Description", key="add_melting_desc")
                
                if st.form_submit_button("➕ Add Melting Loss Rate"):
                    if weight_min is not None and loss_percentage is not None:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO melting_loss_rates 
                                (weight_min, weight_max, loss_percentage, description)
                                VALUES (?, ?, ?, ?)
                            """, (weight_min, weight_max, loss_percentage, description))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added melting loss rate: {weight_min}-{weight_max} kg = {loss_percentage}%")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding melting loss rate: {str(e)}")
                    else:
                        st.error("Please enter weight range and loss percentage.")
        
        elif selected_table == "Conversion Cost Matrix":
            with st.form("add_conversion_cost"):
                col1, col2 = st.columns(2)
                with col1:
                    weight_min = st.number_input("Min Weight (kg)", value=0.0, key="add_conv_weight_min")
                    weight_max = st.number_input("Max Weight (kg)", value=None, key="add_conv_weight_max")
                    volume_category = st.selectbox("Volume Category", ["Low", "Moderate", "Medium", "High"], key="add_volume_cat")
                with col2:
                    annual_tonnage_min = st.number_input("Min Annual Tonnage", value=0.0, key="add_tonnage_min")
                    annual_tonnage_max = st.number_input("Max Annual Tonnage", value=None, key="add_tonnage_max")
                    rate_per_kg = st.number_input("Rate per kg (₹)", value=150.0, key="add_conv_rate")
                
                if st.form_submit_button("➕ Add Conversion Cost"):
                    if rate_per_kg and volume_category:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO conversion_cost_matrix 
                                (weight_min, weight_max, volume_category, annual_tonnage_min, annual_tonnage_max, rate_per_kg)
                                VALUES (?, ?, ?, ?, ?, ?)
                            """, (weight_min, weight_max, volume_category, annual_tonnage_min, annual_tonnage_max, rate_per_kg))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added conversion cost: {volume_category} volume")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding conversion cost: {str(e)}")
                    else:
                        st.error("Please enter rate and volume category.")
        
        elif selected_table == "Sand Core Rates":
            with st.form("add_sand_core"):
                col1, col2 = st.columns(2)
                with col1:
                    volume_category = st.selectbox("Volume Category", ["Low", "Moderate", "Medium", "High"], key="add_sand_cat")
                    rate_min = st.number_input("Min Rate (₹/kg)", value=18.0, key="add_sand_rate_min")
                with col2:
                    rate_max = st.number_input("Max Rate (₹/kg)", value=35.0, key="add_sand_rate_max")
                
                description = st.text_area("Description", key="add_sand_desc")
                
                if st.form_submit_button("➕ Add Sand Core Rate"):
                    if volume_category and rate_min is not None:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO sand_core_rates 
                                (volume_category, rate_per_kg_min, rate_per_kg_max, description)
                                VALUES (?, ?, ?, ?)
                            """, (volume_category, rate_min, rate_max, description))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added sand core rate: {volume_category}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding sand core rate: {str(e)}")
                    else:
                        st.error("Please enter volume category and rate.")
        
        elif selected_table == "Heat Treatment Rates":
            with st.form("add_heat_treatment"):
                col1, col2 = st.columns(2)
                with col1:
                    volume_category = st.selectbox("Volume Category", ["Low", "Moderate", "Medium", "High"], key="add_ht_cat")
                    rate_per_kg = st.number_input("Rate (₹/kg)", value=25.0, key="add_ht_rate")
                
                description = st.text_area("Description", key="add_ht_desc")
                
                if st.form_submit_button("➕ Add Heat Treatment Rate"):
                    if volume_category and rate_per_kg is not None:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO heat_treatment_rates 
                                (volume_category, rate_per_kg, description)
                                VALUES (?, ?, ?)
                            """, (volume_category, rate_per_kg, description))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added heat treatment rate: {volume_category}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding heat treatment rate: {str(e)}")
                    else:
                        st.error("Please enter volume category and rate.")
        
        elif selected_table == "Shot Blasting Rates":
            with st.form("add_shot_blasting"):
                col1, col2 = st.columns(2)
                with col1:
                    volume_category = st.selectbox("Volume Category", ["Low", "Medium", "High"], key="add_sb_cat")
                    rate_min = st.number_input("Min Rate (₹/kg)", value=10.0, key="add_sb_rate_min")
                with col2:
                    rate_max = st.number_input("Max Rate (₹/kg)", value=25.0, key="add_sb_rate_max")
                
                description = st.text_area("Description", key="add_sb_desc")
                
                if st.form_submit_button("➕ Add Shot Blasting Rate"):
                    if volume_category and rate_min is not None:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO shot_blasting_rates 
                                (volume_category, rate_per_kg_min, rate_per_kg_max, description)
                                VALUES (?, ?, ?, ?)
                            """, (volume_category, rate_min, rate_max, description))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added shot blasting rate: {volume_category}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding shot blasting rate: {str(e)}")
                    else:
                        st.error("Please enter volume category and rate.")
        
        elif selected_table == "Machine Rates":
            with st.form("add_machine"):
                col1, col2 = st.columns(2)
                with col1:
                    machine_type = st.text_input("Machine Type", key="add_machine_type")
                    size_range = st.text_input("Size Range", key="add_size_range")
                with col2:
                    hourly_rate = st.number_input("Hourly Rate (₹)", value=500.0, key="add_hourly_rate")
                    capacity_min = st.number_input("Min Capacity (mm)", value=0.0, key="add_capacity_min")
                
                capacity_max = st.number_input("Max Capacity (mm)", value=1000.0, key="add_capacity_max")
                description = st.text_area("Description", key="add_machine_desc")
                
                if st.form_submit_button("➕ Add Machine"):
                    if machine_type and hourly_rate:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO machine_rates 
                                (machine_type, size_range, hourly_rate, capacity_min, capacity_max, description)
                                VALUES (?, ?, ?, ?, ?, ?)
                            """, (machine_type, size_range, hourly_rate, capacity_min, capacity_max, description))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added machine: {machine_type}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding machine: {str(e)}")
                    else:
                        st.error("Please enter machine type and hourly rate.")
        
        elif selected_table == "Surface Treatment Rates":
            with st.form("add_surface_treatment"):
                col1, col2 = st.columns(2)
                with col1:
                    process_name = st.text_input("Process Name", key="add_process_name")
                    cost_formula = st.text_input("Cost Formula", key="add_cost_formula")
                with col2:
                    rate_min = st.number_input("Min Rate", value=0.0, key="add_st_rate_min")
                    rate_max = st.number_input("Max Rate", value=70.0, key="add_st_rate_max")
                
                unit = st.text_input("Unit", value="ft²", key="add_st_unit")
                description = st.text_area("Description", key="add_st_desc")
                
                if st.form_submit_button("➕ Add Surface Treatment"):
                    if process_name and cost_formula:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO surface_treatment_rates 
                                (process_name, cost_formula, rate_min, rate_max, unit, description)
                                VALUES (?, ?, ?, ?, ?, ?)
                            """, (process_name, cost_formula, rate_min, rate_max, unit, description))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added surface treatment: {process_name}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding surface treatment: {str(e)}")
                    else:
                        st.error("Please enter process name and cost formula.")
        
        elif selected_table == "Testing & Inspection Rates":
            with st.form("add_testing"):
                col1, col2 = st.columns(2)
                with col1:
                    test_type = st.text_input("Test Type", key="add_test_type")
                    basis_of_costing = st.text_input("Basis of Costing", key="add_basis")
                with col2:
                    rate = st.number_input("Rate", value=0.0, key="add_test_rate")
                    unit = st.text_input("Unit", key="add_test_unit")
                
                formula = st.text_input("Formula", key="add_test_formula")
                description = st.text_area("Description", key="add_test_desc")
                
                if st.form_submit_button("➕ Add Testing Rate"):
                    if test_type and basis_of_costing:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO testing_rates 
                                (test_type, basis_of_costing, rate, unit, formula, description)
                                VALUES (?, ?, ?, ?, ?, ?)
                            """, (test_type, basis_of_costing, rate, unit, formula, description))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added testing rate: {test_type}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding testing rate: {str(e)}")
                    else:
                        st.error("Please enter test type and basis of costing.")
        
        elif selected_table == "Scrap & Overhead Rates":
            with st.form("add_scrap_overhead"):
                col1, col2 = st.columns(2)
                with col1:
                    category = st.selectbox("Category", ["Scrap", "Overhead"], key="add_so_category")
                    criticality_level = st.selectbox("Criticality Level", ["Low", "Medium", "High"], key="add_so_criticality")
                with col2:
                    percentage = st.number_input("Percentage (%)", value=10.0, key="add_so_percentage")
                
                description = st.text_area("Description", key="add_so_desc")
                
                if st.form_submit_button("➕ Add Scrap/Overhead Rate"):
                    if category and criticality_level and percentage is not None:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO scrap_overhead_rates 
                                (category, criticality_level, percentage, description)
                                VALUES (?, ?, ?, ?)
                            """, (category, criticality_level, percentage, description))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added {category} rate: {criticality_level}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding scrap/overhead rate: {str(e)}")
                    else:
                        st.error("Please enter category, criticality level, and percentage.")
        
        elif selected_table == "Inventory Rates":
            with st.form("add_inventory"):
                col1, col2 = st.columns(2)
                with col1:
                    rate_type = st.text_input("Rate Type", key="add_inv_type")
                    monthly_rate = st.number_input("Monthly Rate (%)", value=1.5, key="add_inv_monthly")
                with col2:
                    annual_rate = st.number_input("Annual Rate (%)", value=18.0, key="add_inv_annual")
                
                description = st.text_area("Description", key="add_inv_desc")
                
                if st.form_submit_button("➕ Add Inventory Rate"):
                    if rate_type and monthly_rate is not None and annual_rate is not None:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO inventory_rates 
                                (rate_type, monthly_rate, annual_rate, description)
                                VALUES (?, ?, ?, ?)
                            """, (rate_type, monthly_rate, annual_rate, description))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added inventory rate: {rate_type}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding inventory rate: {str(e)}")
                    else:
                        st.error("Please enter rate type and rates.")
        
        elif selected_table == "Casting Methods":
            with st.form("add_casting_method"):
                col1, col2 = st.columns(2)
                with col1:
                    method_code = st.text_input("Method Code", key="add_casting_code")
                    method_name = st.text_input("Method Name", key="add_casting_name")
                with col2:
                    weight_min = st.number_input("Min Weight (kg)", value=0.1, key="add_casting_weight_min")
                    weight_max = st.number_input("Max Weight (kg)", value=100.0, key="add_casting_weight_max")
                
                description = st.text_area("Description", key="add_casting_desc")
                
                if st.form_submit_button("➕ Add Casting Method"):
                    if method_code and method_name:
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO casting_methods 
                                (method_code, method_name, description, typical_weight_min, typical_weight_max)
                                VALUES (?, ?, ?, ?, ?)
                            """, (method_code, method_name, description, weight_min, weight_max))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Added casting method: {method_name}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error adding casting method: {str(e)}")
                    else:
                        st.error("Please enter method code and name.")
        
        else:
            st.info(f"Add functionality for {selected_table} coming soon!")
    
    with action_tabs[1]:
        st.markdown("#### Edit Existing Record")
        
        if data:
            # Record selection
            record_options = []
            for i, record in enumerate(data):
                if len(record) > 0:
                    record_options.append(f"Record {i+1}: {record[0] if record[0] else 'N/A'}")
            
            selected_record_idx = st.selectbox("Select Record to Edit:", record_options, key="edit_record")
            
            if selected_record_idx:
                record_idx = int(selected_record_idx.split(":")[0].split()[-1]) - 1
                record = data[record_idx]
                
                st.markdown("**Current Values:**")
                for i, (col_name, value) in enumerate(zip(column_names, record)):
                    st.text(f"{col_name}: {value}")
                
                st.markdown("**Edit Values:**")
                if selected_table == "Material Rates":
                    with st.form("edit_material"):
                        col1, col2 = st.columns(2)
                        with col1:
                            new_grade = st.text_input("Material Grade", value=record[1], key="edit_grade")
                            new_base_rate = st.number_input("Base Rate", value=float(record[2]), key="edit_base_rate")
                        with col2:
                            new_premium = st.number_input("Premium", value=float(record[3]), key="edit_premium")
                            new_reference = st.text_input("Reference", value=record[4], key="edit_reference")
                        
                        new_notes = st.text_area("Notes", value=record[5] if len(record) > 5 else "", key="edit_notes")
                        
                        if st.form_submit_button("💾 Update Material"):
                            try:
                                conn = sqlite3.connect(DB_PATH)
                                cursor = conn.cursor()
                                cursor.execute("""
                                    UPDATE material_rates 
                                    SET grade=?, base_rate=?, premium=?, reference_source=?, notes=?, updated_date=CURRENT_TIMESTAMP
                                    WHERE id=?
                                """, (new_grade, new_base_rate, new_premium, new_reference, new_notes, record[0]))
                                conn.commit()
                                conn.close()
                                st.success("✅ Material updated successfully!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"❌ Error updating material: {str(e)}")
                
                elif selected_table == "Machine Rates":
                    with st.form("edit_machine"):
                        col1, col2 = st.columns(2)
                        with col1:
                            new_machine_type = st.text_input("Machine Type", value=record[1], key="edit_machine_type")
                            new_size_range = st.text_input("Size Range", value=record[2], key="edit_size_range")
                        with col2:
                            new_hourly_rate = st.number_input("Hourly Rate", value=float(record[3]), key="edit_hourly_rate")
                            new_capacity_min = st.number_input("Min Capacity", value=float(record[5]) if record[5] else 0.0, key="edit_capacity_min")
                        
                        new_capacity_max = st.number_input("Max Capacity", value=float(record[6]) if record[6] else 1000.0, key="edit_capacity_max")
                        new_description = st.text_area("Description", value=record[4], key="edit_machine_desc")
                        
                        if st.form_submit_button("💾 Update Machine"):
                            try:
                                conn = sqlite3.connect(DB_PATH)
                                cursor = conn.cursor()
                                cursor.execute("""
                                    UPDATE machine_rates 
                                    SET machine_type=?, size_range=?, hourly_rate=?, description=?, capacity_min=?, capacity_max=?
                                    WHERE id=?
                                """, (new_machine_type, new_size_range, new_hourly_rate, new_description, new_capacity_min, new_capacity_max, record[0]))
                                conn.commit()
                                conn.close()
                                st.success("✅ Machine updated successfully!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"❌ Error updating machine: {str(e)}")
                
                else:
                    st.info(f"Edit functionality for {selected_table} coming soon!")
        else:
            st.info("No records available to edit.")
    
    with action_tabs[2]:
        st.markdown("#### Delete Record")
        
        if data:
            # Record selection for deletion
            delete_options = []
            for i, record in enumerate(data):
                if len(record) > 0:
                    delete_options.append(f"Record {i+1}: {record[0] if record[0] else 'N/A'}")
            
            selected_delete_idx = st.selectbox("Select Record to Delete:", delete_options, key="delete_record")
            
            if selected_delete_idx:
                record_idx = int(selected_delete_idx.split(":")[0].split()[-1]) - 1
                record = data[record_idx]
                
                st.warning("⚠️ **Warning:** This action cannot be undone!")
                st.markdown("**Record to Delete:**")
                for col_name, value in zip(column_names, record):
                    st.text(f"{col_name}: {value}")
                
                if st.button("🗑️ Delete Record", type="secondary"):
                    try:
                        conn = sqlite3.connect(DB_PATH)
                        cursor = conn.cursor()
                        cursor.execute(f"DELETE FROM {table_name} WHERE id=?", (record[0],))
                        conn.commit()
                        conn.close()
                        st.success("✅ Record deleted successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Error deleting record: {str(e)}")
        else:
            st.info("No records available to delete.")
    
    with action_tabs[3]:
        st.markdown("#### Table Details")
        
        # Table schema
        st.markdown("**Table Schema:**")
        schema_df = pd.DataFrame(columns, columns=['Column ID', 'Column Name', 'Data Type', 'Not Null', 'Default', 'Primary Key'])
        st.dataframe(schema_df, use_container_width=True, hide_index=True)
        
        # Sample queries
        st.markdown("**Sample Queries:**")
        
        if selected_table == "Material Rates":
            st.code("""
# Get all materials
SELECT * FROM material_rates ORDER BY grade;

# Get material by grade
SELECT * FROM material_rates WHERE grade = 'ALSi12';

# Update material premium
UPDATE material_rates SET premium = 20.0 WHERE grade = 'A356';
            """, language="sql")
        
        elif selected_table == "Machine Rates":
            st.code("""
# Get machines by capacity
SELECT machine_type, hourly_rate FROM machine_rates 
WHERE capacity_max >= 500 ORDER BY hourly_rate;

# Get VMC machines
SELECT * FROM machine_rates WHERE machine_type LIKE '%VMC%';

# Update machine rate
UPDATE machine_rates SET hourly_rate = 950 WHERE machine_type = 'VMC (medium)';
            """, language="sql")
        
        elif selected_table == "Melting Loss Rates":
            st.code("""
# Get melting loss for specific weight
SELECT loss_percentage FROM melting_loss_rates 
WHERE weight_min <= 2.5 AND (weight_max IS NULL OR weight_max >= 2.5);

# Get all weight ranges
SELECT weight_min, weight_max, loss_percentage FROM melting_loss_rates ORDER BY weight_min;
            """, language="sql")
        
        elif selected_table == "Conversion Cost Matrix":
            st.code("""
# Get conversion rate for specific weight and volume
SELECT rate_per_kg FROM conversion_cost_matrix 
WHERE weight_min <= 4.1 AND (weight_max IS NULL OR weight_max >= 4.1) 
AND annual_tonnage_min <= 1.0 AND (annual_tonnage_max IS NULL OR annual_tonnage_max >= 1.0);

# Get all rates for 1-5 kg range
SELECT * FROM conversion_cost_matrix WHERE weight_min = 1.0 AND weight_max = 5.0;
            """, language="sql")
        
        elif selected_table == "Sand Core Rates":
            st.code("""
# Get sand core rate by volume category
SELECT rate_per_kg_min, rate_per_kg_max FROM sand_core_rates WHERE volume_category = 'Medium';

# Get all volume categories
SELECT volume_category, rate_per_kg_min, rate_per_kg_max FROM sand_core_rates;
            """, language="sql")
        
        elif selected_table == "Heat Treatment Rates":
            st.code("""
# Get heat treatment rate by volume
SELECT rate_per_kg FROM heat_treatment_rates WHERE volume_category = 'High';

# Get all heat treatment rates
SELECT volume_category, rate_per_kg FROM heat_treatment_rates ORDER BY rate_per_kg;
            """, language="sql")
        
        elif selected_table == "Shot Blasting Rates":
            st.code("""
# Get shot blasting rate by volume
SELECT rate_per_kg_min, rate_per_kg_max FROM shot_blasting_rates WHERE volume_category = 'Medium';

# Get all shot blasting rates
SELECT volume_category, rate_per_kg_min, rate_per_kg_max FROM shot_blasting_rates;
            """, language="sql")
        
        elif selected_table == "Surface Treatment Rates":
            st.code("""
# Get surface treatment by process
SELECT cost_formula, rate_min, rate_max FROM surface_treatment_rates WHERE process_name = 'Powder Coating';

# Get all surface treatments
SELECT process_name, cost_formula, rate_min, rate_max, unit FROM surface_treatment_rates;
            """, language="sql")
        
        elif selected_table == "Testing & Inspection Rates":
            st.code("""
# Get testing rate by test type
SELECT basis_of_costing, rate, unit FROM testing_rates WHERE test_type = 'Leak Testing';

# Get all testing rates
SELECT test_type, basis_of_costing, rate, unit FROM testing_rates;
            """, language="sql")
        
        elif selected_table == "Scrap & Overhead Rates":
            st.code("""
# Get scrap allowance by criticality
SELECT percentage FROM scrap_overhead_rates WHERE category = 'Scrap' AND criticality_level = 'High';

# Get all scrap and overhead rates
SELECT category, criticality_level, percentage FROM scrap_overhead_rates ORDER BY category, criticality_level;
            """, language="sql")
        
        elif selected_table == "Inventory Rates":
            st.code("""
# Get inventory rate by type
SELECT monthly_rate, annual_rate FROM inventory_rates WHERE rate_type = 'Standard';

# Get all inventory rates
SELECT rate_type, monthly_rate, annual_rate FROM inventory_rates;
            """, language="sql")
        
        elif selected_table == "Casting Methods":
            st.code("""
# Get casting method by code
SELECT method_name, description FROM casting_methods WHERE method_code = 'GDC';

# Get all casting methods
SELECT method_code, method_name, typical_weight_min, typical_weight_max FROM casting_methods;
            """, language="sql")
        
        else:
            st.code(f"""
# Get all records
SELECT * FROM {table_name};

# Count records
SELECT COUNT(*) FROM {table_name};

# Get unique values for first column
SELECT DISTINCT {column_names[1]} FROM {table_name};
            """, language="sql")
    
    # Database backup section
    st.markdown("---")
    st.markdown("### 💾 Database Management")
    
    col_backup1, col_backup2, col_backup3 = st.columns(3)
    
    with col_backup1:
        if st.button("📥 Export Database"):
            try:
                import shutil
                backup_path = f"estimation_master_backup_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.db"
                shutil.copy2(DB_PATH, backup_path)
                st.success(f"✅ Database exported to: {backup_path}")
            except Exception as e:
                st.error(f"❌ Export failed: {str(e)}")
    
    with col_backup2:
        if st.button("🔄 Reset to Defaults"):
            if st.checkbox("I understand this will reset all data", key="reset_confirm"):
                try:
                    from database import populate_master_data
                    # Clear all tables
                    conn = sqlite3.connect(DB_PATH)
                    cursor = conn.cursor()
                    for table in tables.values():
                        cursor.execute(f"DELETE FROM {table}")
                    conn.commit()
                    conn.close()
                    # Repopulate with defaults
                    populate_master_data()
                    st.success("✅ Database reset to default values!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Reset failed: {str(e)}")
    
    with col_backup3:
        if st.button("📊 Database Stats"):
            try:
                conn = sqlite3.connect(DB_PATH)
                cursor = conn.cursor()
                
                stats = []
                for table_name, table_key in tables.items():
                    cursor.execute(f"SELECT COUNT(*) FROM {table_key}")
                    count = cursor.fetchone()[0]
                    stats.append({"Table": table_name, "Records": count})
                
                conn.close()
                
                stats_df = pd.DataFrame(stats)
                st.dataframe(stats_df, use_container_width=True, hide_index=True)
                
            except Exception as e:
                st.error(f"❌ Stats failed: {str(e)}")
