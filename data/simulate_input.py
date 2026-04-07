"""
simulate_input.py

Generates synthetic `.fasta` files to simulate an eDNA amplicon sequencing run from
multiple monitoring stations.

The simulated reads include sequences that match our reference database,
as well as "novel" sequences that should trigger HDBSCAN clustering.
"""

import os
import random
from typing import List

# Predefined length of simulated reads (not strictly used by our multi-sketch which
# splits into N bins, but realistic for FASTA generation)
READ_LENGTH = 150

# The 4 nucleotide bases
BASES = ['A', 'C', 'G', 'T']

def generate_random_dna(length: int) -> str:
    """Generates a random DNA sequence of specified length."""
    return "".join(random.choices(BASES, k=length))

def generate_mutated_sequence(base_sequence: str, mutation_rate: float = 0.05) -> str:
    """Introduces random point mutations into a DNA sequence."""
    seq_list = list(base_sequence)
    for i in range(len(seq_list)):
        if random.random() < mutation_rate:
            seq_list[i] = random.choice(BASES)
    return "".join(seq_list)

def create_synthetic_fasta(filepath: str, num_reads: int, 
                           known_ratio: float = 0.8, 
                           taxa_distribution: dict = None) -> dict:
    """
    Creates a synthetic FASTA file.
    
    Args:
        filepath (str): Path to save the FASTA file.
        num_reads (int): Total number of reads to generate.
        known_ratio (float): Ratio of reads that come from known species.
        taxa_distribution (dict): Optional dict mapping "Species_Name" -> Probability.
                                  If None, uniformly picks from a default set.
                                  
    Returns:
        dict: Ground truth counts of what was generated (useful for validation).
    """
    
    # Normally we would use the actual REFERENCE_SPECIES from reference_db
    # But for generating string FASTA that our Sketch algorithm will digest, 
    # we need base sequence templates.
    # Since we don't have real reference FASTAs, we will generate "Template" sequences
    # for each species on the fly to act as the "true" biological sequence.
    
    from .reference_db import REFERENCE_SPECIES
    
    # Generate a random biological template sequence for each known species
    templates = {species: generate_random_dna(READ_LENGTH) for species in REFERENCE_SPECIES}
    
    # Also generate template sequences for "novel" unknown species
    num_novel_species = 3
    novel_templates = {f"Novel_Species_{i}": generate_random_dna(READ_LENGTH) 
                       for i in range(1, num_novel_species + 1)}
    
    num_known = int(num_reads * known_ratio)
    num_novel = num_reads - num_known
    
    ground_truth = {"Known": {}, "Novel": {}}
    
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    with open(filepath, 'w') as f:
        # Generate Known Reads
        for i in range(num_known):
            if taxa_distribution:
                species = random.choices(list(taxa_distribution.keys()), 
                                         weights=list(taxa_distribution.values()), k=1)[0]
            else:
                species = random.choice(REFERENCE_SPECIES)
                
            ground_truth["Known"][species] = ground_truth["Known"].get(species, 0) + 1
            read_seq = generate_mutated_sequence(templates[species])
            f.write(f">Read_{i}_Known\n{read_seq}\n")
            
        # Generate Novel Reads
        for i in range(num_novel):
            species = random.choice(list(novel_templates.keys()))
            ground_truth["Novel"][species] = ground_truth["Novel"].get(species, 0) + 1
            read_seq = generate_mutated_sequence(novel_templates[species])
            f.write(f">Read_{i}_Novel\n{read_seq}\n")
            
    return ground_truth

if __name__ == "__main__":
    test_filepath = "data/mock_sample_station_A.fasta"
    truth = create_synthetic_fasta(test_filepath, num_reads=1000)
    print(f"Generated FASTA at {test_filepath}")
    print(f"Ground Truth Dist: {truth}")
