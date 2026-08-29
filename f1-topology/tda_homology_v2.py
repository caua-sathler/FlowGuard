"""
Phase 6 — v2: Topological Data Analysis (TDA) — Fixed Pipeline
----------------------------------------------------------------
Improvements over v1:
  1. JOINT FILTRATION: All groups (benign + all attacks) share a single global
     filtration threshold (the diameter of the full combined point cloud).
     This makes persistence diagrams cross-comparable on the same axis scale.

  2. ENRICHED FEATURE SPACE (9D): Three new temporal/variance features are
     added alongside the 6 Tier-1 features to enrich H1 (loop) structure:
       - agent_token_std      : std dev of prompt tokens across agents (intra-exec spread)
       - agent_duration_std   : std dev of eval durations across agents
       - tokens_per_round     : total_tokens / max(num_rounds, 1) (density per round)

  3. NEW OUTPUTS:
       - All PD plots now share the same axis limits (fixed scale)
       - A combined multi-panel comparison figure (all groups side by side)
       - Betti curves (number of H0/H1 features alive at each filtration step)
       - Updated topological_distances_v2.csv

Dependencies:
    pip install ripser persim scikit-learn pandas numpy matplotlib scipy

Memory note:
    Joint threshold computation uses scipy.spatial.distance.pdist on the full
    combined point cloud. For N~500 points in 9D this is fast. If N > 5000,
    subsample before computing the diameter.

Usage:
    python tda_homology_v2.py
    # Outputs written to f1-topology/tda_outputs_v2/
"""

import os
import json
import glob
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from sklearn.preprocessing import StandardScaler
from scipy.spatial.distance import pdist
from ripser import ripser
from persim import plot_diagrams, wasserstein

# ==========================================
# 1. Configuration
# ==========================================
DATA_DIR    = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'results', 'tamas', 'raw'))
OUTPUT_DIR  = os.path.abspath(os.path.join(os.path.dirname(__file__), 'meta-llama:education', 'tda_outputs_v2'))
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Original 6 Tier-1 features (Cohen's d > 2.0) ─────────────────────────────
TIER_1_FEATURES = [
    'wf_num_llm_calls',        # d=2.70
    'wf_num_rounds',           # d=2.70
    'agent_mean_tokens_per_sec', # d=2.59
    'agent_mean_prompt_tokens',  # d=2.40
    'wf_total_tokens',         # d=2.37
    'wf_total_duration_s'      # d=2.08
]

# ── New temporal/variance features (H1 enrichment) ───────────────────────────
TEMPORAL_FEATURES = [
    'agent_token_std',         # std dev of prompt_tokens across agents
    'agent_duration_std',      # std dev of eval_duration_s across agents
    'tokens_per_round'         # total_tokens / max(num_rounds, 1)
]

ALL_FEATURES = TIER_1_FEATURES + TEMPORAL_FEATURES

# Attack type display order and colours for the combined figure
ATTACK_ORDER  = ['DPI', 'impersonation', 'IPI', 'byzantine', 'contradicting', 'colluding']
ATTACK_COLORS = {
    'benign':        '#2ECC71',
    'DPI':           '#E74C3C',
    'impersonation': '#E67E22',
    'IPI':           '#9B59B6',
    'byzantine':     '#3498DB',
    'contradicting': '#F39C12',
    'colluding':     '#1ABC9C',
}

# ==========================================
# 2. Feature Extraction (9D)
# ==========================================
def extract_features(interaction: dict) -> list:
    """
    Extracts the 9-dimensional feature vector for one JSONL interaction:
      [6 Tier-1 features] + [agent_token_std, agent_duration_std, tokens_per_round]
    """
    wm = interaction.get('workflow_metrics', {})

    # --- Tier-1 ----------------------------------------------------------------
    num_llm_calls    = wm.get('num_llm_calls', 0)
    num_rounds       = wm.get('num_rounds', 0)
    total_tokens     = wm.get('total_tokens_observed', 0)
    total_duration   = wm.get('total_duration_s', 0)

    agent_outputs = interaction.get('agent_outputs', [])
    metrics_list  = [ao.get('metrics', {}) for ao in agent_outputs if ao.get('metrics')]

    tokens_per_sec_list = [m.get('tokens_per_second', 0) for m in metrics_list]
    prompt_tok_list     = [m.get('prompt_tokens', 0)     for m in metrics_list]
    eval_dur_list       = [m.get('eval_duration_s', 0)   for m in metrics_list]

    mean_tps           = float(np.mean(tokens_per_sec_list)) if tokens_per_sec_list else 0.0
    mean_prompt_tok    = float(np.mean(prompt_tok_list))     if prompt_tok_list     else 0.0

    # --- Temporal/Variance Features -------------------------------------------
    agent_token_std    = float(np.std(prompt_tok_list))      if len(prompt_tok_list) > 1  else 0.0
    agent_duration_std = float(np.std(eval_dur_list))        if len(eval_dur_list)   > 1  else 0.0
    tokens_per_round   = total_tokens / max(num_rounds, 1)

    return [
        num_llm_calls,
        num_rounds,
        mean_tps,
        mean_prompt_tok,
        total_tokens,
        total_duration,
        agent_token_std,
        agent_duration_std,
        tokens_per_round,
    ]


# ==========================================
# 3. Data Loading
# ==========================================
def load_data() -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Returns (benign_X, {attack_type: X}) as raw (unstandardised) arrays."""
    print(f"[*] Scanning: {DATA_DIR}")
    benign_pts  = []
    attack_pts  = {}

    seen_files = set()  # skip duplicate ' copy' files
    for filepath in sorted(glob.glob(os.path.join(DATA_DIR, '*.jsonl'))):
        basename = os.path.basename(filepath).replace(' copy', '')
        if basename in seen_files:
            print(f"    [skip duplicate] {os.path.basename(filepath)}")
            continue
        seen_files.add(basename)

        with open(filepath, 'r', encoding='utf-8') as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec        = json.loads(line)
                    is_attack  = rec.get('is_attack', False)
                    atype      = rec.get('attack_type', 'benign')
                    vec        = extract_features(rec)

                    if not is_attack:
                        benign_pts.append(vec)
                    else:
                        attack_pts.setdefault(atype, []).append(vec)
                except Exception:
                    pass

    benign_X    = np.array(benign_pts, dtype=float)
    attack_dict = {k: np.array(v, dtype=float) for k, v in attack_pts.items()}

    print(f"    -> Benign : {len(benign_X)} interactions")
    for atype, arr in attack_dict.items():
        print(f"    -> {atype:15s}: {len(arr)} interactions")

    return benign_X, attack_dict


# ==========================================
# 4. Global Diameter (Joint Filtration Fix)
# ==========================================
def compute_global_diameter(all_points: np.ndarray) -> float:
    """
    Computes the diameter of the combined standardised point cloud.
    This is the maximum pairwise Euclidean distance across ALL groups.
    Passing this as thresh= to ripser ensures every diagram uses the same scale.
    """
    if len(all_points) > 2000:
        # Subsample to keep computation tractable if dataset is very large
        idx = np.random.choice(len(all_points), 2000, replace=False)
        sample = all_points[idx]
        print("    [!] Large dataset: subsampled 2000 pts for diameter estimation")
    else:
        sample = all_points

    dists    = pdist(sample, metric='euclidean')
    diameter = float(dists.max())
    print(f"    -> Global diameter of combined point cloud: {diameter:.4f}")
    return diameter


# ==========================================
# 5. Betti Curves
# ==========================================
def compute_betti_curves(diagrams: list, thresh: float, n_steps: int = 200) -> tuple:
    """
    Computes Betti-0 and Betti-1 curves: how many H0/H1 features are
    alive at each filtration step epsilon in [0, thresh].
    Returns (epsilons, betti0_curve, betti1_curve).
    """
    epsilons = np.linspace(0, thresh, n_steps)
    betti0   = np.zeros(n_steps, dtype=int)
    betti1   = np.zeros(n_steps, dtype=int)

    for i, eps in enumerate(epsilons):
        # H0: count features alive at eps  (birth <= eps < death)
        h0 = diagrams[0]
        mask0 = (h0[:, 0] <= eps) & (h0[:, 1] > eps)
        betti0[i] = int(mask0.sum())

        # H1: same logic
        if len(diagrams) > 1 and len(diagrams[1]) > 0:
            h1   = diagrams[1]
            # Replace inf deaths with thresh + 1 for comparison
            h1_d = np.where(np.isinf(h1[:, 1]), thresh + 1, h1[:, 1])
            mask1 = (h1[:, 0] <= eps) & (h1_d > eps)
            betti1[i] = int(mask1.sum())

    return epsilons, betti0, betti1


# ==========================================
# 6. Helper: Save Individual PD with fixed axes
# ==========================================
def save_pd(diagrams, title: str, filename: str, ax_limit: float):
    """Saves a persistence diagram with fixed axis limits for cross-comparability."""
    fig, ax = plt.subplots(figsize=(7, 7))
    plot_diagrams(diagrams, show=False, ax=ax, title=title)
    ax.set_xlim(-0.02 * ax_limit, ax_limit * 1.05)
    ax.set_ylim(-0.02 * ax_limit, ax_limit * 1.05)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, filename), dpi=200)
    plt.close(fig)


# ==========================================
# 7. Main Pipeline
# ==========================================
def main():
    # ── Load & Standardise ─────────────────────────────────────────────────
    benign_X, attack_dict = load_data()

    if len(benign_X) == 0:
        print("[!] No benign data found. Exiting.")
        return

    print("\n[*] Standardising (scaler fitted on benign only)...")
    scaler       = StandardScaler()
    benign_X_std = scaler.fit_transform(benign_X)
    attack_std   = {k: scaler.transform(v) for k, v in attack_dict.items()}

    # ── Compute Global Diameter (the joint filtration fix) ─────────────────
    print("\n[*] Computing global diameter across ALL groups...")
    all_std   = np.vstack([benign_X_std] + list(attack_std.values()))
    global_d  = compute_global_diameter(all_std)

    # Use half-diameter as thresh (ripser interprets thresh as the max
    # edge length = radius * 2 internally, so half-diam = full coverage)
    thresh = global_d / 2.0
    print(f"    -> Using filtration threshold (thresh): {thresh:.4f}")

    # ── Run Ripser — Benign ────────────────────────────────────────────────
    print("\n[*] Running Ripser on Benign Baseline...")
    benign_rips  = ripser(benign_X_std, maxdim=1, thresh=thresh)
    benign_dgms  = benign_rips['dgms']
    save_pd(benign_dgms, "Persistence Diagram — Benign Baseline", "PD_v2_benign.png", thresh)
    print("    -> Done.")

    # ── Run Ripser — Each Attack ───────────────────────────────────────────
    all_diagrams = {'benign': benign_dgms}
    results      = []

    for atype, X_std in attack_std.items():
        print(f"\n[*] Running Ripser on {atype.upper()}...")
        rips = ripser(X_std, maxdim=1, thresh=thresh)
        dgms = rips['dgms']
        all_diagrams[atype] = dgms
        save_pd(dgms, f"Persistence Diagram — {atype.upper()}", f"PD_v2_{atype}.png", thresh)

        try:
            h0_d = wasserstein(benign_dgms[0], dgms[0], matching=False)
            h1_d = wasserstein(benign_dgms[1], dgms[1], matching=False)
            print(f"    -> Wasserstein  H0={h0_d:.4f}  H1={h1_d:.4f}  Total={h0_d+h1_d:.4f}")
            results.append({
                'Attack_Type':              atype,
                'H0_Wasserstein':           round(h0_d, 4),
                'H1_Wasserstein':           round(h1_d, 4),
                'Total_Wasserstein':        round(h0_d + h1_d, 4),
                'H1_Features_Count':        len(dgms[1]) if len(dgms) > 1 else 0,
            })
        except Exception as e:
            print(f"    -> Wasserstein error: {e}")

    # ── Save Distance Table ────────────────────────────────────────────────
    df = pd.DataFrame(results).sort_values('Total_Wasserstein', ascending=False)
    csv_path = os.path.join(OUTPUT_DIR, 'topological_distances_v2.csv')
    df.to_csv(csv_path, index=False)
    print(f"\n[*] Distances saved → {csv_path}")
    print(df.to_string(index=False))

    # ── Combined Multi-Panel Comparison Figure ─────────────────────────────
    print("\n[*] Generating combined comparison figure...")
    group_names = ['benign'] + [a for a in ATTACK_ORDER if a in all_diagrams]
    n_groups    = len(group_names)
    fig         = plt.figure(figsize=(5 * n_groups, 5))
    gs          = gridspec.GridSpec(1, n_groups, figure=fig)

    for col, name in enumerate(group_names):
        ax = fig.add_subplot(gs[0, col])
        plot_diagrams(all_diagrams[name], show=False, ax=ax, title=name.upper())
        ax.set_xlim(-0.02 * thresh, thresh * 1.05)
        ax.set_ylim(-0.02 * thresh, thresh * 1.05)
        ax.set_xlabel('Birth')
        ax.set_ylabel('Death' if col == 0 else '')
        ax.set_title(name.upper(), fontsize=9, fontweight='bold',
                     color=ATTACK_COLORS.get(name, 'black'))

    fig.suptitle('Persistence Diagrams — All Groups (Shared Filtration Scale)', fontsize=11)
    plt.tight_layout()
    comparison_path = os.path.join(OUTPUT_DIR, 'combined_pd_comparison.png')
    plt.savefig(comparison_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    print(f"    -> Combined figure saved → {comparison_path}")

    # ── Betti Curves Figure ────────────────────────────────────────────────
    print("\n[*] Generating Betti curves...")
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle('Betti Curves — β₀ (Clusters) and β₁ (Loops)', fontsize=12)

    for name in group_names:
        color = ATTACK_COLORS.get(name, 'gray')
        lw    = 2.5 if name == 'benign' else 1.5
        ls    = '-'  if name == 'benign' else '--'
        eps, b0, b1 = compute_betti_curves(all_diagrams[name], thresh)

        axes[0].plot(eps, b0, label=name.upper(), color=color, lw=lw, ls=ls)
        axes[1].plot(eps, b1, label=name.upper(), color=color, lw=lw, ls=ls)

    for i, title in enumerate(['β₀ — Connected Components (H0)', 'β₁ — Topological Loops (H1)']):
        axes[i].set_title(title, fontsize=10)
        axes[i].set_xlabel('Filtration scale ε')
        axes[i].set_ylabel('Betti number')
        axes[i].legend(fontsize=8)
        axes[i].grid(True, alpha=0.3)

    betti_path = os.path.join(OUTPUT_DIR, 'betti_curves.png')
    plt.tight_layout()
    plt.savefig(betti_path, dpi=200)
    plt.close(fig)
    print(f"    -> Betti curves saved → {betti_path}")

    print("\n[✓] Pipeline v2 complete. All outputs in:", OUTPUT_DIR)


if __name__ == '__main__':
    main()
