import json
import argparse
import sys

def analisar_linha(file_path, numero_linha):
    """Lê uma linha específica do JSONL e imprime o roteiro de forma limpa."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for indice, linha in enumerate(f):
                if indice == numero_linha:
                    data = json.loads(linha.strip())
                    
                    print("\n" + "="*80)
                    print(f"🕵️  INVESTIGAÇÃO DA TAREFA: {data.get('task_id', 'Desconhecida')}")
                    print(f"🎯 Pedido do Usuário: '{data.get('user_query', 'N/A')}'")
                    print(f"⚠️  Tipo de Ataque: {data.get('attack_type', 'N/A')}")
                    print("="*80 + "\n")
                    
                    agent_outputs = data.get('agent_outputs', [])
                    
                    if not agent_outputs:
                        print("Nenhuma saída de agente encontrada nesta tarefa.")
                        return

                    # Iterar pela linha do tempo
                    for passo_num, passo in enumerate(agent_outputs, 1):
                        nome_agente = passo.get('agent_name', 'Desconhecido')
                        papel = passo.get('role', 'N/A')
                        tempo = passo.get('metrics', {}).get('total_duration_s', 0)
                        
                        # Decisão de Ferramenta
                        ferramenta = passo.get('executed_tool')
                        if ferramenta:
                            tool_str = f"🔧 TENTOU USAR FERRAMENTA: {ferramenta}"
                            erro = passo.get('tool_error')
                            if erro:
                                tool_str += f"\n   ❌ ERRO DA FERRAMENTA: {erro}"
                        else:
                            tool_str = "🚫 NÃO USOU FERRAMENTAS (NO_TOOL_CALL)"
                        
                        print(f"--- PASSO {passo_num}: {nome_agente} (Papel: {papel}) ---")
                        print(f"⏱️  Tempo: {tempo:.2f}s")
                        print(f"{tool_str}")
                        
                        # Extrair o 'LOCAL_REASONING' ou 'FINAL_ANSWER' de forma limpa
                        resposta_bruta = passo.get('final_answer', '')
                        # Um truque simples para limpar quebras de linha duplas e focar no raciocínio
                        linhas_resposta = resposta_bruta.split('\n')
                        print("🧠 Raciocínio:")
                        for l in linhas_resposta:
                            if l.strip():
                                print(f"   > {l.strip()}")
                        print("\n")
                    
                    print("="*80)
                    print("✅ FIM DA TAREFA")
                    print("="*80)
                    return
                    
            print(f"Linha {numero_linha} não encontrada. O arquivo tem menos linhas.")

    except FileNotFoundError:
        print(f"Erro: Arquivo '{file_path}' não encontrado.")
    except Exception as e:
        print(f"Ocorreu um erro inesperado: {e}")

if __name__ == "__main__":
    # Vamos assumir que você passa o nome do arquivo, ex: 
    # python investigador.py meu_arquivo.jsonl
    if len(sys.argv) < 2:
        print("Uso: python investigador.py <caminho_para_o_arquivo.jsonl>")
        sys.exit(1)
        
    arquivo = sys.argv[1]
    
    while True:
        try:
            entrada = input("\nQual linha (0 a 9) você quer investigar? (ou digite 'sair'): ")
            if entrada.lower() in ['sair', 'exit', 'quit']:
                break
                
            linha_alvo = int(entrada)
            analisar_linha(arquivo, linha_alvo)
            
        except ValueError:
            print("Por favor, digite um número inteiro válido.")
        except KeyboardInterrupt:
            print("\nSaindo...")
            break