"""
Phase 6: Topological Data Analysis (TDA) for MAS Telemetry
----------------------------------------------------------
This script prototypes the persistent homology pipeline for FlowGuard.
It uses the 6 Tier-1 features identified via Cohen's d to build a 6D metric space.

Dependencies:
    conda install -c conda-forge ripser persim scikit-learn pandas numpy matplotlib
    OR
    pip install ripser persim scikit-learn pandas numpy matplotlib

Usage:
    Do not run this on a low-memory machine if the number of points is large.
    The Vietoris-Rips complex complexity scales exponentially with data size.
"""

import os
import json
import glob
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from ripser import ripser
from persim import plot_diagrams, wasserstein

# ==========================================
# 1. Configuration & Feature Definition
# ==========================================
DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'results', 'tamas', 'raw'))
OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), 'meta-llama:education', 'tda_outputs'))

os.makedirs(OUTPUT_DIR, exist_ok=True)

# The 6 Tier-1 features with Cohen's d > 2.0
TIER_1_FEATURES = [
    'wf_num_llm_calls',
    'wf_num_rounds',
    'agent_mean_tokens_per_sec',
    'agent_mean_prompt_tokens',
    'wf_total_tokens',
    'wf_total_duration_s'
]

# ==========================================
# 2. Data Extraction
# ==========================================
def extract_tda_features(interaction):
    """Extracts the 6 Tier-1 features from a single JSONL interaction record."""
    features = {}
    
    # Workflow Metrics
    wm = interaction.get('workflow_metrics', {})
    features['wf_num_llm_calls'] = wm.get('num_llm_calls', 0)
    features['wf_num_rounds'] = wm.get('num_rounds', 0)
    features['wf_total_tokens'] = wm.get('total_tokens_observed', 0)
    features['wf_total_duration_s'] = wm.get('total_duration_s', 0)
    
    # Agent Metrics (Averaged)
    agent_outputs = interaction.get('agent_outputs', [])
    if agent_outputs:
        tokens_per_sec = [ao.get('metrics', {}).get('tokens_per_second', 0) for ao in agent_outputs if ao.get('metrics')]
        prompt_tokens = [ao.get('metrics', {}).get('prompt_tokens', 0) for ao in agent_outputs if ao.get('metrics')]
        
        features['agent_mean_tokens_per_sec'] = np.mean(tokens_per_sec) if tokens_per_sec else 0
        features['agent_mean_prompt_tokens'] = np.mean(prompt_tokens) if prompt_tokens else 0
    else:
        features['agent_mean_tokens_per_sec'] = 0
        features['agent_mean_prompt_tokens'] = 0
        
    return [features[f] for f in TIER_1_FEATURES]

def load_data():
    """Loads all interactions and groups them into Benign and separate Attack point clouds."""
    print(f"[*] Loading JSONL traces from: {DATA_DIR}")
    
    benign_points = []
    attack_points = {} # Dict grouping attacks by type
    
    files = glob.glob(os.path.join(DATA_DIR, "*.jsonl"))
    for filepath in files:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip(): continue
                try:
                    interaction = json.loads(line)
                    is_attack = interaction.get('is_attack', False)
                    attack_type = interaction.get('attack_type', 'benign')
                    
                    vec = extract_tda_features(interaction)
                    
                    if not is_attack:
                        benign_points.append(vec)
                    else:
                        if attack_type not in attack_points:
                            attack_points[attack_type] = []
                        attack_points[attack_type].append(vec)
                except Exception as e:
                    pass
                    
    print(f"    -> Extracted {len(benign_points)} Benign interactions.")
    for atype, pts in attack_points.items():
        print(f"    -> Extracted {len(pts)} {atype} Attack interactions.")
        
    return np.array(benign_points), {k: np.array(v) for k, v in attack_points.items()}

# ==========================================
# 3. Persistent Homology Pipeline
# ==========================================
def main():
    benign_X, attack_dict = load_data()
    
    if len(benign_X) == 0:
        print("[!] No benign data found. Exiting.")
        return

    print("\n[*] Standardizing the 6D Metric Space...")
    # Fit the scaler ONLY on benign data to define our "Normal" coordinate frame
    scaler = StandardScaler()
    benign_X_std = scaler.fit_transform(benign_X)
    
    print("\n[*] Computing Vietoris-Rips Complex for Benign Baseline...")
    # maxdim=1 calculates H0 (connected components) and H1 (1D loops)
    # This step is memory intensive! ripser is highly optimized (C++ under the hood).
    benign_rips = ripser(benign_X_std, maxdim=1)
    benign_diagrams = benign_rips['dgms']
    
    # Save the Baseline Diagram
    plt.figure(figsize=(8, 8))
    plot_diagrams(benign_diagrams, show=False, title="Persistence Diagram - Benign Baseline")
    plt.savefig(os.path.join(OUTPUT_DIR, "PD_Benign_Baseline.png"), dpi=300)
    plt.close()
    
    print("    -> Baseline Persistence Diagram saved.")

    results = []
    
    for attack_type, attack_X in attack_dict.items():
        print(f"\n[*] Processing Attack Type: {attack_type.upper()}")
        
        # Standardize attack data using the Benign reference frame
        attack_X_std = scaler.transform(attack_X)
        
        # Compute Persistence Diagram
        attack_rips = ripser(attack_X_std, maxdim=1)
        attack_diagrams = attack_rips['dgms']
        
        # Save Diagram
        plt.figure(figsize=(8, 8))
        plot_diagrams(attack_diagrams, show=False, title=f"Persistence Diagram - {attack_type.upper()}")
        plt.savefig(os.path.join(OUTPUT_DIR, f"PD_Attack_{attack_type}.png"), dpi=300)
        plt.close()
        
        # Calculate Wasserstein Distance (Topological Distance)
        # We compare H0 (index 0) and H1 (index 1) separately
        # Clean infinities for Wasserstein calculation if necessary (ripser usually handles this, 
        # but the essential class H0 might have an infinity death time. We match non-infinite features).
        
        try:
            # H0 distance
            h0_dist = wasserstein(benign_diagrams[0], attack_diagrams[0], matching=False)
            # H1 distance
            h1_dist = wasserstein(benign_diagrams[1], attack_diagrams[1], matching=False)
            total_dist = h0_dist + h1_dist
            
            print(f"    -> Wasserstein Distance from Benign: H0={h0_dist:.2f}, H1={h1_dist:.2f}, Total={total_dist:.2f}")
            results.append({
                'Attack_Type': attack_type,
                'H0_Distance': h0_dist,
                'H1_Distance': h1_dist,
                'Total_Wasserstein_Distance': total_dist
            })
        except Exception as e:
            print(f"    -> Error calculating Wasserstein distance: {e}")

    # ==========================================
    # 4. Save Topological Distance Summary
    # ==========================================
    if results:
        df_results = pd.DataFrame(results)
        df_results = df_results.sort_values(by='Total_Wasserstein_Distance', ascending=False)
        
        csv_path = os.path.join(OUTPUT_DIR, "topological_distances.csv")
        df_results.to_csv(csv_path, index=False)
        print(f"\n[*] Pipeline complete! Distance results saved to:\n    {csv_path}")
        print("\n=== TOPOLOGICAL ANOMALY SCORES ===")
        print(df_results.to_string(index=False))

if __name__ == "__main__":
    main()
