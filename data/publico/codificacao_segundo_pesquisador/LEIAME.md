# Planilhas do segundo codificador

As três planilhas são cegas: não mostram as decisões da primeira codificadora. O texto das avaliações já vem censurado e os aplicativos aparecem só pelas máscaras `APP_xxx`. Preencha apenas as colunas que terminam em `_2` e não altere as outras.

| Planilha | Etapa | O que preencher |
| --- | --- | --- |
| `etapa4_triagem_topicos.csv` | Triagem de 65 tópicos | `decisao_pesquisador_2`: `manter` ou `excluir`. Se excluir, `categoria_exclusao_2`: `bugs_sincronizacao`, `usabilidade_funcionalidades`, `nao_informativas`, `outros_idiomas` ou `fora_de_escopo`. Em `motivo_2`, uma frase curta |
| `etapa5_dossie_topicos.csv` | Leitura de 15 tópicos | `codigos_indutivos_2`, `evidencia_dark_pattern_2`, `gray_high_2`, `gray_meso_2`, `gray_low_2`, `tema_candidato_2` e `memorando_2` |
| `etapa5_amostra_avaliacoes.csv` | Codificação de 78 avaliações | `codigos_iniciais_2`, `evidencia_dark_pattern_2`, `gray_high_2`, `gray_meso_2`, `gray_low_2`, `tema_2` e `observacao_2` |

Valores aceitos em `evidencia_dark_pattern_2`: `explicit` (há um mecanismo enganoso ou coercitivo descrito), `insufficient_evidence` (o relato menciona bloqueio ou perda, mas sem detalhe da interface) e `not_a_dark_pattern` (por exemplo, uma queixa só sobre o preço).

Quando a evidência for `explicit`, use nas colunas `gray_*` os nomes em inglês da ontologia de Gray et al. (2024): 5 estratégias (`Obstruction`, `Sneaking`, `Interface Interference`, `Forced Action`, `Social Engineering`), suas táticas de nível meso e, se houver, o padrão de nível baixo. A árvore completa e as regras de codificação estão em [docs/codebook_etapa5.md](../../../docs/codebook_etapa5.md) e [docs/protocolo_codificacao_qualitativa.md](../../../docs/protocolo_codificacao_qualitativa.md).

Mantenha o formato CSV em UTF-8 e devolva os três arquivos para a pesquisadora. A concordância é calculada pelos scripts `src/12_triage_topics.py --interrater` e `src/13_thematic_analysis.py --interrater`.

Arquivos gerados por `src/08c_build_public_codificacao.py`.
