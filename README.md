# IntiCore2 - Foundry Quoting & Analysis Tool

A comprehensive Streamlit application for foundry quotation generation, combining 3D model analysis, 2D drawing extraction, and automated cost calculation based on master data from the Estimation Costing Master Document.

## Features

### 📐 3D Model Analysis

- Extract volume, surface area, and geometric properties
- Interactive 3D visualization with Plotly
- Support for STL, STEP, OBJ, PLY, OFF, 3DS, DAE, FBX, glTF, X3D, VRML, IGES
- Automatic unit detection and conversion
- Weight calculation from volume and material density

### 📄 2D Drawing Analysis

- AI-powered text extraction from PDFs and images
- Vision AI for direct drawing analysis
- Automatic dimension extraction
- Material specification detection
- Part number and revision extraction

### 🔍 2D vs 3D Comparison

- Smart dimension matching algorithm
- Visual indicators for matches (✅ ⚠️ ❌)
- Tolerance-based comparison
- Match quality assessment

### 💰 Quotation Generation

- Auto-populated quotation forms
- Master data integration
- Real-time cost calculation
- Comprehensive cost breakdown
- Professional quotation layout

### 🗄️ Master Data Management

- Complete CRUD operations for all 12 master tables
- Material rates, machine rates, conversion costs
- Database backup and reset functionality
- Real-time updates affecting cost calculations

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

3. **Upload files** using the file uploaders in the sidebar:

   - 3D model (STEP, STL, OBJ, etc.)
   - 2D drawing (PDF, PNG, JPG, etc.)

4. **Navigate through tabs**:
   - **3D Analysis**: View 3D model properties and visualization
   - **2D Analysis**: See extracted drawing information
   - **2D vs 3D Comparison**: Compare dimensions between drawing and model
   - **Quotation**: Generate comprehensive foundry quotation
   - **Master Data**: Manage costing rates and configurations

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

## Master Data Database

The application includes a comprehensive SQLite database (`estimation_master.db`) with 12 master tables containing all costing reference data:

### Database Tables

1. **Material Rates** (7 records) - Aluminum grades and pricing
2. **Melting Loss Rates** (4 records) - Weight-based loss percentages
3. **Conversion Cost Matrix** (16 records) - Weight and volume-based rates
4. **Sand Core Rates** (4 records) - Core costing by volume category
5. **Heat Treatment Rates** (4 records) - Heat treatment costs
6. **Shot Blasting Rates** (3 records) - Surface preparation costs
7. **Machine Rates** (15 records) - Machine hourly rates and capacities
8. **Surface Treatment Rates** (4 records) - Coating and finishing costs
9. **Testing & Inspection Rates** (4 records) - Quality control costs
10. **Scrap & Overhead Rates** (6 records) - Allowances and overheads
11. **Inventory Rates** (2 records) - Inventory carrying costs
12. **Casting Methods** (5 records) - Available casting processes

### Cost Calculation Engine

The system includes automated cost calculation based on:

- Material cost with melting loss
- Conversion cost by weight and volume
- Core, heat treatment, and shot blasting costs
- Machining costs with machine rates
- Surface treatment and testing costs
- Scrap allowances and overheads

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

## Usage Examples

### Basic 3D Analysis

1. Upload a 3D model (STEP, STL, etc.)
2. Select correct source unit (Meters for STEP files)
3. View volume, surface area, and dimensions
4. Interactive 3D visualization

### 2D Drawing Analysis

1. Upload technical drawing (PDF or image)
2. AI extracts part number, material, dimensions
3. Vision AI analyzes drawing directly
4. Review extracted information

### Dimension Comparison

1. Upload both 2D drawing and 3D model
2. System automatically matches dimensions
3. Visual indicators show match quality
4. Tolerance-based comparison

### Quotation Generation

1. Upload both files for complete analysis
2. Auto-populated quotation form
3. Edit fields as needed
4. Calculate total costs automatically
5. Professional quotation layout

### Master Data Management

1. Navigate to Master Data tab
2. Select table to manage (Material Rates, Machine Rates, etc.)
3. Add, edit, or delete records
4. Export database or reset to defaults
5. Changes immediately affect cost calculations

## Project Structure

```
inticore2/
├── app.py                    # Main Streamlit application
├── ui_components.py          # UI components and quotation logic
├── analysis_2d.py            # 2D drawing analysis
├── analysis_3d.py            # 3D model analysis
├── ai_analysis.py            # AI-powered extraction
├── database.py               # Database operations
├── cost_calculator.py        # Cost calculation engine
├── estimation_master.db       # SQLite master data database
├── requirements.txt          # Python dependencies
├── pyproject.toml           # Project configuration
├── .gitignore              # Git ignore rules
├── README.md               # This file
└── venv/                   # Virtual environment (created after setup)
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
- **SQLite3**: Database operations

### AI & Processing

- **OpenAI**: GPT models for text analysis
- **Anthropic**: Claude models for vision analysis
- **pytesseract**: OCR for text extraction
- **python-magic**: File type detection
- **Pillow**: Image processing support

## Cost Calculation Example

For a typical aluminum casting (4.1 kg, ALSi12, 250 parts/year):

```
Material Cost:          ₹1,146.26
  Weight: 4.1 kg
  Melting Loss: 5.5%
  Effective Weight: 4.326 kg
  Rate: ₹265/kg (₹250 + ₹15 premium)

Conversion Cost:        ₹656.00
  Rate: ₹160/kg (1-5kg, Low volume)

Sand Core Cost:         ₹48.75
  Core Weight: 1.5 kg
  Rate: ₹32.5/kg (Low volume avg)

Shot Blasting:          ₹102.50
  Rate: ₹25/kg (Low volume)

─────────────────────────
Subtotal:               ₹1,953.51

Scrap Allowance (5%):   ₹97.68
Overhead (15%):         ₹307.68

═════════════════════════
TOTAL PER PART:         ₹2,358.87
TOTAL FOR 250 PARTS:    ₹589,717.50
```

## Development

### Code Formatting

```bash
black .
```

### Linting

```bash
flake8 .
```

## Contributing

1. Create a feature branch
2. Make your changes
3. Run code formatting and linting
4. Submit a pull request

## License

This project is licensed under the MIT License.
