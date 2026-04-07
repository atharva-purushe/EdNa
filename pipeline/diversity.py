"""
diversity.py

Computes biodiversity indices from standard abundance counts.
Includes:
- Shannon Diversity (alpha diversity)
- Simpson Index 
- Bray-Curtis Dissimilarity (beta diversity between two stations)
- Novelty Index (ratio of novel cluster reads / total reads)
"""

import numpy as np
import math
from typing import Dict

def shannon_diversity(abundance_dict: Dict[str, int]) -> float:
    """
    Computes Shannon Diversity Index (H').
    Formula: H' = -sum(p_i * ln(p_i)) where p_i is the proportion of species i.
    """
    total_individuals = sum(abundance_dict.values())
    if total_individuals == 0:
        return 0.0
        
    shannon_index = 0.0
    for count in abundance_dict.values():
        if count > 0:
            p_i = count / total_individuals
            shannon_index -= p_i * math.log(p_i)
            
    return shannon_index

def simpson_index(abundance_dict: Dict[str, int]) -> float:
    """
    Computes Simpson's Diversity Index (1 - D).
    Formula: D = sum(p_i^2). Higher value (1-D) = higher diversity.
    """
    total_individuals = sum(abundance_dict.values())
    if total_individuals == 0:
        return 0.0
        
    simpson_d = 0.0
    for count in abundance_dict.values():
        if count > 0:
            p_i = count / total_individuals
            simpson_d += (p_i ** 2)
            
    # Return 1 - D (Probability that two randomly selected individuals are different species)
    return 1.0 - simpson_d

def bray_curtis_dissimilarity(abundance_A: Dict[str, int], abundance_B: Dict[str, int]) -> float:
    """
    Computes Bray-Curtis Dissimilarity between two stations (beta diversity).
    Formula: BC = 1 - (2 * C_ij) / (S_i + S_j)
    where C_ij is the sum of lesser values for only those species in common,
    and S_i, S_j are total number of specimens counted at both sites.
    0 means identical, 1 means completely disjoint.
    """
    all_species = set(list(abundance_A.keys()) + list(abundance_B.keys()))
    
    sum_lesser = 0
    total_abundances = 0
    
    for species in all_species:
        count_A = abundance_A.get(species, 0)
        count_B = abundance_B.get(species, 0)
        
        sum_lesser += min(count_A, count_B)
        total_abundances += (count_A + count_B)
        
    if total_abundances == 0:
        return 0.0
        
    bc_dissimilarity = 1.0 - ((2.0 * sum_lesser) / total_abundances)
    return bc_dissimilarity

def compute_novelty_index(total_reads: int, tau_rejected_reads: int, noise_reads: int) -> float:
    """
    Custom Novelty Index for Bioprospecting.
    Ratio of reads that belong to valid novel clusters vs total valid reads.
    
    (tau_rejected - noise) / (total_reads - noise)
    """
    valid_reads = total_reads - noise_reads
    if valid_reads <= 0:
        return 0.0
        
    novel_cluster_reads = tau_rejected_reads - noise_reads
    
    # Bound between 0 and 1
    index = max(0.0, novel_cluster_reads / valid_reads)
    return index
