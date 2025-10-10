"""
3D file analysis and processing functions.
"""

import numpy as np
import plotly.graph_objects as go
from typing import Dict, Any, Optional
from pathlib import Path

# 3D processing libraries
try:
    import trimesh
    import open3d as o3d
    import meshio
    TRIMESH_AVAILABLE = True
except ImportError:
    TRIMESH_AVAILABLE = False

def load_3d_file(file_path: str) -> Optional[trimesh.Trimesh]:
    """Load a 3D file using trimesh."""
    if not TRIMESH_AVAILABLE:
        return None
        
    file_ext = Path(file_path).suffix.lower()
    
    try:
        # Try to load with trimesh
        mesh = trimesh.load(file_path)
        
        # If it's a scene, extract the first mesh
        if hasattr(mesh, 'geometry'):
            if len(mesh.geometry) > 0:
                mesh = list(mesh.geometry.values())[0]
            else:
                return None
        
        # Check if mesh is valid
        if mesh is None or mesh.is_empty:
            return None
            
        return mesh
        
    except ImportError as e:
        if 'cascadio' in str(e):
            # STEP file support requires additional dependencies
            return None
        else:
            return None
    except Exception:
        return None

def calculate_mesh_properties(mesh: trimesh.Trimesh, source_unit: str = "mm") -> Dict[str, Any]:
    """Calculate various properties of the 3D mesh.
    
    Args:
        mesh: The trimesh object to analyze
        source_unit: The unit system the 3D model was created in (mm, cm, m, in, ft, yd)
    """
    properties = {}
    
    try:
        # Store the source unit for later conversion
        properties['source_unit'] = source_unit
        
        # Basic geometric properties (in source units)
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
            
    except Exception:
        pass
    
    return properties

def extract_detailed_dimensions(mesh: trimesh.Trimesh) -> Dict[str, Any]:
    """
    Extract detailed dimensions from 3D model for comparison with 2D drawings.
    Returns dimensions in a format comparable to AI-extracted drawing data.
    """
    dimensions = {
        "overall_dimensions": {},
        "features": [],
        "wall_analysis": {},
        "comparison_ready": []
    }
    
    try:
        # Overall bounding box dimensions
        extents = mesh.extents
        bounds = mesh.bounds
        
        dimensions["overall_dimensions"] = {
            "length": float(extents[0]),  # X dimension
            "width": float(extents[1]),   # Y dimension
            "height": float(extents[2]),  # Z dimension
            "unit": "mm"  # Assuming mm, can be adjusted
        }
        
        # Create comparison-ready dimension list
        dimensions["comparison_ready"] = [
            {
                "type": "overall_length",
                "value": float(extents[0]),
                "unit": "mm",
                "description": "Overall Length (X)"
            },
            {
                "type": "overall_width",
                "value": float(extents[1]),
                "unit": "mm",
                "description": "Overall Width (Y)"
            },
            {
                "type": "overall_height",
                "value": float(extents[2]),
                "unit": "mm",
                "description": "Overall Height (Z)"
            }
        ]
        
        # Volume and mass properties
        dimensions["volume_mm3"] = float(mesh.volume)
        dimensions["surface_area_mm2"] = float(mesh.area)
        
        # Estimate wall thickness using section analysis
        try:
            # Simple approach: use convex hull volume difference
            if mesh.is_watertight:
                convex_vol = mesh.convex_hull.volume
                actual_vol = mesh.volume
                volume_ratio = actual_vol / convex_vol if convex_vol > 0 else 1.0
                
                # Rough estimation
                if volume_ratio < 0.5:
                    # Likely hollow or thin-walled
                    avg_dimension = (extents[0] + extents[1] + extents[2]) / 3
                    estimated_wall = avg_dimension * (1 - volume_ratio) * 0.1
                    
                    dimensions["wall_analysis"] = {
                        "estimated_avg_wall_thickness": float(estimated_wall),
                        "volume_ratio": float(volume_ratio),
                        "note": "Estimated from volume ratio"
                    }
        except Exception:
            pass
        
        # Try to detect cylindrical features (holes, shafts)
        try:
            # This is a simplified approach - would need more sophisticated analysis
            # for production use
            pass
        except Exception:
            pass
            
    except Exception as e:
        dimensions["error"] = str(e)
    
    return dimensions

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
    except Exception:
        return go.Figure()
