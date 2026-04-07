"""
mpa_monitor.py

Use Case 3: Marine Protected Area (MPA) Effectiveness Monitor
Computes beta diversity metrics between inside-MPA and outside-MPA paired stations.

Often MPAs expect to see HIGHER alpha diversity inside, and a significant 
Bray-Curtis dissimilarity showing the protected community has diverged/recovered
compared to the fished outside zone.
"""

from pipeline.diversity import bray_curtis_dissimilarity

def analyze_mpa_effectiveness(abundance_inside: dict, abundance_outside: dict, 
                              shannon_inside: float, shannon_outside: float) -> dict:
    """
    Analyzes MPA paired stations.
    
    Returns:
        dict containing dissimilarity, diversity comparison, and effectiveness judgement.
    """
    bc_dist = bray_curtis_dissimilarity(abundance_inside, abundance_outside)
    
    diversity_diff = shannon_inside - shannon_outside
    
    status = "NEUTRAL"
    if diversity_diff > 0.5:
        status = "POSITIVE - MPA works (Higher diversity inside)"
    elif diversity_diff < -0.2:
        status = "NEGATIVE - Concern (Lower diversity inside)"
        
    return {
        "bray_curtis_dissimilarity": round(bc_dist, 4),
        "shannon_inside": round(shannon_inside, 3),
        "shannon_outside": round(shannon_outside, 3),
        "diversity_difference": round(diversity_diff, 3),
        "effectiveness_status": status
    }
