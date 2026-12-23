# Codebook da Etapa 5 — Análise Temática Reflexiva e Ontologia de Gray et al. (2024)

Atualizado em 09/12/2026. Documento de referência operacional para a codificação qualitativa humana sobre o corpus final **$N_5 = 5.653$ avaliações** (`63` tópicos mantidos: `29 pt`, `21 en`, `13 es`; `51` aplicativos distintos mascarados como `APP_xxx`), adotando o **Recorte A — Dark UX estrito**, fiel a Alsebayel et al. (2025).

> **Princípio de integridade científica:** As colunas auxiliares terminadas em `_ia` nas planilhas de trabalho servem **exclusivamente** como pré-organização não vinculante sobre cópias redigidas. O script `src/13_thematic_analysis.py` **nunca** copia colunas `*_ia` para as colunas oficiais humanas. Toda decisão de código, evidência, mapeamento ontológico e tema exige validação humana e consolidação consensual entre os pesquisadores.

---

## 1. Fases da Análise Temática Reflexiva (Braun & Clarke, 2006, 2019)

1. **Familiarização:** leitura imersiva dos 63 tópicos mantidos (`data/topicos/etapa5/dossie_63_topicos_N5.csv`) e da amostra estratificada de avaliações (`data/topicos/etapa5/amostra_codificacao_avaliacoes_N5.csv`, `seed = 42`), registrando memorandos analíticos.
2. **Codificação inicial (indutiva):** formulação de rótulos descritivos curtos em português (`codigos_iniciais` / `codigos_indutivos`, separados por `; `) capturando a experiência concreta relatada pelo usuário, sem inferir a intenção oculta do desenvolvedor.
3. **Mapeamento dedutivo (Gray et al., 2024):** classificação do status de evidência (`evidencia_dark_pattern`) e, quando `explicit`, atribuição hierárquica estrita aos níveis **High-Level** (`gray_high`), **Meso-Level** (`gray_meso`) e, quando o relato trouxer detalhe suficiente de interface, **Low-Level** (`gray_low`).
4. **Revisão de temas candidatos:** comparação transversal entre português, inglês e espanhol, verificando coesão interna e distinção externa dos agrupamentos temáticos.
5. **Definição, nomeação e consolidação em equipe:** revisão independente de subamostra cega de 25% pelo 2º pesquisador (`codificacao_segundo_pesquisador_etapa5.csv`), cálculo de concordância (`--interrater`), resolução consensual das divergências e fechamento das tabelas de temas e prevalência por aplicativo (`--summarize`).

---

## 2. Regra de Evidência (`evidencia_dark_pattern`)

Mesmo dentro dos 63 tópicos mantidos na Etapa 4, avaliações individuais variam em especificidade. Classifique obrigatoriamente `evidencia_dark_pattern` em um dos três valores:

| Valor | Quando aplicar | Campos `gray_high` / `gray_meso` / `gray_low` |
|---|---|---|
| `explicit` | A avaliação descreve uma prática, fluxo ou elemento concreto de interface enganoso, coercitivo, assimétrico, oculto ou obstrutivo (ex.: cobrança após cancelamento, *trial* convertido sem aviso, ausência de botão de cancelar/excluir conta, anúncio obrigatório que desvia para pagamento, propaganda em plano pago vendido sem anúncios, exigência opaca de dados sensíveis). | `gray_high` e `gray_meso` **obrigatórios**; `gray_low` preenchido quando aplicável na árvore abaixo (ou vazio quando o padrão meso não possui subtipo baixo ou o relato não especifica o meio visual exato). |
| `insufficient_evidence` | O relato indica prejuízo financeiro ou bloqueio (ex.: *"comprei o Pro e ainda não liberou"*, *"deu erro na assinatura"*), mas o texto não permite distinguir falha técnica de sincronização de compra vs. prática enganosa deliberada. | Deixar `gray_high`, `gray_meso` e `gray_low` **vazios**. |
| `not_a_dark_pattern` | A avaliação expressa apenas discordância com o preço ou modelo comercial transparente (ex.: *"acho caro pagar mensalidade"*, *"preferia que fosse 100% grátis"*), bug funcional isolado ou comentário genérico sem mecanismo manipulativo. | Deixar `gray_high`, `gray_meso` e `gray_low` **vazios**. |

---

## 3. Ontologia Hierárquica Oficial de Gray et al. (2024, CHI '24)

Os nomes abaixo reproduzem **literalmente** a folha de referência oficial publicada por Gray, Santos, Bielova e Mildner (2024, DOI `10.1145/3613904.3642436`). O validador de `src/13_thematic_analysis.py` aceita exclusivamente combinações respeitando esta árvore (`High-Level → Meso-Level → Low-Level`):

### 3.1. `Obstruction` (Obstrução — dificultar fluxos contrários ao interesse comercial)
| Meso-Level (`gray_meso`) | Low-Level válidos (`gray_low`) | Critério operacional em apps financeiros |
|---|---|---|
| `Roach Motel` | `Immortal Accounts`, `Dead End` *(ou vazio)* | Fácil assinar/cadastrar, mas difícil cancelar ou sair. Usar `Immortal Accounts` quando não há opção funcional para excluir a conta/dados; usar `Dead End` quando o link/fluxo de cancelamento ou suporte trava, some ou leva a beco sem saída. |
| `Creating Barriers` | `Price Comparison Prevention`, `Intermediate Currency` *(ou vazio)* | Barreiras artificiais para comparar planos/preços ou uso de créditos intermediários que mascaram custo real. |
| `Adding Steps` | `Privacy Maze` *(ou vazio)* | Labirinto de telas/etapas desnecessárias para exercer direitos de privacidade, reembolso ou configuração. |

### 3.2. `Sneaking` (Furtividade — ocultar, atrasar ou disfarçar informações/custos)
| Meso-Level (`gray_meso`) | Low-Level válidos (`gray_low`) | Critério operacional em apps financeiros |
|---|---|---|
| `Bait and Switch` | `Disguised Ad` *(ou vazio)* | Anunciar/entregar uma proposta (app gratuito, função inclusa, plano Pro sem anúncios, licença vitalícia) e substituí-la unilateralmente por cobrança, remoção de backup gratuito ou exibição de anúncios. Usar `Disguised Ad` quando publicidade imita conteúdo/botão funcional. |
| `Hiding Information` | `Sneak into Basket`, `Drip Pricing, Hidden Costs, or Partitioned Pricing`, `Reference Pricing` *(ou vazio)* | Ocultação de custos ou termos relevantes até etapas tardias (ex.: baixar e preencher cadastro completo em app divulgado como grátis para só então descobrir assinatura obrigatória → `Drip Pricing, Hidden Costs, or Partitioned Pricing`). |
| `(De)contextualizing Cues` | `Conflicting Information`, `Information without Context` *(ou vazio)* | Informações contraditórias ou fora de contexto (ex.: destacar preço mensal equivalente quando a cobrança real é anual à vista; omitir que o fim do *trial* bloqueia 100% da consulta aos próprios dados). |

### 3.3. `Interface Interference` (Interferência na Interface — manipular arquitetura de escolha)
| Meso-Level (`gray_meso`) | Low-Level válidos (`gray_low`) | Critério operacional em apps financeiros |
|---|---|---|
| `Manipulating Visual Choice Architecture` | `False Hierarchy`, `Visual Prominence`, `Bundling`, `Pressured Selling` *(ou vazio)* | Destaque visual assimétrico para o botão de assinatura paga, venda casada ou pressão repetitiva de upgrade. |
| `Bad Defaults` | *(sem subtipo Low-Level)* | Opções pré-selecionadas desfavoráveis ao usuário (renovação ou compartilhamento ativados por padrão). |
| `Emotional or Sensory Manipulation` | `Cuteness`, `Positive or Negative Framing` *(ou vazio)* | Enquadramento emocional/culpabilizador sobre descontrole financeiro para induzir compra. |
| `Trick Questions` | *(sem subtipo Low-Level)* | Redação ambígua ou duplas negativas em telas de aceite/cancelamento. |
| `Choice Overload` | *(sem subtipo Low-Level)* | Excesso deliberado de opções/configurações confundindo a decisão do usuário. |
| `Hidden Information` | *(sem subtipo Low-Level)* | Informações críticas escondidas visualmente (letras miúdas, baixo contraste). |
| `Language Inaccessibility` | `Wrong Language`, `Complex Language` *(ou vazio)* | Termos contratuais/financeiros em outro idioma ou jargão inacessível em fluxos críticos de cobrança/privacidade. |
| `Feedforward Ambiguity` | *(sem subtipo Low-Level)* | Falta de clareza sobre a consequência financeira/contratual de clicar em um botão (ex.: iniciar *trial* pago sem perceber). |

### 3.4. `Forced Action` (Ação Forçada — coagir ações ou exposição de dados para acessar funções)
| Meso-Level (`gray_meso`) | Low-Level válidos (`gray_low`) | Critério operacional em apps financeiros |
|---|---|---|
| `Nagging` | *(sem subtipo Low-Level)* | Interrupções repetitivas (pop-ups de anúncios ou de upgrade a cada clique, *prompts* obrigatórios de avaliação 5 estrelas) que interrompem o registro de gastos. |
| `Forced Continuity` | *(sem subtipo Low-Level)* | Continuidade forçada de cobrança recorrente após término de *free trial* sem aviso claro ou manutenção de débitos após pedido de cancelamento/desinstalação. |
| `Forced Registration` | *(sem subtipo Low-Level)* | Obrigar criação de conta/cadastro completo ou vinculação de método de pagamento antes de permitir conhecer o app. |
| `Forced Communication or Disclosure` | `Privacy Zuckering`, `Friend Spam`, `Address Book Leeching`, `Social Pyramid` *(ou vazio)* | Coleta excessiva/coercitiva de CPF, dados pessoais ou permissões sensíveis sem finalidade clara (`Privacy Zuckering`) ou envio/compartilhamento abusivo de mensagens. |
| `Gamification` | `Pay-to-Play`, `Grinding` *(ou vazio)* | Condicionar funções essenciais (registrar despesas, consultar histórico, criar mais de 1–3 contas) a pagamento obrigatório (`Pay-to-Play`) ou à execução repetitiva de tarefas/vídeos publicitários por lançamento (`Grinding`). |
| `Attention Capture` | `Auto-Play` *(ou vazio)* | Reprodução automática intrusiva de mídia/vídeos publicitários. |

### 3.5. `Social Engineering` (Engenharia Social — explorar pressões sociais, urgência ou vergonha)
| Meso-Level (`gray_meso`) | Low-Level válidos (`gray_low`) | Critério operacional em apps financeiros |
|---|---|---|
| `Scarcity and Popularity Claims` | `High Demand`, `Low Stock` *(ou vazio)* | Alegações artificiais de vagas/ofertas escassas. |
| `Social Proof` | `Endorsements and Testimonials`, `Parasocial Pressure`, `Activity Messages` *(ou vazio)* | Provas sociais ou mensagens de atividade fabricadas/manipulativas. |
| `Urgency` | `Countdown Timer`, `Limited Time Message` *(ou vazio)* | Cronômetros ou ofertas "por tempo limitado" pressionando assinatura imediata. |
| `Shaming` | `Confirmshaming` *(ou vazio)* | Botões de recusa que ridicularizam ou culpam o usuário (ex.: *"Não quero organizar minha vida financeira"*). |
| `Personalization` | *(sem subtipo Low-Level)* | Personalização opaca explorando vulnerabilidades financeiras do perfil. |

---

## 4. Temas Candidatos Iniciais (para revisão humana)

Os quatro temas abaixo são **hipóteses organizadoras iniciais** derivadas da leitura transversal dos 63 tópicos (`pt`, `en`, `es`) e estão registrados apenas nas colunas auxiliares `tema_sugerido_ia`. Os pesquisadores devem fundir, dividir, renomear ou criar novos temas livremente nas colunas humanas `tema_candidato` / `tema`:

1. **`T1_armadilhas_assinatura_cancelamento`** — *Armadilhas de período de teste, renovação silenciosa e obstrução ao cancelamento* (predomínio de `Forced Continuity` e `Obstruction > Roach Motel`).
2. **`T2_falsa_gratuidade_paywall_bait_switch`** — *Falsa gratuidade, paywalls coercitivos e revogação de recursos adquiridos* (predomínio de `Sneaking > Bait and Switch`, `Hiding Information > Drip Pricing, Hidden Costs, or Partitioned Pricing` e `Forced Action > Gamification > Pay-to-Play`).
3. **`T3_publicidade_intrusiva_condicionada`** — *Publicidade intrusiva, condicionamento de registros por anúncios e interrupção forçada* (predomínio de `Forced Action > Nagging`, `Gamification > Grinding` e `Sneaking > Bait and Switch` em planos pagos com anúncios).
4. **`T4_privacidade_coleta_dados_exclusao_conta`** — *Coleta opaca de dados sensíveis e aprisionamento de conta* (predomínio de `Obstruction > Roach Motel > Immortal Accounts` e `Forced Communication or Disclosure > Privacy Zuckering`).

---

## 5. Regras de Citação e Privacidade

- Toda avaliação é referenciada por seu identificador composto **`[T_ID, R_ID]`** + idioma (ex.: `[T7, R00024]` em `pt`).
- Nas planilhas privadas (`data/topicos/etapa5/`), o texto redigido (`[NOME]`, `[APP]`, `[MARCA]`, `[LOCAL]`) é mantido intacto para auditoria.
- No manuscrito (`artigo/`), **toda citação ilustrativa deve ser parafraseada** (preservando o sentido e o identificador `[T_ID, R_ID]` + máscara `APP_xxx` quando pertinente, mas impedindo busca reversa literal nas lojas).
