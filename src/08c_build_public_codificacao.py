"""Etapa 8c — Planilhas cegas do segundo codificador, PÚBLICAS em data/publico/codificacao_segundo_pesquisador/.

Copia, sem alterar o conteúdo:
  data/topicos/triagem_segundo_pesquisador.csv                  -> etapa4_triagem_topicos.csv
  data/topicos/etapa5/dossie_segundo_pesquisador_etapa5.csv     -> etapa5_dossie_topicos.csv
  data/topicos/etapa5/amostra_segundo_pesquisador_etapa5.csv    -> etapa5_amostra_avaliacoes.csv

As planilhas já são cegas (sem as decisões da primeira codificadora) e o texto já vem das
cópias redigidas do passo 7. Antes de gravar, aplica a mesma checagem da etapa 8b em TODAS as
colunas: marca de app da amostra, e-mail, URL, @, telefone/CPF e data com hora. Se algo
sobrar, para sem gravar nada.

Depois de preenchidas, as planilhas voltam para data/topicos/ (mesmos nomes de origem) e o
cálculo de concordância é feito com --interrater nos scripts 12 e 13.
"""
import importlib
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

pub = importlib.import_module("08b_build_public_criticas")

DEST = C.DATA / "publico" / "codificacao_segundo_pesquisador"
ARQUIVOS = {
    C.DATA / "topicos" / "triagem_segundo_pesquisador.csv": "etapa4_triagem_topicos.csv",
    C.DATA / "topicos" / "etapa5" / "dossie_segundo_pesquisador_etapa5.csv": "etapa5_dossie_topicos.csv",
    C.DATA / "topicos" / "etapa5" / "amostra_segundo_pesquisador_etapa5.csv": "etapa5_amostra_avaliacoes.csv",
}


def checar(df, onde):
    texto = df.fillna("").astype(str).agg(" ".join, axis=1)
    alvo = pd.DataFrame({"content": texto, "at": df["at"].astype(str) if "at" in df else ""})
    pub.check(alvo, onde)


def main():
    tabelas = {}
    for origem, nome in ARQUIVOS.items():
        if not origem.exists():
            raise SystemExit(f"Falta {origem}. Rode antes os scripts 12 e 13.")
        df = pd.read_csv(origem, dtype=str, encoding="utf-8-sig", keep_default_na=False)
        checar(df, nome)
        tabelas[nome] = df
    DEST.mkdir(parents=True, exist_ok=True)
    for nome, df in tabelas.items():
        df.to_csv(DEST / nome, index=False, encoding="utf-8-sig")
        print(f"{nome}: {len(df)} linhas")


if __name__ == "__main__":
    main()
