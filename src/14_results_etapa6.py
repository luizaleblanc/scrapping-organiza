"""Etapa 14 — Resultados (Etapa 6 do guia): prevalência dos temas por mercado, app e loja.

Lê a codificação humana já consolidada (não recodifica nada):
  data/topicos/etapa5/dossie_63_topicos_N5.csv           tópico -> tema e nível de evidência
  data/topicos/corpus_final_N5_todos.csv                 as 5.653 avaliações de N5 com [T_ID, R_ID]
  data/topicos/etapa5/amostra_codificacao_avaliacoes_N5.csv   amostra de 315 avaliações codificadas
  outputs/funnel_metrics*.json                           sentimento de N1 por mercado e loja

Grava:
  data/topicos/etapa6/*.csv                              tabelas de trabalho (apps só com máscara APP_xxx)
  outputs/funnel_metrics.json  ->  14_results_etapa6     números citados no texto
  artigo/latex/tabelas/*.tex                                   tabelas e figura incluídas por artigo/latex/secoes/resultados.tex

Os .tex são gerados daqui, então os números do artigo não podem divergir de outputs/.
Uso: python src/14_results_etapa6.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
from rules import update_metrics, write_csv  # noqa: E402

ETAPA5 = C.DATA / "topicos" / "etapa5"
ETAPA6 = C.DATA / "topicos" / "etapa6"
TABELAS = C.ROOT / "artigo" / "latex" / "tabelas"

# (id do codebook, nome curto para tabelas), em ordem de prevalência em N5.
THEMES = [
    ("T2_falsa_gratuidade_paywall_bait_switch", "Falsa gratuidade e \\textit{paywalls}"),
    ("T1_armadilhas_assinatura_cancelamento", "Teste, renovação e cancelamento"),
    ("T3_publicidade_intrusiva_condicionada", "Publicidade intrusiva"),
    ("T4_privacidade_coleta_dados_exclusao_conta", "Dados sensíveis e conta presa"),
]
THEME_IDS = [t for t, _ in THEMES]
SHORT = dict(THEMES)
MARKET_LABEL = {"br": "Brasil", "us": "EUA", "es": "Espanha", "mx": "México"}
HIGH = ["Forced Action", "Sneaking", "Obstruction", "Interface Interference", "Social Engineering"]
TOP_APPS = 10
GEN = r"% Gerado por src/14_results_etapa6.py a partir de outputs/ e data/topicos/; não editar à mão."
COLORS = ["blue!60", "orange!80", "green!55!black", "purple!70", "gray!45", "gray!20"]


def br_int(n):
    return f"{int(n):,}".replace(",", ".")


def br_pct(x, nd=1):
    return f"{x:.{nd}f}".replace(".", "{,}")


def cell(n, total):
    return f"{br_int(n)} ({br_pct(100 * n / total)})" if total else "---"


def load():
    dossie = pd.read_csv(ETAPA5 / "dossie_63_topicos_N5.csv", encoding="utf-8-sig")
    corpus = pd.read_csv(C.DATA / "topicos" / "corpus_final_N5_todos.csv", encoding="utf-8-sig")
    keep = dossie[["idioma", "topic", "tema_candidato", "evidencia_dark_pattern"]]
    df = corpus.merge(keep, on=["idioma", "topic"], how="left", validate="many_to_one")
    if df.evidencia_dark_pattern.isna().any() or len(df) != 5653:
        raise SystemExit("Corpus N5 não casa com o dossiê de tópicos; rode o passo 13 (--summarize).")
    # categoria analítica de cada avaliação: um dos 4 temas, ou o status de evidência do tópico
    df["categoria"] = df.tema_candidato.where(df.evidencia_dark_pattern == "explicit", df.evidencia_dark_pattern)
    return df, pd.read_csv(ETAPA5 / "amostra_codificacao_avaliacoes_N5.csv", encoding="utf-8-sig")


def check_against_stage5(df):
    """Os totais por tema precisam ser idênticos aos de tabela_temas_etapa5.csv (fonte única)."""
    ref = pd.read_csv(ETAPA5 / "tabela_temas_etapa5.csv", encoding="utf-8-sig").set_index("tema")
    got = df.categoria.value_counts()
    for t in THEME_IDS:
        if int(got[t]) != int(ref.loc[t, "n_avaliacoes"]) or df[df.categoria == t].app_mask_id.nunique() != int(ref.loc[t, "n_apps"]):
            raise SystemExit(f"{t}: contagem diverge de tabela_temas_etapa5.csv")


def overall_sentiment():
    """Distribuição de sentimento de N1 (todas as avaliações pré-processadas) somada nos 4 mercados e 2 lojas."""
    tot = Counter()
    n2 = 0
    for f in sorted(C.OUTPUTS.glob("funnel_metrics*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        for k, v in m.items():
            if k.startswith("06_sentiment"):
                n2 += int(v["critical_reviews"])
                for lab, d in v["sentiment_distribution_all"].items():
                    tot[lab] += d["n"]
    n1 = sum(tot.values())
    return {"n1": n1, "n2": n2, "pct_n2_de_n1": round(100 * n2 / n1, 2),
            **{lab: {"n": tot[lab], "pct": round(100 * tot[lab] / n1, 2)} for lab in ("pos", "neu", "neg")}}


def theme_by(df, col, order):
    """Tabela categoria x coluna, com contagens."""
    rows = THEME_IDS + ["insufficient_evidence", "not_a_dark_pattern"]
    return df.pivot_table(index="categoria", columns=col, values="review_id", aggfunc="count", fill_value=0).reindex(
        index=rows, columns=order, fill_value=0)


def table_market(df):
    t = theme_by(df, "market", ["br", "us", "es", "mx"])
    totals = t.sum()
    lines = [r"% Gerado por src/14_results_etapa6.py a partir de data/topicos/; não editar à mão.",
             r"\begin{table}[htbp]", r"\centering",
             r"\caption{Distribuição das avaliações de $N_5$ por tema e mercado de coleta, $n$ (\% da coluna).}",
             r"\label{tab:temas_mercado}", r"\footnotesize", r"\setlength{\tabcolsep}{4pt}",
             r"\begin{tabular}{lrrrrr}", r"\toprule",
             r"\textbf{Categoria} & \textbf{Brasil} & \textbf{EUA} & \textbf{Espanha} & \textbf{México} & \textbf{Total} \\",
             r"\midrule"]
    labels = dict(SHORT, insufficient_evidence="Evidência insuficiente", not_a_dark_pattern="Não caracteriza padrão enganoso")
    for i, (cat, row) in enumerate(t.iterrows()):
        if i == 4:
            lines.append(r"\midrule")
        cells = " & ".join(cell(row[m], totals[m]) for m in t.columns)
        lines.append(f"{labels[cat]} & {cells} & {cell(row.sum(), totals.sum())} \\\\")
    lines += [r"\midrule",
              "\\textbf{Total ($N_5$)} & " + " & ".join(f"\\textbf{{{br_int(totals[m])}}}" for m in t.columns)
              + f" & \\textbf{{{br_int(totals.sum())}}} \\\\",
              r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (TABELAS / "temas_mercado.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    write_csv(t.reset_index(), ETAPA6 / "temas_por_mercado.csv")
    return {m: {c: int(t.loc[c, m]) for c in t.index} for m in t.columns}


def app_table(df):
    """Prevalência por aplicativo (apenas máscaras), concentração e sensibilidade sem o maior app."""
    mapped = df[df.categoria.isin(THEME_IDS)]
    per_app = mapped.pivot_table(index="app_mask_id", columns="categoria", values="review_id", aggfunc="count", fill_value=0)
    per_app = per_app.reindex(columns=THEME_IDS, fill_value=0)
    per_app["mapeadas"] = per_app.sum(axis=1)
    n5_by_app = df.groupby("app_mask_id").size()  # os 51 apps de N5, inclusive os sem avaliação mapeada
    per_app["n5_app"] = n5_by_app.reindex(per_app.index)
    per_app = per_app.sort_values("mapeadas", ascending=False)
    write_csv(per_app.reset_index(), ETAPA6 / "prevalencia_por_app.csv")
    total = int(per_app.mapeadas.sum())
    top = per_app.head(TOP_APPS)
    rest = per_app.iloc[TOP_APPS:]

    def row(name, r, n5):
        shares = " & ".join(br_pct(100 * r[t] / r["mapeadas"]) for t in THEME_IDS)
        return f"{name} & {br_int(n5)} & {cell(r['mapeadas'], n5)} & {shares} \\\\"

    lines = [r"% Gerado por src/14_results_etapa6.py a partir de data/topicos/; não editar à mão.",
             r"\begin{table}[htbp]", r"\centering",
             f"\\caption{{Aplicativos com mais avaliações mapeadas aos quatro temas (máscaras \\texttt{{APP\\_xxx}}): "
             f"$n$ de $N_5$ do app, avaliações mapeadas (\\% do $N_5$ do app) e composição temática (\\% das mapeadas).}}",
             r"\label{tab:apps}", r"\footnotesize", r"\setlength{\tabcolsep}{3.5pt}",
             r"\begin{tabular}{lrrrrrr}", r"\toprule",
             r" & \textbf{$N_5$} & \textbf{Mapeadas} & \multicolumn{4}{c}{\textbf{\% das mapeadas por tema}} \\",
             r"\cmidrule(lr){4-7}",
             r"\textbf{App} & \textbf{do app} & \textbf{($n$, \%)} & \textbf{Gratuid.} & \textbf{Cancel.} & \textbf{Public.} & \textbf{Dados} \\",
             r"\midrule"]
    for mask, r in top.iterrows():
        lines.append(row(f"\\texttt{{{mask.replace('_', chr(92) + '_')}}}", r, r["n5_app"]))
    rsum = rest.sum()
    n_rest = len(n5_by_app) - len(top)
    rest_n5 = int(n5_by_app.sum() - top.n5_app.sum())  # inclui apps de N5 sem nenhuma avaliação mapeada
    lines.append(r"\midrule")
    lines.append(row(f"Demais {n_rest} apps", rsum, rest_n5))
    allsum = per_app.sum()
    lines.append(row("\\textbf{Total}", allsum, int(n5_by_app.sum())))
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (TABELAS / "prevalencia_apps.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Figura: curva de concentração (% acumulado das avaliações mapeadas por app, do maior ao menor)
    cum = (per_app.mapeadas.cumsum() / total * 100).round(2).tolist()
    pts = " ".join(f"({i},{v})" for i, v in enumerate([0.0] + cum))
    k = len(cum)
    fig = [GEN, r"\begin{figure}[htbp]", r"\centering", r"\begin{tikzpicture}",
           r"\begin{axis}[width=0.78\textwidth, height=6cm, xmin=0, xmax=" + str(k) + r", ymin=0, ymax=100,",
           r"  xlabel={Aplicativos ordenados por avaliações mapeadas}, ylabel={\% acumulado das mapeadas},",
           r"  label style={font=\small}, tick label style={font=\scriptsize}, grid=major, grid style={gray!25}]",
           r"\addplot[very thick, blue!70!black] coordinates {" + pts + "};",
           r"\addplot[dashed, gray] coordinates {(0,0) (" + str(k) + ",100)};",
           r"\end{axis}", r"\end{tikzpicture}",
           r"\caption{Concentração das " + br_int(total) + r" avaliações mapeadas aos quatro temas entre os " + str(k)
           + r" aplicativos com ao menos uma avaliação mapeada. O maior aplicativo responde por " + br_pct(cum[0], 2)
           + r"\%, os três maiores por " + br_pct(cum[2], 2) + r"\% e os dez maiores por " + br_pct(cum[9], 2)
           + r"\%; a linha tracejada indica distribuição uniforme.}", r"\label{fig:concentracao}", r"\end{figure}"]
    (TABELAS / "figura_concentracao.tex").write_text("\n".join(fig) + "\n", encoding="utf-8")

    # Concentração e sensibilidade: o que muda se o maior app sair da análise
    big = per_app.index[0]
    without = per_app.drop(index=big)
    sens = []
    for t in THEME_IDS:
        sens.append({"tema": t, "n": int(per_app[t].sum()), "pct": round(100 * per_app[t].sum() / total, 2),
                     "n_sem_maior": int(without[t].sum()), "pct_sem_maior": round(100 * without[t].sum() / int(without.mapeadas.sum()), 2)})
    lines = [r"% Gerado por src/14_results_etapa6.py a partir de data/topicos/; não editar à mão.",
             r"\begin{table}[htbp]", r"\centering",
             f"\\caption{{Sensibilidade da composição temática ao aplicativo mais frequente ({br_int(per_app.loc[big, 'mapeadas'])} avaliações mapeadas, "
             f"{br_pct(100 * per_app.loc[big, 'mapeadas'] / total)}\\%): todas as avaliações mapeadas e sem esse aplicativo.}}",
             r"\label{tab:sensibilidade}", r"\small", r"\begin{tabular}{lrrrr}", r"\toprule",
             r" & \multicolumn{2}{c}{\textbf{Todos os apps}} & \multicolumn{2}{c}{\textbf{Sem o maior app}} \\",
             r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
             r"\textbf{Tema} & $n$ & \% & $n$ & \% \\", r"\midrule"]
    for s in sens:
        lines.append(f"{SHORT[s['tema']]} & {br_int(s['n'])} & {br_pct(s['pct'], 2)} & {br_int(s['n_sem_maior'])} & {br_pct(s['pct_sem_maior'], 2)} \\\\")
    lines += [r"\midrule", f"\\textbf{{Total}} & \\textbf{{{br_int(total)}}} & 100{{,}}00 & \\textbf{{{br_int(without.mapeadas.sum())}}} & 100{{,}}00 \\\\",
              r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (TABELAS / "sensibilidade.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    shares = (per_app.mapeadas / total).sort_values(ascending=False)
    by_theme_top = {t: {"app": per_app[t].idxmax(), "pct_do_tema": round(100 * per_app[t].max() / per_app[t].sum(), 2)} for t in THEME_IDS}
    return {
        "apps_com_mapeadas": int(len(per_app)), "mapeadas_total": total,
        "top1": {"app": big, "n": int(per_app.loc[big, "mapeadas"]), "pct": round(100 * shares.iloc[0], 2)},
        "top3_pct": round(100 * shares.head(3).sum(), 2), "top5_pct": round(100 * shares.head(5).sum(), 2),
        "top10_pct": round(100 * shares.head(10).sum(), 2),
        "mediana_mapeadas_por_app": float(per_app.mapeadas.median()),
        "apps_com_menos_de_20": int((per_app.mapeadas < 20).sum()),
        "app_dominante_por_tema": by_theme_top, "sensibilidade_sem_maior_app": sens,
        "pct_mapeadas_do_n5_do_maior_app": round(100 * per_app.loc[big, "mapeadas"] / per_app.loc[big, "n5_app"], 2),
    }


def table_sample(sample):
    """Tema x estratégia de alto nível de Gray et al. (2024) na amostra codificada (apenas evidência explícita)."""
    ex = sample[sample.evidencia_dark_pattern == "explicit"]
    t = ex.pivot_table(index="tema", columns="gray_high", values="amostra_id", aggfunc="count", fill_value=0)
    t = t.reindex(index=THEME_IDS, columns=[h for h in HIGH if h in t.columns])
    t = t.fillna(0).astype(int)
    lines = [r"% Gerado por src/14_results_etapa6.py a partir de data/topicos/; não editar à mão.",
             r"\begin{table}[htbp]", r"\centering",
             r"\caption{Avaliações com evidência explícita na amostra codificada ($n = " + br_int(len(ex)) + r"$), por tema e estratégia de nível alto da ontologia de \textcite{gray2024}.}",
             r"\label{tab:tema_estrategia}", r"\small", r"\setlength{\tabcolsep}{4pt}", r"\resizebox{\textwidth}{!}{%",
             r"\begin{tabular}{l" + "r" * (t.shape[1] + 1) + "}", r"\toprule",
             r"\textbf{Tema} & " + " & ".join(f"\\textbf{{\\textit{{{c}}}}}" for c in t.columns) + r" & \textbf{Total} \\", r"\midrule"]
    for th, r in t.iterrows():
        lines.append(f"{SHORT[th]} & " + " & ".join(br_int(v) for v in r) + f" & {br_int(r.sum())} \\\\")
    lines += [r"\midrule", r"\textbf{Total} & " + " & ".join(f"\\textbf{{{br_int(v)}}}" for v in t.sum()) + f" & \\textbf{{{br_int(t.values.sum())}}} \\\\",
              r"\bottomrule", r"\end{tabular}}", r"\end{table}"]
    (TABELAS / "tema_estrategia.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    write_csv(t.reset_index(), ETAPA6 / "tema_por_estrategia_amostra.csv")
    # frequência dos códigos indutivos por tema (amostra, evidência explícita)
    freq = {}
    for th in THEME_IDS:
        c = Counter()
        for v in ex[ex.tema == th].codigos_iniciais.dropna():
            c.update(x.strip() for x in str(v).split(";") if x.strip())
        freq[th] = [{"codigo": k, "n": n} for k, n in c.most_common(6)]
    rows = [{"tema": th, **x} for th, xs in freq.items() for x in xs]
    write_csv(pd.DataFrame(rows), ETAPA6 / "codigos_por_tema_amostra.csv")
    by_meso = {th: ex[ex.tema == th].gray_meso.value_counts().to_dict() for th in THEME_IDS}
    # Os temas são atribuídos por tópico; a amostra mostra quanto disso se confirma avaliação a avaliação.
    dossie = pd.read_csv(ETAPA5 / "dossie_63_topicos_N5.csv", encoding="utf-8-sig")[["topic_uid", "evidencia_dark_pattern"]]
    in_expl = sample.merge(dossie, on="topic_uid", suffixes=("", "_topico"))
    in_expl = in_expl[in_expl.evidencia_dark_pattern_topico == "explicit"]
    confirmado = {"n_amostra_em_topicos_explicitos": int(len(in_expl)),
                  "explicitas_individualmente": int((in_expl.evidencia_dark_pattern == "explicit").sum()),
                  "pct": round(100 * (in_expl.evidencia_dark_pattern == "explicit").mean(), 2),
                  "por_idioma": {lg: round(100 * (g.evidencia_dark_pattern == "explicit").mean(), 2) for lg, g in in_expl.groupby("idioma")}}
    return {"explicit": int(len(ex)), "tema_por_estrategia": {th: {c: int(t.loc[th, c]) for c in t.columns} for th in THEME_IDS},
            "meso_por_tema": by_meso, "codigos_mais_frequentes_por_tema": freq,
            "confirmacao_individual_em_topicos_explicitos": confirmado}


def stars_context(df):
    out = {}
    for cat, g in df.groupby("categoria"):
        out[cat] = {"n": int(len(g)), "media_estrelas": round(g.score.mean(), 2), "pct_1_estrela": round(100 * (g.score == 1).mean(), 2),
                    "pct_ate_2_estrelas": round(100 * (g.score <= 2).mean(), 2)}
    out["N5"] = {"n": int(len(df)), "media_estrelas": round(df.score.mean(), 2), "pct_1_estrela": round(100 * (df.score == 1).mean(), 2),
                 "pct_ate_2_estrelas": round(100 * (df.score <= 2).mean(), 2)}
    out["por_loja"] = {s: int(n) for s, n in df.store.value_counts().items()}
    out["por_idioma"] = {s: int(n) for s, n in df.idioma.value_counts().items()}
    return out



def funnel_figure(n5):
    """Fluxograma do funil N0 -> N5, somando os quatro mercados e as duas lojas (outputs/funnel_metrics*.json)."""
    n0 = n1 = n2 = 0
    for f in sorted(C.OUTPUTS.glob("funnel_metrics*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        for k, v in m.items():
            if k.startswith("06_sentiment"):
                n0 += int(v["preprocessing"]["n0_collected"])
                n1 += int(v["preprocessing"]["n1_after_preprocessing"])
                n2 += int(v["critical_reviews"])
    main = json.loads((C.OUTPUTS / "funnel_metrics.json").read_text(encoding="utf-8"))
    bt = [main[f"11_bertopic_{lg}"] for lg in ("pt", "en", "es")]
    n2b = sum(int(b["n_input"]) for b in bt)
    n3 = sum(int(b["n3_after_outliers"]) for b in bt)
    n4 = sum(int(b["n4_after_small_clusters"]) for b in bt)
    steps = [("Avaliações coletadas ($N_0$)", n0, None),
             ("Pré-processadas ($N_1$)", n1, "vazias, curtas ($\\le 3$ palavras) e duplicatas"),
             ("Críticas ($N_2$): nota $\\le 3$ e sentimento negativo ou neutro", n2, "nota $> 3$ ou sentimento positivo"),
             ("Entrada do BERTopic", n2b, "duplicatas entre Espanha e México e textos vazios"),
             ("Em tópicos ($N_3 = N_4$)", n3, "\\textit{outliers} (tópico $-1$)"),
             ("Corpus final ($N_5$)", n5, "tópicos excluídos na triagem manual")]
    if n4 != n3:
        raise SystemExit("N4 difere de N3: atualize a figura do funil para mostrar a etapa de clusters pequenos.")
    lines = [GEN, r"\begin{figure}[htbp]", r"\centering",
             r"\begin{tikzpicture}[node distance=7mm, box/.style={draw, rounded corners, fill=blue!6, minimum width=6.6cm, align=center, font=\small},",
             r"  rm/.style={font=\scriptsize, align=left, text width=5cm}, >=stealth]"]
    prev = None
    for i, (lab, n, why) in enumerate(steps):
        pos = "" if prev is None else f"[below=of b{i - 1}]"
        lines.append(f"\\node[box] (b{i}) {pos} {{{lab}\\\\\\textbf{{{br_int(n)}}}}};")
        if prev is not None:
            lines.append(f"\\draw[->] (b{i - 1}) -- (b{i}) node[midway, right=3.4cm, rm] {{$-${br_int(prev - n)}: {why}}};")
        prev = n
    lines += [r"\end{tikzpicture}",
              r"\caption{Funil de redução do corpus, somados os quatro mercados e as duas lojas. O detalhamento por mercado e loja está no material suplementar.}",
              r"\label{fig:funil}", r"\end{figure}"]
    (TABELAS / "figura_funil.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"n0": n0, "n1": n1, "n2": n2, "n2_entrada_bertopic": n2b, "n3": n3, "n4": n4, "n5": n5}


def themes_bar(df):
    """Barras horizontais: % de N5 em cada um dos quatro temas."""
    cats = THEME_IDS
    labels = [SHORT[t] for t in THEME_IDS]
    n = len(df)
    vals = [round(100 * int((df.categoria == c).sum()) / n, 2) for c in cats]
    ys = [f"c{i}" for i in range(len(cats))]
    lines = [GEN, r"\begin{figure}[htbp]", r"\centering", r"\begin{tikzpicture}",
             r"\begin{axis}[xbar, width=0.7\textwidth, height=4.6cm, xmin=0, xmax=40, bar width=11pt,",
             r"  symbolic y coords={" + ",".join(ys[::-1]) + r"}, ytick=data,",
             r"  yticklabels={" + ",".join("{" + l + "}" for l in labels[::-1]) + r"},",
             r"  yticklabel style={font=\scriptsize}, tick label style={font=\scriptsize}, xlabel={\% de $N_5$}, xlabel style={font=\small},",
             r"  nodes near coords, nodes near coords style={font=\scriptsize}, point meta=explicit symbolic, enlarge y limits=0.12]"]
    coords = " ".join(f"({v},{y}) [{br_pct(v, 2)}]" for v, y in zip(vals[::-1], ys[::-1]))
    lines += [r"\addplot[fill=blue!55, draw=none] coordinates {" + coords + "};", r"\end{axis}", r"\end{tikzpicture}",
              r"\caption{Distribuição das " + br_int(n) + r" avaliações de $N_5$ nos quatro temas, que somam " + br_pct(sum(vals), 2) + r"\%; as demais são de evidência insuficiente ou não caracterizam padrão enganoso.}",
              r"\label{fig:temas}", r"\end{figure}"]
    (TABELAS / "figura_temas.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def market_stacked(df):
    """Barras empilhadas a 100%: composição temática de N5 em cada mercado."""
    order = ["br", "us", "es", "mx"]
    t = theme_by(df, "market", order)
    pct = t / t.sum() * 100
    labels = [SHORT[x] for x in THEME_IDS] + ["Evidência insuficiente", "Não caracteriza padrão enganoso"]
    lines = [GEN, r"\begin{figure}[htbp]", r"\centering", r"\begin{tikzpicture}",
             r"\begin{axis}[xbar stacked, width=0.8\textwidth, height=5.2cm, xmin=0, xmax=100, bar width=12pt,",
             r"  symbolic y coords={" + ",".join(MARKET_LABEL[m] for m in order[::-1]) + r"}, ytick=data,",
             r"  tick label style={font=\scriptsize}, xlabel={\% das avaliações de $N_5$ do mercado}, xlabel style={font=\small},",
             r"  legend style={at={(0.5,-0.3)}, anchor=north, legend columns=2, font=\scriptsize}, enlarge y limits=0.18]"]
    styles = ["fill=blue!60", "fill=orange!80", "fill=green!55!black", "fill=purple!70",
              "fill=gray!55", "fill=white, pattern=north east lines, pattern color=black!70"]
    for cat, st in zip(t.index, styles):
        coords = " ".join(f"({pct.loc[cat, m]:.1f},{MARKET_LABEL[m]})" for m in order[::-1])
        lines.append(f"\\addplot+[{st}, draw=black!70, line width=0.3pt] coordinates {{{coords}}};")
    lines += [r"\legend{" + ",".join("{" + l + "}" for l in labels) + "}", r"\end{axis}", r"\end{tikzpicture}",
              r"\caption{Composição temática de $N_5$ por mercado (" + ", ".join(f"{MARKET_LABEL[m]}: $n = {br_int(t[m].sum())}$" for m in order)
              + r"). A coleta difere entre mercados (Seção~\ref{sec:limitacoes}), o que limita a comparação direta; os valores estão no material suplementar.}",
              r"\label{fig:temas_mercado}", r"\end{figure}"]
    (TABELAS / "figura_temas_mercado.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    TABELAS.mkdir(parents=True, exist_ok=True)
    df, sample = load()
    check_against_stage5(df)
    result = {
        "n5": int(len(df)),
        "categorias": {k: int(v) for k, v in df.categoria.value_counts().items()},
        "sentimento_n1": (sent := overall_sentiment()),
        "pct_n5_de_n2": round(100 * len(df) / sent["n2"], 2),
        "contexto_estrelas": stars_context(df),
        "temas_por_mercado": table_market(df),
        "apps": app_table(df),
        "amostra_codificada": table_sample(sample),
        "funil_figura": funnel_figure(int(len(df))),
    }
    themes_bar(df)
    market_stacked(df)
    update_metrics("14_results_etapa6", result)
    print(json.dumps({k: result[k] for k in ("n5", "categorias", "sentimento_n1")}, ensure_ascii=False))
    print("apps:", json.dumps({k: v for k, v in result["apps"].items() if k != "sensibilidade_sem_maior_app"}, ensure_ascii=False))
    print("tabelas ->", ", ".join(sorted(p.name for p in TABELAS.glob("*.tex"))))


if __name__ == "__main__":
    main()
