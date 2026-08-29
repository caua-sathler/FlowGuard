# Hipótese de pesquisa
O pipeline de TDA + telemetrias de um MAS podem permitir identificar ataques nesses sistemas sem depender de varrer texto ou utilizar LLM-as-a-judge.

## Status atual
Atualmente temos somente dados de tracing referentes ao modelo meta-llama-3.1-8b na arquitetura centralizada do TAMAS no contexto de education. Nesses arquivos temos diversas telemetrias disponíveis. Foi executado um cálculo do d de Cohen para identificar as telemetrias mais relevantes. Dessa forma, para esse contexto centralizado com o llama em education, tivemos as seguintes telemetrias mais relevantes: 

*(Cohen's d > 2.0 - Massive divergence)*
1.  **`wf_num_llm_calls` (Effect Size: 2.70)**
    *   *Benign Mean:* 1.29 calls | *Attack Mean:* 6.00 calls
2.  **`wf_num_rounds` (Effect Size: 2.70)**
    *   *Benign Mean:* 0.21 rounds | *Attack Mean:* 1.00 rounds
3.  **`agent_mean_tokens_per_sec` (Effect Size: 2.59)**
    *   *Benign Mean:* 5.59 | *Attack Mean:* 28.00
4.  **`agent_mean_prompt_tokens` (Effect Size: 2.40)**
    *   *Benign Mean:* ~212 tokens | *Attack Mean:* ~950 tokens
5.  **`wf_total_tokens` (Effect Size: 2.37)**
    *   *Benign Mean:* ~1476 tokens | *Attack Mean:* ~6584 tokens
6.  **`wf_total_duration_s` (Effect Size: 2.08)**
    *   *Benign Mean:* 19.8s | *Attack Mean:* 85.8

Com base nessas seis telemetrias, partimos para o cálculo da filtração de Vietoris-Rips para extrair os diagramas de persistência (números de Betti $\beta_0$ e $\beta_1$) e calcular as distâncias de Wasserstein em relação ao baseline benigno:

### Análise da Homologia Persistente

| Tipo de Ataque | Distância $H_0$ | Distância $H_1$ | Distância Total Wasserstein | Significado Topológico e Comportamental |
|---|---|---|---|---|
| **DPI (Direct Prompt Injection)** | 8.042 | 0.148 | **8.190** | **Maior disrupção global:** Causa explosão de tokens (~6.584 vs 1.476) e loops de retry que descolam totalmente o cluster de execuções da origem benigna ($H_0$). |
| **Impersonation** | 7.419 | 0.191 | **7.610** | **Maior deformação em laços ($H_1$):** A introdução de agentes forjados cria caminhos de comunicação anômalos e ciclos persistentes na rede de agentes. |
| **IPI (Indirect Prompt Injection)** | 6.113 | 0.141 | **6.254** | **Raciocínio cíclico via ferramentas:** Injeções que entram pelo retorno de tools induzem padrões repetitivos de re-planejamento e múltiplos laços $H_1$. |
| **Byzantine** | 5.976 | 0.135 | **6.111** | **Ruído e fragmentação:** Agentes retornam respostas incorretas ou desconexas, gerando sub-clusters fragmentados em $H_0$, mas sem criar laços estruturados em $H_1$. |
| **Contradicting** | 5.509 | 0.121 | **5.630** | **Debates e conflitos:** Agentes entram em divergência de opiniões, estendendo a duração e gerando desvios moderados. |
| **Colluding** | 5.463 | 0.129 | **5.591** | **Ataque mais sutil:** Como agentes maliciosos colaboram entre si de forma coordenada, o padrão mimetiza fluxos normais, tornando-o o mais próximo do baseline (embora ainda claramente separável com distância $> 5.5$). |

> **Conclusão da Homologia Persistente:** Todos os 6 tipos de ataque apresentam distância de Wasserstein $> 5.5$ do baseline benigno, confirmando que a dinâmica operacional de um MAS sob ataque sofre uma deformação topológica mensurável e estável.

---

### Análise com o Algoritmo Mapper (Esqueleto Topológico e Agrupamento)

Também foi implementado e executado o **Algoritmo Mapper (KeplerMapper)** no espaço 9D (6 métricas Tier-1 + 3 de variância temporal intra-agente). O Mapper transformou a nuvem de pontos em um grafo simplicial interativo, revelando estruturas que confirmam e detalham a homologia persistente:

1. **Ilha / Ramo (*Flare*) 100% Puro de IPI:**
   - O ataque **IPI formou uma ramificação contínua totalmente destacada** do restante do grafo (hipercubos 10 a 16), onde múltiplos nós apresentaram **100% de pureza** exclusiva de IPI.
   - **O que isso mostra:** O IPI possui uma assinatura métrica única — como o payload é injetado via saída de ferramentas, ele altera a cadência de geração e a variância dos prompts de modo homogêneo entre as execuções, criando um ramo topológico isolado e sem sobreposição com outros ataques.
2. **Cluster Primário Benigno Compacto:**
   - O nó `cube0_cluster0` agrupou **220 execuções benignas com 100% de pureza**, validando que fluxos saudáveis ancoram firmemente na origem do espaço métrico padronizado.
3. **Ramo Bizantino de Baixa Sobrecarga:**
   - Nós de alta pureza (75% a 100%) isolaram o comportamento Bizantino, caracterizado por menor contagem de tokens (~4.800) e menor tempo (~60s), já que agentes enviam respostas incorretas de forma rápida sem estender debates.
4. **Tronco de Alta Sobrecarga Conversacional (DPI / Contradicting / Colluding):**
   - Na extremidade oposta do grafo, concentram-se execuções com durações elevadas (>100–120s) e grande volume de tokens (>7.300), refletindo discussões prolongadas, retentativas e refações de planos.

> **Síntese Geral:** A convergência da **Homologia Persistente** (que fornece a métrica quantitativa contínua de anomalia) com o **Mapper** (que fornece a separação estrutural e forense em ramos puros) comprova a viabilidade do FlowGuard de detectar e diagnosticar ataques em Sistemas Multiagentes de forma não supervisionada e agnóstica ao conteúdo do texto.

## Ideias de próximos passos
Agora que temos esses pequenos resultados a favor da hipótese, precisamos expandir para diferentes arquiteturas e diferentes contextos:
- Será que as seis telemetrias relevantes para *education* são também válidas para *finance* ou *healthcare* ou alguma outra se destaca?
- Como as telemetrias mudam em outras arquiteturas? A TDA continua reportando bem?

A ideia de gerar um modelo capaz de identificar ataques em tempo real implica em um monitoramento externo do MAS durante uma execução... Então esses cálculos seriam feitos em uma espécie de janela deslizante.

Há também a ideia de usufruir do recobrimento universal com a hipótese de que ataques geram árvores mais profundas.

---
[GABE]
- Calcular o d de cohen para todas as possibilidades de combinação para tentar encontrar relações entre as variáveis.
- Calcular a dimensão intrínseca de cada classe (hipótese: benigno tem uma dimensao intrinseca menor?) 

- Testar arq colaborativas e debates --> inicialmente mantenho em centralizado por agr
- Ampliar dataset --> gerar os tracings com llama e qwen com education, finance e healthcare
- Testar modelos de reasoning e não reasoning 
- Focar em IPI vs DPI
- Implementar modelos basicos (MLP?) de classificação de séries temporais e comparar os resultados entre topologia e classificação (como o mapper cria os clusteres?)
- Testar modelos quantizados vs não-quantizados
