"""
fisheries.py

Use Case 4: Fisheries Stock Health
Monitors abundance of commercial species (e.g., tuna, mackerel, sardine, shrimp)
Flags declining stocks and issues a status report.

Outputs larval/adult eDNA ratio as recruitment index (simplified in this mock
by assigning random life-stage flags if real phase data isn't available).
"""

import random

# Core commercial species in our reference
COMMERCIAL_SPECIES = [
    "Thunnus_albacares",          # Yellowfin Tuna
    "Sardina_pilchardus",         # Sardine
    "Scomber_scombrus",           # Atlantic Mackerel
    "Penaeus_monodon",            # Giant Tiger Prawn
    "Gadus_morhua"                # Atlantic Cod
]

# Baseline expected counts for a healthy stock at our mock stations
BASELINE_ABUNDANCE = {
    "Thunnus_albacares": 50,
    "Sardina_pilchardus": 150,
    "Scomber_scombrus": 100,
    "Penaeus_monodon": 80,
    "Gadus_morhua": 60
}

def analyze_fisheries_health(abundance_dict: dict) -> dict:
    """
    Analyzes commercial fish stock abundance against expected baselines.
    Also mocks a Larval vs Adult ratio for recruitment indices since our
    current simulated reads don't encode life stage.
    """
    stock_reports = {}
    total_commercial_reads = 0
    
    for species in COMMERCIAL_SPECIES:
        count = abundance_dict.get(species, 0)
        total_commercial_reads += count
        expected = BASELINE_ABUNDANCE[species]
        
        status = "HEALTHY"
        if count < expected * 0.5:
            status = "DEPLETED (Critical)"
        elif count < expected * 0.8:
            status = "DECLINING (Warning)"
            
        # Mock recruitment index (Larval vs Adult Ratio)
        # In a real pipeline, size-fractionated filtration or targeted primers
        # help distinguish life stages. Here we simulate it based on stock health.
        if status == "HEALTHY":
            larval_ratio = random.uniform(0.3, 0.6)  # Good recruitment
        else:
            larval_ratio = random.uniform(0.05, 0.2) # Poor recruitment
            
        stock_reports[species] = {
            "current_count": count,
            "baseline_expected": expected,
            "status": status,
            "recruitment_index": round(larval_ratio, 2)
        }
        
    return {
        "overall_status": "MONITORING",
        "total_commercial_reads": total_commercial_reads,
        "stocks": stock_reports
    }
