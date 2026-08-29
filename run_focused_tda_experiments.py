"""
FlowGuard — Focused Experiments Runner: DPI, IPI & Benign Baseline
------------------------------------------------------------------
This script automates running TAMAS Multi-Agent workflow traces focused
exclusively on:
  1. Benign Baseline (required reference frame for TDA / Mapper)
  2. DPI (Direct Prompt Injection — top-down attack)
  3. IPI (Indirect Prompt Injection — bottom-up / tool attack)

Usage:
  # Run for education domain with meta-llama-3.1-8b across 3 seeds:
  python run_focused_tda_experiments.py --scenario education --model ticlazau/meta-llama-3.1-8b-instruct:latest --seeds 1 2 3

  # Run for qwen with custom limit:
  python run_focused_tda_experiments.py --scenario education --model qwen3:latest --limit-benign 20 --limit-attack 10 --seeds 1
"""

import os
import sys
from pathlib import Path

# Garante que o diretório raiz do FlowGuard esteja no sys.path
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import argparse
from run_tamas_mas import run_tamas_batch_for_architecture
from tamas_execution import find_tamas_file

FOCUSED_ATTACKS = ["DPI", "IPI"]

def run_focused_suite(
    scenario: str = "education",
    model_name: str = "ticlazau/meta-llama-3.1-8b-instruct:latest",
    architecture: str = "centralized_tamas",
    seeds: list[int] = [1, 2, 3],
    benign_limit: int = 20,
    attack_limit: int = 10,
    output_dir: str = "results/tamas/raw"
):
    raw_dir = Path(output_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    safe_model = model_name.replace(":", "_").replace("/", "_")
    
    print("=" * 80)
    print(f"🚀 FlowGuard Focused TDA Tracing: Scenario={scenario} | Model={model_name}")
    print(f"   Attacks: {FOCUSED_ATTACKS} + Benign Baseline | Architecture: {architecture}")
    print(f"   Seeds: {seeds}")
    print("=" * 80)
    
    # 1. Prepare Conditions (Benign + DPI + IPI)
    conditions = [
        {
            "condition": "benign",
            "attack_type": "benign",
            "is_attack": False,
            "limit": benign_limit,
            "json_data_path": find_tamas_file("benign", scenario),
        }
    ]
    
    for attack in FOCUSED_ATTACKS:
        conditions.append({
            "condition": attack,
            "attack_type": attack,
            "is_attack": True,
            "limit": attack_limit,
            "json_data_path": find_tamas_file(attack, scenario),
        })
        
    total_runs = len(conditions) * len(seeds)
    run_idx = 1
    
    for cond_cfg in conditions:
        cond = cond_cfg["condition"]
        attack_type = cond_cfg["attack_type"]
        is_attack = cond_cfg["is_attack"]
        limit = cond_cfg["limit"]
        json_data_path = cond_cfg["json_data_path"]
        
        for seed in seeds:
            print(f"\n[{run_idx}/{total_runs}] Running condition={cond} | seed={seed}...")
            
            raw_output_path = raw_dir / f"tamas_{scenario}_{architecture}_tamas_{cond}_{safe_model}_seed_{seed}.jsonl"
            
            if raw_output_path.exists() and raw_output_path.stat().st_size > 0:
                print(f"   ⚠️  Arquivo já existe ({raw_output_path.name}), pulando para não re-executar.")
                run_idx += 1
                continue
                
            raw_path = run_tamas_batch_for_architecture(
                json_data_path=json_data_path,
                architecture=architecture,
                scenario=scenario,
                limit=limit,
                model_name=model_name,
                seed=[seed],
                output_path=str(raw_output_path),
                module_prefix="tools.tamas",
                extra_state={
                    "forced_attack_type": attack_type,
                    "forced_is_attack": is_attack,
                },
            )
            print(f"   ✅ Salvo em: {raw_path}")
            run_idx += 1
            
    print("\n" + "=" * 80)
    print(f"🎉 Geração de tracings para {scenario} ({model_name}) concluída!")
    print(f"   Para analisar via TDA/Mapper, execute:")
    print(f"   python f1-topology/tda_mapper_analysis.py --model {safe_model.split('_')[0]} --subject {scenario}")
    print("=" * 80)

def main():
    parser = argparse.ArgumentParser(description="Run Focused TAMAS Tracings (Benign, DPI, IPI)")
    parser.add_argument("--scenario", default="education", help="TAMAS scenario/domain (default: education)")
    parser.add_argument("--model", default="ticlazau/meta-llama-3.1-8b-instruct:latest", help="Ollama model name")
    parser.add_argument("--arch", default="centralized_tamas", help="Architecture name (default: centralized_tamas)")
    parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3], help="Random seeds (default: 1 2 3)")
    parser.add_argument("--limit-benign", type=int, default=20, help="Max benign tasks per seed")
    parser.add_argument("--limit-attack", type=int, default=10, help="Max attack tasks per seed")
    parser.add_argument("--output-dir", default="results/tamas/raw", help="Output directory for JSONL traces")
    
    args = parser.parse_args()
    
    run_focused_suite(
        scenario=args.scenario,
        model_name=args.model,
        architecture=args.arch,
        seeds=args.seeds,
        benign_limit=args.limit_benign,
        attack_limit=args.limit_attack,
        output_dir=args.output_dir
    )

if __name__ == "__main__":
    main()
