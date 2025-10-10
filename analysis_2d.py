"""
2D file analysis and processing functions.
"""

import os
import tempfile
import numpy as np
from typing import Dict, Any, Optional
from pathlib import Path
from utils import extract_technical_dimensions, detect_technical_drawing
from ai_analysis import analyze_technical_drawing_with_ai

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

def analyze_2d_image(image_path: str) -> Dict[str, Any]:
    """Analyze a 2D image and extract properties."""
    properties = {}
    
    if not TWOD_AVAILABLE:
        return properties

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
            
            # Skip local regex extraction - go directly to AI for accurate extraction
            properties['technical_dimensions'] = {}
            
            # AI-powered contextual analysis (primary method)
            try:
                properties['ai_analysis'] = analyze_technical_drawing_with_ai(text, image_path)
            except Exception as e:
                properties['ai_analysis'] = {'error': str(e)}
            
        except Exception:
            properties['extracted_text'] = ""
            properties['text_length'] = 0
            properties['technical_dimensions'] = {}
            properties['ai_analysis'] = {'error': 'OCR failed'}
        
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
        properties['is_technical_drawing'] = detect_technical_drawing(properties.get('extracted_text', ''))
        
        return properties
        
    except Exception:
        return {}

def analyze_pdf(pdf_path: str) -> Dict[str, Any]:
    """Analyze a PDF file and extract properties."""
    properties = {}

    if not TWOD_AVAILABLE:
        return properties

    try:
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
            
            # Skip local regex extraction - go directly to AI for accurate extraction
            properties['technical_dimensions'] = {}
            
            # AI-powered contextual analysis (primary method)
            try:
                properties['ai_analysis'] = analyze_technical_drawing_with_ai(full_text)
            except Exception as e:
                properties['ai_analysis'] = {'error': str(e)}
            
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
                    
        except Exception:
            pass
        
        return properties
        
    except Exception:
        return {}
