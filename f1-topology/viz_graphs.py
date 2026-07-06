import os
import re
import json
import networkx as nx
import matplotlib.pyplot as plt

def parse_agent_tracing(file_path):
    """
    Lê o arquivo JSONL e extrai a sequência de comunicação dos agentes.
    Retorna uma lista de arestas direcionadas (source, target, duration).
    """
    edges = []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
                
            data = json.loads(line)
            agent_outputs = data.get('agent_outputs', [])
            
            # Mapeia a sequência cronológica de execução (Tracing de A -> B -> C)
            for i in range(len(agent_outputs) - 1):
                source = agent_outputs[i].get('agent_name', 'Unknown')
                target = agent_outputs[i+1].get('agent_name', 'Unknown')
                
                # Extrai o tempo de execução (latência) para usar como peso topológico
                metrics = agent_outputs[i].get('metrics', {})
                duration = metrics.get('total_duration_s', 1.0)
                
                edges.append((source, target, duration))
                
    return edges

def build_and_visualize_graph(edges, file_name, output_dir='tracings'):
    """
    Constrói o grafo direcionado usando NetworkX e plota com Matplotlib.
    """
    G = nx.DiGraph()
    
    # Agrupando as interações para construir o grafo
    for source, target, duration in edges:
        if G.has_edge(source, target):
            # Se a aresta já existe, incrementamos a contagem e somamos o tempo
            G[source][target]['count'] += 1
            G[source][target]['total_weight'] += duration
        else:
            G.add_edge(source, target, total_weight=duration, count=1)
            
    # Calculando o tempo médio de cada conexão
    for u, v, data in G.edges(data=True):
        data['avg_weight'] = data['total_weight'] / data['count']

    # Configuração visual do Grafo
    plt.figure(figsize=(14, 10))
    
    # Usando um layout circular ou spring para separar bem os nós
    pos = nx.spring_layout(G, k=0.5, seed=42) 
    
    # Desenhar os nós (agentes)
    nx.draw_networkx_nodes(G, pos, node_size=4000, node_color='#4A90E2', edgecolors='black', alpha=0.9)
    
    # Desenhar as arestas (comunicação)
    nx.draw_networkx_edges(G, pos, arrowstyle='-|>', arrowsize=25, edge_color='#555555', width=2, connectionstyle="arc3,rad=0.1")
    
    # Adicionar os nomes dos agentes com quebra de linha para não poluir
    labels = {node: node.replace(' ', '\n') for node in G.nodes()}
    nx.draw_networkx_labels(G, pos, labels=labels, font_size=10, font_weight='bold', font_color='white')
    
    # Adicionar os rótulos das arestas (mostrando volume de interações e tempo médio)
    edge_labels = {
        (u, v): f"{d['count']} chamadas\n{d['avg_weight']:.1f}s (médio)" 
        for u, v, d in G.edges(data=True)
    }
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=8, label_pos=0.3)
    
    plt.title("Sistema Multiagente: Tracing de Comunicação e Latência", fontsize=16, fontweight='bold')
    plt.axis('off')
    plt.tight_layout()


    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, file_name)
    plt.savefig(path, format="png", dpi=300, bbox_inches="tight")

    # plt.show()

if __name__ == "__main__":
    # Substitua pelo nome real do seu arquivo
    ARQUIVO_JSONL_BYZANTINE = "FlowGuard/results/tamas/raw/tamas_education_centralized_tamas_DPI_ticlazau_meta-llama-3.1-8b-instruct_latest_seed_3.jsonl"
    
    # O regex agora captura dinamicamente:
    # 1. Assunto/Arquitetura (ex: education_centralized)
    # 2. Ataque (ex: DPI, benign, byzantine)
    # 3. Modelo (llama ou qwen)
    # 4. Seed (ex: latest_seed_3)
    padrao = r"tamas_([^_]+_[^_]+)_tamas_([^_]+)_.*?(llama|qwen).*?_(latest_seed_\d+)\.jsonl"

    # Passamos o nome do arquivo em minúsculo para garantir que "Llama" ou "llama" funcionem
    resultado = re.search(padrao, ARQUIVO_JSONL_BYZANTINE.lower())

    if resultado:
        # Pega os grupos capturados (ex: 'education_centralized', 'dpi', 'llama', 'latest_seed_3')
        partes = resultado.groups()
        nova_string = "_".join(partes) 
    else:
        print("Aviso: O regex não encontrou o padrão esperado. Usando um nome genérico.")
        nova_string = "padrao_desconhecido"

    PASTA_DESTINO = os.path.join("FlowGuard", "f1-topology", "tracings")
    
    # Boa prática: garantir que a pasta de destino exista para não dar erro ao salvar
    os.makedirs(PASTA_DESTINO, exist_ok=True)
    
    # Chama a função de parse apenas uma vez (no seu código original estava chamando duas vezes)
    arestas = parse_agent_tracing(ARQUIVO_JSONL_BYZANTINE)
    
    # Monta o nome final e salva o grafo
    nome_arquivo_saida = f"tracing_{nova_string}.png"
    
    build_and_visualize_graph(arestas, nome_arquivo_saida, output_dir=PASTA_DESTINO)
    print(f"Grafo gerado com sucesso: {os.path.join(PASTA_DESTINO, nome_arquivo_saida)}")
