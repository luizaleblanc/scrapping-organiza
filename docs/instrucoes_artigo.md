# Instruções e documentação metodológica para o artigo (Etapas 0 a 5)

Atualizado em 09/12/2026. Este documento consolida tudo o que foi executado no código e redigido em LaTeX da **Etapa 0 (Fases 1 e 2)** até o início da **Etapa 5** (busca, triagem, pareamento, coleta, anonimização, redação, Termos de Serviço, pré-processamento, análise de sentimento + auditoria manual, modelagem de tópicos com BERTopic, fechamento do funil manual até $N_5 = 5.653$ e exportação do corpus `[T_ID, R_ID]` para Análise Temática Reflexiva), servindo de referência auditável para continuar a escrita e fechar o manuscrito.

> **Referências de base**
> - Guia metodológico (fixo, não editar): [guia_metodologia_reviews.md](guia_artigo/guia_metodologia_reviews.md)
> - Checklist de progresso: [checklist_artigo.md](checklist_artigo.md)
> - Texto LaTeX em produção: [artigo/latex/secoes/metodologia.tex](../artigo/latex/secoes/metodologia.tex) e [artigo/latex/referencias.bib](../artigo/latex/referencias.bib)
> - Fonte única de números: `outputs/funnel_metrics*.json`

---

## 1. Convenções de escrita (baseadas no artigo-base)

Para manter unidade estilística com o artigo-base (*Padrões Enganosos em Aplicativos de Finanças Pessoais: Uma Análise de Avaliações de Usuários*), siga estas convenções ao expandir ou revisar qualquer seção em `artigo/`:

1. **Tom e voz:** português acadêmico formal, objetivo e conciso (estilo SBC). Alternar primeira pessoa do plural nas decisões metodológicas (*definimos*, *coletamos*, *retemos*, *adotamos*) com construções impessoais na descrição de procedimentos (*são registrados*, *são removidas*). Evitar adjetivos valorativos e transições longas.
2. **Estrutura interna das subseções:** abrir blocos temáticos com cabeçalhos em negrito inline (`\textbf{Strings de busca.}`, `\textbf{Critérios de elegibilidade.}`, `\textbf{Coleta das avaliações.}`), descrever critérios em prosa, acompanhados de uma tabela com justificativa (`tab:criterios`), em vez de listas numeradas `(1)`–`(6)`, e usar tabelas com `booktabs` (`\toprule`, `\midrule`, `\bottomrule`).
3. **Citações e notas de rodapé:** usar `biblatex` com estilo `authoryear` (`\textcite{...}` para citação narrativa e `\parencite{...}` para parênteses). URLs de bibliotecas, APIs e modelos vão em `\footnote{\url{...}}`. Toda referência, número e afirmação deve ser conferida nas fontes originais antes da submissão.
4. **Formatação numérica (pt-BR):** separador de milhar com ponto (`223.688`), separador decimal com vírgula (`0{,}05` no modo matemático; `68{,}5\%`). Nunca inventar números: todo dado vem de `outputs/funnel_metrics*.json`; valores ainda não gerados ficam como `[N]` acompanhados de `% TODO`.
5. **Privacidade e anonimização absoluta:** jamais incluir nomes de pessoas, nomes comerciais de aplicativos da amostra, `appId`, `trackId`, `bundleId` ou nomes de desenvolvedores em `artigo/` ou `data/publico/`. Usar somente máscaras `APP_xxx` e parafrasear qualquer trecho citado no artigo.

---

## 2. Fases 1 e 2 — Busca, triagem, coleta, privacidade e Termos de Serviço

### 2.1. O que foi executado e onde está no código

| Etapa | Scripts | Métricas (`outputs/funnel_metrics*.json`) | Texto no artigo |
|---|---|---|---|
| Busca nas duas lojas (S1–S6, top 30) | `src/01_search_google_play.py`, `src/02_search_app_store.py`, `src/config.py` | `01_google_play_search`, `02_app_store_search` | `artigo/latex/secoes/metodologia.tex` (`\subsection{Seleção dos aplicativos e coleta}`, Tabela `tab:strings`) |
| Deduplicação intraloja e triagem em cascata | `src/03_clean_stores.py`, `src/rules.py`, `src/text_norm.py` | `03_clean_google_play_store`, `03_clean_app_store` | `\subsection{Seleção dos aplicativos e coleta}` (critérios em prosa e `tab:criterios`) |
| Verificação cruzada de disponibilidade | `src/03b_check_other_store.py` | `03b_availability_check` | `\subsection{Seleção dos aplicativos e coleta}` |
| Pareamento 1:1 entre lojas e validação internacional | `src/04_cross_store_dedup.py`, `src/09b_build_market_samples.py` | `04_cross_store`, `09b_amostras_outros_idiomas`, `10_pastas_por_pais` | `\subsection{Seleção dos aplicativos e coleta}` (Tabela `tab:coleta`) |
| Coleta de avaliações (Google Play + App Store) | `src/05_scrape_google_play_reviews.py`, `src/05b_scrape_app_store_reviews.py` | `05_reviews`, `05b_app_store_reviews` | `\subsection{Seleção dos aplicativos e coleta}` (Tabela `tab:coleta`) |
| Mascaramento `APP_xxx`, redação e verificação contra vazamentos | `src/05_*.py`, `src/07_build_ai_share.py`, `src/review_redaction.py`, `src/08b_build_public_criticas.py` | `05_reviews.redactions_this_run`, `05b_app_store_reviews.redactions`, `07_ai_share` | `\subsection{Seleção dos aplicativos e coleta}` (*Anonimização, mascaramento e redação de dados*) |
| Termos de Serviço e ética | Protocolo + revisão pendente | — | `\subsection{Seleção dos aplicativos e coleta}` (*Termos de serviço e considerações éticas*, com `% TODO`) |

### 2.2. Strings de busca (S1–S6)

Buscas executadas em **22/11/2026** (corte de recência de 12 meses: **22/11/2025**), individualmente, sem consultas por marca, limitadas aos **30 primeiros resultados** por termo em cada loja:

| ID | Brasil (`pt`) | Estados Unidos (`en`) | Espanha e México (`es`) |
|---|---|---|---|
| S1 | `finanças` | `finance` | `finanzas` |
| S2 | `organizador de finanças` | `finance organizer` | `organizador de finanzas` |
| S3 | `educador de finanças` | `finance educator` | `educador de finanzas` |
| S4 | `aplicativos financeiros` | `financial apps` | `aplicaciones financieras` |
| S5 | `ia para finanças` | `ai for finance` | `ia para finanzas` |
| S6 | `organizador financeiro com ia` | `ai financial organizer` | `organizador financiero con ia` |

### 2.3. Critérios de elegibilidade e motivos de exclusão

A triagem (`src/rules.py`) aplica regras em cascata (a primeira falha registra o motivo):

1. **Conflito de interesse:** exclui o aplicativo em desenvolvimento no contexto aplicado da pesquisa (`0` removidos).
2. **Categoria:** aceita `Finanças` (`Finance` / `Finanzas`) e, na categoria `Educação` (`Education` / `Educación`), apenas aplicativos cujo título ou desenvolvedor indiquem explicitamente educação financeira (excluídos cursos/simulados de certificação profissional e *trading*). Produtividade, jogos e outras categorias são excluídos (`224` removidos no total: `180` outras categorias + `44` produtividade/jogos).
3. **Escopo funcional direto ao consumidor:** exclui, via listas auditáveis em `src/config.py` (ampliadas com equivalentes em inglês e espanhol fora do Brasil), bancos/contas digitais/maquininhas (`108`), carteiras digitais/pagamentos/remessas (`55`), *trading*/cripto/corretoras/investimentos (`127`), ferramentas B2B/contabilidade/crédito (`48`) e sinais na descrição oficial (`9`).
4. **Avaliações:** exige ao menos uma avaliação registrada (`93` removidos sem avaliações).
5. **Recência:** exige data de atualização válida nos últimos 12 meses (`0` sem data; `23` desatualizados).
6. **Disponibilidade nas duas lojas:** exige presença tanto na Google Play quanto na App Store no mesmo mercado. Aplicativos elegíveis em apenas uma loja são checados na loja complementar (`src/03b_check_other_store.py`) e submetidos às mesmas regras. O pareamento 1:1 (`src/04_cross_store_dedup.py`) segue quatro camadas (`exact`, `exact_title`, `normalized_brand`, `fuzzy_review` com aprovação humana obrigatória; `0` pares pendentes).

Total de exclusões intraloja: **687** (`290` Google Play + `397` App Store). Na validação manual dos mercados internacionais (`src/09b_build_market_samples.py`), foram removidos **4** aplicativos fora do escopo (`1` EUA, `1` Espanha, `2` México).

### 2.4. Funil verificado de busca, triagem e coleta bruta ($N_0$)

| Mercado (idioma) | Ocorr. GP / AS | Únicos GP / AS | Elegíveis GP (busca + check) | Elegíveis AS (busca + check) | Pares 2 lojas | Amostra final | Aval. GP ($N_0$) | Aval. AS ($N_0$) | Total ($N_0$) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Brasil (`pt`) | 180 / 170 | 98 / 147 | 58 (51 + 7) | 64 (46 + 18) | 40 | 40 | 223.688 | 5.467 | 229.155 |
| Estados Unidos (`en`) | 163 / 165 | 115 / 138 | 36 (25 + 11) | 42 (35 + 7) | 25 | 24 | 23.638 | 6.664 | 30.302 |
| Espanha (`es`) | 145 / 138 | 101 / 123 | 24 (24 + 0) | 35 (28 + 7) | 12 | 11 | 7.441 | 901 | 8.342 |
| México (`es`) | 144 / 141 | 106 / 122 | 34 (30 + 4) | 29 (24 + 5) | 16 | 14 | 7.911 | 2.336 | 10.247 |
| **Total** | **632 / 614** | **—** | **—** | **—** | **93** | **89** (67 distintos; 12 em >1 mercado) | **262.678** | **15.368** | **278.046** |

**Regras de coleta e limitações inerentes à fonte:**
- **Google Play (`google-play-scraper`, `Sort.NEWEST`):** no Brasil, todo o histórico acessível (`max_per_app = all`); fora do Brasil (EUA, Espanha, México), apenas notas de 1 a 3 estrelas filtradas na origem, limitadas a até 1.000 avaliações por nota e por aplicativo (máximo de 3.000 por aplicativo).
- **App Store (Apple RSS público `customerreviews`, `sortby=mostrecent`):** mantida como fonte por decisão das autoras (divergindo de Alsebayel et al., 2025), limitada tecnicamente a 10 páginas $\times$ 50 = até **500 avaliações mais recentes** por aplicativo, concatenando título e corpo.
- **Geografia em espanhol:** as lojas de Espanha e México podem retornar avaliações em espanhol oriundas de outros países; analisar sempre por mercado de coleta e idioma, sem inferir residência do avaliador.

### 2.5. Anonimização, mascaramento e redação de dados

- **Ingestão (`src/05`, `src/05b`):** política de *allowlist* retém apenas `app_mask_id`, `content`, `score`, `lang` e `at` (descartando nome do autor, foto, link e identificador da avaliação).
- **Mascaramento (`APP_xxx`):** sorteio criptograficamente aleatório (`secrets.SystemRandom`), nunca alfabético; mesma máscara reaproveitada entre lojas e países; chave armazenada exclusivamente em `data/chave_apps_mascarados_NAO_COMPARTILHAR/` (fora do git).
- **Redação camada 1 — regras determinísticas (`src/review_redaction.py`):** substitui `[EMAIL]`, `[URL]`, `[CPF]`, `[PHONE]`, `[POSSIBLE_PHONE_OR_NUMBER]`, `[HANDLE]` e nomes autodeclarados (`[NOME]`).
- **Redação camada 2 — marcas e NER (`src/07_build_ai_share.py`, `src/review_redaction.py`):** regex insensível a caixa/acentos troca marcas dos apps da amostra por `[APP]` (excluindo palavras genéricas de uso cotidiano); modelo multilíngue `Davlan/bert-base-multilingual-cased-ner-hrl` (limiar $\ge 0{,}6$, expansão para palavra inteira, blocos de até 800 caracteres) troca pessoas (`[NOME]`), outras empresas (`[MARCA]`) e lugares (`[LOCAL]`); datas truncadas ao dia (`AAAA-MM-DD`).
- **Trava contra vazamentos (`src/08b_build_public_criticas.py`):** bloqueia a geração de `data/publico/` se detectar marcas residuais, e-mail, URL, `@`, telefone, CPF ou hora na data.
- **Publicação do artigo:** trechos citados no texto devem ser parafraseados para evitar busca reversa.

### 2.6. Termos de Serviço (pendência com a orientação)

- Declarado em `artigo/latex/secoes/metodologia.tex` com base em Krotov et al. (2020) e Alsebayel et al. (2025).
- **Pendência aberta (`% TODO` no LaTeX):** confirmar com a orientação (i) a verificação formal dos Termos de Serviço da Google Play Store e (ii) se o uso do *feed* RSS público da Apple App Store permanece autorizado ou se exige ajuste frente aos Termos e Condições da Apple. Quando confirmado, atualizar o parágrafo e trocar `[~]` por `[x]` em `docs/checklist_artigo.md`.

---

## 3. Etapa 1 — Pré-processamento

### 3.1. Decisões metodológicas e implementação

Implementada em **`src/06_filter_sentiment.py`** (função `preprocess(df)`), com parâmetros centralizados em **`src/config.py`** (`MIN_WORDS = 3`, `SEED = 42`) e validada por testes unitários em **`tests/test_review_rules.py`**:

1. **Ordem no pipeline (decisão fechada):** o pré-processamento executa **antes** da análise de sentimento e do filtro por estrelas, alinhado ao [guia metodológico](guia_artigo/guia_metodologia_reviews.md) e ao funil $N_0 \to N_1 \to N_2$.
   - *Detalhe técnico importante:* a classificação de sentimento (LeIA / VADER / `pysentimiento`) continua recebendo o texto **original** (`content`) das avaliações sobreviventes a $N_1$, pois LeIA e VADER utilizam letras maiúsculas como intensificadores de polaridade; já a deduplicação exata e as etapas subsequentes (BERTopic) utilizam o texto normalizado em minúsculas (`content_clean`).
2. **Preservação do dado bruto:** `reviews_anonymized.csv` permanece intacto; todo o pré-processamento opera sobre cópia em memória.
3. **Remoção de textos vazios:** descartam-se avaliações cujo texto, após remoção de espaços nas extremidades (`strip()`), fica vazio (`removed_empty`).
4. **Definição de "unidade" e corte de extensão:** define-se **unidade textual** como **palavra separada por espaços em branco** (`str.split()`). Avaliações com **3 ou menos palavras** ($\le 3$, `MIN_WORDS = 3`) são removidas (`removed_short_le_3_words`), mantendo-se apenas relatos com 4 ou mais palavras.
5. **Normalização sem destruição lexical:** gera-se `content_clean` convertendo o texto para minúsculas e colapsando espaços múltiplos em espaço simples (`str.lower().str.split().str.join(" ")`), **sem remoção de *stopwords* e sem *stemming***, preservando o contexto semântico necessário para os *embeddings* do BERTopic.
6. **Remoção de duplicatas exatas:** dentro de cada loja e mercado, ordenam-se os registros cronologicamente (`sort_values("at")`) e removem-se duplicatas exatas em `content_clean`, mantendo-se a ocorrência mais antiga (`keep="first"`) (`removed_exact_duplicates`).
7. **Registro auditável do funil ($N_0 \to N_1$):** cada execução grava `n0_collected`, `removed_empty`, `removed_short_le_3_words`, `removed_exact_duplicates` e `n1_after_preprocessing` em `outputs/funnel_metrics*.json` sob `06_sentiment_google_play.preprocessing` e `06_sentiment_app_store.preprocessing`.

### 3.2. Contagens finais do pré-processamento ($N_0 \to N_1$)

Todos os quatro mercados consolidados em `outputs/funnel_metrics*.json`:

| Mercado / Loja | Coleta bruta ($N_0$) | Vazias | Curtas ($\le 3$ pal.) | Duplicatas exatas | Após pré-proc. ($N_1$) |
|---|---:|---:|---:|---:|---:|
| Brasil — Google Play | 223.688 | 158 | 67.507 | 5.739 | 150.284 |
| Brasil — App Store | 5.467 | 0 | 315 | 16 | 5.136 |
| **Subtotal Brasil** | **229.155** | **158** | **67.822** | **5.755** | **155.420** |
| EUA — Google Play | 23.638 | 2 | 1.664 | 20 | 21.952 |
| EUA — App Store | 6.664 | 0 | 212 | 1 | 6.451 |
| **Subtotal EUA** | **30.302** | **2** | **1.876** | **21** | **28.403** |
| Espanha — Google Play | 7.441 | 5 | 556 | 4 | 6.876 |
| Espanha — App Store | 901 | 0 | 33 | 2 | 866 |
| **Subtotal Espanha** | **8.342** | **5** | **589** | **6** | **7.742** |
| México — Google Play | 7.911 | 5 | 575 | 4 | 7.327 |
| México — App Store | 2.336 | 0 | 137 | 4 | 2.195 |
| **Subtotal México** | **10.247** | **5** | **712** | **8** | **9.522** |
| **Total geral** | **278.046** | **170** | **70.999** | **5.790** | **201.087** |

### 3.3. Contagens finais da Etapa 2 — Sentimento e filtro de criticidade ($N_1 \to N_2$)

Geradas na mesma execução de `src/06_filter_sentiment.py` (regra de interseção: nota $\le 3$ **e** sentimento negativo ou neutro; LeIA em `pt`, VADER em `en`, `pysentimiento` em `es`):

| Mercado / Loja | $N_1$ | Pos. (%) | Neu. (%) | Neg. (%) | Só estrelas ($\le 3$) | Rem. nota $> 3$ | Rem. pos. | Críticas ($N_2$) | Amostra checagem (`seed=42`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Brasil — GP | 150.284 | 68,50% (102.945) | 10,52% (15.804) | 20,98% (31.535) | 31.507 | 118.777 | 9.191 | **22.316** | 100 críticas + 100 pos. |
| Brasil — AS | 5.136 | 50,31% (2.584) | 7,50% (385) | 42,19% (2.167) | 2.595 | 2.541 | 575 | **2.020** | 100 críticas + 100 pos. |
| EUA — GP\* | 21.952 | 44,48% (9.764) | 18,43% (4.046) | 37,09% (8.142) | 21.952 | 0 | 9.764 | **12.188** | 100 críticas + 100 pos. |
| EUA — AS | 6.451 | 71,48% (4.611) | 7,81% (504) | 20,71% (1.336) | 2.574 | 3.877 | 1.176 | **1.398** | 100 críticas + 100 pos. |
| Espanha — GP\* | 6.876 | 8,30% (571) | 25,12% (1.727) | 66,58% (4.578) | 6.876 | 0 | 571 | **6.305** | 100 críticas + 100 pos. |
| Espanha — AS | 866 | 55,77% (483) | 11,43% (99) | 32,79% (284) | 299 | 567 | 17 | **282** | 100 críticas + 17 pos. |
| México — GP\* | 7.327 | 8,08% (592) | 25,07% (1.837) | 66,85% (4.898) | 7.327 | 0 | 592 | **6.735** | 100 críticas + 100 pos. |
| México — AS | 2.195 | 62,60% (1.374) | 11,75% (258) | 25,65% (563) | 545 | 1.650 | 26 | **519** | 100 críticas + 26 pos. |
| **Total geral** | **201.087** | **—** | **—** | **—** | **73.675** | **127.412** | **21.912** | **51.763** | **—** |

\*Nos mercados internacionais, a Google Play foi coletada apenas para notas de 1 a 3 estrelas (`removed_by_score_gt_3 = 0`). Além disso, observou-se na execução que `mx/google_play` compartilha grande parte das avaliações em espanhol já presentes em `es/google_play` (apenas 456 textos únicos novos em `mx/google_play` além dos 6.876 de `es/google_play`); considerar deduplicação entre ES e MX caso o BERTopic seja rodado por idioma (`es`).

### 3.4. Auditoria manual do filtro de sentimento (`06b_manual_sentiment_check`)

Realizada em `data/checagem_manual_sentimento_100.csv` (`seed = 42`, pontuada por `src/06b_manual_sentiment_check.py --score` e gravada em `outputs/funnel_metrics.json`):

- **Amostra (100 avaliações):** 50 retidas como `critica` + 50 descartadas como `removida_positiva` (nota $\le 3$), estratificadas em 34 `pt` (LeIA), 33 `en` (VADER) e 33 `es` (`pysentimiento`, sem duplicatas entre ES e MX), sendo 70 Google Play e 30 App Store.
- **Resultado global:** `40/100` erros (**40,0%**), com forte assimetria entre os estratos:
  - **Falsos positivos entre retidas como críticas:** `6/50` (**12,0%**, isto é, **88,0% de precisão** no corpus crítico que segue para o BERTopic).
  - **Falsos negativos entre removidas por sentimento positivo (nota $\le 3$):** `34/50` (**68,0%**), confirmando empiricamente a limitação de exclusão de relatos críticos com tom polido, misto ou irônico.
- **Por idioma/classificador:** `pt` (LeIA) `11/34` (**32,35%**); `es` (`pysentimiento`) `12/33` (**36,36%**); `en` (VADER) `17/33` (**51,52%**).
- **Por loja:** Google Play `26/70` (**37,14%**); App Store `14/30` (**46,67%**).

---

## 4. Etapa 3 — Modelagem de tópicos (BERTopic) e preparação da Etapa 4

### 4.1. Sincronização prévia das cópias redigidas e `data/publico/`

Antes de executar o BERTopic, foram atualizados todos os mercados para o novo funil pós-pré-processamento ($N_2 = 51.763$):
- `src/07_build_ai_share.py` (Brasil `22.316` GP / `2.020` AS; EUA `12.188` / `1.398`; Espanha `6.305` / `282`; México `6.735` / `519`);
- `src/10_build_country_folders.py` (pastas privadas por país e `apps_em_varios_paises.csv`, `12` aplicativos compartilhados);
- `src/08b_build_public_criticas.py` (`data/publico/` regenerado para os 4 países e 2 lojas, aprovado em todas as travas contra vazamento).

### 4.2. Decisões metodológicas, hiperparâmetros e versões (`src/11_bertopic.py`)

- **Entrada segura:** exclusivamente `reviews_critical_redacted.csv` (Google Play + App Store unidas por idioma), com `review_id` estável (`R00001`–`R51763`) em ordem determinística de mercado, loja, máscara, data e texto.
- **Modelagem por idioma (decisão registrada):** modelagem separada para **`pt`**, **`en`** e **`es`** (mantida opção `--juntos`), evitando que a língua domine a projeção UMAP/HDBSCAN e preservando palavras-chave semanticamente coerentes em cada idioma.
- **Deduplicação intermercados e tratamento de marcadores:** na união de Espanha e México (`es`), foram removidas **`6.300` duplicatas exatas** compartilhadas na Google Play; na entrada dos *embeddings* e vetorização, marcadores de censura (`[NOME]`, `[APP]`, `[MARCA]`, `[LOCAL]` etc.) são retirados temporariamente (mantendo o texto redigido intacto nas saídas) e o texto vai em minúsculas sem remoção de *stopwords* nem *stemming* (`1` avaliação em `pt` ficou vazia após remover marcadores e saiu). Entrada única total: **`45.462` avaliações**.
- **Hiperparâmetros e versões salvos em `outputs/funnel_metrics.json` (`11_bertopic_{pt,en,es}`):**
  - Embeddings: `paraphrase-multilingual-MiniLM-L12-v2` (`sentence-transformers` `6.3.0`)
  - UMAP (`umap-learn` `0.6.0`): `n_neighbors=15`, `n_components=5`, `min_dist=0.0`, `metric="cosine"`, `random_state=42`
  - HDBSCAN (`hdbscan` `0.8.44`): `min_cluster_size=15`, `min_samples=None` (padrão = `15`), `metric="euclidean"`, `cluster_selection_method="eom"`, `prediction_data=True`
  - BERTopic `0.17.4` (`Python` `3.14.4`): `nr_topics=None`, `top_n_words=10`
  - `CountVectorizer` (`scikit-learn` `1.9.1`): *stopwords* gramaticais por idioma (`196` `pt`, `157` `en`, `180` `es`) aplicadas **somente** na extração de palavras-chave (c-TF-IDF)
  - Coerência $c_v$ (Röder et al., 2015): implementação direta em `NumPy` `2.5.5` (`roder2015_numpy`, janela deslizante de 110 tokens e NPMI indireta sobre as 10 palavras-chave), adotada pela indisponibilidade de wheel do `gensim` para Python 3.14 no Windows
  - Visualizações interativas: `plotly` `7.2.0`

### 4.3. Resultados por idioma e funil acumulado ($N_0 \to N_4$)

| Idioma (mercados) | Redigidas | Dup. intermercados / vazias | Entrada única | Tópicos ($T$) | Outliers ($-1$) | % Outliers | $N_3$ = $N_4$ | Clusters $< 15$ | $c_v$ média (mediana) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Português (BR) | 24.336 | 0 / 1 | 24.335 | 116 | 13.824 | 56,81% | 10.511 | 0 | 0,4689 (0,4536) |
| Inglês (EUA) | 13.586 | 0 / 0 | 13.586 | 98 | 6.526 | 48,03% | 7.060 | 0 | 0,4664 (0,4305) |
| Espanhol (ES + MX) | 13.841 | 6.300 / 0 | 7.541 | 46 | 2.875 | 38,12% | 4.666 | 0 | 0,4594 (0,4396) |
| **Total** | **51.763** | **6.300 / 1** | **45.462** | **260** | **23.225** | **51,09%** | **22.237** | **0** | **—** |

**Artefatos privados gerados em `data/topicos/{pt,en,es}/`:**
- `review_topics.csv` (todas as avaliações com `review_id`, metadados, `content` redigido, `topic` e `probability`)
- `topic_info.csv` (`topic`, `n`, 10 `palavras_chave`, `c_v`)
- `representative_docs.csv` (até 5 avaliações representativas por tópico ordenadas por similaridade de cosseno ao centroide)
- `intertopic_map.html` e `similarity_matrix.html` (mapas interativos para inspeção visual)
- `triagem_topicos.csv` (planilha da Etapa 4 sem tópico `-1`, com 3 exemplos por tópico, colunas humanas `decisao`, `categoria_exclusao` e `motivo` em branco e colunas auxiliares de apoio `sugestao_ia`, `categoria_sugerida_ia` e `justificativa_ia`)

---

## 5. Etapa 4 — Inspeção manual dos tópicos, concordância e fechamento até $N_5$

### 5.1. Recorte temático e categorias oficiais de exclusão (`src/12_triage_topics.py`)

Foi adotado o **Recorte A — Dark UX estrito**, fiel a Alsebayel et al. (2025): mantêm-se apenas tópicos plausivelmente ligados a padrões enganosos (*dark patterns*), monetização opaca/abusiva, *trials* enganosos, obstrução ao cancelamento ou exclusão de conta (*Roach Motel*), publicidade intrusiva ou práticas coercitivas de privacidade/dados. As cinco categorias oficiais de exclusão (`EXCLUSION_CATEGORIES` em `src/12_triage_topics.py`) são:

1. `bugs_sincronizacao`: bugs técnicos, travamentos, erros de login/senha, falhas de sincronização bancária ou entre dispositivos e perda técnica de dados;
2. `usabilidade_funcionalidades`: problemas de usabilidade/UI, tradução incompleta, ausência de recursos e pedidos de novas funcionalidades;
3. `nao_informativas`: avaliações vagas ou genéricas (*"pior app"*, *"horrível"*, *"testando"*) ou elogios residuais sem crítica concreta;
4. `outros_idiomas`: tópicos predominantemente em idioma diferente do corpus modelado;
5. `fora_de_escopo`: assuntos alheios ao design enganoso do aplicativo (ex.: alertas de segurança emitidos por aplicativos bancários de terceiros ou atendimento genérico).

### 5.2. Resultados oficiais da triagem humana e fechamento do funil ($N_4 \to N_5$)

Triagem manual concluída nos **260 tópicos** (`data/topicos/{pt,en,es}/triagem_topicos.csv`) e consolidada por `python src/12_triage_topics.py --finalize` em `outputs/funnel_metrics.json` (`12_triage_etapa4`):

| Idioma | $N_4$ (antes) | Tópicos ($T$) | Mantidos ($T$ / aval. $N_5$) | Excluídos ($T$ / aval.) | `bugs_sincronizacao` | `usabilidade_funcionalidades` | `nao_informativas` | `fora_de_escopo` | `outros_idiomas` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Português (BR) | 10.511 | 116 | 29 / **2.594** | 87 / 7.917 | 55 / 5.851 | 24 / 1.359 | 8 / 707 | 0 / 0 | 0 / 0 |
| Inglês (EUA) | 7.060 | 98 | 21 / **2.003** | 77 / 5.057 | 48 / 3.003 | 23 / 1.578 | 5 / 451 | 1 / 25 | 0 / 0 |
| Espanhol (ES + MX) | 4.666 | 46 | 13 / **1.056** | 33 / 3.610 | 19 / 2.444 | 13 / 909 | 1 / 257 | 0 / 0 | 0 / 0 |
| **Total** | **22.237** | **260** | **63 / 5.653** | **197 / 16.584** | **122 / 11.298** | **60 / 3.846** | **14 / 1.415** | **1 / 25** | **0 / 0** |

- **Distribuição do corpus final $N_5 = 5.653$:** `5.095` avaliações da Google Play e `558` da App Store (`2.594` BR, `2.003` US, `896` ES e `160` MX), cobrindo **`51` aplicativos distintos**.
- **Arquivos exportados para a Etapa 5 (privados):** `data/topicos/{pt,en,es}/corpus_final_N5.csv` e `data/topicos/corpus_final_N5_todos.csv`, com `citacao_tag` (`[T_ID, R_ID]`) e colunas `codigos_iniciais`, `gray_high`, `gray_meso`, `gray_low`, `tema`, `observacao`.
- **Pendência remanescente da Etapa 4 (concordância):** `data/topicos/triagem_segundo_pesquisador.csv` (65 tópicos = 25%, `seed = 42`) permanece pronta para o 2º pesquisador; após preenchimento, rodar `.\.venv\Scripts\python.exe src\12_triage_topics.py --interrater` para preencher `[N]%` e $\kappa =$ `[N]` em `artigo/latex/secoes/metodologia.tex`.

---

## 6. Etapa 5 — Análise Temática Reflexiva e Ontologia de Gray et al. (2024)

### 6.1. Referencial dedutivo e Codebook (`docs/codebook_etapa5.md` e `src/13_thematic_analysis.py`)

- **Referencial aprovado:** **Recorte A estrito** — Análise Temática Reflexiva (Braun & Clarke, 2006, 2019) + árvore hierárquica oficial de **3 níveis de Gray et al. (2024, CHI '24, DOI `10.1145/3613904.3642436`)**:
  - **5 estratégias High-Level:** `Obstruction`, `Sneaking`, `Interface Interference`, `Forced Action` e `Social Engineering`;
  - **25 táticas Meso-Level** e **34 execuções Low-Level**, validadas automaticamente por `validate_gray_mapping()` em `src/13_thematic_analysis.py` conforme [codebook_etapa5.md](codebook_etapa5.md).
- **Status de evidência obrigatório (`evidencia_dark_pattern`):** `explicit` (exige `gray_high` + `gray_meso` válidos e `gray_low` opcional dentro da árvore), `insufficient_evidence` (`gray_*` vazios) ou `not_a_dark_pattern` (`gray_*` vazios).

### 6.2. Resultados consolidados da codificação humana do 1º pesquisador (`13_thematic_analysis_etapa5`)

Codificação humana concluída e validada nos **63 tópicos** (`dossie_63_topicos_N5.csv`) e nas **315 avaliações estratificadas** (`amostra_codificacao_avaliacoes_N5.csv`, `seed = 42`), consolidada por `.\.venv\Scripts\python.exe src\13_thematic_analysis.py --summarize` em `outputs/funnel_metrics.json`:

1. **Auditoria individual na amostra estratificada ($n = 315$, 5 avaliações/tópico):**
   - **`explicit`:** **150/315 (47,62%)** — `pt`: 69/145 (`47,59%`), `en`: 49/105 (`46,67%`), `es`: 32/65 (`49,23%`).
   - **`insufficient_evidence`:** **54/315 (17,14%)** — `pt`: 23, `en`: 18, `es`: 13.
   - **`not_a_dark_pattern`:** **111/315 (35,24%)** — `pt`: 53, `en`: 38, `es`: 20.
   - **Estratégias High-Level de Gray et al. (2024) nas 150 explícitas:** `Forced Action` (`76`; 50,67%), `Sneaking` (`46`; 30,67%), `Obstruction` (`24`; 16,00%), `Interface Interference` (`4`; 2,67%) e `Social Engineering` (`0`).
   - **Táticas Meso-Level (13):** `Bait and Switch` (`28`), `Roach Motel` (`24`), `Forced Continuity` (`22`), `Gamification` (`20`), `Nagging` (`19`), `Forced Communication or Disclosure` (`12`), `(De)contextualizing Cues` (`11`), `Hiding Information` (`7`), `Forced Registration` (`2`), `Bad Defaults` (`2`), `Manipulating Visual Choice Architecture` (`1`), `Feedforward Ambiguity` (`1`) e `Attention Capture` (`1`).
   - **Execuções Low-Level (11 em 71 avaliações; 79 apenas até Meso):** `Privacy Zuckering` (`12`), `Grinding` (`11`), `Immortal Accounts` (`10`), `Conflicting Information` (`9`), `Pay-to-Play` (`9`), `Dead End` (`8`), `Drip Pricing, Hidden Costs, or Partitioned Pricing` (`7`), `Information without Context` (`2`), `Disguised Ad` (`1`), `Pressured Selling` (`1`) e `Auto-Play` (`1`).

2. **Consolidação temática no corpus $N_5 = 5.653$ (`tabela_temas_etapa5.csv` e `prevalencia_temas_por_app.csv`):**
   - **50 tópicos `explicit`** (`22 pt` / `2.116` aval.; `16 en` / `1.409` aval.; `12 es` / `1.030` aval.) = **4.555 avaliações (80,58% de $N_5$)** em **48 aplicativos distintos** (de 51 em $N_5$).
   - **10 tópicos `insufficient_evidence`** = **746 avaliações (13,20% de $N_5$)**.
   - **3 tópicos `not_a_dark_pattern`** (`PT-T094`, `EN-T006`, `EN-T009`) = **352 avaliações (6,23% de $N_5$)**.

| Código do tema | Nome no artigo | Tópicos | Aval. $N_5$ (%) | Amostra explícita (`/315`) | Apps (`APP_xxx`) | Citação-âncora |
|---|---|---:|---:|---:|---:|---|
| `T2_falsa_gratuidade_paywall_bait_switch` | Falsa gratuidade, *paywalls* coercitivos e revogação de recursos | 22 | 1.733 (30,66%) | 50 (15,87%) | 40 | `[T19, R01870]` |
| `T1_armadilhas_assinatura_cancelamento` | Armadilhas de teste, renovação silenciosa e obstrução ao cancelamento | 12 | 1.337 (23,65%) | 42 (13,33%) | 37 | `[T3, R00140]` |
| `T3_publicidade_intrusiva_condicionada` | Publicidade intrusiva e condicionamento de registros por anúncios | 10 | 1.230 (21,76%) | 37 (11,75%) | 31 | `[T10, R15122]` |
| `T4_privacidade_coleta_dados_exclusao_conta` | Coleta opaca de dados sensíveis e aprisionamento de conta | 6 | 255 (4,51%) | 21 (6,67%) | 22 | `[T52, R07180]` |
| **Total mapeado** | **4 temas principais** | **50** | **4.555 (80,58%)** | **150 (47,62%)** | **48** | — |

### 6.3. Comandos pendentes apenas para a concordância do 2º pesquisador

```powershell
# Etapa 4 (após 2º pesquisador preencher data/topicos/triagem_segundo_pesquisador.csv — 65 tópicos)
.\.venv\Scripts\python.exe src\12_triage_topics.py --interrater

# Etapa 5 (após 2º pesquisador preencher data/topicos/etapa5/{dossie,amostra}_segundo_pesquisador_etapa5.csv — 15 tópicos + 78 avaliações)
.\.venv\Scripts\python.exe src\13_thematic_analysis.py --interrater
```

---

## 7. Próximos passos imediatos

1. **Etapa 6 (Resultados e limitações):** gerar gráficos/síntese de prevalência de temas por aplicativo (`prevalencia_temas_por_app.csv`) e redigir a seção de **Resultados** (1 a 3 citações parafraseadas rastreáveis `[T_ID, R_ID]` por tema, abrindo com sentimento geral e tamanho do corpus crítico) e a seção de **Limitações** (RSS limitado a 500 avaliações; ES/MX sem garantia de residência; falso negativo do filtro de sentimento; outliers do BERTopic; natureza interpretativa e percepções dos usuários).
2. **Concordância do 2º pesquisador (Etapas 4 e 5):** preencher as 3 planilhas cegas do 2º pesquisador e rodar `--interrater` em `src/12` e `src/13` para substituir os dois pares de `[N]%` / `κ = [N]` em `artigo/latex/secoes/metodologia.tex`.
3. **Pendência de orientação:** confirmar a redação de Termos de Serviço (`% TODO` em `artigo/latex/secoes/metodologia.tex`) antes da submissão.
