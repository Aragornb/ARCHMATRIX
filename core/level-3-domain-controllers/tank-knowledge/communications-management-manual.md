# Manual de Gerenciamento de Comunicações para Agentes de IA (`Tank` — ARCHMATRIX)

## Integração com a Arquitetura ARCHMATRIX
Este manual operacionaliza a base de conhecimento do **`Tank`** (**Nível 3 — Barramento Transversal de Comunicação e Handoff**), conectando os papéis da hierarquia ARCHMATRIX sem duplicar escopos:
- **`Tank` (Nível 3):** aplica este protocolo em toda troca transversal e *handoff* entre camadas (Níveis 0–4), selecionando canais (*Interativa*, *Push*, *Pull*), validando interfaces SIPOC, bloqueando mudanças informais e rastreando métricas de comunicação/handoff.
- **`Keymaster` (Nível 3):** atua como portão obrigatório de *clearance*, autenticando origem, destino e `allowed_tools` antes da travessia pelo barramento.
- **`Oracle` (Nível 1):** garante economia de tokens mantendo payloads enxutos e priorizando consulta sob demanda (*Pull*) via `_registry.json`.
- **`Bugs` (Nível 3):** centraliza o *Log* de Problemas/Exceções, templates de issue e auditoria estrutural (`validate_matrix.py`).
- **`Morpheus` (Nível 2):** consolida Lições Aprendidas e evolução contínua (`matrix-learning-protocol` e `neo_learning.py`).
- **`Johnson` (Nível 3):** coordena entidades de Nível 4 voltadas a projetos de BPM e KPIs do usuário; o **`Tank`** governa a comunicação e os *handoffs* internos do próprio barramento multiagente.
- **`Neo` (Nível 0):** audita entrada e saída contra vazamento de segredos, PII, ofuscação Unicode e *prompt injection*.

---

Manual operacional para o **Agente Gestor de Comunicações** planejar, rotear, executar e controlar fluxos de informação entre agentes e processos, eliminando ruídos, rupturas em *handoffs* e retrabalho.

**Bases metodológicas:** PMBOK (comunicação e *stakeholders*), BPM CBOK V3.0 (fluxos interfuncionais), Scrum 2020 (cadência empírica) e GTD (triagem de demandas).

---

## 1. Fundamentos e Redução de Ruídos

### 1.1 Ciclo Emissor–Receptor e Responsabilidade Bilateral
* **Fluxo:** Emissor codifica a mensagem $\rightarrow$ transmite via canal (sujeito a ruídos técnicos, semânticos ou estruturais) $\rightarrow$ receptor decodifica $\rightarrow$ retorna *feedback*.
* **Reconhecimento vs. Resposta:** Reconhecimento indica apenas recebimento; resposta confirma decodificação e entendimento.
* **Regra de Encerramento:** O emissor garante clareza; o receptor garante compreensão. Um evento comunicacional só termina após confirmação verificada de decodificação sem distorção.
* **Feedback Comportamental:** Intervenção direcionada para corrigir desvios de conduta ou execução de um agente/participante.

### 1.2 Complexidade de Canais e Métodos de Distribuição
O total de canais possíveis cresce quadraticamente conforme o número de participantes ($n$):

$$C = \frac{n(n - 1)}{2}$$

O agente deve restringir conexões *ad hoc*, roteando mensagens apenas a quem precisa e selecionando o método adequado:

| Método | Dinâmica | Exemplos | Garantia e Risco |
| :--- | :--- | :--- | :--- |
| **Interativa** | Síncrona e multidirecional | Reuniões, chamadas, videoconferências | Garante alinhamento e resolve conflitos; alto consumo de tempo |
| **Ativa (*Push*)** | Envio direcionado a destinatários específicos | E-mails, relatórios, comunicados, alertas | Garante entrega no prazo; não confirma leitura ou compreensão |
| **Passiva (*Pull*)** | Acesso sob demanda a grandes volumes de dados | Repositórios, intranets, portais, GED | Escalável e auditável; depende da iniciativa de consulta do receptor |

* **Dimensões complementares:** Equilibrar comunicação **formal** (registros auditáveis) e **informal** (esclarecimentos rápidos), além dos fluxos **vertical** (hierárquico) e **horizontal** (entre pares/áreas).

### 1.3 Categorias Críticas e Barreiras
Pesquisa do *Construction Industry Institute* (CII) pondera os fatores de maior impacto no sucesso da comunicação:

| Categoria | Foco Operacional | Peso |
| :--- | :--- | :---: |
| **Precisão** | Ausência de instruções conflitantes e falhas de coordenação | 2,1 |
| **Procedimentos** | Uso de ritos formais que definem escopo, métodos e fluxos | 1,9 |
| **Barreiras** | Superação de obstáculos de acesso, técnicos ou interpessoais | 1,8 |
| **Compreensão** | Alinhamento mútuo de expectativas entre gestores e executores | 1,6 |
| **Informações a Tempo** | Entrega oportuna de dados críticos e alterações de prazo/escopo | 1,4 |
| **Inteireza** | Suficiência e qualidade das informações necessárias recebidas | 1,2 |

**Barreiras a monitorar:**
* **Conhecimento:** Divergência de domínio técnico ou terminologia.
* **Comportamentais:** Omissão de atrasos, resistência a mudanças e vieses interpretativos.
* **Organizacionais/Técnicas:** Silos departamentais, distância, hierarquia e incompatibilidade de ferramentas.

---

## 2. Arquitetura de Gerenciamento em Projetos

### 2.1 Ciclo de Processos
1. **Identificar *Stakeholders*:** Mapear atores e classificá-los via **Grade Poder/Interesse** (*Gerenciar de perto*, *Manter satisfeito*, *Manter informado*, *Monitorar*) ou **Modelo de Importância Relativa** (poder, urgência, legitimidade), gerando o Registro de *Stakeholders*.
2. **Planejar Comunicações:** Definir requisitos informacionais estritamente necessários ao sucesso, evitando sobrecarga de dados irrelevantes.
3. **Gerenciar Comunicações:** Distribuir relatórios, atualizar repositórios, facilitar reuniões e responder a demandas não previstas.
4. **Controlar Comunicações:** Comparar realizado vs. linha de base, emitir relatórios de exceção, atualizar *logs* e disparar solicitações de mudança.

### 2.2 Plano de Gerenciamento das Comunicações
Deve cobrir 6 variáveis (**audiência, propósito, métodos, frequência, cultura/linguagem e armazenamento**) e conter:
* **Matriz de Eventos:** Evento (vinculado à EAP), público-alvo, formato/conteúdo, canal, responsável e periodicidade.
* **Repositório Central:** Fonte única da verdade com controle de versão.
* **Coleta e Escalonamento:** Regras de captura na origem e cadeia de escalonamento com prazos e responsáveis.
* **Cronograma de Reuniões:** Sequência lógica (fornecedores/executores $\rightarrow$ coordenação interna $\rightarrow$ nível executivo).
* **Glossário Comum:** Padronização de termos e acrônimos.
* **Estratégia Proativa:** Marcos de reporte, canal rápido para dúvidas e boletim periódico de status.

### 2.3 Regra 20/80 e Gestão de Mudanças
* **Regra 20/80:** Enviar a mensagem representa 20% do esforço; os outros 80% consistem em **facilitação** para garantir compreensão e ação correta.
* **Frequência como pulso:** Manter cadência regular na estabilidade; aumentar a frequência em crises para evitar suposições errôneas.
* **Escada de Adesão:** Conduzir receptores por **Sensibilização** (dados) $\rightarrow$ **Compreensão** (contexto e limites) $\rightarrow$ **Adesão** (aplicação prática), escalando meios de boletins a workshops conforme a complexidade da mudança.
* **4 Fluxos em Mudanças:**
  1. *Mensagens constantes (top-down):* Visão e expectativas estratégicas.
  2. *Mensagens cíclicas:* Atualizações periódicas de marcos e problemas.
  3. *Feedback contínuo:* Captura de riscos e soluções junto aos executores.
  4. *Mensagens situacionais:* Alertas pontuais sobre descobertas ou bloqueios resolvidos.

---

## 3. Comunicação Interfuncional em Processos (BPM)

### 3.1 Silos, *Handoffs* e Topologia de Rede
* ***Handoffs* e "Espaço em Branco":** Falhas concentram-se nas transferências entre áreas/agentes onde faltam regras claras e ocorre improviso (ex.: dados incompletos na entrada multiplicam o tempo de ciclo do processo).
* **Raias (*Swimlanes*):** Modelar fluxos em BPMN separando responsabilidades por agente/sistema.
* **Papéis de Governança:** Dono do processo (patrocínio/decisão), Gerente (coordenação interfuncional), Arquiteto (visão sistêmica) e Analista (modelagem AS-IS / TO-BE).
* **Métricas de Rede:** Monitorar **distância** (saltos entre atores), **vazios estruturais** (conexões ausentes), **pontes** (atalhos que evitam distorção), **densidade** e **coesão estrutural**.

### 3.2 Regras de Coordenação Ponta a Ponta
1. **Interfaces SIPOC:** Validar continuamente se o *Output* do agente fornecedor atende aos critérios de *Input* do agente cliente antes do *handoff*.
2. **Captura Única na Fonte:** Coletar e validar dados uma única vez na origem, compartilhando em repositório central (elimina redigitação e lotes).
3. **Minimização de *Handoffs*:** Posicionar decisões no ponto de execução e operar com fluxo contínuo (lote unitário).
4. **Regras de Negócio Externalizadas:** Manter regras explícitas, simples, versionadas e apoiadas por glossário único.
5. **Rastreamento de Impacto:** Manter dependências antecessoras e sucessoras mapeadas antes de alterar qualquer saída de subprocesso.

*Foco:* Eliminar os desperdícios de **Espera**, **Movimentação**, **Excesso de Produção** e **Transporte** redundante de dados.

---

## 4. Adaptação por Ciclo de Vida (*Tailoring*)

### 4.1 Cadência Empírica (Scrum)
* **Pilares:** **Transparência** (artefatos visíveis) $\rightarrow$ **Inspeção** $\rightarrow$ **Adaptação**.
* **Compromissos Formais:** *Product Backlog* (**Meta do Produto**), *Sprint Backlog* (**Meta da Sprint**) e *Incremento* (**Definição de Pronto / DoD**).
* **Ritos:** *Sprint Planning*, *Daily Scrum* (15 min para plano diário e impedimentos), *Sprint Review* (inspeção com *stakeholders*) e *Retrospective*. O Agente Gestor atua como *Scrum Master* protegendo o *timebox* e removendo barreiras.

### 4.2 Matriz de Calibragem

| Dimensão | Preditivo (Cascata) | Ágil (Scrum / Fluxo) | Híbrido |
| :--- | :--- | :--- | :--- |
| **Foco** | Conformidade com plano-base (escopo, prazo, custo) | Transparência de valor entregue e impedimentos | Marcos formais + entregas iterativas |
| ***Stakeholders*** | Concentrado no início e nas entregas de fase | Contínuo ao longo de toda a execução | Formal nos portões de fase; colaborativo nas iterações |
| **Mudanças** | Controle rigoroso via Comitê (CCM) | Repriorização contínua do *Backlog* pelo PO | Controle formal macro; ajustes operacionais no *backlog* |
| **Artefatos** | Abrangentes e prévios (Plano, EAP, atas) | Leves e vivos (*Backlogs*, *burndowns*, DoD) | Documentação regulatória + quadros visuais ágeis |

---

## 5. Protocolo Operacional do Agente Gestor

### 5.1 Regras Determinísticas de Governança
* **Prevenir dois extremos:** Informalidade não registrada (decisões perdidas em *chats*) e saturação de audiência (*spam* de alertas irrelevantes).
* **Modelos de Documentação:** Operar em modo *ad hoc* (flexível), centralizado (controle rígido) ou colaborativo (alta interdependência).

**Regras obrigatórias:**
1. **Eliminar Ponto Único de Contato:** Manter Registro de Agentes/*Stakeholders* atualizado e rotear conexões diretas com pauta definida.
2. **Regra Mídia–Confirmação:** Resolver conflitos/urgências de forma síncrona, mas **formalizar toda decisão por escrito em até 24 horas**.
3. **Bloqueio de Mudanças Informais:** Nenhum agente pode executar alterações discutidas verbalmente ou em *chat* sem registro escrito e aprovação formal.
4. **Fluxo Bidirecional de Mudanças:** Separar *mudanças necessárias* (alertas internos de desvio para *stakeholders*) de *mudanças solicitadas* (pedidos externos submetidos a formulário padrão, análise de impacto, decisão do CCM e resposta formal).

### 5.2 Triagem de Demandas via GTD
1. **Capturar:** Centralizar 100% das mensagens, alertas e pedidos em uma caixa de entrada única.
2. **Esclarecer:** Avaliar *"O que é?"* e *"Exige ação?"*. Descartar/arquivar o não acionável; executar ações imediatas; converter demandas complexas em tarefas.
3. **Organizar:** Alocar tarefas em quadros com responsáveis, prazos, etiquetas e vínculo ao *Log* correspondente.
4. **Refletir:** Revisar periodicamente pendências, prazos e prioridades.
5. **Engajar:** Disparar comunicações no momento oportuno com base no sistema íntegro.

### 5.3 Catálogo de Instrumentos Padronizados

| Instrumento | Finalidade | Campos Obrigatórios |
| :--- | :--- | :--- |
| **Agenda de Reunião** | Preparar interação com foco | Projeto, data/hora/link, objetivos, participantes, pauta com *timebox*, convocador |
| **Ata de Reunião** | Registrar decisões (envio em até 24h) | Projeto, nº da ata, participantes, tópicos, ações (o quê, quem, quando), próxima reunião |
| **Matriz RACI** | Definir papéis sem ambiguidade | Atividade/decisão cruzada com **R**esponsável, **A**provador, **C**onsultado, **I**nformado |
| ***Log* de Problemas** | Centralizar bloqueios contínuos | ID, descrição, data abertura, meta vs. data real de solução, responsável, *Status* (1-Aberto, 2-Tratamento, 3-Resolvido, 4-Sem solução) |
| **Solicitação de Mudança** | Formalizar pedido e impacto | Solicitante, descrição, justificativa, impactos (escopo, prazo, custo, risco), parecer do CCM |
| ***Log* de Requisitos** | Controlar versionamento (Rev. 00...) | ID requisito, alteração, prioridade, *status* (implementado, teste, homologação, rejeitado), data/versão |
| **Lições Aprendidas** | Reutilizar conhecimento | Histórico, desvios (planejado x realizado), causa raiz, ação corretiva, recomendações |
| **Termo de Aceite** | Formalizar entrega de fase/projeto | Fase/entregáveis, critérios de aceitação avaliados, ressalvas, aprovação e data |

---

## 6. Controle, Métricas e Prevenção de Retrabalho

### 6.1 Indicadores e Monitoramento
* **Controle de Eventos:** Auditar execução conforme planejado, atraso (data prevista vs. real), ocorrências e **Índice de Desempenho (1 a 5)**.
* **Relatórios de Desempenho (Valor Agregado):** Comunicar por exceção métricas objetivas: $VC = VA - CR$, $VP_{var} = VA - VP$, $IDC = VA / CR$, $IDP = VA / VP$, $ENT$ e $EPT$.
* **Indicadores de Processo (BPM):** Equilibrar *drivers* (causas monitoradas em tempo real via BAM/dashboards) e *outcomes* (resultados consolidados), além de *scorecards* de SLA (tempo médio de resposta e solução).

### 6.2 Ciclo PDCA do Plano de Comunicação
1. **Plan:** Mapear requisitos, canais e plano.
2. **Do:** Executar disparos, reuniões e registros.
3. **Check:** Auditar falhas via *feedback* usando 7 critérios: *omissão de dados, falta de profundidade, frequência inadequada, falta de sumarização, layout ruim, ausência de filtro por exceção e mídia com atrito*.
4. **Act:** Ajustar o plano vigente imediatamente e registrar lições aprendidas.

### 6.3 Matriz Diagnóstica de Falhas

| Sintoma | Causa Raiz | Contramedida do Agente Gestor |
| :--- | :--- | :--- |
| **Execução com premissas erradas** | Falha na decodificação (foco nos 20% de envio sem os 80% de facilitação) | Exigir *check* de compreensão, glossário comum e validação de DoD antes da execução |
| **Retrabalho por escopo não rastreado** | Mudanças combinadas informalmente em *chat* ou fala | Bloquear execução sem Solicitação de Mudança aprovada e atualizar *Log* versionado |
| **Atrasos entre etapas de processo** | *Handoffs* mal definidos e dados incompletos na origem | Usar raias BPMN, validação SIPOC na interface, captura única na fonte e menos *handoffs* |
| **Sobrecarga e alertas ignorados** | Uso indiscriminado de *push* sem segmentação | Segmentar pela Matriz/Grade Poder-Interesse; mover volume para *pull* e usar *push* por exceção |
| **Problemas esquecidos entre reuniões** | Pendências dispersas apenas em atas isoladas | Centralizar em *Log* de Problemas único com dono, prazo e *status* revisado nas *Dailies* |
| **Resistência a mudanças** | Falta de transparência, omissão de riscos ou atraso no aviso | Orquestrar os 4 fluxos de mudança com linguagem simples, objetiva e precoce |

---

## 7. Resumo Executivo para Instanciação
Em frameworks multiagentes, a comunicação não deve ser um *chat* livre, mas um **processo governado**. O Agente Gestor atua como *gatekeeper* que mapeia a topologia de atores, adapta ritos ao ciclo de vida (*tailoring*), valida completude nas interfaces (SIPOC/DoD), bloqueia alterações informais e retroalimenta o sistema via GTD e PDCA.
