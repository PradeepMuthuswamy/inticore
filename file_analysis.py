"""
File analysis and type detection functions.
"""

import os
from pathlib import Path
from typing import Dict, Any
from config import FILE_TYPE_MAPPING

# File type detection
try:
    import magic
    MAGIC_AVAILABLE = True
except ImportError:
    MAGIC_AVAILABLE = False

def detect_file_type(file_path: str) -> str:
    """Detect the type of file based on extension and MIME type."""
    file_ext = Path(file_path).suffix.lower()
    
    # Map file extensions to types
    detected_type = FILE_TYPE_MAPPING.get(file_ext, f"Unknown ({file_ext})")
    
    # Try to get MIME type if magic is available
    if MAGIC_AVAILABLE:
        try:
            mime_type = magic.from_file(file_path, mime=True)
            return f"{detected_type} ({mime_type})"
        except Exception:
            pass
    
    return detected_type

def get_file_info(file_path: str) -> Dict[str, Any]:
    """Get basic file information."""
    return {
        'size_bytes': os.path.getsize(file_path),
        'extension': Path(file_path).suffix.lower(),
        'name': Path(file_path).name,
        'type': detect_file_type(file_path)
    }


