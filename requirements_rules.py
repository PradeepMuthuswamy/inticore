"""
Recommendation helpers for material- and finish-driven default requirements.

This module provides lightweight rules that suggest sensible defaults when the
2D drawing doesn't specify values. All outputs are intended to be editable in
the UI; they simply serve as initial values.
"""

from typing import Dict, Any, List


def normalize_material(material_grade: str) -> str:
    if not material_grade:
        return ""
    mg = material_grade.lower().replace(" ", "")
    # Group common aluminum casting grades together
    if any(x in mg for x in ["al", "lm", "a356", "alsi", "si"]):
        return "aluminium"
    if "steel" in mg:
        return "steel"
    if "iron" in mg:
        return "cast_iron"
    if "brass" in mg:
        return "brass"
    if "bronze" in mg:
        return "bronze"
    return mg


def suggest_requirements(material_grade: str, finishes: List[str]) -> Dict[str, Any]:
    """
    Return suggested requirement defaults based on material and chosen finishes.

    Keys returned may include:
    - heat_treatment: str (e.g., "T6" for aluminium)
    - hardness_hb: float
    - surface_finish_ra_um: float
    - tolerance_standard: str
    - finish_params: Dict[process -> Dict[param -> value]]
    """
    material = normalize_material(material_grade)
    suggestions: Dict[str, Any] = {
        "heat_treatment": "",
        "hardness_hb": None,
        "surface_finish_ra_um": 3.2,  # general machining finish
        "tolerance_standard": "ISO 2768-m",
        "finish_params": {},
    }

    if material == "aluminium":
        # Common defaults for Al castings
        suggestions["heat_treatment"] = "T6"
        suggestions["hardness_hb"] = 65.0  # typical for Al-Si after T6
        suggestions["surface_finish_ra_um"] = 3.2
        suggestions["tolerance_standard"] = "ISO 8062-3 CT8-CT10"
    elif material == "steel":
        suggestions["hardness_hb"] = 180.0
        suggestions["surface_finish_ra_um"] = 1.6
        suggestions["tolerance_standard"] = "ISO 2768-m"
    elif material == "cast_iron":
        suggestions["hardness_hb"] = 170.0
        suggestions["surface_finish_ra_um"] = 6.3
        suggestions["tolerance_standard"] = "ISO 8062-3 CT10"

    # Per-finish defaults
    for proc in finishes or []:
        p = proc.lower()
        params: Dict[str, Any] = {}
        if "anodiz" in p and material == "aluminium":
            # Normal anodizing thickness range
            params.update({
                "thickness_um": 12.0,  # 10–15 typical
                "color": "Natural",
            })
        elif "hard" in p and "anodiz" in p and material == "aluminium":
            params.update({
                "thickness_um": 35.0,
                "color": "Natural",
            })
        elif "powder" in p:
            params.update({
                "color": "RAL 7035",
                "coat_rate_rs_per_ft2": 55.0,  # within 40–70 range
            })
        elif "paint" in p:
            params.update({
                "system": "Epoxy-polyester",
            })

        if params:
            suggestions["finish_params"][proc] = params

    return suggestions



