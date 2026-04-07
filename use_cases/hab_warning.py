"""
hab_warning.py

Use Case 1: Harmful Algal Bloom (HAB) Warning
Monitors specific taxa (e.g., Noctiluca, Karenia) and flags abundance thresholds.
Outputs an alert level (GREEN/YELLOW/RED) based on relative abundance.

Thresholds:
YELLOW: > 5% of total reads
RED: > 15% of total reads
"""

from typing import Dict

# Known HAB bloom-formers in our reference DB
HAB_SPECIES = [
    "Noctiluca_scintillans",
    "Karenia_brevis",
    "Alexandrium_fundyense"
]

YELLOW_ALERT_THRESHOLD = 0.05
RED_ALERT_THRESHOLD = 0.15

def analyze_hab_risk(abundance_dict: Dict[str, int]) -> dict:
    """
    Analyzes HAB risk based on relative abundances.
    
    Returns:
        dict containing:
            - alert_level (str)
            - flagged_species (list of dicts with name, count, and percentage)
    """
    total_reads = sum(abundance_dict.values())
    if total_reads == 0:
        return {"alert_level": "GREEN", "flagged_species": []}
        
    flagged = []
    highest_risk = "GREEN"
    
    for hab_taxon in HAB_SPECIES:
        count = abundance_dict.get(hab_taxon, 0)
        if count > 0:
            percentage = count / total_reads
            
            risk = "GREEN"
            if percentage >= RED_ALERT_THRESHOLD:
                risk = "RED"
                highest_risk = "RED"
            elif percentage >= YELLOW_ALERT_THRESHOLD:
                risk = "YELLOW"
                if highest_risk != "RED":
                    highest_risk = "YELLOW"
                    
            if risk != "GREEN":
                flagged.append({
                    "species": hab_taxon,
                    "count": count,
                    "percentage": round(percentage * 100, 2),
                    "risk_level": risk
                })
                
    # Sort flagged by percentage descending
    flagged.sort(key=lambda x: x["percentage"], reverse=True)
                
    return {
        "alert_level": highest_risk,
        "flagged_species": flagged
    }
