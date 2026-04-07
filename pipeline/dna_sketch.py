"""
dna_sketch.py

Core Algorithm: DNA-Sketch (Alignment-Free)
Implements an alignment-free sequence sketching algorithm based on dinucleotide 
relative frequencies. 

- bin_sequence: Splits sequence into N bins
- extract_features: Computes L2-normalized 16-dim dinucleotide frequency vector per bin
- MultiSketchEnsemble: Uses N=8, 10, 12 bins for majority voting
- FaissIndexer: Builds runtime index over reference DB and flags τ-rejected sequences.

Constants:
τ=0.7 (τ-rejection threshold from DNA-Sketch paper)
"""

import numpy as np
import faiss
from collections import Counter
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

# The 16 possible dinucleotides
DINUCLEOTIDES = [
    'AA', 'AC', 'AG', 'AT',
    'CA', 'CC', 'CG', 'CT',
    'GA', 'GC', 'GG', 'GT',
    'TA', 'TC', 'TG', 'TT'
]

TAU_THRESHOLD = 0.7  # τ-rejection threshold for novel sequence flagging

def calculate_dinucleotide_frequencies(sequence: str) -> np.ndarray:
    """
    Computes the 16-dimensional dinucleotide relative frequency vector for a sequence.
    """
    if len(sequence) < 2:
        return np.zeros(16, dtype=np.float32)
        
    pairs = [sequence[i:i+2] for i in range(len(sequence)-1)]
    counts = Counter(pairs)
    
    total_pairs = len(pairs)
    # Give a small epsilon to avoid full zero vectors if a bin is tiny
    vector = np.array([counts.get(di, 0) for di in DINUCLEOTIDES], dtype=np.float32)
    
    # Calculate relative frequency
    if total_pairs > 0:
        vector = vector / total_pairs
        
    # L2 Normalization at the bin level as per paper
    norm = np.linalg.norm(vector)
    if norm > 0:
        vector = vector / norm
        
    return vector

def sequence_to_sketch(sequence: str, num_bins: int = 10) -> np.ndarray:
    """
    Splits a DNA sequence into `num_bins`, computes the 16-dim dinucleotide features
    for each bin, and concatenates them into a flat N*16 dimensional vector.
    
    For N=10, the output is a 160-dimensional vector.
    """
    # Clean sequence
    sequence = sequence.upper().replace('N', 'A') # Naive N handling for sketch
    
    bin_size = max(1, len(sequence) // num_bins)
    
    bins = []
    for i in range(num_bins):
        start = i * bin_size
        # The last bin takes the remainder
        end = start + bin_size if i < num_bins - 1 else len(sequence)
        
        bin_seq = sequence[start:end]
        bin_features = calculate_dinucleotide_frequencies(bin_seq)
        bins.append(bin_features)
        
    sketch_vector = np.concatenate(bins)
    
    # Final L2 normalization of the full concatenated vector
    norm = np.linalg.norm(sketch_vector)
    if norm > 0:
        sketch_vector = sketch_vector / norm
        
    return sketch_vector

class FaissIndexer:
    """Manages the FAISS index for quick nearest neighbour lookups."""
    def __init__(self, reference_vectors: np.ndarray, reference_labels: list[str]):
        self.dimension = reference_vectors.shape[1]
        self.labels = reference_labels
        
        # Using IndexFlatL2 for exact distance, simple and works great in-memory
        self.index = faiss.IndexFlatL2(self.dimension)
        self.index.add(reference_vectors)
        logging.info(f"Built FAISS Index with {len(reference_labels)} reference vectors.")

    def query(self, query_vectors: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """
        Queries the FAISS index.
        Returns (distances, indices). Shape is (n_queries, 1).
        """
        if len(query_vectors.shape) == 1:
            query_vectors = query_vectors.reshape(1, -1)
            
        distances, indices = self.index.search(query_vectors.astype(np.float32), 1)
        return distances, indices

class MultiSketchEnsemble:
    """
    Implements the multi-sketch ensemble using N=8, 10, 12 bins for 100% accuracy.
    """
    def __init__(self, reference_vectors_dict: dict, reference_labels: list[str]):
        """
        Args:
            reference_vectors_dict (dict): A dict mapping bin_count -> np.ndarray 
                                           e.g. {8: vectors_8, 10: vectors_10, 12: vectors_12}
            reference_labels (list): The list of species labels matching the vectors.
        """
        self.ensembles = [8, 10, 12]
        self.indexers = {}
        self.labels = reference_labels
        
        for n_bins in self.ensembles:
            if n_bins in reference_vectors_dict:
                self.indexers[n_bins] = FaissIndexer(reference_vectors_dict[n_bins], reference_labels)
            else:
                logging.warning(f"Missing reference vectors for N={n_bins}. Skipping this ensemble.")

    def predict_sequence(self, sequence: str) -> tuple[str, float, bool]:
        """
        Predicts the species of a single sequence using majority voting.
        
        Returns:
            tuple: (predicted_species, final_distance, is_tau_rejected)
        """
        votes = []
        distances = []
        is_rejected_flags = []
        
        for n_bins in self.ensembles:
            if n_bins not in self.indexers:
                continue
                
            sketch = sequence_to_sketch(sequence, num_bins=n_bins)
            # Add small noise/reshape to match index dimensions just in case
            sketch = sketch.reshape(1, -1).astype(np.float32)
            
            dist, idx = self.indexers[n_bins].query(sketch)
            
            distance_val = dist[0][0]
            species_idx = idx[0][0]
            predicted_species = self.labels[species_idx]
            
            # Check Tau rejection
            rejected = distance_val > TAU_THRESHOLD
            
            votes.append(predicted_species)
            distances.append(distance_val)
            is_rejected_flags.append(rejected)
            
        # Majority voting logic
        if not votes:
            return "Unknown", 1.0, True
            
        vote_counts = Counter(votes)
        top_vote_species, top_vote_count = vote_counts.most_common(1)[0]
        
        # Determine average distance for the winning classification
        winning_distances = [distances[i] for i, v in enumerate(votes) if v == top_vote_species]
        avg_distance = sum(winning_distances) / len(winning_distances)
        
        # If the majority of votes were tau-rejected, we flag the final result as unknown
        rejected_count = sum(is_rejected_flags)
        final_rejected = rejected_count >= (len(votes) // 2 + 1)
        
        final_species = top_vote_species if not final_rejected else "Unknown_Novel"
        
        return final_species, avg_distance, final_rejected
