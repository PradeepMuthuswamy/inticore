"""
3D & 2D File Analyzer - Main Streamlit Application
Refactored modular version with separate components.
"""

import streamlit as st
import tempfile
import os
from pathlib import Path
from typing import Dict, Any

# Import our custom modules
from config import Unit, SUPPORTED_3D_EXTENSIONS, SUPPORTED_2D_EXTENSIONS, PAGE_CONFIG, CUSTOM_CSS, AI_PROVIDERS
from file_analysis import detect_file_type
from analysis_3d import load_3d_file, calculate_mesh_properties
from analysis_2d import analyze_2d_image, analyze_pdf
from ui_components import display_2d_analysis, display_3d_analysis, show_3d_formats, show_2d_formats, display_comparison_tab

# Page configuration
st.set_page_config(**PAGE_CONFIG)

# Custom CSS
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

def process_3d_file(uploaded_file, selected_unit, model_source_unit):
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
            <p><strong>Model Source Units:</strong> {model_source_unit.value[2]} ({model_source_unit.value[0]})</p>
            <p><strong>Display Units:</strong> {selected_unit.value[2]} ({selected_unit.value[0]})</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Analyze 3D file
        with st.spinner("Loading and analyzing 3D file..."):
            mesh = load_3d_file(tmp_file_path)
            
            if mesh is not None:
                # Calculate properties with source unit
                properties = calculate_mesh_properties(mesh, source_unit=model_source_unit.value[0])
                
                # Display results
                display_3d_analysis(properties, mesh, selected_unit, model_source_unit)
            else:
                st.error("Failed to load the 3D file. Please check if the file format is supported.")
    
    finally:
        # Clean up temporary file
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)

def process_2d_file(uploaded_file, selected_unit, ai_provider):
    """Process 2D file upload and analysis."""
    # Check if we already processed this file
    file_id = f"{uploaded_file.name}_{uploaded_file.size}"
    
    if 'cached_2d_analysis' not in st.session_state:
        st.session_state['cached_2d_analysis'] = {}
    
    if file_id in st.session_state['cached_2d_analysis']:
        properties = st.session_state['cached_2d_analysis'][file_id]['properties']
        file_type_name = st.session_state['cached_2d_analysis'][file_id]['file_type']
        tmp_file_path = st.session_state['cached_2d_analysis'][file_id]['temp_path']
        display_2d_analysis(properties, file_type_name, selected_unit, tmp_file_path, ai_provider)
        return
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_file:
        tmp_file.write(uploaded_file.getvalue())
        tmp_file_path = tmp_file.name
    
    try:
        # Analyze 2D file
        with st.spinner("Analyzing drawing and extracting quoting data..."):
            file_ext = Path(tmp_file_path).suffix.lower()
            
            if file_ext == '.pdf':
                properties = analyze_pdf(tmp_file_path)
                file_type_name = "PDF Document"
            else:
                properties = analyze_2d_image(tmp_file_path)
                file_type_name = "2D Image"
        
        if properties:
            # Cache the results
            st.session_state['cached_2d_analysis'][file_id] = {
                'properties': properties,
                'file_type': file_type_name,
                'temp_path': tmp_file_path
            }
            # Display 2D file analysis
            display_2d_analysis(properties, file_type_name, selected_unit, tmp_file_path, ai_provider)
        else:
            st.error("Failed to analyze the 2D file.")
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)
    
    except Exception as e:
        st.error(f"Error processing 2D file: {str(e)}")
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)

def get_cached_analysis(uploaded_2d_file, uploaded_3d_file, model_source_unit):
    """Get cached 2D and 3D analysis results."""
    drawing_properties = None
    model_properties = None
    mesh_3d = None
    
    # Get 2D analysis from cache
    if uploaded_2d_file:
        file_2d_id = f"{uploaded_2d_file.name}_{uploaded_2d_file.size}"
        if 'cached_2d_analysis' in st.session_state and file_2d_id in st.session_state['cached_2d_analysis']:
            drawing_properties = st.session_state['cached_2d_analysis'][file_2d_id]['properties']
        else:
            # Process if not cached
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_2d_file.name).suffix) as tmp_2d:
                tmp_2d.write(uploaded_2d_file.getvalue())
                tmp_2d_path = tmp_2d.name
            
            file_ext = Path(tmp_2d_path).suffix.lower()
            if file_ext == '.pdf':
                drawing_properties = analyze_pdf(tmp_2d_path)
            else:
                drawing_properties = analyze_2d_image(tmp_2d_path)
            
            # Cache it
            if 'cached_2d_analysis' not in st.session_state:
                st.session_state['cached_2d_analysis'] = {}
            st.session_state['cached_2d_analysis'][file_2d_id] = {
                'properties': drawing_properties,
                'file_type': 'PDF Document' if file_ext == '.pdf' else '2D Image',
                'temp_path': tmp_2d_path
            }
    
    # Get 3D analysis from cache
    if uploaded_3d_file:
        file_3d_id = f"{uploaded_3d_file.name}_{uploaded_3d_file.size}_{model_source_unit.value[0]}"
        if 'cached_3d_analysis' not in st.session_state:
            st.session_state['cached_3d_analysis'] = {}
        
        if file_3d_id in st.session_state['cached_3d_analysis']:
            model_properties = st.session_state['cached_3d_analysis'][file_3d_id]['properties']
            mesh_3d = st.session_state['cached_3d_analysis'][file_3d_id]['mesh']
        else:
            # Process if not cached
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_3d_file.name).suffix) as tmp_3d:
                tmp_3d.write(uploaded_3d_file.getvalue())
                tmp_3d_path = tmp_3d.name
            
            mesh_3d = load_3d_file(tmp_3d_path)
            if mesh_3d:
                model_properties = calculate_mesh_properties(mesh_3d, source_unit=model_source_unit.value[0])
                # Cache it
                st.session_state['cached_3d_analysis'][file_3d_id] = {
                    'properties': model_properties,
                    'mesh': mesh_3d
                }
            
            if os.path.exists(tmp_3d_path):
                os.unlink(tmp_3d_path)
    
    return drawing_properties, model_properties, mesh_3d

def main():
    """Main Streamlit application."""
    
    # Header
    st.markdown('<h1 class="main-header">📐 3D & 2D File Analyzer</h1>', unsafe_allow_html=True)
    st.markdown("**Foundry Quoting Tool:** Upload technical drawings (PDFs, images) or 3D models to extract dimensions, materials, tolerances, and manufacturing specs for accurate casting quotes.")
    
    # Add reset button in sidebar
    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 Clear All & Reset"):
        # Clear all session state
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()
    
    # Create tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📐 3D Analysis", "📄 2D Analysis", "🔍 2D vs 3D Comparison", "💰 Quotation", "🗄️ Master Data"])
    
    # Sidebar
    st.sidebar.header("📁 File Upload")
    
    # File uploader for 3D files
    uploaded_3d_file = st.sidebar.file_uploader(
        "Choose a 3D file",
        type=SUPPORTED_3D_EXTENSIONS,
        help="Supported 3D formats: STL, STEP, OBJ, PLY, OFF, 3DS, DAE, FBX, glTF, X3D, VRML, IGES",
        key="3d_uploader"
    )
    
    # File uploader for 2D files
    uploaded_2d_file = st.sidebar.file_uploader(
        "Upload Technical Drawing",
        type=SUPPORTED_2D_EXTENSIONS,
        help="Upload PDF or image of technical drawing for quoting analysis",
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
    
    # Auto-suggest unit based on uploaded file type
    suggested_unit_index = 0  # Default to mm
    if uploaded_3d_file is not None:
        file_ext = Path(uploaded_3d_file.name).suffix.lower()
        # STEP/IGES files typically use meters
        if file_ext in ['.step', '.stp', '.iges', '.igs']:
            suggested_unit_index = 2  # Meter
            st.sidebar.info("💡 **Auto-detected:** STEP/IGES files typically use **METERS**. Default set to Meter.")
        # STL/OBJ typically use mm
        elif file_ext in ['.stl', '.obj']:
            suggested_unit_index = 0  # Millimeter
            st.sidebar.info("💡 **Auto-detected:** STL/OBJ files typically use **MILLIMETERS**. Default set to mm.")
    
    # 3D Model Source Unit (what unit the model was created in)
    model_source_unit_name = st.sidebar.selectbox(
        "3D Model Source Unit:",
        options=list(unit_options.keys()),
        index=suggested_unit_index,
        help="⚠️ IMPORTANT: Select the unit system your 3D model file stores data in.\n\n"
             "📌 STEP/IGES files typically use METERS\n"
             "📌 STL files typically use MILLIMETERS or INCHES\n\n"
             "If your dimensions look 1000x too small or large, change this setting!",
        key="model_source_unit"
    )
    model_source_unit = unit_options[model_source_unit_name]
    
    # Display unit (what to show measurements in)
    selected_unit_name = st.sidebar.selectbox(
        "Display Unit:",
        options=list(unit_options.keys()),
        index=0,  # Default to millimeter
        help="All measurements will be converted to and displayed in this unit",
        key="display_unit"
    )
    selected_unit = unit_options[selected_unit_name]
    
    # AI Provider selection
    st.sidebar.header("🤖 AI Analysis")
    ai_provider = st.sidebar.selectbox(
        "Select AI Provider:",
        options=AI_PROVIDERS,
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
    
    # Add note about the tool
    st.sidebar.info("""
    **🏭 Foundry Quoting Tool**
    
    This tool extracts critical information from technical drawings to help generate accurate casting quotes:
    
    ✅ Dimensions & tolerances  
    ✅ Material specifications  
    ✅ Surface finish requirements  
    ✅ Casting complexity indicators  
    ✅ Part quantities
    
    **Supported formats:**
    - PDFs (best for technical drawings)
    - Images (JPG, PNG, TIFF, etc.)
    - 3D models (STL, STEP, OBJ, etc.)
    """)
    
    # Process files in their respective tabs
    with tab1:
        st.subheader("3D File Analysis")
        if uploaded_3d_file is not None:
            process_3d_file(uploaded_3d_file, selected_unit, model_source_unit)
        else:
            st.info("👆 Please upload a 3D file using the file uploader in the sidebar to get started.")
            show_3d_formats()
    
    with tab2:
        st.subheader("Drawing Analysis for Quoting")
        if uploaded_2d_file is not None:
            process_2d_file(uploaded_2d_file, selected_unit, ai_provider)
        else:
            st.info("👆 Upload a technical drawing (PDF or image) to extract dimensions, materials, and specs for accurate foundry quoting.")
            show_2d_formats()
    
    with tab3:
        st.subheader("Quality Control: Verify Drawing vs Model Match")
        
        if uploaded_2d_file is not None and uploaded_3d_file is not None:
            # Use cached analysis
            with st.spinner("Loading comparison data..."):
                drawing_properties, model_properties, mesh_3d = get_cached_analysis(
                    uploaded_2d_file, uploaded_3d_file, model_source_unit
                )
                
                if mesh_3d and drawing_properties and model_properties:
                    # Get temp path for drawing
                    file_2d_id = f"{uploaded_2d_file.name}_{uploaded_2d_file.size}"
                    tmp_2d_path = st.session_state['cached_2d_analysis'][file_2d_id]['temp_path']
                    
                    # Display comparison
                    display_comparison_tab(
                        drawing_properties=drawing_properties,
                        model_properties=model_properties,
                        drawing_path=tmp_2d_path,
                        model_mesh=mesh_3d,
                        selected_unit=selected_unit,
                        model_source_unit=model_source_unit
                    )
                else:
                    st.error("Failed to analyze one or both files. Please check file formats.")
        
        else:
            st.info("👆 Upload both a technical drawing (2D) and a 3D model using the sidebar to compare and verify they match.")
            
            # Show what to upload
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 📄 Required: Technical Drawing")
                st.write("Upload the 2D drawing (PDF or image) containing:")
                st.write("• Dimensions with tolerances")
                st.write("• Material specifications")
                st.write("• Part numbers and revisions")
                st.write("• Surface finish requirements")
            
            with col2:
                st.markdown("### 📦 Required: 3D Model")
                st.write("Upload the 3D model file (STEP, STL, etc.) to:")
                st.write("• Extract actual dimensions")
                st.write("• Calculate volume and weight")
                st.write("• Verify dimensional accuracy")
                st.write("• Check for manufacturing feasibility")
    
    with tab4:
        st.subheader("💰 Generate Foundry Quotation")
        
        if uploaded_2d_file is not None and uploaded_3d_file is not None:
            # Use cached analysis
            with st.spinner("Loading quotation data..."):
                drawing_properties, model_properties, mesh_3d = get_cached_analysis(
                    uploaded_2d_file, uploaded_3d_file, model_source_unit
                )
                
                if mesh_3d and drawing_properties and model_properties:
                    # Import quotation display
                    from ui_components import display_quotation_tab
                    
                    # Display quotation
                    display_quotation_tab(
                        drawing_properties=drawing_properties,
                        model_properties=model_properties,
                        selected_unit=selected_unit,
                        model_source_unit=model_source_unit,
                        uploaded_2d_filename=uploaded_2d_file.name,
                        uploaded_3d_filename=uploaded_3d_file.name
                    )
                else:
                    st.error("Failed to analyze one or both files. Please check file formats.")
        
        else:
            st.info("👆 Upload both a technical drawing (2D) and a 3D model to generate a quotation.")
            
            st.markdown("""
            ### 📋 Quotation Generation
            
            This tool automatically generates a foundry quotation by extracting data from:
            
            **From 2D Drawing:**
            - Part number, name, and revision
            - Material specification
            - Dimensions and tolerances
            - Quantity required
            - Surface finish requirements
            
            **From 3D Model:**
            - Exact dimensions (L×B×H)
            - Volume and weight calculations
            - Surface area
            - Complexity assessment
            
            **Auto-calculated:**
            - Casting costs (die, pattern, core)
            - Machining costs (fixtures, tools, operations)
            - Total quotation amount
            
            Upload both files to get started!
            """)
    
    with tab5:
        st.subheader("🗄️ Master Data Management")
        
        # Import master data management functions
        from ui_components import display_master_data_tab
        
        # Display master data management interface
        display_master_data_tab()

if __name__ == "__main__":
    main()
