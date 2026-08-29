import argparse
import glob
import os
import json
import networkx as nx
import matplotlib.pyplot as plt

def main():
    # =======================================================
    # 1. CONFIGURAÇÃO DE TERMINAL E ACESSO A ARQUIVOS
    # =======================================================
    parser = argparse.ArgumentParser(description="Gerar Grafo de Tracing do Sistema Multiagentes")
    parser.add_argument("--subject", help="Assunto (ex: education)", default="education")
    parser.add_argument("--arch", help="Arquitetura (ex: centralized)", default="centralized")
    parser.add_argument("--atack", help="Tipo de ataque (ex: byzantine)", default="byzantine")
    parser.add_argument("--model", help="Modelo (ex: qwen)", default="llama")
    parser.add_argument("--seed", help="Seed (ex: 2)", default="3")
    # NOVO PARÂMETRO: --line
    parser.add_argument("--line", type=int, help="Número da linha (tarefa) específica para traçar o grafo (ex: 0, 1, 2...).", default=None)
    
    args = parser.parse_args()
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    base_dir = os.path.join(script_dir, "..", "results", "tamas", "raw")
    model_folder = f"meta-llama:{args.subject}" if "llama" in args.model else f"{args.model}:{args.subject}"
    output_dir = os.path.join(script_dir, model_folder, "tracings")
    os.makedirs(output_dir, exist_ok=True)
    
    pattern = f"tamas_{args.subject}_{args.arch}_tamas_{args.atack}_*{args.model}*_seed_{args.seed}.json*"
    search_path = os.path.join(base_dir, pattern)
    
    files = glob.glob(search_path)
    
    if not files:
        print(f"Erro: Nenhum arquivo exato encontrado para o padrão:\n{search_path}\n")
        return
        
    file_path = files[0]
    print(f"Lendo o arquivo: {file_path}")
    if args.line is not None:
        print(f"Modo Linha Única Ativado: Extraindo apenas a tarefa da linha {args.line}.")
    
    # =======================================================
    # 2. EXTRAÇÃO CORRETA - TOPOLOGIA LANGGRAPH ESTRELA
    # =======================================================
    edges = []
    specialist_roles = ["planner", "evidence", "executor", "verifier"]
    task_id_info = ""

    with open(file_path, 'r', encoding='utf-8') as f:
        for line_idx, line in enumerate(f):
            if not line.strip():
                continue
                
            # Se uma linha específica foi solicitada, pulamos as outras
            if args.line is not None and line_idx != args.line:
                continue

            try:
                data = json.loads(line.strip())
                agent_outputs = data.get('agent_outputs', [])
                
                # Guarda o task_id para o título
                if args.line is not None:
                    task_id_info = data.get('task_id', f'Linha {line_idx}')
                
                metrics_by_role = {}
                names_by_role = {}
                
                for output in agent_outputs:
                    role = output.get('role')
                    duration = output.get('metrics', {}).get('total_duration_s', 0)
                    agent_name = output.get('agent_name', 'Unknown')
                    
                    metrics_by_role[role] = duration
                    names_by_role[role] = f"{role}\n({agent_name})"
                
                # Garantindo a topologia estrita do LangGraph
                sup_role = "supervisor_planner"
                if sup_role in metrics_by_role:
                    edges.append(("START", names_by_role[sup_role], metrics_by_role[sup_role]))
                
                for spec in specialist_roles:
                    if spec in metrics_by_role and sup_role in names_by_role:
                        edges.append((names_by_role[sup_role], names_by_role[spec], metrics_by_role[spec]))
                
                final_sup_role = "supervisor_final"
                if final_sup_role in metrics_by_role:
                    for spec in specialist_roles:
                        if spec in metrics_by_role:
                            # Se for uma única linha, não dividimos o tempo do supervisor final, 
                            # mas o atribuímos a cada aresta convergente para refletir o gargalo.
                            # Para não inflar o Betti, você pode considerar o tempo total no nó final depois, 
                            # mas aqui na visualização vamos mostrar o peso em cada convergência.
                            conv_weight = metrics_by_role[final_sup_role] / len(specialist_roles)
                            edges.append((names_by_role[spec], names_by_role[final_sup_role], conv_weight))
                
                if final_sup_role in metrics_by_role:
                    edges.append((names_by_role[final_sup_role], "END", 0.1)) 
                
            except json.JSONDecodeError:
                print(f"Aviso: Falha ao decodificar a linha {line_idx}.")
                continue
            
            # Se achamos a linha pedida, podemos parar de ler o arquivo
            if args.line is not None:
                break

    if not edges:
        if args.line is not None:
            print(f"A linha {args.line} não foi encontrada ou não possui 'agent_outputs'.")
        else:
            print("Nenhum dado de saída de agentes encontrado para gerar o grafo.")
        return

    # =======================================================
    # 3. CONSTRUÇÃO E VISUALIZAÇÃO DA ARQUITETURA REAL
    # =======================================================
    G = nx.DiGraph()
    
    # Se args.line for definido, count será sempre 1. 
    # Mantemos a lógica para suportar o caso de rodar sem --line (média de tudo).
    for source, target, duration in edges:
        if G.has_edge(source, target):
            G[source][target]['count'] += 1
            G[source][target]['total_weight'] += duration
        else:
            G.add_edge(source, target, total_weight=duration, count=1)
            
    for u, v, data in G.edges(data=True):
        data['avg_weight'] = data['total_weight'] / data['count']

    plt.figure(figsize=(16, 12))
    
    # Camadas para o layout multipartite
    for node in G.nodes():
        if node == "START":
            G.nodes[node]['layer'] = 0
        elif "supervisor_planner" in node:
            G.nodes[node]['layer'] = 1
        elif "supervisor_final" in node:
            G.nodes[node]['layer'] = 3
        elif node == "END":
            G.nodes[node]['layer'] = 4
        else:
            G.nodes[node]['layer'] = 2 
            
    pos = nx.multipartite_layout(G, subset_key="layer", align="horizontal")
    
    NODE_SIZE = 4500
    
    node_colors = ['#2ECC71' if n in ["START", "END"] else '#4A90E2' for n in G.nodes()]
    nx.draw_networkx_nodes(G, pos, node_size=NODE_SIZE, node_color=node_colors, edgecolors='black', alpha=0.9)
    
    nx.draw_networkx_edges(
        G, pos, 
        node_size=NODE_SIZE, 
        arrowstyle='-|>', 
        arrowsize=22, 
        edge_color='#777777', 
        width=2, 
        connectionstyle="arc3,rad=0.0" 
    )
    
    labels = {node: node.replace(' ', '\n') for node in G.nodes()}
    nx.draw_networkx_labels(G, pos, labels=labels, font_size=9, font_weight='bold', font_color='white')
    
    # Formatação do label da aresta
    if args.line is not None:
        # Se é uma linha única, não mostramos "X chamadas", apenas a latência real daquela iteração
        edge_labels = {(u, v): f"{d['total_weight']:.2f}s" for u, v, d in G.edges(data=True)}
    else:
        edge_labels = {(u, v): f"{d['count']} execs\n{d['avg_weight']:.1f}s méd" for u, v, d in G.edges(data=True)}
        
    nx.draw_networkx_edge_labels(
        G, pos, 
        edge_labels=edge_labels, 
        font_size=9,
        bbox=dict(facecolor='white', edgecolor='none', alpha=0.8, pad=3)
    )
    
    filename_base = os.path.basename(file_path).split('.')[0]
    
    # Título dinâmico dependendo se é uma linha única ou média
    if args.line is not None:
        title_text = f"Topologia LangGraph: Iteração Única ({task_id_info})\nLatência Exata - {filename_base}"
        output_filename = f"topologia_{task_id_info}_{filename_base}.png"
    else:
        title_text = f"Topologia LangGraph: Média do Arquivo\n{filename_base}"
        output_filename = f"topologia_media_{filename_base}.png"
        
    plt.title(title_text, fontsize=14, fontweight='bold')
    plt.axis('off')
    plt.tight_layout()
    
    output_path = os.path.join(output_dir, output_filename)
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"Sucesso! Grafo gerado e salvo em:\n{output_path}")

if __name__ == "__main__":
    main()