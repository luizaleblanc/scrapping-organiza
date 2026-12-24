# Padrões enganosos em apps de finanças pessoais: pipeline de dados

Este repositório reúne o código que coleta e prepara os dados do artigo sobre padrões enganosos (*dark patterns*) em aplicativos de finanças pessoais.

O pipeline faz quatro coisas:

1. busca apps de finanças pessoais e educação financeira na Google Play e na App Store;
2. seleciona os apps que atendem aos critérios da pesquisa;
3. coleta as avaliações públicas desses apps;
4. guarda apenas as avaliações críticas, isto é, com nota até 3 estrelas e sentimento negativo ou neutro.

## Documentação

| Documento | Conteúdo |
| --- | --- |
| [docs/fonte_original/proposta_original_organiza.pdf](docs/fonte_original/proposta_original_organiza.pdf) | Proposta original da pesquisa, ponto de partida do projeto |
| [artigo/pdf/artigo.pdf](artigo/pdf/artigo.pdf) | Versão compilada do artigo; o código-fonte LaTeX fica em [artigo/latex/](artigo/latex/) |
| [Zenodo: doi.org/10.5281/zenodo.25584764](https://doi.org/10.5281/zenodo.25584764) | Depósito versionado com as avaliações críticas mascaradas, o funil, o código, o codebook e as planilhas dos dois codificadores |
| [docs/pipeline_explicativo.md](docs/pipeline_explicativo.md) | Protocolo completo: etapas, decisões e arquivos gerados |
| [docs/alteracoes_artigo.md](docs/alteracoes_artigo.md) | Mudanças propostas para o artigo em relação à proposta original |
| [docs/checklist_artigo.md](docs/checklist_artigo.md) | Andamento do artigo, item por item |
| [docs/protocolo_codificacao_qualitativa.md](docs/protocolo_codificacao_qualitativa.md) | Como as avaliações são codificadas na análise qualitativa |

## Países pesquisados

A pesquisa usa seis termos de busca (S1 a S6), traduzidos para o idioma de cada país. As traduções mantêm o sentido das buscas aprovadas. Nenhuma busca usa nome de marca.

| País | Código | Idioma | Pasta dos dados |
| --- | --- | --- | --- |
| Brasil | `br` | Português | `data/brasil/` |
| Estados Unidos | `us` | Inglês | `data/mercados_internacionais/estados_unidos/` |
| Espanha | `es` | Espanhol | `data/mercados_internacionais/espanha/` |
| México | `mx` | Espanhol | `data/mercados_internacionais/mexico/` |

O país é escolhido pela variável `MARKET`. Sem ela, o pipeline usa o Brasil (`br`).

## Como as avaliações são coletadas

**Google Play.** A coleta usa a biblioteca `google-play-scraper`. No Brasil, são coletadas todas as avaliações que a loja disponibiliza. Nos outros países, são coletadas as avaliações de 1, 2 e 3 estrelas, até 1.000 por nota em cada app.

**App Store.** A coleta usa o feed RSS público da Apple, que mostra apenas as 500 avaliações mais recentes de cada app. A pesquisadora decidiu manter a App Store como fonte. Como os termos de uso da Apple podem restringir esse uso, a questão fica registrada como risco a verificar com a orientação.

## Como as avaliações críticas são selecionadas

Uma avaliação é crítica quando tem nota até 3 estrelas e sentimento negativo ou neutro. O sentimento é medido por uma ferramenta diferente em cada idioma:

| Idioma | Ferramenta | Regra |
| --- | --- | --- |
| Português | LeIA | descarta a avaliação se o *compound* for 0,05 ou mais |
| Inglês | VADER | descarta a avaliação se o *compound* for 0,05 ou mais |
| Espanhol | `pysentimiento` | mantém `NEG` e `NEU`; descarta `POS` |

Avaliações sem texto não interrompem o processamento.

## Como os dados são protegidos

Antes de qualquer compartilhamento, o texto das avaliações passa por censura automática, feita por regras e pelo modelo `Davlan/bert-base-multilingual-cased-ner-hrl`. Cada informação sensível vira uma etiqueta:

| Informação | Etiqueta |
| --- | --- |
| Nome de pessoa | `[NOME]` |
| Nome de app da amostra | `[APP]` |
| Outra empresa ou marca | `[MARCA]` |
| Lugar | `[LOCAL]` |
| E-mail | `[EMAIL]` |
| Telefone | `[PHONE]` |
| CPF | `[CPF]` |
| Endereço da web | `[URL]` |
| Perfil com @ | `[HANDLE]` |

Nomes de app que também são palavras comuns, como "era" e "wallet", não são censurados.

## Dados públicos

Só a pasta `data/publico/` vai para o GitHub. Ela é gerada pelo script `src/08b_build_public_criticas.py` e contém:

- `data/publico/<país>/apps.csv`: lista dos apps, identificados por códigos `APP_xxx`, com categoria e número de avaliações críticas;
- `data/publico/<país>/<google_play|app_store>/APP_xxx.csv`: avaliações críticas de cada app, até 1.500 linhas por arquivo, para que o GitHub consiga exibi-las como tabela.

Antes de gravar os arquivos, o script confere se sobrou algum nome de app, e-mail, URL, @, telefone, CPF ou horário. Se encontrar, ele para e não grava nada.

A correspondência entre os códigos `APP_xxx` e os apps reais fica em `data/chave_apps_mascarados_NAO_COMPARTILHAR/`. Essa pasta é privada e não deve ser compartilhada.

## Como executar

Instale as dependências e o LeIA uma única vez:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
git clone https://github.com/rafjaa/LeIA.git vendor/LeIA
```

Rode os scripts de `src/` a partir da pasta do projeto, na ordem numérica descrita em [docs/pipeline_explicativo.md](docs/pipeline_explicativo.md). Para outro país, defina `MARKET` antes das etapas de busca, coleta e filtro:

```powershell
$env:MARKET = "us"
```

A pasta pública é gerada sem `MARKET`:

```powershell
Remove-Item Env:MARKET -ErrorAction SilentlyContinue
python src/08b_build_public_criticas.py
```

As buscas nas lojas podem dar resultados diferentes a cada execução.

## Ética e limites

- Só são usadas avaliações públicas.
- Nome, foto e identificador de quem escreveu a avaliação não entram nos arquivos de análise.
- As datas públicas não incluem horário.
- A censura automática pode falhar. Por isso, não envie a chave dos códigos nem dados identificáveis a serviços externos.
- A App Store mostra menos avaliações que a Google Play e só as mais recentes, e o uso do feed RSS depende dos termos da Apple.

## Como citar os dados

Ferraz, L. (2026). *Deceptive Patterns in Personal Finance Apps: User Review Dataset, Coding Sheets and Analysis Pipeline* [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25584764

## Licença

O código está sob a [licença MIT](LICENSE), © 2026 Luiza Ferraz Leblanc. A licença não cobre o texto das avaliações nem os dados das lojas. Os dados públicos usam códigos e texto censurado; não tente identificar pessoas ou apps.
