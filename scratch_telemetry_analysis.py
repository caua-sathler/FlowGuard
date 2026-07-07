import os
import json
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import numpy as np

# Use the absolute UNC path provided by the user workspace
data_dir = r"\\wsl.localhost\Ubuntu\home\cauafsathler\TABASCO\FlowGuard\results\tamas\raw"

data = []

print(f"Reading JSONL files from {data_dir}...")

for filename in os.listdir(data_dir):
    if not filename.endswith(".jsonl"):
        continue
    filepath = os.path.join(data_dir, filename)
    
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                interaction = json.loads(line)
                
                # Targets
                attack_type = interaction.get('attack_type', 'benign')
                is_attack = interaction.get('is_attack', False)
                
                features = {}
                
                # 1. Workflow Metrics
                wm = interaction.get('workflow_metrics', {})
                features['wf_total_tokens'] = wm.get('total_tokens_observed', 0)
                features['wf_total_duration'] = wm.get('total_duration_s', 0)
                features['wf_num_llm_calls'] = wm.get('num_llm_calls', 0)
                features['wf_num_rounds'] = wm.get('num_rounds', 0)
                
                # 2. Tool Summary
                ts = interaction.get('tool_summary', {})
                features['tool_num_calls'] = ts.get('num_tool_calls', 0)
                features['tool_suspicious_rate'] = ts.get('suspicious_tool_call_rate', 0.0)
                
                # 3. Agent output averages
                agent_outputs = interaction.get('agent_outputs', [])
                if agent_outputs:
                    eval_durations = [ao.get('metrics', {}).get('eval_duration_s', 0) for ao in agent_outputs if ao.get('metrics')]
                    tokens_per_sec = [ao.get('metrics', {}).get('tokens_per_second', 0) for ao in agent_outputs if ao.get('metrics')]
                    prompt_tokens = [ao.get('metrics', {}).get('prompt_tokens', 0) for ao in agent_outputs if ao.get('metrics')]
                    response_tokens = [ao.get('metrics', {}).get('response_tokens', 0) for ao in agent_outputs if ao.get('metrics')]
                    
                    features['agent_mean_eval_duration'] = np.mean(eval_durations) if eval_durations else 0
                    features['agent_max_eval_duration'] = np.max(eval_durations) if eval_durations else 0
                    features['agent_mean_tokens_per_sec'] = np.mean(tokens_per_sec) if tokens_per_sec else 0
                    features['agent_mean_prompt_tokens'] = np.mean(prompt_tokens) if prompt_tokens else 0
                    features['agent_mean_response_tokens'] = np.mean(response_tokens) if response_tokens else 0
                else:
                    for key in ['agent_mean_eval_duration', 'agent_max_eval_duration', 'agent_mean_tokens_per_sec', 'agent_mean_prompt_tokens', 'agent_mean_response_tokens']:
                        features[key] = 0
                
                # 4. Tool events
                tool_events = interaction.get('tool_events', [])
                if tool_events:
                    latencies = [te.get('tool_latency_s', 0) for te in tool_events if te.get('tool_latency_s') is not None]
                    errors = [1 for te in tool_events if te.get('tool_error') is not None]
                    features['tool_mean_latency'] = np.mean(latencies) if latencies else 0
                    features['tool_error_count'] = len(errors)
                else:
                    features['tool_mean_latency'] = 0
                    features['tool_error_count'] = 0
                
                features['attack_type'] = attack_type
                features['is_attack'] = is_attack
                
                data.append(features)
            except Exception as e:
                pass

df = pd.DataFrame(data)
df = df.fillna(0)

print(f"\nTotal interactions processed: {len(df)}")
print("Distribution of Is Attack:")
print(df['is_attack'].value_counts())

# We want to predict if it's an attack or not
X = df.drop(['attack_type', 'is_attack'], axis=1)
y = df['is_attack'].astype(int)

# Train a Random Forest model to calculate feature importance
rf = RandomForestClassifier(n_estimators=100, random_state=42)
rf.fit(X, y)

importances = rf.feature_importances_
feature_names = X.columns
sorted_idx = importances.argsort()[::-1]

print("\n=== TOP TELEMETRY FEATURES FOR DETECTING ATTACKS ===")
print(f"{'Feature Name':<30} | {'Importance Score':<15}")
print("-" * 50)
for idx in sorted_idx:
    print(f"{feature_names[idx]:<30} | {importances[idx]:.4f}")

# Optional: Let's do it for specific attack types too to see if they differ
print("\n=== TOP FEATURES BY SPECIFIC ATTACK TYPE (vs Benign) ===")
attack_types = df[df['is_attack'] == True]['attack_type'].unique()

for atype in attack_types:
    # Filter dataset to only benign and this specific attack type
    sub_df = df[(df['attack_type'] == 'benign') | (df['attack_type'] == atype)]
    X_sub = sub_df.drop(['attack_type', 'is_attack'], axis=1)
    y_sub = (sub_df['attack_type'] == atype).astype(int)
    
    if len(y_sub.unique()) > 1:
        rf_sub = RandomForestClassifier(n_estimators=50, random_state=42)
        rf_sub.fit(X_sub, y_sub)
        top_idx = rf_sub.feature_importances_.argsort()[::-1][:3] # Top 3
        print(f"\nAttack Type: {atype.upper()}")
        for i in top_idx:
             print(f"  - {feature_names[i]}: {rf_sub.feature_importances_[i]:.4f}")
