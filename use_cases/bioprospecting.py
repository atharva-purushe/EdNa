"""
bioprospecting.py

Use Case 2: Deep-Sea Bioprospecting
Ranks sampling stations by novelty index.
Extracts novel clusters with their nearest-relative taxa for targeted
follow-up cruise sampling.
"""

def analyze_bioprospecting_potential(station_results: dict) -> dict:
    """
    Analyzes a station's results for bioprospecting.
    
    Expects station_results to have:
        - novelty_index (float)
        - hdbscan_results (dict from cluster_novel_sequences)
        
    Returns:
        dict with ranking metrics and top clusters.
    """
    novelty_idx = station_results.get("novelty_index", 0.0)
    clusters = station_results.get("hdbscan_results", {}).get("cluster_summaries", {})
    
    # Sort clusters by size (most coherent/abundant novel organisms first)
    sorted_clusters = sorted(
        [{"id": k, **v} for k, v in clusters.items()],
        key=lambda x: x["size"],
        reverse=True
    )
    
    # Remove centroid tensor for clean JSON output
    for c in sorted_clusters:
        if "centroid" in c:
            del c["centroid"]
            
    # Classify potential
    potential = "LOW"
    if novelty_idx > 0.1:
        potential = "HIGH"
    elif novelty_idx > 0.05:
        potential = "MEDIUM"
        
    return {
        "novelty_index": round(novelty_idx, 4),
        "potential_rating": potential,
        "target_clusters": sorted_clusters
    }
