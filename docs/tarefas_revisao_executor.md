# Tarefas para o executor (Claude Code): revisão crítica do artigo

Origem: revisão externa feita sobre o PDF antigo da proposta ([fonte_original/proposta_original_organiza.pdf](fonte_original/proposta_original_organiza.pdf)).
Fonte da verdade: `artigo/main.tex`, `artigo/secoes/*.tex`, `artigo/referencias.bib` e `outputs/funnel_metrics*.json`.
Conferido em 23/12/2026.

Antes de começar, siga o [CLAUDE.md](../CLAUDE.md): leia o checklist e o guia, use só números de `outputs/`, escreva `[N]` + `% TODO` quando o número não existir, não coloque nomes de apps ou pessoas em `artigo/`, não faça commit.

## 1. Pontos da revisão que o artigo atual já resolve (não mexer)

| Crítica | Situação no artigo atual |
| --- | --- |
| Sem resultados, discussão e conclusão; `[TODO: Main findings]` | Já existem `resultados.tex`, `discussao.tex` e `conclusao.tex`; os resumos em `main.tex` trazem os achados |
| Verbos no futuro de protocolo | O texto relata o estudo executado, no passado |
| `[Nota de revisão]` e seção "Decisão metodológica pendente" | Removidas; o recorte estrito (dark patterns) foi adotado |
| 9 referências com "VERIFICAR DOI" | Nenhuma ocorrência em `referencias.bib` |
| Pergunta de pesquisa sobre o design do Organiza AI | Substituída por RQ1–RQ3 sobre os relatos (`introducao.tex`) |
| Sem trabalhos relacionados | Existe `fundamentacao.tex` ("Fundamentação e Trabalhos Relacionados", 3 subseções) |
| Google Acadêmico; RENOTE e RBIE tratados como bases | A busca bibliográfica saiu do artigo |
| Metodologia, ética e ameaças em listas | Estão em prosa e tabelas; a única lista é a das RQs |
| Metodologia sem parâmetros | Há subseções com funil, limiares, seeds e tabelas (`metodologia.tex`) |
| "Replicates the protocol" | O texto diz "adapta", e as adaptações estão em `tab:adaptacoes` |
| Apps nomeados × promessa de mascaramento | Só aparecem máscaras `APP_xxx` |
| Viés de exigir presença nas duas lojas | Discutido em `limitacoes.tex` ("Seleção dos aplicativos e das plataformas") |
| Pereira (2021) citado como referência do LeIA | O LeIA cita `almeida2018` |

## 2. Pontos ainda abertos (fazer)

1. **Lacuna de pesquisa** (`introducao.tex:12`): confirmar com busca na literatura que não existe estudo equivalente. Se existir, citar e reformular a lacuna. Não afirmar sem fonte.
2. **Comparação com trabalhos anteriores** (`discussao.tex:16`): comparar os achados com Alsebayel et al. (2025) e Rakovic e Inal (2023) só depois de ler os originais, apontando onde estratégias e táticas coincidem ou divergem.
3. **Ontologia** (`metodologia.tex:279`): conferir os nomes da `tab:ontologia` com a folha de referência oficial de Gray et al. (2024).
4. **Concordância entre pesquisadores** (`metodologia.tex:245-246`, `303-305`, `limitacoes.tex:18`): preencher `[N]%` e κ quando o segundo pesquisador terminar. Se isso não acontecer, declarar revisão por pesquisadora única. Decisão das autoras: manter κ na Etapa 5 ou relatar apenas o consenso.
5. **Declaração de uso de IA** (`declaracoes.tex:11`): listar ferramentas, modelos, versões e tarefas. Só afirmar que "toda referência foi verificada" depois de conferir cada uma na fonte.
6. **Bibliografia**: remover de `referencias.bib` as entradas que não são citadas (por exemplo `pereira2021`), se não forem usadas.
7. **Pendências que dependem das autoras** (não preencher pelo executor): autores e instituição (`main.tex:19`), comitê de ética (`declaracoes.tex:5`), vínculo com a ferramenta (`declaracoes.tex:8`), URL/DOI do repositório (`declaracoes.tex:14`) e redação do trecho em `metodologia.tex:121`.

## 3. Ao terminar

- Marque os itens correspondentes em [checklist_artigo.md](checklist_artigo.md).
- Sugira um commit por item, no formato `git add` / `git commit -m "..."`, sem a linha Co-Authored-By.
