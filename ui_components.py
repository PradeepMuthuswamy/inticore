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
