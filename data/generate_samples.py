"""
generate_samples.py

A quick helper script to generate default test FASTA samples for the eDNA Analyzer CLI.
"""

import os
import sys

# Add parent directory to path so we can import from data
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from data.simulate_input import create_synthetic_fasta

def main():
    print("Generating sample inputs for eDNA-Analyzer...")
    
    os.makedirs("data", exist_ok=True)
    
    file_a = "data/sample_A.fasta"
    file_b = "data/sample_B.fasta"
    
    print(f"Creating Primary Station File: {file_a} (Diverse, some HAB risk)")
    create_synthetic_fasta(file_a, num_reads=5000, known_ratio=0.85)
    
    print(f"Creating Secondary Station File: {file_b} (Stressed, less diverse)")
    create_synthetic_fasta(file_b, num_reads=3000, known_ratio=0.95)
    
    print("\nSample generation complete!")
    print(f"You can now run: python main.py --station_a {file_a} --station_b {file_b}")

if __name__ == "__main__":
    main()
