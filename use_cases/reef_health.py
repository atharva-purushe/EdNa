"""
reef_health.py

Use Case 5: Reef Health Score
Computes a composite score (0-100) combining Shannon diversity, stress-indicator 
taxa abundance (Vibrio, opportunistic algae), and bleaching-associated species.
Outputs the 0-100 score + descriptive status.
"""

from pipeline.diversity import shannon_diversity

STRESSOR_TAXA = [
    "Vibrio_coralliilyticus",       # Pathogen
    "Caulerpa_taxifolia"            # Invasive algae
]

# High abundance of free-living symbiont can indicate bleaching events 
# (expelled zooxanthellae in the water column)
BLEACHING_INDICATORS = [
    "Symbiodinium_microadriaticum"
]

def calculate_reef_health_score(abundance_dict: dict, shannon_idx: float) -> dict:
    """
    Calculates a 0-100 Reef Health Score.
    """
    # 1. Base Score from Diversity (Assume Shannon 3.0+ is great = 60 points)
    diversity_score = min(60, (shannon_idx / 3.0) * 60)
    
    # 2. Stressor Penalty (Up to -30 points)
    total_reads = sum(abundance_dict.values())
    stressor_reads = sum(abundance_dict.get(tx, 0) for tx in STRESSOR_TAXA)
    stressor_ratio = (stressor_reads / total_reads) if total_reads > 0 else 0
    
    # If stressor ratio > 10%, full 30 point penalty
    penalty_ratio = min(1.0, stressor_ratio / 0.10)
    stressor_penalty = penalty_ratio * 30
    
    # 3. Bleaching Penalty (Up to -10 points)
    bleaching_reads = sum(abundance_dict.get(tx, 0) for tx in BLEACHING_INDICATORS)
    bleaching_ratio = (bleaching_reads / total_reads) if total_reads > 0 else 0
    b_penalty_ratio = min(1.0, bleaching_ratio / 0.05)
    bleaching_penalty = b_penalty_ratio * 10
    
    # Final Score
    final_score = diversity_score + 40 - stressor_penalty - bleaching_penalty
    final_score = max(0, min(100, round(final_score, 1)))
    
    # Determine Status
    status = "EXCELLENT"
    if final_score < 40:
        status = "CRITICAL (Severe degradation)"
    elif final_score < 70:
        status = "FAIR (Showing stress)"
        
    return {
        "score_0_to_100": final_score,
        "status": status,
        "metrics": {
            "diversity_contribution": round(diversity_score, 1),
            "stressor_penalty_deduction": round(stressor_penalty, 1),
            "bleaching_penalty_deduction": round(bleaching_penalty, 1),
            "stressor_abundance_pct": round(stressor_ratio * 100, 1)
        }
    }
