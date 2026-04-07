"""
hdbscan_cluster.py

Novel Species Detection module using HDBSCAN.
Takes τ-rejected (novel) sequences, clusters their 160-dim vectors, 
identifies dense clusters as coherent unknown organisms, 
and assigns nearest-relative taxon labels.

Constants:
MIN_CLUSTER_SIZE = 5 (Minimum reads to form a valid novel cluster)
"""

import numpy as np
import hdbscan
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

MIN_CLUSTER_SIZE = 5

def cluster_novel_sequences(rejected_vectors: np.ndarray, 
                            faiss_indexer) -> dict:
    """
    Applies HDBSCAN to the 160-dim vectors of tau-rejected reads.
    
    Args:
        rejected_vectors (np.ndarray): Shape (n_rejected, 160)
        faiss_indexer: Evaluated FaissIndexer from dna_sketch to find nearest relatives
        
    Returns:
        dict: Summary containing:
            - n_clusters: Number of valid novel clusters found (excluding noise)
            - labels: HDBSCAN cluster labels for each vector (-1 is noise)
            - cluster_summaries: Dict computing mean vector and nearest relative for each cluster
    """
    if len(rejected_vectors) < MIN_CLUSTER_SIZE:
        logging.warning("Not enough rejected vectors to run HDBSCAN clustering.")
        return {
            "n_clusters": 0,
            "labels": np.full(len(rejected_vectors), -1),
            "cluster_summaries": {}
        }
    
    logging.info(f"Running HDBSCAN on {len(rejected_vectors)} novel vectors...")
    
    # Run clustering
    # Using 'euclidean' since L2 distance on normalized vectors = Cosine similarity space
    clusterer = hdbscan.HDBSCAN(min_cluster_size=MIN_CLUSTER_SIZE, 
                                metric='euclidean',
                                core_dist_n_jobs=-1)
    
    cluster_labels = clusterer.fit_predict(rejected_vectors.astype(np.float64))
    
    # 0 or above are valid clusters. -1 is noise.
    unique_clusters = set(cluster_labels)
    if -1 in unique_clusters:
        unique_clusters.remove(-1)
        
    n_clusters = len(unique_clusters)
    logging.info(f"HDBSCAN found {n_clusters} dense novel clusters and {list(cluster_labels).count(-1)} noise points.")
    
    cluster_summaries = {}
    
    # For each dense cluster, compute centroid and query FAISS for nearest relative
    for cluster_id in unique_clusters:
        # Get all vectors belonging to this cluster
        indices = np.where(cluster_labels == cluster_id)[0]
        cluster_points = rejected_vectors[indices]
        
        # Compute centroid
        centroid = np.mean(cluster_points, axis=0)
        # Re-normalize centroid just in case
        norm = np.linalg.norm(centroid)
        if norm > 0:
            centroid = centroid / norm
            
        # Query FAISS to find the closest *known* reference species
        dist, idx = faiss_indexer.query(centroid.reshape(1, -1))
        nearest_relative = faiss_indexer.labels[idx[0][0]]
        nearest_distance = dist[0][0]
        
        cluster_summaries[f"Novel_Cluster_{cluster_id}"] = {
            "size": len(indices),
            "nearest_relative": nearest_relative,
            "nearest_distance": float(nearest_distance),
            "centroid": centroid
        }
        
    return {
        "n_clusters": n_clusters,
        "labels": cluster_labels,
        "cluster_summaries": cluster_summaries
    }
