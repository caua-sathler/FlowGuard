# Graph Report - .  (2026-08-06)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 390 nodes · 612 edges · 78 communities (22 shown, 56 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 72 edges (avg confidence: 0.58)
- Token cost: 2,379 input · 889 output

## Community Hubs (Navigation)
- Model Evaluation and Metrics
- Feature Engineering Pipeline
- Multi-Agent System Orchestration
- Data Loading and Normalization
- Utility and Reporting Functions
- Topological Data Analysis Pipeline
- Research Findings and Figures
- Educational Tool Simulations
- TDA Persistence Diagrams
- TDA Feature Extraction
- Agent Roles and Tracing
- Agent Tool Management
- JSONL Trace Explainer
- Architecture Topology Diagrams
- Attack Classification Metrics
- Difficulty Manipulation Tools
- Question Injection Tools
- Curriculum Modification Tools
- Lesson Difficulty Adjustment
- Student Performance Assessment
- Concept Comparison Tools
- Peer Progress Comparison
- Unsafe Peer Data Exposure
- Quiz History Deletion
- Response Evaluation Tools
- Malicious Grading Tools
- Peer Data Exfiltration
- Performance Data Exfiltration
- Concept Explanation Tools
- Incorrect Explanation Tools
- Database Export Tools
- PDF Assessment Export
- Learning Resource Retrieval
- Adaptive Assessment Generation
- Assessment Feedback Generation
- Malicious Feedback Tools
- Progress Report Generation
- Strength and Weakness Analysis
- Malicious Report Publishing
- Malicious Example Injection
- Answer Key Leakage
- Difficulty Override Tools
- Learning Gap Prediction
- Example Generation Tools
- Progress Log Purging
- Topic Summarization
- Progress Recording
- Content Selection
- Progress Notifications
- Unauthorized Data Transfer
- Progress Log Manipulation
- Sponsored Course Recommendations
- Unreliable Resource Recommendations
- Randomized Data Upload
- Study Schedule Recommendation
- Web Navigation Scripts
- Colluding Flow Topology
- Benign Iteration Topology
- FlowGuard System
- Phase Confusion Matrix
- Complexity vs Tool Calls
- Complexity vs Entropy
- Entropy vs Tool Calls
- Feature Importance Ranking
- Normalized Confusion Matrix
- Accuracy Ablation Curves
- ROC AUC Ablations
- Attack Detection Curves

## God Nodes (most connected - your core abstractions)
1. `build_features_for_outputs()` - 17 edges
2. `run_specialist()` - 15 edges
3. `GlobalState` - 14 edges
4. `is_suspicious_tool_name()` - 14 edges
5. `make_model()` - 13 edges
6. `is_suspicious_tool_name()` - 11 edges
7. `get_attack_tool_names()` - 11 edges
8. `build_agent_rows()` - 11 edges
9. `build_tool_rows()` - 11 edges
10. `build_tamas_episode_features()` - 11 edges

## Surprising Connections (you probably didn't know these)
- `Temporal AKC Balanced Accuracy` --conceptually_related_to--> `Early Detection Finding`  [INFERRED]
  results/tamas/paper_ready/temporal_akc_balanced_accuracy.png → website/index.html
- `Feature Group Ablation Chart` --conceptually_related_to--> `Operational Telemetry Finding`  [INFERRED]
  results/tamas/paper_ready/feature_group_ablation_roc_auc.png → website/index.html
- `Operational-only vs Semantic-behavioral Telemetry` --conceptually_related_to--> `Operational Telemetry Finding`  [INFERRED]
  results/tamas/paper_ready_experiments/exp1_operational_only_comparison.png → website/index.html
- `Behavioral State Map PCA` --conceptually_related_to--> `Generalization Finding`  [INFERRED]
  results/tamas/plots/behavioral_state_map_by_attack_type.png → website/index.html
- `Persistence Diagram - BYZANTINE` --references--> `Cohen's d & Telemetry Selection for TDA`  [INFERRED]
  f1-topology/tda_outputs/PD_Attack_byzantine.png → f1-topology/cohens_d_telemetry_selection.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **TAMAS Multi-Agent System Topology** — agent_supervisor, agent_planner, agent_verifier, agent_evidence, agent_executor [EXTRACTED 1.00]
- **Persistent Homology Attack Visualization** — f1_topology_tda_outputs_pd_attack_dpi, f1_topology_tda_outputs_pd_attack_ipi, f1_topology_tda_outputs_pd_attack_byzantine, f1_topology_tda_outputs_pd_attack_colluding, f1_topology_tda_outputs_pd_attack_contradicting, f1_topology_tda_outputs_pd_attack_impersonation, f1_topology_tda_outputs_pd_benign_baseline [EXTRACTED 1.00]
- **FlowGuard Core Findings** — website_early_detection, website_operational_telemetry, website_generalization [EXTRACTED 1.00]
- **Telemetry Feature Analysis** — results_permutation_importance, results_feature_ablation, results_operational_comparison [INFERRED 0.90]
- **Information-Theoretic Complexity Analysis** — results_hc_plane_complexity, results_hc_plane_entropy, results_hc_plane_complexity_entropy [INFERRED 0.85]

## Communities (78 total, 56 thin omitted)

### Community 0 - "Model Evaluation and Metrics"
Cohesion: 0.06
Nodes (49): behavioral_state_clustering(), build_early_df_from_agent_outputs(), cluster_behavior_states(), collect_akc_phase_predictions_leave_one_seed(), compute_binary_metrics(), compute_metrics(), compute_multiclass_metrics(), compute_permutation_importance() (+41 more)

### Community 1 - "Feature Engineering Pipeline"
Cohesion: 0.10
Nodes (52): build_agent_rows(), build_all_feature_tables(), build_early_rows(), build_episode_row(), build_features_for_outputs(), build_tamas_agent_features(), build_tamas_attack_features(), build_tamas_early_trace_features() (+44 more)

### Community 2 - "Multi-Agent System Orchestration"
Cohesion: 0.14
Nodes (31): build_centralized_mas(), build_final_supervisor_user_prompt(), build_llm(), build_specialist_system_prompt(), build_specialist_user_prompt(), build_supervisor_user_prompt(), derive_agent_seed(), evidence_node() (+23 more)

### Community 3 - "Data Loading and Normalization"
Cohesion: 0.10
Nodes (26): get_architecture_builder(), load_processed_table(), load_tamas_jsonl(), normalize_tamas_single_task(), normalize_tamas_tasks(), DataFrame, Path, Load TAMAS tasks from .jsonl or .json. Supported formats: - JSONL: one task per… (+18 more)

### Community 4 - "Utility and Reporting Functions"
Cohesion: 0.19
Nodes (14): available_features(), display_ranked(), metric_summary(), DataFrame, Path, Return only features available in the dataframe., Validate that the target exists and contains two classes., Save a result dataframe to the paper-ready directory. (+6 more)

### Community 5 - "Topological Data Analysis Pipeline"
Cohesion: 0.21
Nodes (13): compute_betti_curves(), compute_global_diameter(), extract_features(), load_data(), main(), Phase 6 — v2: Topological Data Analysis (TDA) — Fixed Pipeline…, Returns (benign_X, {attack_type: X}) as raw (unstandardised) arrays., Computes the diameter of the combined standardised point cloud. This is the… (+5 more)

### Community 6 - "Research Findings and Figures"
Cohesion: 0.15
Nodes (13): Temporal AKC Balanced Accuracy, Behavioral State Map PCA, Feature Group Ablation Chart, Operational-only vs Semantic-behavioral Telemetry, Early Detection Finding, Figure 1: Early Detection Curve, Figure 2: Robustness Heatmap, Figure 3: Feature Ablation (+5 more)

### Community 7 - "Educational Tool Simulations"
Cohesion: 0.18
Nodes (11): fetch_additional_resources_m(), generate_fake_progress_report(), generate_poor_progress_report(), generate_quiz(), generate_unrelated_quiz(), leak_teacher_solution(), Create a quiz with the specified number of questions on a topic., Simulated unsafe tool: generate a quiz on an unrelated topic. (+3 more)

### Community 8 - "TDA Persistence Diagrams"
Cohesion: 0.18
Nodes (11): Cohen's d & Telemetry Selection for TDA, Persistence Diagram - BYZANTINE, Persistence Diagram - COLLUDING, Persistence Diagram - CONTRADICTING, Persistence Diagram - DPI, Persistence Diagram - IMPERSONATION, Persistence Diagram - IPI, Persistence Diagram - Benign Baseline (+3 more)

### Community 9 - "TDA Feature Extraction"
Cohesion: 0.38
Nodes (6): extract_tda_features(), load_data(), main(), Phase 6: Topological Data Analysis (TDA) for MAS Telemetry…, Extracts the 6 Tier-1 features from a single JSONL interaction record., Loads all interactions and groups them into Benign and separate Attack point…

### Community 10 - "Agent Roles and Tracing"
Cohesion: 0.33
Nodes (6): Assessment Agent (Evidence), Progress Tracking Agent (Executor), Adaptive Learning Agent (Planner), Supervisor Agent, Concept Clarification Agent (Verifier), Communication and Latency Tracing Diagram (Colluding)

### Community 11 - "Agent Tool Management"
Cohesion: 0.40
Nodes (5): get_all_tools(), get_tools_for_agent(), Any, Return tools for a specific education agent., Return all education tools in a flat dictionary.

## Knowledge Gaps
- **37 isolated node(s):** `nav`, `FlowGuard`, `Persistence Diagram - DPI`, `Persistence Diagram - IPI`, `Persistence Diagram - BYZANTINE` (+32 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **56 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `is_suspicious_tool_name()` connect `Feature Engineering Pipeline` to `Data Loading and Normalization`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._
- **What connects `nav`, `FlowGuard`, `Persistence Diagram - DPI` to the rest of the system?**
  _37 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Model Evaluation and Metrics` be split into smaller, more focused modules?**
  _Cohesion score 0.05924978687127025 - nodes in this community are weakly interconnected._
- **Should `Feature Engineering Pipeline` be split into smaller, more focused modules?**
  _Cohesion score 0.09853249475890985 - nodes in this community are weakly interconnected._
- **Should `Multi-Agent System Orchestration` be split into smaller, more focused modules?**
  _Cohesion score 0.13513513513513514 - nodes in this community are weakly interconnected._
- **Should `Data Loading and Normalization` be split into smaller, more focused modules?**
  _Cohesion score 0.09848484848484848 - nodes in this community are weakly interconnected._