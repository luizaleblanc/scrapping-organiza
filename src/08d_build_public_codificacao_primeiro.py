"""Etapa 8d — Planilhas da primeira codificadora, PÚBLICAS em data/publico/codificacao_primeiro_pesquisador/.

Copia, com nomes únicos (o Zenodo não aceita dois arquivos com o mesmo nome):
  data/topicos/pt/triagem_topicos.csv                     -> triagem_topicos.csv
  data/topicos/en/triagem_topicos.csv                     -> en_triagem_topicos.csv
  data/topicos/es/triagem_topicos.csv                     -> es_triagem_topicos.csv
  data/topicos/etapa5/dossie_63_topicos_N5.csv            -> etapa5_dossie_63_topicos.csv
  data/topicos/etapa5/amostra_codificacao_avaliacoes_N5.csv -> etapa5_amostra_315_avaliacoes.csv

Os originais em data/topicos/ não mudam de nome, porque os scripts 11, 12 e 13 os leem por esse caminho.
Nomes de apps da amostra que passaram pela redação do passo 7 são trocados por [APP] em todas as
colunas de texto. Depois, a mesma checagem da etapa 8b roda coluna a coluna (marca de app, e-mail, URL,
@, telefone/CPF, data com hora); se algo sobrar, para sem gravar nada.
"""
import importlib
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

pub = importlib.import_module("08b_build_public_criticas")
BRANDS = importlib.import_module("07_build_ai_share").BRANDS

T = C.DATA / "topicos"
DEST = C.DATA / "publico" / "codificacao_primeiro_pesquisador"
ARQUIVOS = {
    T / "pt" / "triagem_topicos.csv": "triagem_topicos.csv",
    T / "en" / "triagem_topicos.csv": "en_triagem_topicos.csv",
    T / "es" / "triagem_topicos.csv": "es_triagem_topicos.csv",
    T / "etapa5" / "dossie_63_topicos_N5.csv": "etapa5_dossie_63_topicos.csv",
    T / "etapa5" / "amostra_codificacao_avaliacoes_N5.csv": "etapa5_amostra_315_avaliacoes.csv",
}


def censurar(df):
    n = 0
    for c in df.columns:
        antes = df[c]
        df[c] = antes.map(lambda t: BRANDS.sub("[APP]", t) if BRANDS is not None else t)
        n += int((antes != df[c]).sum())
    return df, n


def checar(df, onde):
    for c in df.columns:  # coluna a coluna: juntar colunas cria falsos positivos
        alvo = pd.DataFrame({"content": df[c], "at": df["at"] if "at" in df else ""})
        pub.check(alvo, f"{onde} [{c}]")


def main():
    tabelas = {}
    for origem, nome in ARQUIVOS.items():
        if not origem.exists():
            raise SystemExit(f"Falta {origem}.")
        df = pd.read_csv(origem, dtype=str, encoding="utf-8-sig", keep_default_na=False)
        df, n = censurar(df)
        checar(df, nome)
        tabelas[nome] = (df, n)
    DEST.mkdir(parents=True, exist_ok=True)
    for nome, (df, n) in tabelas.items():
        df.to_csv(DEST / nome, index=False, encoding="utf-8-sig")
        print(f"{nome}: {len(df)} linhas, {n} célula(s) censurada(s)")


if __name__ == "__main__":
    main()
