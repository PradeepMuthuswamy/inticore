# IntiCore2 - 3D File Analyzer

A powerful Streamlit application for analyzing 3D files and extracting geometric properties like volume, surface area, and other measurements. Supports multiple 3D file formats including STL, STEP, OBJ, PLY, and more.

## Features

- 📐 **3D File Analysis**: Extract volume, surface area, and geometric properties
- 🎨 **Interactive 3D Visualization**: View your 3D models with Plotly
- 📊 **Comprehensive Metrics**: Detailed analysis including mesh statistics and quality metrics
- 🔧 **Multiple Format Support**: STL, STEP, OBJ, PLY, OFF, 3DS, DAE, FBX, glTF, X3D, VRML, IGES
- 📱 **Web Interface**: Easy-to-use Streamlit web application

## Prerequisites

- Python 3.10 or higher
- pip (Python package installer)

## Setup

1. **Clone the repository** (if not already done):

   ```bash
   git clone <repository-url>
   cd inticore2
   ```

2. **Create a virtual environment**:

   ```bash
   python3.10 -m venv venv
   ```

3. **Activate the virtual environment**:

   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```
   - On Windows:
     ```bash
     venv\Scripts\activate
     ```

4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

1. **Start the Streamlit app**:

   ```bash
   streamlit run app.py
   ```

2. **Open your browser** and navigate to the URL shown in the terminal (usually `http://localhost:8501`)

3. **Upload a 3D file** using the file uploader in the sidebar

4. **View the analysis results** including:
   - Volume and surface area
   - Bounding box dimensions
   - Mesh statistics (vertices, faces, edges)
   - Quality metrics (watertight, winding consistency)
   - Interactive 3D visualization

## Supported File Formats

| Format | Extension   | Description                                        |
| ------ | ----------- | -------------------------------------------------- |
| STL    | .stl        | Stereolithography - Most common for 3D printing    |
| STEP   | .step, .stp | Standard for Exchange of Product Data - CAD format |
| OBJ    | .obj        | Wavefront OBJ - Simple 3D format                   |
| PLY    | .ply        | Polygon File Format - Stanford format              |
| OFF    | .off        | Object File Format - Geometry format               |
| 3DS    | .3ds        | 3D Studio - Autodesk format                        |
| DAE    | .dae        | Collada - XML-based format                         |
| FBX    | .fbx        | Filmbox - Autodesk format                          |
| glTF   | .gltf, .glb | GL Transmission Format - Web 3D format             |
| X3D    | .x3d        | Extensible 3D - Web 3D standard                    |
| VRML   | .wrl        | Virtual Reality Modeling Language                  |
| IGES   | .iges, .igs | Initial Graphics Exchange Specification            |

## Analysis Features

### Geometric Properties

- **Volume**: Calculated using mesh volume
- **Surface Area**: Total surface area of the mesh
- **Bounding Box**: Dimensions and volume of the bounding box
- **Convex Hull**: Volume and surface area of the convex hull
- **Convexity**: Ratio of mesh volume to convex hull volume

### Mesh Statistics

- **Vertex Count**: Number of vertices in the mesh
- **Face Count**: Number of triangular faces
- **Edge Count**: Number of edges
- **Quality Metrics**: Watertight status, winding consistency

### Visualization

- **Interactive 3D View**: Rotate, zoom, and pan the 3D model
- **Real-time Rendering**: Powered by Plotly for smooth interaction

## ⚠️ Important: Unit Handling

### Understanding 3D Model Units

Different 3D file formats store dimensional data in different units. It's **critical** to select the correct "3D Model Source Unit" to get accurate measurements.

#### Common Unit Standards by File Type:

| File Format            | Typical Unit                  | Example                              |
| ---------------------- | ----------------------------- | ------------------------------------ |
| **STEP (.step, .stp)** | **METERS**                    | A 362mm part is stored as 0.362      |
| **IGES (.iges, .igs)** | **METERS**                    | A 220mm dimension is stored as 0.220 |
| **STL (.stl)**         | **MILLIMETERS** or **INCHES** | A 171mm part is stored as 171        |
| **OBJ (.obj)**         | **MILLIMETERS** or **INCHES** | Varies by CAD software               |

#### How to Get Correct Measurements:

1. **Upload your 3D file** in the sidebar
2. **The app will auto-detect** the likely unit based on file type
3. **Check the dimensions** displayed in the app:
   - If dimensions are **1000× too small** → Change "3D Model Source Unit" to **Meter (m)**
   - If dimensions are **1000× too large** → Change "3D Model Source Unit" to **Millimeter (mm)**
4. **The app will show a warning** if dimensions seem unusual

#### Example:

For a STEP file with actual dimensions of 362mm × 220mm × 171mm:

- ✅ **Correct:** Set "3D Model Source Unit" to "Meter (m)" → Shows: 362mm × 220mm × 171mm
- ❌ **Wrong:** Set "3D Model Source Unit" to "Millimeter (mm)" → Shows: 0.362mm × 0.220mm × 0.171mm

The app now includes:

- 🤖 **Auto-detection** of file type and suggested units
- ⚠️ **Warning messages** when dimensions appear incorrect
- 💡 **Helpful tooltips** explaining unit selection

## Development

### Code Formatting

```bash
black .
```

### Linting

```bash
flake8 .
```

## Project Structure

```
inticore2/
├── app.py                 # Main Streamlit application
├── requirements.txt       # Python dependencies
├── pyproject.toml        # Project configuration
├── .gitignore           # Git ignore rules
├── README.md            # This file
└── venv/                # Virtual environment (created after setup)
```

## Dependencies

### Core Libraries

- **Streamlit**: Web application framework
- **Trimesh**: 3D mesh processing
- **Open3D**: 3D data processing
- **Meshio**: Mesh I/O operations
- **Plotly**: Interactive 3D visualization
- **NumPy**: Numerical computing
- **Pandas**: Data manipulation

### File Processing

- **python-magic**: File type detection
- **Pillow**: Image processing support

## Contributing

1. Create a feature branch
2. Make your changes
3. Run code formatting and linting
4. Submit a pull request

## License

This project is licensed under the MIT License.
