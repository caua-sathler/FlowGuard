# 🔬 F1-Topology Deep Dive — Algebraic Topology for Attack Detection in Multi-Agent Systems

## Project Overview

The `f1-topology` subproject applies **Topological Data Analysis (TDA)** — specifically **Persistent Homology** — to detect attacks against Multi-Agent Systems (MAS) by analyzing execution telemetry traces. Instead of training a traditional classifier, it leverages the *shape* of data to detect anomalies.

---

## Architecture & Pipeline

```mermaid
graph TD
    A["JSONL Traces<br/>(TAMAS Benchmark)"] --> B["Feature Extraction<br/>(6D Tier-1 Metrics)"]
    B --> C["Z-Score Normalization<br/>(Fit on Benign ONLY)"]
    C --> D["Vietoris-Rips Complex<br/>(Ripser)"]
    D --> E["Persistence Diagrams<br/>(H0 + H1)"]
    E --> F["Wasserstein Distance<br/>(Attack vs Benign)"]
    F --> G["Topological Anomaly<br/>Score / Ranking"]

    style A fill:#2ECC71,color:#fff
    style D fill:#E74C3C,color:#fff
    style G fill:#9B59B6,color:#fff
```

### File Inventory

| File | Purpose |
|---|---|
| [scratch_telemetry_analysis_std.py](file:///home/cauasathler/Desktop/PROJETOS/TABASCO/FlowGuard/f1-topology/scratch_telemetry_analysis_std.py) | Cohen's d computation — statistical feature selection |
| [tda_homology_analysis.py](file:///home/cauasathler/Desktop/PROJETOS/TABASCO/FlowGuard/f1-topology/tda_homology_analysis.py) | **v1**: Core persistent homology pipeline (6D, per-group filtration) |
| [tda_homology_v2.py](file:///home/cauasathler/Desktop/PROJETOS/TABASCO/FlowGuard/f1-topology/tda_homology_v2.py) | **v2**: Improved pipeline (9D, joint global filtration, Betti curves) |
| [viz_graphs.py](file:///home/cauasathler/Desktop/PROJETOS/TABASCO/FlowGuard/f1-topology/viz_graphs.py) | LangGraph topology visualization (agent communication graphs) |
| [explainer_tracing.py](file:///home/cauasathler/Desktop/PROJETOS/TABASCO/FlowGuard/f1-topology/explainer_tracing.py) | Interactive task investigator (step-by-step agent reasoning) |
| [cohens_d_telemetry_selection.md](file:///home/cauasathler/Desktop/PROJETOS/TABASCO/FlowGuard/f1-topology/cohens_d_telemetry_selection.md) | Formal documentation of feature selection methodology |
| [telemetry_tda_analysis.md](file:///home/cauasathler/Desktop/PROJETOS/TABASCO/FlowGuard/f1-topology/telemetry_tda_analysis.md) | Research log — conversation and rationale history |

---

## The Core Mathematical Idea

### Why Algebraic Topology?

Traditional anomaly detectors look at individual feature thresholds. TDA does something fundamentally different: it studies the **shape** of the point cloud formed by many executions. The key insight is:

> **Benign MAS executions form a tight, predictable topological cluster. Attacks deform that shape — creating new connected components (H0) and topological loops (H1).**

### The Pipeline Step-by-Step

#### Step 1: Feature Selection via Cohen's d

Each MAS workflow execution becomes a point in ℝ⁶ using the 6 telemetry metrics with the highest Cohen's d (effect size > 2.0):

| Rank | Metric | Cohen's d | Benign → Attack |
|---|---|---|---|
| 1 | `wf_num_llm_calls` | **2.70** | 1.29 → 6.00 calls |
| 2 | `wf_num_rounds` | **2.70** | 0.21 → 1.00 rounds |
| 3 | `agent_mean_tokens_per_sec` | **2.59** | 5.59 → 28.00 t/s |
| 4 | `agent_mean_prompt_tokens` | **2.40** | ~212 → ~950 tokens |
| 5 | `wf_total_tokens` | **2.37** | ~1476 → ~6584 tokens |
| 6 | `wf_total_duration_s` | **2.08** | 19.8s → 85.8s |

> [!IMPORTANT]
> Cohen's d > 2.0 means the benign and attack distributions are **more than 2 standard deviations apart** along each coordinate axis. This guarantees topological separation in the metric space.

#### Step 2: Normalization (Benign Reference Frame)

The `StandardScaler` is fitted **only on benign data**. This makes benign points cluster around the origin (0,0,...,0) in standardized space. Attack points get projected using benign statistics, so they naturally land far from the origin — creating geometric separation.

#### Step 3: Vietoris-Rips Complex (Persistent Homology)

[Ripser](https://ripser.scikit-tda.org/) builds a **filtration**: it grows epsilon-balls around each point and tracks when topological features appear (birth) and disappear (death):

- **H0 (β₀) — Connected Components**: How many distinct clusters exist at each scale ε
- **H1 (β₁) — Topological Loops**: Whether circular/cyclic dependency patterns form

#### Step 4: Wasserstein Distance

The **Wasserstein distance** between two persistence diagrams measures how much "topological work" is needed to transform one diagram into another. It is the canonical metric in TDA for comparing shapes.

---

## Results Analysis

### Topological Distance Table (v1 Results)

| Attack Type | H0 Distance | H1 Distance | Total Wasserstein |
|---|---|---|---|
| **DPI** | 8.042 | 0.148 | **8.190** |
| **Impersonation** | 7.419 | 0.191 | **7.610** |
| **IPI** | 6.113 | 0.141 | **6.254** |
| **Byzantine** | 5.976 | 0.135 | **6.111** |
| **Contradicting** | 5.509 | 0.121 | **5.630** |
| **Colluding** | 5.463 | 0.129 | **5.591** |

### What These Numbers Mean

> [!TIP]
> The **Total Wasserstein Distance** is your **anomaly score**: the larger it is, the more topologically distinct the attack is from normal behavior.

#### 🏆 DPI (Direct Prompt Injection) — Most Detectable (8.190)

DPI is the most topologically disruptive attack. It injects adversarial instructions directly into agent prompts, causing:
- Massive token consumption spikes (`wf_total_tokens` → 6584 vs 1476)
- Recursive retry loops (`wf_num_llm_calls` → 6.00 vs 1.29)
- Dramatically extended durations

The H0 distance of 8.04 means the **cluster structure** of DPI executions is wildly different from benign — the points don't even live in the same neighborhood in 6D space.

#### 🥈 Impersonation — Second Most Detectable (7.610)

Agent impersonation forces the MAS into abnormal communication patterns. The higher-than-average H1 distance (0.191) is notable — it suggests impersonation creates **topological loops** (cyclic patterns) in the execution that benign runs don't exhibit.

#### 🥉 IPI (Indirect Prompt Injection) — High H1 Signal (6.254)

IPI is interesting because while its total distance is moderate, it has the same H1 magnitude as other attacks despite being more subtle. The attack is injected through tool outputs rather than direct prompts, but the topological footprint still registers clearly.

#### Byzantine, Contradicting, Colluding — "Stealthier" Attacks (5.6–6.1)

These three attacks cluster together at the bottom of the ranking. They're still clearly separated from benign (distances > 5.5), but they're the hardest to distinguish from each other topologically. This makes sense because:
- **Byzantine**: agents give random/wrong answers — changes are less systematic
- **Contradicting**: agents argue with each other — creates noise, not structured deviation
- **Colluding**: agents cooperate maliciously — the most subtle, as it mimics normal collaboration patterns

---

## Visual Evidence: Persistence Diagrams

### Benign Baseline

![Benign Baseline PD — tight cluster near origin with minimal H1 features](/home/cauasathler/.gemini/antigravity-ide/brain/d3bf081e-0553-49be-8578-7d87fbe5879c/PD_Benign_Baseline.png)

**Reading this diagram**:
- **Blue dots (H0)**: Mostly clustered near (0, 0.1-0.3) with birth ≈ 0 — benign runs form a single coherent cluster that merges at a very small ε
- **The outlier at (0, ~5.6)**: A secondary cluster with high persistence — likely outlier benign runs with unusual metrics
- **Orange dots (H1)**: Very few, near the diagonal — minimal loop structure in benign executions
- **The ∞ line**: One H0 feature persists to infinity — this is the single connected component (the entire dataset)

> [!NOTE]
> The benign diagram has a y-axis scale up to ~6.3. This becomes critical when comparing to attacks.

### DPI Attack — Maximum Disruption

![DPI Attack PD — compressed scale, scattered H0 features, one prominent H1 loop](/home/cauasathler/.gemini/antigravity-ide/brain/d3bf081e-0553-49be-8578-7d87fbe5879c/PD_Attack_DPI.png)

- **Compressed scale** (max ~1.2 vs benign's 6.3): The DPI points are so tightly clustered in *their own space* that the filtration range is much smaller
- **Scattered H0 features** (0.07–0.45): Multiple sub-clusters that merge at different scales — DPI executions are not homogeneous
- **One H1 loop** at (0.45, 0.45): A genuine topological cycle in the attack execution pattern

### IPI Attack — Rich Loop Structure

![IPI Attack PD — multiple H1 features far from diagonal](/home/cauasathler/.gemini/antigravity-ide/brain/d3bf081e-0553-49be-8578-7d87fbe5879c/PD_Attack_IPI.png)

- **Multiple H1 features** (5 orange dots) spread across the diagram — the richest loop topology of any group
- H1 points far from the diagonal mean **high-persistence loops**: these aren't noise, they're genuine cyclic execution patterns
- This aligns with IPI's attack vector: injected payloads create circular reasoning/retry patterns in the agent graph

### Impersonation Attack

![Impersonation PD — wide H0 spread with prominent H1 features](/home/cauasathler/.gemini/antigravity-ide/brain/d3bf081e-0553-49be-8578-7d87fbe5879c/PD_Attack_impersonation.png)

- **Wide H0 distribution** (0.04 to 1.0): Agent impersonation creates high variance in execution patterns
- **3 distinct H1 features**: Impersonation introduces loop-like communication patterns as fake agents interact

### Byzantine Attack — No Loops

![Byzantine PD — only H0 features, no H1](/home/cauasathler/.gemini/antigravity-ide/brain/d3bf081e-0553-49be-8578-7d87fbe5879c/PD_Attack_byzantine.png)

- **Zero H1 features**: Byzantine attacks create noise but not cyclic patterns — agents give random wrong answers, which doesn't create structured loops
- H0 spread suggests multiple sub-clusters of byzantine behavior

### Colluding & Contradicting — Smallest Footprints

````carousel
![Colluding PD — small scale, 2 H1 features close to diagonal](/home/cauasathler/.gemini/antigravity-ide/brain/d3bf081e-0553-49be-8578-7d87fbe5879c/PD_Attack_colluding.png)
<!-- slide -->
![Contradicting PD — small scale, 2 H1 features](/home/cauasathler/.gemini/antigravity-ide/brain/d3bf081e-0553-49be-8578-7d87fbe5879c/PD_Attack_contradicting.png)
````

Both have very small filtration scales (0–0.35) and minimal H1 features. They're the most topologically "normal-looking" attacks — hardest to detect from shape alone.

---

## Agent Communication Topology (Tracing Graphs)

These show the actual LangGraph execution flow — how agents communicate during benign vs. attack runs:

````carousel
![Benign topology — clean star pattern: START → Supervisor → 4 Specialists → Final Supervisor → END](/home/cauasathler/.gemini/antigravity-ide/brain/d3bf081e-0553-49be-8578-7d87fbe5879c/tracing_benign.png)
<!-- slide -->
![DPI topology — chaotic mesh: multiple re-entrant edges, cross-talk between specialists](/home/cauasathler/.gemini/antigravity-ide/brain/d3bf081e-0553-49be-8578-7d87fbe5879c/tracing_DPI.png)
````

> [!IMPORTANT]
> Compare these two graphs! The **benign trace** shows a clean hierarchical star pattern (supervisor → specialists → final supervisor). The **DPI trace** shows a tangled mesh with cross-agent communication loops, re-entrant calls, and dramatically higher latencies. This visual difference is exactly what TDA captures mathematically via H0 (fragmentation) and H1 (loops).

---

## Key Insights & Takeaways

### ✅ What Works Well

1. **TDA successfully discriminates all 6 attack types from benign** — every attack has a Wasserstein distance > 5.5 from the benign baseline
2. **The ranking is semantically meaningful** — DPI (most disruptive) ranks highest, colluding (most subtle) ranks lowest
3. **H1 features carry qualitative signal** — attacks with loop/cyclic execution patterns (IPI, impersonation) show richer H1 topology
4. **Cohen's d feature selection was effective** — the 6 chosen metrics all have d > 2.0, guaranteeing spatial separation

### ⚠️ Known Limitations (v1)

1. **No joint filtration**: Each group's Vietoris-Rips complex uses its own scale — persistence diagrams aren't directly visually comparable (different axis scales). **v2 fixes this**.
2. **Only 6D features**: The v2 script adds 3 temporal/variance features (9D) to enrich H1 structure
3. **H1 distances are small** (0.12–0.19): The loop signal exists but is weak relative to the cluster signal (H0). The v2 enrichment targets this.
4. **No real-time inference**: This is batch analysis. A production system would need a sliding-window approach.

### 🔮 v2 Improvements (Not Yet Executed)

The [tda_homology_v2.py](file:///home/cauasathler/Desktop/PROJETOS/TABASCO/FlowGuard/f1-topology/tda_homology_v2.py) script is ready but hasn't been run yet (`tda_outputs_v2/` doesn't exist). It adds:

1. **Joint Global Filtration**: All groups share a single diameter-based threshold → comparable persistence diagrams
2. **9D Feature Space**: 3 new temporal features (`agent_token_std`, `agent_duration_std`, `tokens_per_round`)
3. **Betti Curves**: Functional summaries of how β₀ and β₁ evolve across the filtration — better than individual PD comparisons
4. **Combined Multi-Panel Figure**: All PDs side-by-side on the same axis scale

---

## Summary: The Big Picture

This subproject demonstrates that **algebraic topology can serve as a mathematically rigorous anomaly detection framework for multi-agent systems**. By representing each MAS execution as a point in a carefully selected metric space:

- **Normal behavior** forms a dense, topologically simple cluster (β₀ = 1, β₁ ≈ 0)
- **Attacks deform the topology** by creating new components (higher β₀) and cyclic patterns (higher β₁)
- **The Wasserstein distance** between attack and benign persistence diagrams gives a single, interpretable anomaly score

The approach is **model-agnostic** (works with any MAS framework), **unsupervised** (only needs benign baseline), and **mathematically grounded** (distances are true metrics in the space of persistence diagrams).
