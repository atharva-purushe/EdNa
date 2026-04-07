"""
main.py

eDNA-Analyzer Main Pipeline Script
Runner script that simulates data, runs DNA-Sketch, HDBSCAN, Diversity metrics,
and generates the final HTML dashboard output.
"""

import os
import json
import logging
import argparse
from collections import Counter
import numpy as np

# Data Simulation
from data.reference_db import generate_reference_db
from data.simulate_input import create_synthetic_fasta

# Core Pipeline
from pipeline.dna_sketch import MultiSketchEnsemble, TAU_THRESHOLD, sequence_to_sketch
from pipeline.hdbscan_cluster import cluster_novel_sequences
from pipeline.diversity import shannon_diversity, simpson_index, bray_curtis_dissimilarity, compute_novelty_index

# Use Cases
from use_cases.hab_warning import analyze_hab_risk
from use_cases.bioprospecting import analyze_bioprospecting_potential
from use_cases.fisheries import analyze_fisheries_health
from use_cases.reef_health import calculate_reef_health_score
from use_cases.mpa_monitor import analyze_mpa_effectiveness

# Report
from report.dashboard import generate_dashboard

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def parse_fasta(filepath: str) -> list[str]:
    """Helper to read sequences from a FASTA file."""
    reads = []
    with open(filepath, 'r') as f:
        seq = ""
        for line in f:
            line = line.strip()
            if line.startswith(">"):
                if seq:
                    reads.append(seq)
                    seq = ""
            else:
                seq += line
        if seq:
            reads.append(seq)
    return reads

def process_station(fasta_file: str, indexer: MultiSketchEnsemble) -> dict:
    """Processes a single station's FASTA through the core pipeline."""
    logging.info(f"Processing FASTA: {fasta_file}")
    reads = parse_fasta(fasta_file)
    total_reads = len(reads)
    
    abundance_dict = Counter()
    rejected_vectors = []
    
    # 1. Base Classifications
    logging.info(f"Running DNA-Sketch Multi-Ensemble on {total_reads} reads...")
    for idx, seq in enumerate(reads):
        if idx > 0 and idx % 500 == 0:
            logging.info(f"  ...processed {idx}/{total_reads} reads")
            
        species, dist, rejected = indexer.predict_sequence(seq)
        if rejected:
            # Re-compute N=10 sketch specifically for HDBSCAN clustering later
            sketch_160 = sequence_to_sketch(seq, num_bins=10)
            rejected_vectors.append(sketch_160)
        else:
            abundance_dict[species] += 1
            
    # 2. HDBSCAN Novelty Clustering
    hdbscan_results = None
    if rejected_vectors:
        rejected_array = np.array(rejected_vectors)
        # Pass the N=10 indexer for finding nearest relatives of clusters
        base_indexer = indexer.indexers.get(10)
        if base_indexer:
            hdbscan_results = cluster_novel_sequences(rejected_array, base_indexer)
            
    noise_reads = 0
    if hdbscan_results:
        noise_reads = list(hdbscan_results["labels"]).count(-1)
            
    # 3. Diversity Metrics
    shannon_idx = shannon_diversity(abundance_dict)
    simpson_idx = simpson_index(abundance_dict)
    novelty_idx = compute_novelty_index(total_reads, len(rejected_vectors), noise_reads)
    
    return {
        "total_reads": total_reads,
        "abundance_dict": dict(abundance_dict),
        "rejected_count": len(rejected_vectors),
        "hdbscan_results": hdbscan_results,
        "diversity": {
            "shannon": shannon_idx,
            "simpson": simpson_idx,
            "novelty_index": novelty_idx
        }
    }


def main():
    parser = argparse.ArgumentParser(description="eDNA-Analyzer Pipeline CLI")
    parser.add_argument("--station_a", type=str, required=True, help="Path to primary FASTA sample (e.g., inside MPA)")
    parser.add_argument("--station_b", type=str, required=False, help="Optional path to secondary FASTA sample (e.g., outside MPA)")
    parser.add_argument("--output", type=str, default="outputs", help="Directory to save the final dashboard and summary")
    args = parser.parse_args()

    os.makedirs(args.output, exist_ok=True)
    
    logging.info("=== Starting eDNA-Analyzer Pipeline ===")
    
    # 1. Setup Mock Reference Database
    logging.info("Generating Mock Reference Database...")
    ref_vectors, labels = generate_reference_db()
    
    vector_dict = {
        8: generate_reference_db(num_features=16*8)[0],
        10: ref_vectors, 
        12: generate_reference_db(num_features=16*12)[0]
    }
    
    sketch_ensemble = MultiSketchEnsemble(vector_dict, labels)
    
    # 2. Process Station A (Primary Station for Dashboard)
    if not os.path.exists(args.station_a):
        logging.error(f"Input file not found: {args.station_a}. Please create samples using data/generate_samples.py if you haven't.")
        return
        
    station_A_results = process_station(args.station_a, sketch_ensemble)
    
    station_B_results = None
    if args.station_b:
        if not os.path.exists(args.station_b):
            logging.error(f"Input file not found: {args.station_b}.")
            return
        station_B_results = process_station(args.station_b, sketch_ensemble)
    
    # 3. Compute Use Cases (using Station A as primary, but applying MPA diff against B)
    abundA = station_A_results["abundance_dict"]
    shannonA = station_A_results["diversity"]["shannon"]

    
    hab_results = analyze_hab_risk(abundA)
    fish_results = analyze_fisheries_health(abundA)
    reef_results = calculate_reef_health_score(abundA, shannonA)
    
    # Bioprospecting
    bp_input = {"novelty_index": station_A_results["diversity"]["novelty_index"], 
                "hdbscan_results": station_A_results["hdbscan_results"]}
    bp_results = analyze_bioprospecting_potential(bp_input)
    
    # MPA Monitor (Station A vs B)
    mpa_results = None
    if station_B_results:
        abundB = station_B_results["abundance_dict"]
        shannonB = station_B_results["diversity"]["shannon"]
        mpa_results = analyze_mpa_effectiveness(abundA, abundB, shannonA, shannonB)
    
    
    # 5. Assemble Payload and Output JSON/HTML
    logging.info("Generating final reports...")
    
    novel_clusters_count = 0
    if station_A_results["hdbscan_results"]:
        novel_clusters_count = station_A_results["hdbscan_results"]["n_clusters"]

    final_payload = {
        "station": "Station A",
        "total_reads": station_A_results["total_reads"],
        "known_species_count": len(abundA),
        "novel_clusters_count": novel_clusters_count,
        "species_abundance": abundA,
        "diversity": station_A_results["diversity"],
        "hab_warning": hab_results,
        "fisheries": fish_results,
        "reef_health": reef_results,
        "bioprospecting": bp_results,
        "mpa_monitor": mpa_results
    }
    
    # Export JSON
    summary_out = os.path.join(args.output, "summary.json")
    with open(summary_out, "w") as f:
        json.dump(final_payload, f, indent=4)
        
    # Generate Dashboard
    dash_out = os.path.join(args.output, "dashboard.html")
    generate_dashboard(final_payload, dash_out)
    
    logging.info("Pipeline Complete!")
    logging.info(f"Dashboard saved to: {os.path.abspath(dash_out)}")

if __name__ == "__main__":
    main()
