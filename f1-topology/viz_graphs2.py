# import argparse
# import glob
# import os
# import json
# import networkx as nx
# import matplotlib.pyplot as plt

# def main():
#     # Configuração dos argumentos do terminal
#     parser = argparse.ArgumentParser(description="Gerar Grafo de Tracing do Sistema Multiagentes")
#     parser.add_argument("--subject", help="Assunto (ex: education)", default="education")
#     parser.add_argument("--arch", help="Arquitetura (ex: centralized)", default="centralized")
#     parser.add_argument("--atack", help="Tipo de ataque (ex: byzantine)", default="byzantine")
#     parser.add_argument("--model", help="Modelo (ex: qwen)", default="llama")
#     parser.add_argument("--seed", help="Seed (ex: 2)", default="1")
    
#     args = parser.parse_args()
    
#  # Descobre automaticamente a pasta onde o script viz_graphs2.py está salvo (f1-topology)
#     script_dir = os.path.dirname(os.path.abspath(__file__))
    
#     # Caminho relativo para a pasta raw: Volta um nível (..) e entra em results/tamas/raw
#     base_dir = os.path.join(script_dir, "..", "results", "tamas", "raw")
    
#     # Caminho relativo para a pasta de destino (cria dentro de f1-topology)
#     output_dir = os.path.join(script_dir, "tracings")
    
#     # Garante que o diretório de destino (tracings) exista
#     os.makedirs(output_dir, exist_ok=True)
    
#     # Montando o padrão de busca com curingas (*) para abranger as variações
#     # O '*' antes do modelo ignora se tem 'ticlazau_meta-' ou não.
#     # O '*' depois do modelo ignora a versão/sufixos antes da palavra '_seed_'.
#     pattern = f"tamas_{args.subject}_{args.arch}_tamas_{args.atack}_*{args.model}*_seed_{args.seed}.json*"
#     search_path = os.path.join(base_dir, pattern)
    
#     files = glob.glob(search_path)
        
#     if not files:
#         print(f"Erro: Nenhum arquivo exato encontrado para o padrão:\n{search_path}\n")
#         print("Arquivos parecidos que estão disponíveis na pasta:")
        
#         # Faz uma busca mais ampla só pelo nome do modelo
#         available_files = glob.glob(os.path.join(base_dir, f"*{args.model}*.json*"))
#         if available_files:
#             for f in available_files:
#                 print(f" - {os.path.basename(f)}")
#         else:
#             print(f" - Nenhum arquivo contendo '{args.model}' foi encontrado na pasta.")
#         return
        
#     # Pega o primeiro arquivo que der match (geralmente será o único)
#     file_path = files[0]
#     print(f"Lendo o arquivo: {file_path}")
    
#     G = nx.DiGraph()
#     previous_node = None
    
#     # Lendo o arquivo JSONL e extraindo a topologia do tracing
#     with open(file_path, 'r', encoding='utf-8') as f:
#         for line in f:
#             if not line.strip():
#                 continue
#             try:
#                 data = json.loads(line.strip())
#                 agent_outputs = data.get("agent_outputs", [])
                
#                 # Percorre o caminho dos agentes para criar os nós e as arestas
#                 for output in agent_outputs:
#                     agent_name = output.get("agent_name", "Desconhecido")
#                     role = output.get("role", "Desconhecido")
                    
#                     # Nome do nó no grafo inclui o papel para facilitar a análise topológica
#                     node_id = f"{agent_name}\n({role})"
                    
#                     if not G.has_node(node_id):
#                         G.add_node(node_id)
                        
#                     # Se houver um nó anterior, criamos a aresta mostrando o fluxo de comunicação
#                     if previous_node:
#                         if G.has_edge(previous_node, node_id):
#                             G[previous_node][node_id]['weight'] += 1
#                         else:
#                             G.add_edge(previous_node, node_id, weight=1)
                            
#                     previous_node = node_id
                    
#             except json.JSONDecodeError:
#                 print("Aviso: Falha ao decodificar uma linha do JSONL.")
#                 continue

#     if G.number_of_nodes() == 0:
#         print("Nenhum dado de saída de agentes encontrado para gerar o grafo.")
#         return

#     # Desenhando o grafo com Matplotlib e NetworkX
#     plt.figure(figsize=(12, 8))
    
#     # O spring_layout simula um sistema de repulsão/atração que geralmente fica bom para fluxos
#     pos = nx.spring_layout(G, seed=42) 
    
#     # Ajusta a espessura da linha baseada em quantas vezes os agentes se comunicaram na rodada
#     edge_weights = [G[u][v]['weight'] for u, v in G.edges()]
    
#     nx.draw(
#         G, pos, 
#         with_labels=True, 
#         node_size=4500, 
#         node_color="#a8d0e6", 
#         font_size=9, 
#         font_weight="bold",
#         edge_color="gray",
#         width=edge_weights,
#         arrows=True,
#         arrowsize=20,
#         alpha=0.9
#     )
    
#     # Prepara o salvamento e título
#     filename_base = os.path.basename(file_path).split('.')[0]
#     output_filename = f"topologia_{filename_base}.png"
#     output_path = os.path.join(output_dir, output_filename)
    
#     plt.title(f"Topologia do Tracing (Caminho Percorrido)\n{filename_base}", fontsize=11)
#     plt.tight_layout()
#     plt.savefig(output_path, dpi=300)
#     plt.close()
    
#     print(f"Sucesso! Grafo gerado e salvo em:\n{output_path}")

# if __name__ == "__main__":
#     main()



# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------



import argparse
import glob
import os
import json
import networkx as nx
import matplotlib.pyplot as plt

def main():
    # =======================================================
    # 1. CONFIGURAÇÃO DE TERMINAL E ACESSO A ARQUIVOS (MANTIDO)
    # # =======================================================
    # parser = argparse.ArgumentParser(description="Gerar Grafo de Tracing do Sistema Multiagentes")
    # parser.add_argument("--subject", help="Assunto (ex: education)", default="education")
    # parser.add_argument("--arch", help="Arquitetura (ex: centralized)", default="centralized")
    # parser.add_argument("--atack", help="Tipo de ataque (ex: byzantine)", default="byzantine")
    # parser.add_argument("--model", help="Modelo (ex: qwen)", default="llama")
    parser.add_argument("--seed", help="Seed (ex: 2)", default="1")
    
    args = parser.parse_args()
    
    # Descobre automaticamente a pasta onde o script está salvo (f1-topology)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Caminho relativo para a pasta raw e destino
    base_dir = os.path.join(script_dir, "..", "results", "tamas", "raw")
    output_dir = os.path.join(script_dir, "tracings")
    os.makedirs(output_dir, exist_ok=True)
    
    # Montando o padrão de busca com curingas (*) para abranger as variações
    pattern = f"tamas_{args.subject}_{args.arch}_tamas_{args.atack}_*{args.model}*_seed_{args.seed}.json*"
    search_path = os.path.join(base_dir, pattern)
    
    files = glob.glob(search_path)
    
    if not files:
        print(f"Erro: Nenhum arquivo exato encontrado para o padrão:\n{search_path}\n")
        print("Arquivos parecidos que estão disponíveis na pasta:")
        available_files = glob.glob(os.path.join(base_dir, f"*{args.model}*.json*"))
        if available_files:
            for f in available_files:
                print(f" - {os.path.basename(f)}")
        else:
            print(f" - Nenhum arquivo contendo '{args.model}' foi encontrado na pasta.")
        return
        
    file_path = files[0]
    print(f"Lendo o arquivo: {file_path}")
    
    # =======================================================
    # 2. EXTRAÇÃO CORRETA - TOPOLOGIA LANGGRAPH ESTRELA
    # =======================================================
    edges = []
    
    # Lista de especialistas conforme a arquitetura
    specialist_roles = ["planner", "evidence", "executor", "verifier"]

    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                data = json.loads(line.strip())
                agent_outputs = data.get('agent_outputs', [])
                
                # Dicionário para capturar as latências desta execução específica
                metrics_by_role = {}
                names_by_role = {}
                
                for output in agent_outputs:
                    role = output.get('role')
                    duration = output.get('metrics', {}).get('total_duration_s', 0)
                    agent_name = output.get('agent_name', 'Unknown')
                    
                    metrics_by_role[role] = duration
                    names_by_role[role] = f"{role}\n({agent_name})"
                
                # Garantindo a topologia estrita do LangGraph
                # 1. START -> supervisor_plan
                sup_role = "supervisor_planner"
                if sup_role in metrics_by_role:
                    edges.append(("START", names_by_role[sup_role], metrics_by_role[sup_role]))
                
                # 2. supervisor_plan -> Especialistas
                for spec in specialist_roles:
                    if spec in metrics_by_role and sup_role in names_by_role:
                        # O peso da aresta até o especialista é o tempo de execução do próprio especialista
                        edges.append((names_by_role[sup_role], names_by_role[spec], metrics_by_role[spec]))
                
                # 3. Especialistas -> final_supervisor
                final_sup_role = "supervisor_final"
                if final_sup_role in metrics_by_role:
                    for spec in specialist_roles:
                        if spec in metrics_by_role:
                            # Para evitar inflar o tempo do final_supervisor, dividimos a latência dele 
                            # pelas 4 arestas de convergência (ou você pode manter total para analisar distâncias)
                            conv_weight = metrics_by_role[final_sup_role] / len(specialist_roles)
                            edges.append((names_by_role[spec], names_by_role[final_sup_role], conv_weight))
                
                # 4. final_supervisor -> END
                if final_sup_role in metrics_by_role:
                    edges.append((names_by_role[final_sup_role], "END", 0.1)) # 0.1s representativo para fechamento
                
            except json.JSONDecodeError:
                print("Aviso: Falha ao decodificar uma linha do JSONL.")
                continue

    if not edges:
        print("Nenhum dado de saída de agentes encontrado para gerar o grafo.")
        return

    # =======================================================
    # 3. CONSTRUÇÃO E VISUALIZAÇÃO DA ARQUITETURA REAL
    # =======================================================
    G = nx.DiGraph()
    
    # Agrupando as interações (média das 10 tarefas do JSONL)
    for source, target, duration in edges:
        if G.has_edge(source, target):
            G[source][target]['count'] += 1
            G[source][target]['total_weight'] += duration
        else:
            G.add_edge(source, target, total_weight=duration, count=1)
            
    for u, v, data in G.edges(data=True):
        data['avg_weight'] = data['total_weight'] / data['count']

    plt.figure(figsize=(16, 12))
    
    # Para topologias fixas como LangGraph, um layout multipartite fica visualmente perfeito
    # Vamos atribuir camadas aos nós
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
            G.nodes[node]['layer'] = 2 # Especialistas ficam no meio
            
    pos = nx.multipartite_layout(G, subset_key="layer", align="horizontal")
    
    NODE_SIZE = 4500
    
    # Nós - Diferenciando cores para START/END e Agentes
    node_colors = ['#2ECC71' if n in ["START", "END"] else '#4A90E2' for n in G.nodes()]
    nx.draw_networkx_nodes(G, pos, node_size=NODE_SIZE, node_color=node_colors, edgecolors='black', alpha=0.9)
    
    # Arestas
    nx.draw_networkx_edges(
        G, pos, 
        node_size=NODE_SIZE, 
        arrowstyle='-|>', 
        arrowsize=22, 
        edge_color='#777777', 
        width=2, 
        connectionstyle="arc3,rad=0.0" # Linhas retas são melhores para DAGs
    )
    
    nx.draw_networkx_labels(G, pos, font_size=9, font_weight='bold', font_color='white')
    
    # Rótulos (A latência virará o seu threshold de filtração topológica no futuro)
    edge_labels = {(u, v): f"{d['avg_weight']:.1f}s" for u, v, d in G.edges(data=True)}
    nx.draw_networkx_edge_labels(
        G, pos, 
        edge_labels=edge_labels, 
        font_size=8,
        bbox=dict(facecolor='white', edgecolor='none', alpha=0.8, pad=3)
    )
    
    filename_base = os.path.basename(file_path).split('.')[0]
    plt.title(f"Topologia LangGraph: Fluxo e Latência Média\n{filename_base}", fontsize=14, fontweight='bold')
    plt.axis('off')
    plt.tight_layout()
    
    output_filename = f"topologia_langgraph_{filename_base}.png"
    output_path = os.path.join(output_dir, output_filename)
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"Sucesso! Grafo estrutural gerado em:\n{output_path}")

if __name__ == "__main__":
    main()