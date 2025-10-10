"""
AI-powered contextual analysis for technical drawings.
"""

import os
import json
from typing import Dict, Any, Optional
from config import DEFAULT_OPENAI_MODEL, DEFAULT_ANTHROPIC_MODEL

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
    """Use AI to contextually analyze technical drawings and extract meaningful data for foundry quoting.
    
    Uses vision AI if image_path is provided for more accurate dimension extraction.
    """
    
    client = get_ai_client(provider)
    if not client:
        return {"error": f"AI client not available for {provider}"}
    
    # Foundry-focused prompt for accurate quoting
    system_prompt = """You are an expert foundry engineer analyzing technical drawings to extract data for accurate quoting. Your goal is to identify all information needed to provide a precise cost estimate for casting this component.

CRITICAL INFORMATION TO EXTRACT:

1. **Component Dimensions** - ALL measurements needed to calculate:
   - Total casting volume (for material quantity estimation)
   - Surface area (for finishing operations)
   - Wall thicknesses (affects casting complexity and price)
   - Core dimensions (if internal features require cores)

2. **Material Specifications**:
   - Material type/grade (e.g., Cast Iron, Steel, Aluminum alloy)
   - Heat treatment requirements
   - Surface hardness requirements

3. **Tolerances & Quality**:
   - Dimensional tolerances (tighter = more expensive)
   - Surface finish requirements (Ra values)
   - Inspection requirements
   - Critical dimensions requiring special attention

4. **Manufacturing Complexity Indicators**:
   - Thin sections or walls (casting difficulty)
   - Undercuts (require special tooling)
   - Internal cavities (require cores)
   - Number of cores needed
   - Draft angles

5. **Quantity & Delivery**:
   - Quantity required
   - Part numbers
   - Revision number (important for tracking)

Return ONLY valid JSON in this exact format:
{
    "part_info": {
        "part_number": "string or null",
        "part_name": "string or null",
        "revision": "string or null",
        "quantity": "number or null"
    },
    "dimensions": [
        {
            "type": "overall_length|overall_width|overall_height|wall_thickness|diameter|bore|depth|other",
            "value": "numerical value only",
            "unit": "mm|cm|inch|etc",
            "tolerance": "±X.XX or null",
            "description": "brief description"
        }
    ],
    "material": {
        "specification": "material grade/type",
        "heat_treatment": "string or null",
        "hardness": "string or null"
    },
    "tolerances": {
        "general_tolerance": "string or null",
        "critical_tolerances": ["list of critical tolerance callouts"],
        "surface_finish": "Ra value or description"
    },
    "casting_complexity": {
        "min_wall_thickness": "value + unit or null",
        "has_cores": "yes|no|unknown",
        "has_undercuts": "yes|no|unknown",
        "complexity_notes": "brief notes on casting challenges"
    },
    "quoting_summary": "2-3 sentence summary highlighting key factors that affect quote price: material, size, complexity, tolerances, quantity"
}"""

    user_prompt = f"""Analyze this technical drawing for foundry quoting purposes. Extract dimensions, material specs, tolerances, and manufacturing requirements.

DRAWING TEXT:
{text}

CRITICAL INSTRUCTIONS FOR DIMENSION EXTRACTION:

**OVERALL DIMENSIONS (HIGHEST PRIORITY):**
- Extract the LARGEST three dimensions representing the overall bounding box of the part
- Look for dimensions that define the complete length, width, and height of the assembled component
- Ignore small detail dimensions like hole diameters, fillet radii, or feature dimensions
- Typically these are the dimensions shown on the main views (front, top, side)
- Part name often includes dimension hints (e.g., "3584" in part number might indicate 3584mm length)

**IMPORTANT FEATURES:**
- Wall thickness (critical for casting feasibility)
- Large bore/hole diameters (major features only)
- Depth of major cavities

**MATERIAL & SPECS:**
- Material specification and grade
- Heat treatment requirements
- Surface finish and tolerance requirements

**QUANTITY:**
- Number of parts required

Return ONLY valid JSON. For dimensions array, prioritize OVERALL dimensions first, then major features.

EXAMPLE of what we need:
- Overall Length: 362mm (not detail dimensions like 6mm hole diameter)
- Overall Width: 220mm (not small features like 10mm boss height)  
- Overall Height: 171mm (not radii like 3mm fillet)

Be precise and focus on the main part envelope dimensions."""

    try:
        # Use vision API if image is provided for more accurate extraction
        if image_path and os.path.exists(image_path):
            import base64
            
            # Read and encode image
            with open(image_path, "rb") as img_file:
                image_data = base64.b64encode(img_file.read()).decode('utf-8')
            
            # Determine image format
            image_ext = os.path.splitext(image_path)[1].lower()
            mime_type = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.gif': 'image/gif',
                '.webp': 'image/webp'
            }.get(image_ext, 'image/jpeg')
            
            if provider == "openai":
                # Use GPT-4 Vision for image analysis
                response = client.chat.completions.create(
                    model="gpt-4o",  # Use vision model
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": user_prompt
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:{mime_type};base64,{image_data}",
                                        "detail": "high"
                                    }
                                }
                            ]
                        }
                    ],
                    temperature=0.1,
                    max_tokens=2000
                )
                ai_response = response.choices[0].message.content
            else:  # anthropic with vision
                response = client.messages.create(
                    model="claude-3-5-sonnet-20241022",  # Use vision model
                    max_tokens=2000,
                    temperature=0.1,
                    system=system_prompt,
                    messages=[{
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": mime_type,
                                    "data": image_data
                                }
                            },
                            {
                                "type": "text",
                                "text": user_prompt
                            }
                        ]
                    }]
                )
                ai_response = response.content[0].text
        else:
            # Fallback to text-only analysis
            if provider == "openai":
                response = client.chat.completions.create(
                    model=DEFAULT_OPENAI_MODEL,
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
                    model=DEFAULT_ANTHROPIC_MODEL,
                    max_tokens=2000,
                    temperature=0.1,
                    system=system_prompt,
                    messages=[{"role": "user", "content": user_prompt}]
                )
                ai_response = response.content[0].text
        
        # Try to parse JSON response
        try:
            result = json.loads(ai_response)
            # Add metadata about analysis method
            result['_analysis_method'] = 'vision_ai' if (image_path and os.path.exists(image_path)) else 'text_only'
            result['_ai_provider'] = provider
            return result
        except json.JSONDecodeError:
            # If JSON parsing fails, return the raw response
            return {
                "raw_analysis": ai_response, 
                "error": "Could not parse JSON response",
                "_analysis_method": 'vision_ai' if (image_path and os.path.exists(image_path)) else 'text_only',
                "_ai_provider": provider
            }
            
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
