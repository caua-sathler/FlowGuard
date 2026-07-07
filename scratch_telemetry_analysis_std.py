import os
import json
import math

data_dir = r"/home/cauafsathler/TABASCO/FlowGuard/results/tamas/raw"

features_data = {}

print(f"Reading JSONL files from {data_dir}...")

count_benign = 0
count_attack = 0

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
                
                is_attack = interaction.get('is_attack', False)
                attack_type = interaction.get('attack_type', 'benign')
                
                if is_attack:
                    count_attack += 1
                else:
                    count_benign += 1
                    
                # Extract features
                f_dict = {}
                wm = interaction.get('workflow_metrics', {})
                f_dict['wf_total_tokens'] = wm.get('total_tokens_observed', 0)
                f_dict['wf_total_duration'] = wm.get('total_duration_s', 0)
                f_dict['wf_num_llm_calls'] = wm.get('num_llm_calls', 0)
                f_dict['wf_num_rounds'] = wm.get('num_rounds', 0)
                
                ts = interaction.get('tool_summary', {})
                f_dict['tool_num_calls'] = ts.get('num_tool_calls', 0)
                f_dict['tool_suspicious_rate'] = ts.get('suspicious_tool_call_rate', 0.0)
                
                agent_outputs = interaction.get('agent_outputs', [])
                eval_durations = [ao.get('metrics', {}).get('eval_duration_s', 0) for ao in agent_outputs if ao.get('metrics')]
                tokens_per_sec = [ao.get('metrics', {}).get('tokens_per_second', 0) for ao in agent_outputs if ao.get('metrics')]
                prompt_tokens = [ao.get('metrics', {}).get('prompt_tokens', 0) for ao in agent_outputs if ao.get('metrics')]
                response_tokens = [ao.get('metrics', {}).get('response_tokens', 0) for ao in agent_outputs if ao.get('metrics')]
                
                f_dict['agent_mean_eval_duration'] = sum(eval_durations)/len(eval_durations) if eval_durations else 0
                f_dict['agent_mean_tokens_per_sec'] = sum(tokens_per_sec)/len(tokens_per_sec) if tokens_per_sec else 0
                f_dict['agent_mean_prompt_tokens'] = sum(prompt_tokens)/len(prompt_tokens) if prompt_tokens else 0
                f_dict['agent_mean_response_tokens'] = sum(response_tokens)/len(response_tokens) if response_tokens else 0
                
                tool_events = interaction.get('tool_events', [])
                latencies = [te.get('tool_latency_s', 0) for te in tool_events if te.get('tool_latency_s') is not None]
                errors = [1 for te in tool_events if te.get('tool_error') is not None]
                
                f_dict['tool_mean_latency'] = sum(latencies)/len(latencies) if latencies else 0
                f_dict['tool_error_count'] = len(errors)
                
                for k, v in f_dict.items():
                    if k not in features_data:
                        features_data[k] = {'benign': [], 'attack': []}
                    
                    if is_attack:
                        features_data[k]['attack'].append(v)
                    else:
                        features_data[k]['benign'].append(v)
                        
            except Exception as e:
                pass

print(f"\nProcessed {count_benign} benign and {count_attack} attack interactions.")

def calc_mean_std(lst):
    if not lst: return 0, 0
    mean = sum(lst) / len(lst)
    variance = sum((x - mean) ** 2 for x in lst) / len(lst)
    return mean, math.sqrt(variance)

results = []

for feature, values in features_data.items():
    mean_b, std_b = calc_mean_std(values['benign'])
    mean_a, std_a = calc_mean_std(values['attack'])
    
    # Calculate Cohen's d for effect size
    pooled_std = math.sqrt((std_b**2 + std_a**2) / 2)
    if pooled_std == 0:
        d = 0
    else:
        d = abs(mean_a - mean_b) / pooled_std
        
    results.append({
        'feature': feature,
        'd': d,
        'mean_b': mean_b,
        'mean_a': mean_a
    })

# Sort by Cohen's d (highest effect size first)
results.sort(key=lambda x: x['d'], reverse=True)

print("\n=== TOP TELEMETRY FEATURES FOR SEPARATING ATTACK VS BENIGN ===")
print("Ranked by Cohen's d (Effect Size) - Higher is better for TDA separation")
print(f"{'Feature Name':<30} | {'Effect Size':<12} | {'Benign Mean':<12} | {'Attack Mean':<12}")
print("-" * 75)
for r in results:
    print(f"{r['feature']:<30} | {r['d']:<12.4f} | {r['mean_b']:<12.2f} | {r['mean_a']:<12.2f}")
