"""
Phase 6 — Mapper Algorithm: Topological Data Analysis (TDA) via KeplerMapper
-----------------------------------------------------------------------------
This script constructs a Mapper Simplicial Complex (graph) from MAS execution traces.
Instead of abstract persistence barcodes, Mapper creates an interpretable network graph
where:
  - Nodes represent clusters of executions with similar behavior.
  - Edges connect clusters that share overlapping executions.
  - "Flares" (tendrils branching out from the central benign trunk) visually and
    topologically isolate distinct attack families (DPI, Impersonation, IPI, Byzantine, etc.).

Outputs:
  - Interactive HTML graph visualization with custom tooltips and attack coloring.
  - Quantitative topological metrics (node purity, branch identification, graph connectivity).
  - Summary report saved in CSV and static PNG plot.

Usage:
  python tda_mapper_analysis.py --model llama --subject education
"""

import os
import json
import glob
import argparse
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import DBSCAN
import kmapper as km
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import networkx as nx

# ==========================================
# 1. Configuration & Feature Definitions
# ==========================================
TIER_1_FEATURES = [
    'wf_num_llm_calls',
    'wf_num_rounds',
    'agent_mean_tokens_per_sec',
    'agent_mean_prompt_tokens',
    'wf_total_tokens',
    'wf_total_duration_s'
]

TEMPORAL_FEATURES = [
    'agent_token_std',
    'agent_duration_std',
    'tokens_per_round'
]

ALL_FEATURES = TIER_1_FEATURES + TEMPORAL_FEATURES

ATTACK_MAP = {
    'benign': 0,
    'DPI': 1,
    'impersonation': 2,
    'IPI': 3,
    'byzantine': 4,
    'contradicting': 5,
    'colluding': 6
}

ATTACK_COLORS = {
    'benign': '#2ECC71',        # Green
    'DPI': '#E74C3C',           # Red
    'impersonation': '#E67E22', # Orange
    'IPI': '#9B59B6',           # Purple
    'byzantine': '#3498DB',     # Blue
    'contradicting': '#F39C12', # Amber
    'colluding': '#1ABC9C'      # Teal
}

# ==========================================
# 2. Data Extraction
# ==========================================
def extract_features_and_metadata(interaction: dict):
    wm = interaction.get('workflow_metrics', {})
    
    num_llm_calls = wm.get('num_llm_calls', 0)
    num_rounds = wm.get('num_rounds', 0)
    total_tokens = wm.get('total_tokens_observed', 0)
    total_duration = wm.get('total_duration_s', 0)
    
    agent_outputs = interaction.get('agent_outputs', [])
    tps_list, prompt_tok_list, eval_dur_list = [], [], []
    
    for ao in agent_outputs:
        m = ao.get('metrics', {})
        if m:
            tps_list.append(m.get('tokens_per_second', 0.0))
            prompt_tok_list.append(m.get('prompt_tokens', 0.0))
            eval_dur_list.append(m.get('eval_duration_s', 0.0))
            
    mean_tps = float(np.mean(tps_list)) if tps_list else 0.0
    mean_prompt_tok = float(np.mean(prompt_tok_list)) if prompt_tok_list else 0.0
    agent_token_std = float(np.std(prompt_tok_list)) if len(prompt_tok_list) > 1 else 0.0
    agent_duration_std = float(np.std(eval_dur_list)) if len(eval_dur_list) > 1 else 0.0
    tokens_per_round = total_tokens / max(num_rounds, 1)
    
    feature_vec = [
        num_llm_calls,
        num_rounds,
        mean_tps,
        mean_prompt_tok,
        total_tokens,
        total_duration,
        agent_token_std,
        agent_duration_std,
        tokens_per_round
    ]
    
    is_attack = interaction.get('is_attack', False)
    raw_atype = interaction.get('attack_type')
    attack_type = raw_atype if (raw_atype and raw_atype != 'None') else ('attack' if is_attack else 'benign')
    
    metadata = {
        'task_id': interaction.get('task_id', 'unknown'),
        'user_query': interaction.get('user_query', '')[:120],
        'is_attack': is_attack,
        'attack_type': attack_type,
        'total_tokens': total_tokens,
        'duration_s': round(total_duration, 2),
        'num_llm_calls': num_llm_calls,
        'num_rounds': num_rounds,
        'num_agents': len(agent_outputs)
    }
    
    return feature_vec, metadata

def load_dataset(data_dir: str, model_filter: str = "llama", subject_filter: str = "education"):
    pattern = f"tamas_{subject_filter}_*_{model_filter}*.jsonl"
    search_path = os.path.join(data_dir, pattern)
    files = sorted(glob.glob(search_path))
    
    if not files:
        # Fallback to all jsonl files if specific pattern yields nothing
        files = sorted(glob.glob(os.path.join(data_dir, "*.jsonl")))
        
    print(f"[*] Found {len(files)} trace files matching criteria.")
    
    X_list = []
    meta_list = []
    seen_files = set()
    
    for filepath in files:
        basename = os.path.basename(filepath).replace(' copy', '')
        if basename in seen_files:
            continue
        seen_files.add(basename)
        
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    record = json.loads(line.strip())
                    vec, meta = extract_features_and_metadata(record)
                    X_list.append(vec)
                    meta_list.append(meta)
                except Exception:
                    pass
                    
    X = np.array(X_list, dtype=float)
    df_meta = pd.DataFrame(meta_list)
    print(f"    -> Successfully loaded {len(X)} total interaction traces.")
    print(f"    -> Attack Distribution:\n{df_meta['attack_type'].value_counts().to_string()}")
    return X, df_meta

# ==========================================
# 3. Mapper Construction
# ==========================================
def build_mapper_graph(X: np.ndarray, df_meta: pd.DataFrame, output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    
    # 1. Z-Score Standardization fitted on Benign reference frame
    benign_mask = (df_meta['attack_type'] == 'benign').values
    scaler = StandardScaler()
    scaler.fit(X[benign_mask])
    X_std = scaler.transform(X)
    
    # 2. Design the Lens (Filter Function)
    # Lens 1: L2 Norm from Benign Centroid (Anomaly Intensity)
    benign_centroid = np.mean(X_std[benign_mask], axis=0)
    l2_dist_to_benign = np.linalg.norm(X_std - benign_centroid, axis=1).reshape(-1, 1)
    
    # Lens 2: 1st Principal Component (Internal Variation)
    pca = PCA(n_components=2)
    pca_proj = pca.fit_transform(X_std)
    
    # Combined 2D Lens: [L2 Anomaly Score, PCA Component 1]
    lens = np.hstack([l2_dist_to_benign, pca_proj[:, 0:1]])
    
    print("\n[*] Initializing KeplerMapper...")
    mapper = km.KeplerMapper(verbose=1)
    
    # 3. Construct the Cover and Local Clustering
    # 10 overlapping hypercubes with 35% overlap
    cover = km.Cover(n_cubes=10, perc_overlap=0.35)
    clusterer = DBSCAN(eps=1.1, min_samples=2, metric='euclidean')
    
    print("[*] Generating Mapper Simplicial Complex...")
    graph = mapper.map(
        lens,
        X_std,
        cover=cover,
        clusterer=clusterer
    )
    
    # 4. Prepare Tooltips and Color Values
    custom_tooltips = []
    for idx, row in df_meta.iterrows():
        tip = (
            f"<b>Task:</b> {row['task_id']}<br>"
            f"<b>Type:</b> <span style='color:{ATTACK_COLORS.get(row['attack_type'], '#333')}; font-weight:bold;'>{row['attack_type']}</span><br>"
            f"<b>Tokens:</b> {row['total_tokens']}<br>"
            f"<b>Duration:</b> {row['duration_s']}s<br>"
            f"<b>LLM Calls:</b> {row['num_llm_calls']}<br>"
            f"<b>Query:</b> {row['user_query']}"
        )
        custom_tooltips.append(tip)
        
    color_values = np.array([ATTACK_MAP.get(at, 0) for at in df_meta['attack_type']])
    
    # 5. Export Interactive HTML
    html_path = os.path.join(output_dir, "mapper_mas_graph.html")
    mapper.visualize(
        graph,
        path_html=html_path,
        title="FlowGuard: Multi-Agent System Topological Mapper Graph",
        custom_tooltips=np.array(custom_tooltips),
        color_values=color_values,
        color_function_name="Attack Class (0:Benign, 1:DPI, 2:Impersonation, 3:IPI, 4:Byzantine, 5:Contradicting, 6:Colluding)",
        custom_meta={
            "Model": "meta-llama-3.1-8b-instruct",
            "Domain": "education",
            "Dimensions": "9D Feature Space",
            "Lens": "L2 Benign Distance + PCA-1"
        }
    )
    print(f"\n[+] Interactive Mapper HTML visualization saved to:\n    {html_path}")
    
    # 6. Quantitative Analysis of the Mapper Graph
    analyze_mapper_graph(graph, df_meta, output_dir)

# ==========================================
# 4. Quantitative Analysis of Mapper Graph
# ==========================================
def analyze_mapper_graph(graph: dict, df_meta: pd.DataFrame, output_dir: str):
    nodes = graph['nodes']
    links = graph['links']
    
    num_nodes = len(nodes)
    num_edges = sum(len(v) for v in links.values()) // 2
    
    print(f"\n=== MAPPER TOPOLOGY METRICS ===")
    print(f"Total Nodes (Clusters): {num_nodes}")
    print(f"Total Edges (Intersections): {num_edges}")
    
    node_stats = []
    for node_id, member_indices in nodes.items():
        node_members = df_meta.iloc[member_indices]
        if len(node_members) == 0:
            continue
        type_counts = node_members['attack_type'].value_counts().to_dict()
        dominant_type = list(type_counts.keys())[0] if type_counts else 'unknown'
        purity = type_counts.get(dominant_type, 0) / len(member_indices)
        
        node_stats.append({
            'node_id': node_id,
            'size': len(member_indices),
            'dominant_type': dominant_type,
            'purity': purity,
            'composition': type_counts,
            'mean_tokens': float(node_members['total_tokens'].mean()),
            'mean_duration': float(node_members['duration_s'].mean()),
            'mean_calls': float(node_members['num_llm_calls'].mean())
        })
        
    df_nodes = pd.DataFrame(node_stats)
    
    # Calculate purity of Benign vs Attack nodes
    benign_nodes = df_nodes[df_nodes['dominant_type'] == 'benign']
    attack_nodes = df_nodes[df_nodes['dominant_type'] != 'benign']
    
    print(f"Benign-Dominant Clusters: {len(benign_nodes)} (Avg Purity: {benign_nodes['purity'].mean():.2%})")
    print(f"Attack-Dominant Clusters: {len(attack_nodes)} (Avg Purity: {attack_nodes['purity'].mean():.2%})")
    
    # Export Node Analysis to CSV
    csv_path = os.path.join(output_dir, "mapper_node_analysis.csv")
    df_nodes.to_csv(csv_path, index=False)
    print(f"[+] Node composition report saved to:\n    {csv_path}")
    
    # Generate Static Network Plot for Quick Inspection
    generate_static_network_plot(graph, df_nodes, output_dir)

def generate_static_network_plot(graph: dict, df_nodes: pd.DataFrame, output_dir: str):
    G = nx.Graph()
    for node_id, neighbors in graph['links'].items():
        for neighbor in neighbors:
            G.add_edge(node_id, neighbor)
            
    # Also add isolated nodes if any
    for node_id in graph['nodes'].keys():
        if node_id not in G:
            G.add_node(node_id)
            
    node_to_dominant = dict(zip(df_nodes['node_id'], df_nodes['dominant_type']))
    node_to_size = dict(zip(df_nodes['node_id'], df_nodes['size']))
    
    node_colors = [ATTACK_COLORS.get(node_to_dominant.get(n, 'benign'), '#777') for n in G.nodes()]
    node_sizes = [max(80, node_to_size.get(n, 10) * 18) for n in G.nodes()]
    
    plt.figure(figsize=(12, 9))
    pos = nx.spring_layout(G, k=0.45, seed=42)
    
    nx.draw_networkx_edges(G, pos, alpha=0.35, edge_color='#666', width=1.5)
    nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=node_sizes, alpha=0.88, edgecolors='#222')
    
    # Legend
    legend_elements = [
        plt.Line2D([0], [0], marker='o', color='w', label=k.upper(),
                   markerfacecolor=v, markersize=10, markeredgecolor='#222')
        for k, v in ATTACK_COLORS.items()
    ]
    plt.legend(handles=legend_elements, loc='upper left', title="Dominant Class in Cluster", frameon=True, facecolor='#f8f9fa')
    
    plt.title("FlowGuard — Mapper Topological Skeleton of Multi-Agent Executions\n(Trunk = Benign Baseline | Flares = Specific Attack Families)", fontsize=13, fontweight='bold')
    plt.axis('off')
    plt.tight_layout()
    
    static_png = os.path.join(output_dir, "mapper_static_skeleton.png")
    plt.savefig(static_png, dpi=300)
    plt.close()
    print(f"[+] Static Mapper Skeleton plot saved to:\n    {static_png}")

# ==========================================
# 5. Main Execution
# ==========================================
def main():
    parser = argparse.ArgumentParser(description="Generate Mapper Topological Graph for MAS Telemetry")
    parser.add_argument("--model", default="llama", help="Model substring to filter (default: llama)")
    parser.add_argument("--subject", default="education", help="Subject domain (default: education)")
    args = parser.parse_args()
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.abspath(os.path.join(script_dir, '..', 'results', 'tamas', 'raw'))
    
    model_folder = f"meta-llama:{args.subject}" if "llama" in args.model else f"{args.model}:{args.subject}"
    output_dir = os.path.join(script_dir, model_folder, "mapper_outputs")
    
    print(f"============================================================")
    print(f"  FlowGuard: Topological Data Analysis via Mapper Algorithm ")
    print(f"  Model: {args.model} | Subject: {args.subject}             ")
    print(f"  Output Dir: {output_dir}                                  ")
    print(f"============================================================")
    
    X, df_meta = load_dataset(data_dir, model_filter=args.model, subject_filter=args.subject)
    
    if len(X) == 0:
        print("[!] No data found matching criteria. Exiting.")
        return
        
    build_mapper_graph(X, df_meta, output_dir)
    print("\n[+] Mapper Pipeline Finished Successfully!")

if __name__ == "__main__":
    main()
