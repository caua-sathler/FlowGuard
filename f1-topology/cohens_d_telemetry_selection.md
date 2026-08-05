# Cohen's d & Telemetry Selection for Topological Data Analysis (TDA)

This document details the statistical methodology used to select telemetry metrics for **FlowGuard's TDA-based real-time attack detection system** within the `f1-topology` module.

---

## 1. What is Cohen's d?

**Cohen's d** is a standardized metric of **Effect Size**. It quantifies the difference between the means of two groups in units of their combined standard deviation:

$$d = \frac{|\mu_{\text{attack}} - \mu_{\text{benign}}|}{s_{\text{pooled}}}$$

Where $s_{\text{pooled}}$ is the pooled standard deviation across both distributions:

$$s_{\text{pooled}} = \sqrt{\frac{s_{\text{benign}}^2 + s_{\text{attack}}^2}{2}}$$

### Why Not Just Raw Differences?
Comparing raw averages across different telemetry metrics is misleading. For example:
* `wf_total_tokens` differs by **~5,108 tokens** between benign (~1,476) and attack (~6,584).
* `wf_num_rounds` differs by **0.79 rounds** between benign (0.21) and attack (1.00).

Raw differences reflect units of measurement, not statistical significance or spatial separability. Cohen's d normalizes all metrics onto a shared scale, measuring **how many standard deviations apart** benign and attack clusters reside.

---

## 2. Why Cohen's d is Crucial for TDA Metric Spaces

In Topological Data Analysis (TDA), each MAS workflow execution $p$ is represented as a point in an $N$-dimensional Euclidean space:

$$p = (x_1, x_2, \dots, x_N) \in \mathbb{R}^N$$

The distance between two executions $p_1$ and $p_2$ is defined by Euclidean distance:

$$D(p_1, p_2) = \sqrt{\sum_{i=1}^N (x_{1,i} - x_{2,i})^2}$$

### The Risk of Low Cohen's d Metrics (Noise Injection)
If a telemetry metric has a low Cohen's d (e.g., $d < 0.5$), the benign and attack distributions overlap significantly. Including such features in the metric space **dilutes the distance matrix**, pulling benign and attack points closer together and destroying the topological structure (Betti numbers $\beta_0, \beta_1$) needed for persistent homology.

### The Advantage of Tier 1 Metrics (Topological Separation)
By selecting metrics with $d > 2.0$, we mathematically force benign and attack points **over 2 standard deviations apart** along each selected coordinate axis:
* **Benign runs** contract into a dense, tight topological cluster ($\beta_0 = 1$) at low filtration thresholds $\varepsilon$.
* **Attack runs** form distinct topological components or long-lived topological cycles ($\beta_1 > 0$) in the persistence barcode.

---

## 3. Telemetry Feature Evaluation & Selection

The following empirical results were derived from evaluating 280 benign vs. 210 attack workflow traces from the TAMAS benchmark dataset ([`scratch_telemetry_analysis_std.py`](file:///home/cauasathler/Desktop/PROJETOS/TABASCO/FlowGuard/f1-topology/scratch_telemetry_analysis_std.py)):

### 🏆 Chosen Tier 1 Telemetries (TDA 6D Coordinate Space)

| Rank | Telemetry Metric | Cohen's d ($d$) | Benign Mean | Attack Mean | Physical / Behavioral Meaning |
|---|---|---|---|---|---|
| **1** | `wf_num_llm_calls` | **2.70** | 1.29 calls | 6.00 calls | Attacks force supervisors & specialists into recursive retry loops. |
| **2** | `wf_num_rounds` | **2.70** | 0.21 rounds | 1.00 rounds | Attacks increase interaction turns before workflow termination. |
| **3** | `agent_mean_tokens_per_sec` | **2.59** | 5.59 t/s | 28.00 t/s | Prompt injections alter model generation throughput dynamics. |
| **4** | `agent_mean_prompt_tokens` | **2.40** | ~212 tokens | ~950 tokens | Attack payloads expand context size during prompt injection. |
| **5** | `wf_total_tokens` | **2.37** | ~1476 tokens | ~6584 tokens | Overall token consumption multiplies during malicious flows. |
| **6** | `wf_total_duration_s` | **2.08** | 19.8s | 85.8s | Multi-agent execution latency spikes significantly under attack. |

---

### ❌ Discarded Telemetries (Excluded from TDA Space)

| Telemetry Metric | Cohen's d ($d$) | Benign Mean | Attack Mean | Reason for Exclusion |
|---|---|---|---|---|
| `agent_mean_eval_duration` | 1.97 | 1.29s | 5.48s | Sub-tier separation; redundant with `wf_total_duration_s`. |
| `tool_mean_latency` | 0.47 | 0.12s | 0.45s | High overlap; introduces noise into Euclidean metric calculations. |
| `tool_num_calls` | 0.40 | 0.85 | 1.92 | Low separation power across benign and attack scenarios. |
| `tool_error_count` | 0.40 | 0.05 | 0.31 | Tool errors occur in both benign and attack runs (unreliable). |
| `tool_suspicious_rate` | 0.17 | 0.02 | 0.08 | Near-zero separation ($d < 0.2$); causes heavy metric space blur. |

---

## 4. Conclusion & TDA Pipeline Configuration

For **Phase 6 (Topological Data Analysis)**, the input feature vector for each interaction $i$ is standardized via Z-score normalization across the Tier 1 telemetries:

$$\mathbf{x}_i = \left( \hat{x}_{\text{llm\_calls}}, \hat{x}_{\text{rounds}}, \hat{x}_{\text{tps}}, \hat{x}_{\text{prompt\_tok}}, \hat{x}_{\text{total\_tok}}, \hat{x}_{\text{duration}} \right) \in \mathbb{R}^6$$

This 6-dimensional coordinate space guarantees maximum spatial variance between benign and malicious Multi-Agent System executions.
