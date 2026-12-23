# Checklist do artigo (análise + escrita)

Atualizado em 09/12/2026. Segue [guia_metodologia_reviews.md](guia_artigo/guia_metodologia_reviews.md).

Legenda: `[x]` feito · `[~]` parcial · `[ ]` falta. Cada item tem **(A)** análise no código e **(B)** texto em `artigo/`. Ao concluir um item, marque-o aqui e cite o script ou o arquivo `.tex` correspondente.

## Etapa 0: busca, triagem e coleta (já feitas)

- [x] (A) Busca com 6 strings nas duas lojas e triagem por critérios ([src/01–04](../src/)).
- [x] (A) Coleta: BR com 223.688 (GP) + 5.467 (AS) avaliações de 40 apps; também US, ES e MX ([outputs/](../outputs/)).
- [x] (A) Mascaramento `APP_xxx` e redação de dados pessoais ([src/07](../src/07_build_ai_share.py), [src/review_redaction.py](../src/review_redaction.py)).
- [x] (B) Seção "Seleção de apps e coleta" em [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex) (com referências em [`artigo/latex/referencias.bib`](../artigo/latex/referencias.bib)).
- [x] (B) Declarar os Termos de Serviço e a ética da coleta (Google Play e Apple RSS): parágrafo "Termos de serviço e considerações éticas" em [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex), com dados públicos sem autenticação, intervalo entre requisições, limites de volume, uso acadêmico, minimização dos dados e a ambiguidade dos termos declarada como limitação

## Etapa 1: Pré-processamento

- [x] (A) Remover avaliações com ≤ 3 palavras e anotar a regra de "unidade" (`MIN_WORDS = 3`; unidade = palavra separada por espaço via `str.split()`; [src/config.py](../src/config.py), [src/06_filter_sentiment.py](../src/06_filter_sentiment.py), [tests/test_review_rules.py](../tests/test_review_rules.py)).
- [x] (A) Remover duplicatas exatas e textos vazios, com o N removido registrado no funil ([src/06_filter_sentiment.py](../src/06_filter_sentiment.py)).
- [x] (A) Converter para minúsculas, sem stopwords nem stemming (`content_clean` em [src/06_filter_sentiment.py](../src/06_filter_sentiment.py); sentimento roda sobre o texto original para preservar maiúsculas no LeIA/VADER).
- [x] (A) Registrar N0 → N1 em `outputs/funnel_metrics*.json` (todos os 4 mercados concluídos em [outputs/](../outputs/): `278.046 → 201.087`; BR `150.284` GP / `5.136` AS; US `21.952` / `6.451`; ES `6.876` / `866`; MX `7.327` / `2.195`).
- [x] (B) Parágrafo de pré-processamento (redigido com Tabela `tab:preprocessamento` em [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex) e documentado em [`docs/instrucoes_artigo.md`](instrucoes_artigo.md)).
- [x] O pré-processamento roda antes do filtro ([src/06_filter_sentiment.py](../src/06_filter_sentiment.py), [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex), [`docs/instrucoes_artigo.md`](instrucoes_artigo.md)).

## Etapa 2: Sentimento e filtro

- [x] (A) Ferramenta por idioma: LeIA (pt), VADER (en), pysentimiento (es) ([src/06](../src/06_filter_sentiment.py)).
- [x] (A) Limiar declarado: compound < 0,05; para es, os rótulos NEG/NEU.
- [x] (A) Regra de **interseção**: nota ≤ 3 **E** sentimento negativo ou neutro.
- [x] (A) Contagens pós-pré-processamento: BR `22.316` GP / `2.020` AS; US `12.188` / `1.398`; ES `6.305` / `282`; MX `6.735` / `519` (total `51.763` críticas em [outputs/](../outputs/)).
- [x] (A) N que o filtro só por estrelas reteria (`stars_only_le_3` em [src/06](../src/06_filter_sentiment.py): BR `31.507` GP / `2.595` AS; US `21.952` / `2.574`; ES `6.876` / `299`; MX `7.327` / `545`; total `73.675`).
- [x] (A) Checagem manual de 100 avaliações com a taxa de erro ([`data/checagem_manual_sentimento_100.csv`](../data/checagem_manual_sentimento_100.csv), [src/06b_manual_sentiment_check.py](../src/06b_manual_sentiment_check.py), `06b_manual_sentiment_check` em [outputs/funnel_metrics.json](../outputs/funnel_metrics.json): `seed=42`, erro global `40,0%` [40/100]; apenas `12,0%` de falsos positivos entre críticas [6/50; precisão `88,0%`] vs. `68,0%` de falsos negativos entre removidas positivas [34/50]; por idioma: `pt` `32,35%`, `es` `36,36%`, `en` `51,52%`).
- [x] (B) Parágrafo de sentimento com a frase de limitação (concluído com Tabela `tab:sentimento`, taxa de erro da checagem manual e referências em [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex)).

## Etapa 3: BERTopic

- [x] Decidir se cada mercado ou idioma é modelado separadamente ou em conjunto (decisão: **separado por idioma** — `pt`, `en`, `es` — com deduplicação de `6.300` duplicatas exatas ES/MX na Google Play; opção `--juntos` mantida em [src/11_bertopic.py](../src/11_bertopic.py); documentado em [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex) e [`docs/instrucoes_artigo.md`](instrucoes_artigo.md)).
- [x] (A) Script [src/11_bertopic.py](../src/11_bertopic.py) com embeddings multilíngues (`paraphrase-multilingual-MiniLM-L12-v2`) e `random_state=42` (testado em [tests/test_review_rules.py](../tests/test_review_rules.py); dependências em [requirements.txt](../requirements.txt)).
- [x] (A) Hiperparâmetros e versões salvos em [`outputs/funnel_metrics.json`](../outputs/funnel_metrics.json) (`11_bertopic_pt`, `11_bertopic_en`, `11_bertopic_es`).
- [x] (A) Exportar tópicos, palavras-chave, avaliações representativas, mapa e matriz (`data/topicos/{pt,en,es}/`: `review_topics.csv`, `topic_info.csv`, `representative_docs.csv`, `intertopic_map.html`, `similarity_matrix.html`).
- [x] (A) Coerência c_v por tópico (`roder2015_numpy`, 10 palavras-chave: `pt` `0,4689` [116 tópicos], `en` `0,4664` [98 tópicos], `es` `0,4594` [46 tópicos]; gravado em `topic_info.csv` e [`outputs/funnel_metrics.json`](../outputs/funnel_metrics.json)).
- [x] (B) Parágrafo do BERTopic (redigido com Tabela `tab:bertopic` e referências `grootendorst2022`, `egger2022`, `roder2015` em [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex) e [`artigo/latex/referencias.bib`](../artigo/latex/referencias.bib)).

## Etapa 4: Inspeção dos tópicos

- [x] (A) Outliers (−1) removidos e N registrado (`23.225` outliers: `pt` `13.824` [56,81%], `en` `6.526` [48,03%], `es` `2.875` [38,12%] → `N3 = 22.237`; [src/11_bertopic.py](../src/11_bertopic.py), [`outputs/funnel_metrics.json`](../outputs/funnel_metrics.json)).
- [x] (A) Clusters < 15 removidos, com n e c_v média (`0` clusters / `0` avaliações devido a `min_cluster_size = 15` no HDBSCAN → `N4 = 22.237`; [`outputs/funnel_metrics.json`](../outputs/funnel_metrics.json)).
- [x] Definir as categorias de exclusão conforme a pergunta de pesquisa (**Recorte A — Dark UX estrito**, fiel a Alsebayel et al., 2025; 5 categorias oficiais: `bugs_sincronizacao`, `usabilidade_funcionalidades`, `nao_informativas`, `outros_idiomas`, `fora_de_escopo` em [src/12_triage_topics.py](../src/12_triage_topics.py), [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex) e [`docs/instrucoes_artigo.md`](instrucoes_artigo.md)).
- [x] (A) Planilha de triagem com decisão e motivo (`data/topicos/{pt,en,es}/triagem_topicos.csv` 100% revisadas manualmente nos 260 tópicos: `63` mantidos [`29 pt`, `21 en`, `13 es`] e `197` excluídos [`87 pt`, `77 en`, `33 es`]; validadas por [src/12_triage_topics.py](../src/12_triage_topics.py) `--finalize`).
- [~] (A) Revisão por um segundo pesquisador e concordância (planilha cega `data/topicos/triagem_segundo_pesquisador.csv` gerada com `65` tópicos [25% estratificados: `29 pt`, `24 en`, `12 es`, `seed = 42`] e cálculo pronto em [src/12_triage_topics.py](../src/12_triage_topics.py) `--interrater`; aguarda preenchimento do 2º pesquisador ou declaração de revisora única).
- [x] (A) Funil fechando até N5 (`N4 = 22.237 → -16.584 → N5 = 5.653` avaliações [`2.594 pt`, `2.003 en`, `1.056 es`; `51` apps] gravado em `12_triage_etapa4` de [`outputs/funnel_metrics.json`](../outputs/funnel_metrics.json)).
- [~] (B) Parágrafo e tabela do funil (todos os números de exclusão por categoria e `N5 = 5.653` preenchidos em [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex) e Tabela `tab:funil`; restam apenas `[N]%` e `κ = [N]` da concordância do 2º pesquisador).

## Etapa 5: Análise temática

- [x] Definir o referencial dedutivo (**Recorte A puro — Ontologia estrita de 3 níveis de Gray et al., 2024** + Análise Temática Reflexiva de Braun e Clarke, 2006, 2019, com classificação explícita `explicit` / `insufficient_evidence` / `not_a_dark_pattern`; formalizado em [`docs/codebook_etapa5.md`](codebook_etapa5.md), [src/13_thematic_analysis.py](../src/13_thematic_analysis.py) e [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex)).
- [x] (A) Exportar o corpus com `[T_ID, R_ID]` (`data/topicos/{pt,en,es}/corpus_final_N5.csv` e `data/topicos/corpus_final_N5_todos.csv`, `5.653` avaliações em `63` tópicos com `citacao_tag`, gerados por [src/12_triage_topics.py](../src/12_triage_topics.py) `--finalize`).
- [~] (A) Codificação indutiva, depois dedutiva, e consolidação em equipe (codificação humana do 1º pesquisador **100% concluída e validada** nos `63` tópicos de `dossie_63_topicos_N5.csv` e nas `315` avaliações de `amostra_codificacao_avaliacoes_N5.csv`; falta apenas a revisão cega de 25% pelo 2º pesquisador [`15` tópicos e `78` avaliações] via [src/13_thematic_analysis.py](../src/13_thematic_analysis.py) `--interrater`).
- [x] (A) Tabela de temas com tema, códigos, n, % e exemplo (`data/topicos/etapa5/tabela_temas_etapa5.csv` e `prevalencia_temas_por_app.csv` gerados por [src/13_thematic_analysis.py](../src/13_thematic_analysis.py) `--summarize` e registrados em `13_thematic_analysis_etapa5` de [`outputs/funnel_metrics.json`](../outputs/funnel_metrics.json): `4` temas em `50` tópicos explícitos [`4.555` avaliações; `80,58%` de `N5`; `48` apps] e `150/315` [`47,62%`] explícitas na amostra).
- [~] (B) Parágrafo da análise temática (método, ontologia `tab:ontologia` e adaptações em [`artigo/latex/secoes/metodologia.tex`](../artigo/latex/secoes/metodologia.tex); a tabela de temas `tab:temas` nomes da ontologia conferidos com Gray et al. (2024) em 23/12/2026; os exemplos parafraseados foram para [`artigo/latex/secoes/resultados.tex`](../artigo/latex/secoes/resultados.tex); concordância do 2º pesquisador calculada em 23/12/2026 com `src/12_triage_topics.py --interrater` e `src/13_thematic_analysis.py --interrater`; falta adjudicar as 24 divergências em `data/topicos/adjudicacao_divergencias.csv`).

## Etapa 6: Resultados e limitações

- [x] (A) Prevalência de temas por app e gráficos ([src/14_results_etapa6.py](../src/14_results_etapa6.py): `APP_026` concentra `1.725` das `4.555` avaliações mapeadas [`37,87%`]; análise de sensibilidade sem ele; tabelas e figura em [`artigo/latex/tabelas/`](../artigo/latex/tabelas/); métricas em `14_results_etapa6` de [`outputs/funnel_metrics.json`](../outputs/funnel_metrics.json)).
- [x] (B) Resultados por tema, com citações rastreáveis ([`artigo/latex/secoes/resultados.tex`](../artigo/latex/secoes/resultados.tex), com paráfrases marcadas `[T_ID, R_ID]` e apps como `APP_xxx`).
- [~] (B) Limitações ([`artigo/latex/secoes/limitacoes.tex`](../artigo/latex/secoes/limitacoes.tex): RSS, ES/MX, filtro de sentimento, BERTopic, concentração, codificação; resta preencher `[N]%` e `κ` depois do 2º pesquisador).

## Estrutura do artigo

- [x] Resumo e Abstract com números de `outputs/` ([`artigo/latex/main.tex`](../artigo/latex/main.tex)).
- [~] Introdução ([`artigo/latex/secoes/introducao.tex`](../artigo/latex/secoes/introducao.tex); lacuna ajustada em 23/12/2026 após busca na web; `% TODO` conferir a referência de Alenazi e Sas, trocar `[CITAR Alenazi e Sas]` e repetir a busca em ACM DL e Scopus).
- [x] Fundamentação teórica ([`artigo/latex/secoes/fundamentacao.tex`](../artigo/latex/secoes/fundamentacao.tex)).
- [~] Discussão ([`artigo/latex/secoes/discussao.tex`](../artigo/latex/secoes/discussao.tex); comparação com Rakovic e Inal (2023) escrita a partir do resumo; `% TODO` conferir no texto completo e comparar com Alsebayel et al. (2025)).
- [x] Conclusão ([`artigo/latex/secoes/conclusao.tex`](../artigo/latex/secoes/conclusao.tex)).
- [~] Declarações ([`artigo/latex/secoes/declaracoes.tex`](../artigo/latex/secoes/declaracoes.tex); faltam comitê de ética, vínculo de conflito de interesse, ferramentas de IA e URL do repositório; o funil agregado já está em `data/publico/funil.json`).
- [x] Referências com DOI conferido no Crossref ([`artigo/latex/referencias.bib`](../artigo/latex/referencias.bib)).
- [ ] Título, autores e instituição (placeholders em `main.tex`).
- [ ] Preencher `[N]%` e `κ` das Etapas 4 e 5: as planilhas do 2º pesquisador (`triagem_segundo_pesquisador.csv`, `dossie_segundo_pesquisador_etapa5.csv`, `amostra_segundo_pesquisador_etapa5.csv`) existem, mas estão em branco; depois rodar `12_triage_topics.py --interrater` e `13_thematic_analysis.py --interrater`.

## Reprodutibilidade (antes de submeter)

- [x] Funil fechando em todas as etapas (aritmética conferida: `278.046 → 201.087 → 51.763 → 45.462 → 22.237 → 5.653`; 37 números do `.tex` batem com `outputs/funnel_metrics.json`).
- [x] Semente e hiperparâmetros registrados (seção de metodologia, `tab:bertopic`).
- [~] Material suplementar pronto (`data/publico/` e o funil agregado em [`data/publico/funil.json`](../data/publico/funil.json), regravado por [src/08_build_public_data.py](../src/08_build_public_data.py) `--so-funil` sem identificadores; faltam o URL ou DOI do repositório e decidir se `outputs/funnel_metrics_{us,es,mx}.json` também vão como suplemento).
- [~] Nenhum nome de pessoa ou app real em `artigo/` nem em `data/publico/` (`artigo/` limpo, reconferido por busca dos nomes privados em `artigo/` e em `data/publico/funil.json`; em `data/publico/` a troca de marcas genéricas e de apps fora da amostra foi corrigida em [src/review_redaction.py](../src/review_redaction.py) e [src/07_build_ai_share.py](../src/07_build_ai_share.py) `--so-marcas`, com `data/publico/` regravado por [src/08b](../src/08b_build_public_criticas.py); restam só expressões comuns em minúsculas, como "meu dinheiro", e a conferência de outros apps citados por avaliadores).
