"""Etapa 12 — Consolidação da Etapa 4 (triagem humana dos tópicos, concordância e funil até N5).

Recorte metodológico aprovado pelas autoras: Recorte A (Dark UX estrito, fiel a Alsebayel et al., 2025).

Categorias oficiais de exclusão (`EXCLUSION_CATEGORIES`):
  - bugs_sincronizacao          : bugs técnicos, travamentos, login/senha, falhas de sincronização ou perda técnica de dados
  - usabilidade_funcionalidades : problemas de usabilidade/UI, recursos ausentes ou pedidos de funcionalidades
  - nao_informativas            : avaliações vagas/genéricas ("pior app", "horrível") ou elogios residuais sem crítica concreta
  - outros_idiomas              : tópicos/avaliações em idioma distinto do corpus modelado
  - fora_de_escopo              : assuntos fora do escopo (atendimento genérico, serviços externos, spam/assédio etc.)

IMPORTANTE: Este script NUNCA copia `sugestao_ia` para `decisao`. A coluna `decisao`
(e `categoria_exclusao` / `motivo`) exige preenchimento e validação humana.

Modos de uso:
  python src/12_triage_topics.py --build-second-rater [--frac 0.25]
      Gera planilha cega `data/topicos/triagem_segundo_pesquisador.csv` (seed=42, sem decisao nem sugestao_ia).
  python src/12_triage_topics.py --interrater
      Calcula concordância percentual e Kappa de Cohen entre 1º e 2º pesquisador e salva `12_interrater_etapa4`.
  python src/12_triage_topics.py --finalize
      Valida as decisões humanas de pt/en/es, fecha o funil até N5 em `outputs/funnel_metrics.json`
      (`12_triage_etapa4`) e exporta o corpus final N5 com `[T_ID, R_ID]` para a Etapa 5.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
from rules import update_metrics, write_csv  # noqa: E402

SEED = getattr(C, "SEED", 42)
LANGS = ("pt", "en", "es")
TOPICS_ROOT = C.DATA / "topicos"
SECOND_RATER_PATH = TOPICS_ROOT / "triagem_segundo_pesquisador.csv"
DISAGREEMENTS_PATH = TOPICS_ROOT / "divergencias_triagem_etapa4.csv"

EXCLUSION_CATEGORIES = [
    "bugs_sincronizacao",
    "usabilidade_funcionalidades",
    "nao_informativas",
    "outros_idiomas",
    "fora_de_escopo",
]
VALID_DECISIONS = {"manter", "excluir"}


def norm_decision(val):
    s = "" if pd.isna(val) else str(val).strip().lower()
    aliases = {
        "manter": "manter", "keep": "manter", "sim": "manter", "incluir": "manter",
        "excluir": "excluir", "exclude": "excluir", "remover": "excluir", "nao": "excluir", "não": "excluir",
    }
    return aliases.get(s, "")


def norm_category(val):
    return "" if pd.isna(val) else str(val).strip().lower()


def cohen_kappa(y1, y2):
    """Calcula Kappa de Cohen e concordância percentual entre duas listas categóricas."""
    assert len(y1) == len(y2)
    n = len(y1)
    if n == 0:
        return {"n": 0, "agreements": 0, "percent_agreement": 0.0, "cohen_kappa": None}
    agreements = sum(a == b for a, b in zip(y1, y2))
    po = agreements / n
    labels = sorted(set(y1) | set(y2))
    pe = sum((y1.count(lbl) / n) * (y2.count(lbl) / n) for lbl in labels)
    kappa = 1.0 if (1.0 - pe) == 0 else (po - pe) / (1.0 - pe)
    return {
        "n": int(n),
        "agreements": int(agreements),
        "percent_agreement": round(100 * po, 2),
        "cohen_kappa": round(float(kappa), 4),
    }


def load_triage_tables(langs=LANGS, root=TOPICS_ROOT):
    tables = {}
    for lang in langs:
        path = root / lang / "triagem_topicos.csv"
        if not path.exists():
            raise SystemExit(f"Planilha ausente: {path}. Rode src/11_bertopic.py primeiro.")
        df = pd.read_csv(
            path,
            encoding="utf-8-sig",
            dtype={"topic": int, "decisao": "object", "categoria_exclusao": "object", "motivo": "object"},
        )
        tables[lang] = df
    return tables


def build_second_rater_sample(tables, frac=0.25, seed=SEED):
    """Gera amostra estratificada cega (sem decisao do 1º pesquisador e sem sugestao_ia)."""
    parts = []
    for lang, df in tables.items():
        n_sample = max(1, round(len(df) * frac))
        n_sample = min(len(df), n_sample)
        sub = df.sample(n_sample, random_state=seed).copy()
        sub.insert(0, "idioma", lang)
        parts.append(sub)
    out = pd.concat(parts, ignore_index=True)
    out = out.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    out.insert(0, "amostra_id", [f"S{i:03d}" for i in range(1, len(out) + 1)])
    cols = [
        "amostra_id", "idioma", "topic", "n", "palavras_chave",
        "exemplo_1", "exemplo_2", "exemplo_3", "c_v",
    ]
    out = out[cols].copy()
    out["decisao_pesquisador_2"] = ""
    out["categoria_exclusao_2"] = ""
    out["motivo_2"] = ""
    return out


def compute_interrater(tables, second_df):
    """Calcula concordância e Kappa de Cohen entre 1º e 2º pesquisador."""
    r1_frames = []
    for lang, df in tables.items():
        tmp = df[["topic", "decisao", "categoria_exclusao"]].copy()
        tmp["idioma"] = lang
        r1_frames.append(tmp)
    r1 = pd.concat(r1_frames, ignore_index=True)
    merged = second_df.merge(r1, on=["idioma", "topic"], how="left")
    merged["d1"] = merged["decisao"].map(norm_decision)
    merged["d2"] = merged["decisao_pesquisador_2"].map(norm_decision)
    miss1 = int((merged["d1"] == "").sum())
    miss2 = int((merged["d2"] == "").sum())
    if miss1 or miss2:
        raise ValueError(
            f"Decisões incompletas na amostra de concordância: "
            f"{miss1} faltando no 1º pesquisador, {miss2} faltando no 2º pesquisador."
        )
    overall = cohen_kappa(merged["d1"].tolist(), merged["d2"].tolist())
    by_lang = {
        lang: cohen_kappa(g["d1"].tolist(), g["d2"].tolist())
        for lang, g in merged.groupby("idioma")
    }
    both_excl = merged[(merged["d1"] == "excluir") & (merged["d2"] == "excluir")].copy()
    both_excl["c1"] = both_excl["categoria_exclusao"].map(norm_category)
    both_excl["c2"] = both_excl["categoria_exclusao_2"].map(norm_category)
    cat_valid = both_excl[(both_excl["c1"] != "") & (both_excl["c2"] != "")]
    category_agreement = cohen_kappa(cat_valid["c1"].tolist(), cat_valid["c2"].tolist())

    disagreements = merged[merged["d1"] != merged["d2"]][
        ["amostra_id", "idioma", "topic", "n", "palavras_chave", "d1", "categoria_exclusao",
         "d2", "categoria_exclusao_2", "motivo_2"]
    ].copy()
    metrics = {
        "seed": SEED,
        "overall_decision": overall,
        "by_language": by_lang,
        "exclusion_category_among_agreed_exclusions": category_agreement,
        "disagreements_count": int(len(disagreements)),
    }
    return metrics, disagreements


def validate_and_summarize_triage(tables, review_topics_by_lang):
    """Valida decisões humanas, fecha aritmética N4 -> N5 e gera corpus final [T_ID, R_ID]."""
    errors = []
    by_lang_metrics = {}
    total_cat_topics = {c: 0 for c in EXCLUSION_CATEGORIES}
    total_cat_reviews = {c: 0 for c in EXCLUSION_CATEGORIES}
    final_frames = []

    for lang, tdf in tables.items():
        work = tdf.copy()
        work["dec_norm"] = work["decisao"].map(norm_decision)
        work["cat_norm"] = work["categoria_exclusao"].map(norm_category)
        work["motivo_clean"] = work["motivo"].astype("object").fillna("").astype(str).str.strip()

        for r in work.itertuples():
            if r.dec_norm not in VALID_DECISIONS:
                errors.append(f"[{lang}] T{r.topic}: decisao inválida ou vazia ({r.decisao!r})")
            elif r.dec_norm == "excluir":
                if r.cat_norm not in EXCLUSION_CATEGORIES:
                    errors.append(f"[{lang}] T{r.topic}: categoria_exclusao inválida ({r.categoria_exclusao!r})")
                if not r.motivo_clean:
                    errors.append(f"[{lang}] T{r.topic}: motivo vazio para tópico excluído")

        if errors:
            continue

        rt = review_topics_by_lang[lang].copy()
        valid_rt = rt[rt["topic"] >= 0].copy()
        n4 = int(len(valid_rt))
        topic_counts = valid_rt["topic"].value_counts().to_dict()

        kept_tids = set(work.loc[work["dec_norm"] == "manter", "topic"].astype(int))
        excl_df = work[work["dec_norm"] == "excluir"]

        cat_summary = {}
        excl_reviews_sum = 0
        for cat in EXCLUSION_CATEGORIES:
            sub = excl_df[excl_df["cat_norm"] == cat]
            n_t = int(len(sub))
            n_r = int(sum(topic_counts.get(int(t), 0) for t in sub["topic"]))
            cat_summary[cat] = {"topics": n_t, "reviews": n_r}
            total_cat_topics[cat] += n_t
            total_cat_reviews[cat] += n_r
            excl_reviews_sum += n_r

        kept_reviews = valid_rt[valid_rt["topic"].isin(kept_tids)].copy()
        n5 = int(len(kept_reviews))
        if n4 - excl_reviews_sum != n5:
            raise ValueError(
                f"[{lang}] Erro de aritmética no funil: N4 ({n4}) - excluídas ({excl_reviews_sum}) != N5 ({n5})"
            )

        kw_map = dict(zip(work["topic"].astype(int), work["palavras_chave"].fillna("").astype(str)))
        kept_reviews.insert(0, "citacao_tag", [
            f"[T{int(t)}, {rid}]" for t, rid in zip(kept_reviews["topic"], kept_reviews["review_id"])
        ])
        kept_reviews.insert(1, "idioma", lang)
        kept_reviews["palavras_chave_topico"] = kept_reviews["topic"].map(kw_map)
        for col in ("codigos_iniciais", "gray_high", "gray_meso", "gray_low", "tema", "observacao"):
            kept_reviews[col] = ""
        final_frames.append((lang, kept_reviews))

        by_lang_metrics[lang] = {
            "n4_before_triage": n4,
            "topics_total": int(len(work)),
            "topics_kept": int(len(kept_tids)),
            "topics_excluded": int(len(excl_df)),
            "reviews_excluded": int(excl_reviews_sum),
            "excluded_by_category": cat_summary,
            "n5_final": n5,
        }

    if errors:
        preview = "\n  ".join(errors[:20])
        more = f"\n  ... e mais {len(errors) - 20} erro(s)." if len(errors) > 20 else ""
        raise ValueError(f"Triagem humana incompleta ou inválida ({len(errors)} erro(s)):\n  {preview}{more}")

    total_n4 = sum(m["n4_before_triage"] for m in by_lang_metrics.values())
    total_excl = sum(m["reviews_excluded"] for m in by_lang_metrics.values())
    total_n5 = sum(m["n5_final"] for m in by_lang_metrics.values())
    assert total_n4 - total_excl == total_n5

    summary = {
        "recorte": "Recorte A — Dark UX estrito (Alsebayel et al., 2025)",
        "exclusion_categories": EXCLUSION_CATEGORIES,
        "total": {
            "n4_before_triage": int(total_n4),
            "topics_total": int(sum(m["topics_total"] for m in by_lang_metrics.values())),
            "topics_kept": int(sum(m["topics_kept"] for m in by_lang_metrics.values())),
            "topics_excluded": int(sum(m["topics_excluded"] for m in by_lang_metrics.values())),
            "reviews_excluded": int(total_excl),
            "excluded_by_category": {
                cat: {"topics": total_cat_topics[cat], "reviews": total_cat_reviews[cat]}
                for cat in EXCLUSION_CATEGORIES
            },
            "n5_final": int(total_n5),
        },
        "by_language": by_lang_metrics,
    }
    return summary, final_frames


def main():
    if C.MARKET != "br":
        raise SystemExit("Rode este script sem MARKET (ou MARKET=br).")
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build-second-rater", action="store_true", help="gera planilha cega para o 2º pesquisador")
    mode.add_argument("--interrater", action="store_true", help="calcula concordância e Kappa de Cohen")
    mode.add_argument("--finalize", action="store_true", help="valida triagem, fecha funil N5 e exporta corpus Etapa 5")
    ap.add_argument("--frac", type=float, default=0.25, help="fração de tópicos para revisão do 2º pesquisador (padrão: 0.25)")
    args = ap.parse_args()

    tables = load_triage_tables()

    if args.build_second_rater:
        sample = build_second_rater_sample(tables, frac=args.frac, seed=SEED)
        write_csv(sample, SECOND_RATER_PATH)
        print(f"Planilha cega gerada: {SECOND_RATER_PATH} ({len(sample)} tópicos; seed={SEED})")
        print("Por idioma:", sample["idioma"].value_counts().to_dict())
        return

    if args.interrater:
        if not SECOND_RATER_PATH.exists():
            raise SystemExit(f"Arquivo ausente: {SECOND_RATER_PATH}. Rode --build-second-rater antes.")
        second_df = pd.read_csv(
            SECOND_RATER_PATH,
            encoding="utf-8-sig",
            dtype={
                "topic": int,
                "decisao_pesquisador_2": "object",
                "categoria_exclusao_2": "object",
                "motivo_2": "object",
            },
        )
        try:
            metrics, disagreements = compute_interrater(tables, second_df)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        write_csv(disagreements, DISAGREEMENTS_PATH)
        update_metrics("12_interrater_etapa4", metrics)
        print("Concordância entre pesquisadores (Etapa 4):")
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
        print(f"Divergências exportadas em: {DISAGREEMENTS_PATH} ({len(disagreements)} linhas)")
        return

    review_topics = {}
    for lang in LANGS:
        p = TOPICS_ROOT / lang / "review_topics.csv"
        if not p.exists():
            raise SystemExit(f"Arquivo ausente: {p}")
        review_topics[lang] = pd.read_csv(p, encoding="utf-8-sig", dtype={"at": str})
    try:
        summary, final_frames = validate_and_summarize_triage(tables, review_topics)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    all_final = []
    for lang, fdf in final_frames:
        write_csv(fdf, TOPICS_ROOT / lang / "corpus_final_N5.csv")
        all_final.append(fdf)
    write_csv(pd.concat(all_final, ignore_index=True), TOPICS_ROOT / "corpus_final_N5_todos.csv")
    update_metrics("12_triage_etapa4", summary)
    print("Etapa 4 finalizada com sucesso! Resumo do funil até N5:")
    print(json.dumps(summary["total"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
