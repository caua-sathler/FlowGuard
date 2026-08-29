 O diretório f1-topology é o submódulo de Pesquisa e Detecção Topológica do projeto FlowGuard.                                                
                                                                                                                                               
  Ele aplica Topological Data Analysis (TDA) — em especial Homologia Persistente (Persistent Homology) — e Análise de Grafos de Comunicação    
  para detectar ataques contra Sistemas Multiagentes (MAS) a partir de traços de telemetria de execução.                                       
  ──────                                                                                                                                       
  ### 🎯 1. Objetivo e Ideia Central                                                                                                           
                                                                                                                                               
  Em vez de treinar classificadores tradicionais ou definir regras manuais por métrica, o f1-topology modela cada execução de um fluxo         
  multiagente como um ponto em um espaço métrico multidimensional e analisa a sua forma geométrica/topológica:                                 
                                                                                                                                               
  • Execuções Benignas: Formam um cluster topológico coeso e denso perto da origem (β₀ = 1,β₁ ≈ 0).                                            
  • Execuções sob Ataque: Deformam esse espaço, gerando novas componentes conexas (H₀) e laços/ciclos topológicos de execução (H₁) decorrentes 
  de retentativas, injeções e conversas maliciosas.                                                                                            
  ──────                                                                                                                                       
  ### 🏗️ 2. Pipeline e Metodologia                                                                                                             
                                                                                                                                               
    graph TD                                                                                                                                   
        A["Traços JSONL<br/>(Benchmark TAMAS)"] --> B["Seleção de Features<br/>(Cohen's d > 2.0)"]                                             
        B --> C["Normalização Z-Score<br/>(Fit apenas no Benigno)"]                                                                            
        C --> D["Complexo Vietoris-Rips<br/>(Ripser: H0 e H1)"]                                                                                
        D --> E["Diagramas de Persistência<br/>(Benigno vs Ataques)"]                                                                          
        E --> F["Distância de Wasserstein<br/>(Score de Anomalia)"]                                                                            
                                                                                                                                               
        style A fill:#2ECC71,color:#fff                                                                                                        
        style D fill:#E74C3C,color:#fff                                                                                                        
        style F fill:#9B59B6,color:#fff                                                                                                        
                                                                                                                                               
  1. Seleção Estatística de Features via d de Cohen (scratch_telemetry_analysis_std.py):                                                       
  Para evitar ruído no espaço euclidiano, foram selecionadas as métricas com efeito d > 2.0 (mais de 2 desvios-padrão de separação entre       
  execuções benignas e sob ataque):                                                                                                            
      • wf_num_llm_calls (d = 2.70)                                                                                                            
      • wf_num_rounds (d = 2.70)                                                                                                               
      • agent_mean_tokens_per_sec (d = 2.59)                                                                                                   
      • agent_mean_prompt_tokens (d = 2.40)                                                                                                    
      • wf_total_tokens (d = 2.37)                                                                                                             
      • wf_total_duration_s (d = 2.08)                                                                                                         
      (Métricas com baixo d, como taxa de erro de ferramentas, foram descartadas para não degradar a separação).                               
  2. Referencial Benigno: O StandardScaler é ajustado somente sobre dados benignos, fazendo com que execuções normais fiquem agrupadas na      
  origem e os ataques sejam projetados distantes.                                                                                              
  3. Filtração de Vietoris-Rips (Ripser https://ripser.scikit-tda.org/): Constrói complexos simpliciais variando o raio varepsilon, rastreando 
  o surgimento e desaparecimento de componentes conexas (H₀) e laços (H₁).                                                                     
  4. Distância de Wasserstein: Mede o custo de deformação entre os diagramas de persistência benigno e sob ataque, gerando o Score de Anomalia 
  Topológica.                                                                                                                                  
  ──────                                                                                                                                       
  ### 📊 3. Principais Resultados (Distâncias Topológicas)                                                                                     
                                                                                                                                               
   Tipo de Ataque                  │ Distância H₀ │ Distância H₁ │ Distância Total Wassers… │ Comportamento Topológico
  ─────────────────────────────────┼──────────────┼──────────────┼──────────────────────────┼─────────────────────────────────
   DPI (Direct Prompt Injection)   │ 8.042        │ 0.148        │ 8.190 🏆                 │ Máxima disrupção: explosão de tokens e loops de
                                   │              │              │                          │ retry.
   Impersonation                   │ 7.419        │ 0.191        │ 7.610 🥈                 │ Alto sinal de H₁: agentes forjados geram ciclos
                                   │              │              │                          │ anômalos.
   IPI (Indirect Prompt Injection) │ 6.113        │ 0.141        │ 6.254 🥉                 │ Rico em laços H₁: payloads via ferramentas criam
                                   │              │              │                          │ raciocínio cíclico.
   Byzantine                       │ 5.976        │ 0.135        │ 6.111                    │ Ruído e respostas inválidas, sem estruturas
                                   │              │              │                          │ cíclicas claras.
   Contradicting                   │ 5.509        │ 0.121        │ 5.630                    │ Conflitos e divergências entre agentes
                                   │              │              │                          │ especialistas.
   Colluding                       │ 5.463        │ 0.129        │ 5.591                    │ O mais sutil e furtivo (mimetiza colaboração
                                   │              │              │                          │ benigna).

 ## 📌 1. Conclusões sobre os Resultados Atuais                                                                                               
                                                                                                                                               
  ### 1.1. Eficácia e Rigor Estatístico na Seleção de Métricas                                                                                 
                                                                                                                                               
  • Isolamento de Sinal vs. Ruído: A triagem via d de Cohen descartou métricas com alto ruído e sobreposição (como tool_suspicious_rate d = 0. 
  17) e isolou 6 métricas críticas com d > 2.0.                                                                                                
  • Separação Espacial Garantida: Ter métricas com d ∈ [2.08,2.70] significa que o comportamento benigno e o comportamento sob ataque estão a  
  mais de 2 desvios-padrão de distância em cada eixo, garantindo que o espaço métrico não sofra degradação por diluição dimensional.           
                                                                                                                                               
  ### 1.2. Capacidade de Detecção Topológica                                                                                                   
                                                                                                                                               
  • 100% de Discriminação Global: Todos os 6 tipos de ataque geraram distâncias de Wasserstein elevadas em relação ao baseline benigno         
  (Distância > 5.5), demonstrando que a forma da execução de um MAS atacado é intrinsecamente distinta de uma execução saudável.               
  • Gradiente de Detectabilidade Semântico:                                                                                                    
      • DPI (8.190) e Impersonation (7.610): Ataques que causam estresse imediato no fluxo (retentativas forçadas, explosão de chamadas e      
      criação de agentes intrusos) são os mais evidentes e causam deformação severa em H₀ (dispersão e surgimento de novos clusters).          
      • IPI (6.254): Apresentou uma das maiores riquezas em laços H₁, refletindo o raciocínio circular e a busca iterativa provocada por       
      payloads injetados via ferramentas.                                                                                                      
      • Colluding (5.591) e Contradicting (5.630): São os ataques mais sutis, pois mimetizam a colaboração regular entre agentes legítimos,    
      mantendo métricas globais mais próximas do padrão benigno.                                                                               
                                                                                                                                               
                                                                                                                                               
  ### 1.3. Deformação Estrutural de Grafos (LangGraph)                                                                                         
                                                                                                                                               
  • As análises em viz_graphs.py e tracings confirmam visualmente o fundamento da teoria:                                                      
      • Benigno: Estrutura determinística em estrela hierárquica (Supervisor → Especialistas → Supervisor Final).                              
      • Ataque: Colapso em uma malha caótica com cross-talk, retroalimentação desordenada e reentrância.                                       
                                                                                                                                               
  ──────                                                                                                                                       
  ## 🚀 2. Potencial da Pesquisa e Diferenciais Competitivos                                                                                   
                                                                                                                    
  
  1. Detecção Agnóstica à Carga Útil (Content-Agnostic):
  A maioria das defesas atuais (como Guardrails de LLM) inspeciona o texto da mensagem, o que é computacionalmente caro, propenso a evasão     
  semântica (jailbreaks) e viola privacidade. O TDA opera puramente sobre a "física" do sistema (latências, throughput, fluxo de tokens e      
  chamadas).
  2. Defesa Robusta contra Ataques Zero-Day em MAS:
  Como a metodologia aprende apenas a topologia do comportamento benigno, qualquer vetor de ataque novo que perturbe a dinâmica do fluxo       
  multiagente será projetado fora do envelope topológico normal.
  3. Respaldo e Garantias Matemáticas:
  O TDA oferece propriedades formais (como o Teorema da Estabilidade de Wasserstein), garantindo que pequenas variações e ruídos naturais não  
  causem falsos positivos bruscos.
  ──────
  ## ⚠️ 3. Gargalos e Limitações a Superar
  
  1. Predomínio de H₀ sobre H₁ na v1: A maior parte da distância de separação veio de componentes conexas (H₀), enquanto o sinal de laços (H₁) 
  variou entre 0.12 e 0.19. A ampliação para 9D na v2 visa corrigir isso introduzindo variâncias temporais intra-agentes.
  2. Inferência em Lote (Batch) vs. Tempo Real (Streaming): A implementação atual processa traços completos gravados. Para atuar como firewall 
  ativo em produção (FlowGuard Runtime), é necessário calcular persistência em janela deslizante (sliding window).
  3. Classificação Fina entre Ataques Sutis: Diferenciar Colluding de Contradicting com base apenas na telemetria agregada é difícil. Isso     
  exigirá combinar o TDA da telemetria com o TDA da matriz de adjacência temporal de mensagens entre agentes.

---

# Passos necessários
  Atualmente, o que temos é uma Prova de Conceito (PoC) muito bem-sucedida, mas restrita a um subconjunto limitado de condições. Para          
  transformar essa hipótese em uma metodologia científica robusta e publicável, precisamos expandir os dados em 4 eixos fundamentais:          
  ──────                                                                                                                                       
  ### 🧱 1. O Grande Desafio: Novas Arquiteturas de MAS                                                                                        
                                                                                                                                               
  Toda a premissa atual foi validada sobre a arquitetura centralizada (onde um Supervisor orquestra especialistas em formato estrela). Nessa   
  topologia, qualquer desvio ou comunicação cruzada salta aos olhos.                                                                           
                                                                                                                                               
  Porém, diferentes arquiteturas têm dinâmicas intrínsecas distintas:                                                                          
                                                                                                                                               
    graph TD                                                                                                                                   
        subgraph Centralizada["1. Centralizada (Atual)"]                                                                                       
            S[Supervisor] <--> A1[Planner]                                                                                                     
            S <--> A2[Executor]                                                                                                                
            S <--> A3[Verifier]                                                                                                                
        end                                                                                                                                    
                                                                                                                                               
        subgraph Descentralizada["2. Descentralizada / Mesh"]                                                                                  
            D1[Agente A] <--> D2[Agente B]                                                                                                     
            D2 <--> D3[Agente C]                                                                                                               
            D3 <--> D1                                                                                                                         
        end                                                                                                                                    
                                                                                                                                               
        subgraph Sequencial["3. Sequencial / Pipeline"]                                                                                        
            P1[Input] --> P2[Planner] --> P3[Executor] --> P4[Verifier] --> P5[Output]                                                         
        end                                                                                                                                    
                                                                                                                                               
        subgraph Debate["4. Debate / Consenso"]                                                                                                
            B1[Agente 1] <--> B2[Agente 2]                                                                                                     
            B2 <--> B3[Juiz]                                                                                                                   
        end                                                                                                                                    
                                                                                                                                               
  #### Por que isso é vital para a hipótese do TDA?                                                                                            
                                                                                                                                               
  • Em arquiteturas de Debate ou Mesh, é normal haver múltiplos ciclos de mensagens e retentativas (ou seja, laços H₁ legítimos).              
  • Nova pergunta científica: O TDA consegue diferenciar os ciclos normais de um debate benigno dos ciclos anômalos gerados por ataques como   
  IPI ou Byzantine?                                                                                                                            
  • A hipótese teórica é que ciclos benignos morrem rápido na filtração (baixa persistência), enquanto ataques geram laços de alta persistência
  no diagrama. Mas isso precisa ser provado empiricamente com tracings dessas outras arquiteturas.
  ──────
  ### 🌐 2. Expansão de Domínios (Além de education)
  
  Ao inspecionar a pasta , temos 3 domínios disponíveis:
  
  1. education_benign.json (o único testado a fundo até agora)
  2. finance_benign.json
  3. healthcare_benign.json
  
  Tarefas financeiras e médicas exigem mais chamadas de ferramentas de precisão e verificações mais rigorosas. Gerar traços para esses outros  
  domínios confirmará se as 6 métricas de Cohen's d (d > 2.0) permanecem universais ou se variam por área.
  ──────
  ### 🤖 3. Diversidade de Modelos de Linguagem (LLMs)
  
  Na pasta raw, a grande maioria dos traços densos veio do meta-llama-3.1-8b-instruct (os arquivos de qwen3 foram poucos ou muito curtos).     
  
  • Modelos diferentes têm cadências de geração, verbosidade e resistências diferentes a injeções.
  • Precisamos rodar execuções completas com outros modelos (ex: Qwen 2.5/3, Mistral, Llama 3.3) para confirmar que a normalização Z-score     
  (fitada no benigno) neutraliza as diferenças de velocidade e tamanho de resposta de cada LLM.
  ──────
  ### 📈 4. Volume Amostral e Validação Estatística (ROC/AUC)
  
  Para validar a hipótese em nível de artigo científico / produto:
  
  • Mais sementes e tarefas: Precisamos de centenas de execuções por cenário para calcular curvas ROC (Receiver Operating Characteristic) e AUC
  (Area Under Curve) de detecção em função da distância de Wasserstein.
  • Matriz de Confusão: Medir a taxa real de Falsos Positivos e Falsos Negativos quando aplicamos um limiar de corte no score de anomalia.     
  ──────
  ### 🗺️ Roteiro Prático Recomendado
  
  1. Adicionar Novas Arquiteturas: Implementar em architectures padrões como sequential_mas.py, decentralized_mesh_mas.py ou debate_mas.py e   
  registrá-los no architecture_registry.py.
  2. Executar Batch Completo TAMAS: Rodar o run_tamas_mas.py para os domínios finance e healthcare em todas as combinações de ataques.         
  3. Rodar a v2 do TDA: Executar o tda_homology_v2.py sobre essa nova base ampliada para extrair as curvas de Betti e avaliar a capacidade de  
  generalização do modelo.