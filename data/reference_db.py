"""
reference_db.py

Generates a mock reference database containing typical marine species and their
synthetic 160-dimensional DNA-Sketch feature vectors.

This avoids the need for a real bulky FASTA database and FAISS index pre-training step
during Phase 1 of the SIH project.
"""

import numpy as np

# Seed for reproducibility
np.random.seed(42)

# Core dictionary of reference species for the 5 use cases
REFERENCE_SPECIES = [
    # Commercial Fisheries
    "Thunnus_albacares",          # Yellowfin Tuna
    "Sardina_pilchardus",         # European Pilchard (Sardine)
    "Scomber_scombrus",           # Atlantic Mackerel
    "Penaeus_monodon",            # Giant Tiger Prawn
    
    # HAB (Harmful Algal Bloom)
    "Noctiluca_scintillans",      # Sea Sparkle (Bloom former)
    "Karenia_brevis",             # Red Tide organism
    "Alexandrium_fundyense",      # Paralytic shellfish poisoning
    
    # Reef Health / Stress Indicators
    "Vibrio_coralliilyticus",     # Coral pathogen
    "Symbiodinium_microadriaticum",# Coral symbiont (bleaching indicator)
    "Caulerpa_taxifolia",         # Opportunistic invasive algae
    
    # MPA / General Diversity
    "Carcharhinus_melanopterus",  # Blacktip reef shark
    "Chelonia_mydas",             # Green sea turtle
    "Acropora_cervicornis",       # Staghorn coral
    "Delphinus_delphis",          # Short-beaked common dolphin
    "Gadus_morhua"                # Atlantic Cod
]

def generate_reference_db(num_features: int = 160) -> tuple[np.ndarray, list[str]]:
    """
    Generates mock 160-dimensional L2-normalized feature vectors for our reference species.
    
    Args:
        num_features (int): The dimensionality of the DNA-Sketch vector (default 160).
        
    Returns:
        tuple: (vectors, species_names)
            - vectors: np.ndarray of shape (len(REFERENCE_SPECIES), num_features)
            - species_names: list of strings containing the species names
    """
    n_species = len(REFERENCE_SPECIES)
    
    # Generate random vectors (simulating 16-bin dinucleotide frequencies)
    raw_vectors = np.random.rand(n_species, num_features).astype(np.float32)
    
    # L2 normalize the vectors (crucial for FAISS IVFFlat / inner product or L2 distance)
    norms = np.linalg.norm(raw_vectors, axis=1, keepdims=True)
    normalized_vectors = raw_vectors / norms
    
    return normalized_vectors, REFERENCE_SPECIES

if __name__ == "__main__":
    # Test generation
    vectors, names = generate_reference_db()
    print(f"Generated {len(names)} reference species.")
    print(f"Vector shape: {vectors.shape}")
    print(f"First 5 species: {names[:5]}")
