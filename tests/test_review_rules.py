import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import config
import review_redaction as redaction


def load_script(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "src" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sentiment = load_script("filter_sentiment", "06_filter_sentiment.py")
manual_check = load_script("manual_sentiment_check", "06b_manual_sentiment_check.py")
bertopic_mod = load_script("bertopic_pipeline", "11_bertopic.py")
triage_mod = load_script("triage_topics", "12_triage_topics.py")
thematic_mod = load_script("thematic_analysis", "13_thematic_analysis.py")
# The public script imports step 7 for its brand pattern. Stub that module so
# importing the check cannot inspect any project data files.
sys.modules["07_build_ai_share"] = types.SimpleNamespace(BRANDS=None)
public = load_script("build_public_criticas", "08b_build_public_criticas.py")


class SentimentRulesTests(unittest.TestCase):
    def test_protocol_cutoff_keeps_negative_and_neutral_but_not_positive_boundary(self):
        cutoff = config.POSITIVE_COMPOUND
        compounds = [-1.0, 0.0, cutoff - 0.0001, cutoff, cutoff + 0.0001, 1.0]
        retained = [value for value in compounds if value < config.POSITIVE_COMPOUND]
        self.assertEqual(retained, [-1.0, 0.0, cutoff - 0.0001])

    def test_preprocess_removes_empty_short_and_exact_duplicates_keeping_oldest(self):
        import pandas as pd
        rows = pd.DataFrame([
            {"app_mask_id": "APP_001", "score": 1, "lang": "pt", "at": "2026-01-01", "content": ""},
            {"app_mask_id": "APP_001", "score": 1, "lang": "pt", "at": "2026-01-02", "content": "   "},
            {"app_mask_id": "APP_001", "score": 1, "lang": "pt", "at": "2026-01-03", "content": "app muito ruim"},
            {"app_mask_id": "APP_001", "score": 1, "lang": "pt", "at": "2026-01-05", "content": "App cobra   sem avisar antes"},
            {"app_mask_id": "APP_001", "score": 2, "lang": "pt", "at": "2026-01-04", "content": "app cobra sem avisar antes"},
            {"app_mask_id": "APP_001", "score": 1, "lang": "pt", "at": "2026-01-06", "content": "Não consigo cancelar a assinatura"},
        ])
        cleaned, steps = sentiment.preprocess(rows)
        self.assertEqual(steps, {
            "n0_collected": 6,
            "removed_empty": 2,
            "removed_short_le_3_words": 1,
            "removed_exact_duplicates": 1,
            "n1_after_preprocessing": 2,
        })
        self.assertEqual(cleaned["at"].tolist(), ["2026-01-04", "2026-01-06"])
        self.assertEqual(
            cleaned["content_clean"].tolist(),
            ["app cobra sem avisar antes", "não consigo cancelar a assinatura"],
        )

    def test_main_filters_score_sentiment_spanish_labels_and_preprocessing(self):
        import pandas as pd
        from unittest.mock import MagicMock
        rows = pd.DataFrame([
            {"score": 3, "lang": "en", "at": "2026-01-01", "content": "this app is very negative", "app_mask_id": "APP_001"},
            {"score": 3, "lang": "en", "at": "2026-01-02", "content": "this app is totally neutral", "app_mask_id": "APP_001"},
            {"score": 3, "lang": "en", "at": "2026-01-03", "content": "this app hits positive boundary", "app_mask_id": "APP_001"},
            {"score": 4, "lang": "en", "at": "2026-01-04", "content": "low sentiment but high score", "app_mask_id": "APP_001"},
            {"score": 5, "lang": "en", "at": "2026-01-05", "content": "high score and great app", "app_mask_id": "APP_001"},
            {"score": 2, "lang": "en", "at": "2026-01-06", "content": "", "app_mask_id": "APP_001"},
            {"score": 2, "lang": "en", "at": "2026-01-07", "content": "too short review", "app_mask_id": "APP_001"},
            {"score": 3, "lang": "es", "at": "2026-01-08", "content": "esta app es muy negativa", "app_mask_id": "APP_001"},
            {"score": 3, "lang": "es", "at": "2026-01-09", "content": "esta app es totalmente neutra", "app_mask_id": "APP_001"},
            {"score": 3, "lang": "es", "at": "2026-01-10", "content": "esta app es muy positiva", "app_mask_id": "APP_001"},
        ])
        fake_path = MagicMock()
        fake_path.exists.return_value = True
        missing_path = MagicMock()
        missing_path.exists.return_value = False
        analyzers = {
            "this app is very negative": -0.2,
            "this app is totally neutral": 0.0,
            "this app hits positive boundary": config.POSITIVE_COMPOUND,
            "low sentiment but high score": -0.5,
            "high score and great app": 0.8,
        }
        analyzer = MagicMock()
        analyzer.polarity_scores.side_effect = lambda text: {"compound": analyzers[text]}
        spanish = MagicMock()
        spanish.predict.return_value = [
            types.SimpleNamespace(output="NEG", probas={"POS": 0.1, "NEG": 0.8}),
            types.SimpleNamespace(output="NEU", probas={"POS": 0.2, "NEG": 0.2}),
            types.SimpleNamespace(output="POS", probas={"POS": 0.8, "NEG": 0.1}),
        ]
        leia = types.ModuleType("leia")
        leia.SentimentIntensityAnalyzer = MagicMock(return_value=analyzer)
        paths = {"reviews": fake_path, "critical": Path("critical.csv"),
                 "as_reviews": missing_path, "as_critical": Path("as_critical.csv")}
        saved = {}
        metrics = {}
        with patch.dict(sys.modules, {"leia": leia}), \
             patch.object(sentiment.C, "PATHS", paths), \
             patch.object(sentiment.pd, "read_csv", return_value=rows), \
             patch.object(sentiment, "SentimentIntensityAnalyzer", return_value=analyzer), \
             patch.object(sentiment, "spanish_analyzer", return_value=spanish), \
             patch.object(sentiment, "write_csv", side_effect=lambda df, path: saved.update({Path(path).name: df.copy()})), \
             patch.object(sentiment, "update_metrics", side_effect=lambda k, v: metrics.update({k: v})):
            sentiment.main()
        result = saved["critical.csv"]
        self.assertEqual(
            result.content.tolist(),
            [
                "this app is very negative",
                "this app is totally neutral",
                "esta app es muy negativa",
                "esta app es totalmente neutra",
            ],
        )
        self.assertEqual(
            spanish.predict.call_args.args[0],
            ["esta app es muy negativa", "esta app es totalmente neutra", "esta app es muy positiva"],
        )
        self.assertEqual(metrics["06_sentiment_google_play"]["preprocessing"]["n0_collected"], 10)
        self.assertEqual(metrics["06_sentiment_google_play"]["preprocessing"]["removed_empty"], 1)
        self.assertEqual(metrics["06_sentiment_google_play"]["preprocessing"]["removed_short_le_3_words"], 1)
        self.assertEqual(metrics["06_sentiment_google_play"]["preprocessing"]["n1_after_preprocessing"], 8)
        self.assertEqual(metrics["06_sentiment_google_play"]["stars_only_le_3"], 6)
        self.assertEqual(metrics["06_sentiment_google_play"]["critical_reviews"], 4)


class RedactionTests(unittest.TestCase):
    def test_redact_text_removes_identifiers_and_keeps_date_and_money(self):
        text = "Fale com ana@example.com, https://exemplo.com, CPF 123.456.789-00, telefone 11 98765-4321, @luiza; meu nome \u00e9 Fulano de Tal e meu nome e CPF."
        counters = {}
        result = redaction.redact_text(text, counters)
        for marker in ("[EMAIL]", "[URL]", "[CPF]", "[PHONE]", "[HANDLE]", "[NOME]"):
            self.assertIn(marker, result)
        self.assertIn("meu nome e CPF", result)
        self.assertNotIn("Fulano", result)
        self.assertEqual(counters["email"], 1)
        self.assertEqual(counters["url"], 1)
        self.assertEqual(counters["cpf"], 1)
        self.assertEqual(counters["phone"], 1)
        self.assertEqual(counters["handle"], 1)
        self.assertEqual(counters["name"], 1)

    def test_redact_text_handles_nulls_and_ambiguous_numbers(self):
        self.assertEqual(redaction.redact_text(None), "")
        self.assertIn("[POSSIBLE_PHONE_OR_NUMBER]", redaction.redact_text("meu número 123456789"))

    def test_redact_person_names_and_organizations_with_stub_ner(self):
        text = "Carlos gostou do Mobills"
        def fake_ner(_texts, batch_size=32):
            return [[
                {"start": 0, "end": 6, "entity_group": "PER", "score": 0.99},
                {"start": 19, "end": 26, "entity_group": "ORG", "score": 0.95},
            ]]
        redaction._ner = fake_ner
        self.addCleanup(setattr, redaction, "_ner", None)
        counters = {}
        result = redaction.redact_person_names([text], counters)
        self.assertEqual(result, ["[NOME] gostou do [MARCA]"])
        self.assertEqual(counters["person_name"], 1)
        self.assertEqual(counters["other_brand"], 1)

    def test_redact_brands_is_case_and_accent_insensitive_and_respects_word_boundaries(self):
        pattern = redaction.brand_regex({"Mobills", "Financas Ja"})
        counters = {}
        result = redaction.redact_brands(["MOBILLS ajuda; financas-ja tambem. mobillsx fica."], pattern, counters)
        self.assertEqual(result, ["[APP] ajuda; [APP] tambem. mobillsx fica."])
        self.assertEqual(counters["app_brand"], 2)

    def test_generic_brand_terms_are_not_redacted(self):
        pattern = redaction.brand_regex({"Mobills", "era", "wallet"})
        self.assertEqual(redaction.redact_brands(["Mobills era wallet"], pattern), ["[APP] era wallet"])
        self.assertTrue({"era", "wallet"}.issubset(redaction.GENERIC_BRANDS))

    def test_generic_brand_phrase_is_redacted_only_as_proper_noun(self):
        pattern = redaction.brand_regex({"minhas economias", "mis gastos"})
        text = "Perdi minhas economias no Minhas Economias. O MINHAS ECONOMIAS some; controlar mis gastos e Mis Gastos."
        self.assertEqual(
            redaction.redact_brands([text], pattern),
            ["Perdi minhas economias no [APP]. O [APP] some; controlar mis gastos e [APP]."],
        )

    def test_generic_brand_phrase_is_redacted_by_app_context_keeping_the_prefix(self):
        pattern = redaction.brand_regex({"minhas economias", "meu dinheiro"})
        cases = {
            "uso o minhas economias hoje": "uso o [APP] hoje",
            "migrei do app minhas economias": "migrei do app [APP]",
            'referencia para as "minhas economias"': 'referencia para as "[APP]"',
            "bom o aplicativo meu dinheiro": "bom o aplicativo [APP]",
            "nesse app das minhas economias voltei": "nesse app das [APP] voltei",
            "Minhas economias, por exemplo": "[APP], por exemplo",
            # frase comum, com concordância correta: não pode ser alterada
            "perdi todas as minhas economias": "perdi todas as minhas economias",
            "sumiu o meu dinheiro e das minhas economias": "sumiu o meu dinheiro e das minhas economias",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(redaction.redact_brands([text], pattern), [expected])

    def test_single_generic_word_is_redacted_only_mid_sentence_and_capitalized(self):
        pattern = redaction.brand_regex({"era", "all", "wallet"})
        text = "Era bom. All good. Usei o Wallet e o App Era mas era ruim; all data, [x]. Wallet abre."
        self.assertEqual(
            redaction.redact_brands([text], pattern),
            ["Era bom. All good. Usei o [APP] e o App [APP] mas era ruim; all data, [x]. Wallet abre."],
        )

    def test_strict_brand_handles_accents_and_keeps_text_boundaries(self):
        pattern = redaction.brand_regex({"gastos diarios", "mobills"})
        text = "o Gastos Diários trava; Gastos Diarioss fica; mobills tambem."
        self.assertEqual(redaction.redact_brands([text], pattern),
                         ["o [APP] trava; Gastos Diarioss fica; [APP] tambem."])

    def test_brand_regex_returns_none_without_terms(self):
        self.assertIsNone(redaction.brand_regex(set()))

    def test_person_name_span_expansion_never_leaves_partial_word(self):
        text = "atendimento"
        redaction._ner = lambda _texts, batch_size=32: [[
            {"start": 0, "end": 5, "entity_group": "PER", "score": 0.99},
        ]]
        self.addCleanup(setattr, redaction, "_ner", None)
        self.assertEqual(redaction.redact_person_names([text]), ["[NOME]"])


class PublicCheckTests(unittest.TestCase):
    def setUp(self):
        self.brand_patch = patch.object(public, "BRANDS", None)
        self.brand_patch.start()
        self.addCleanup(self.brand_patch.stop)

    @staticmethod
    def frame(content="texto seguro", at="2024-01-02"):
        import pandas as pd
        return pd.DataFrame([{"content": content, "at": at}])

    def test_accepts_clean_redacted_row(self):
        public.check(self.frame(), "teste")

    def test_rejects_remaining_app_brand(self):
        with patch.object(public, "BRANDS", redaction.brand_regex({"Mobills"})):
            with self.assertRaisesRegex(SystemExit, "marca de app"):
                public.check(self.frame("Mobills é bom"), "teste")

    def test_rejects_personal_identifiers(self):
        for text, expected in (("contato ana@example.com", "email"), ("visite https://example.com", "url"),
                               ("fale com @luiza", "handle"),
                               ("meu numero 11 98765-4321", "cpf_ou_telefone"),
                               ("CPF 123.456.789-00", "cpf_ou_telefone")):
            with self.subTest(expected=expected), self.assertRaisesRegex(SystemExit, expected):
                public.check(self.frame(text), "teste")

    def test_rejects_datetime(self):
        with self.assertRaisesRegex(SystemExit, "data com hora"):
            public.check(self.frame(at="2024-01-02 10:30:00"), "teste")


class ManualSentimentCheckTests(unittest.TestCase):
    def test_sample_stratified_builds_100_rows_balanced_by_lang_and_group(self):
        import pandas as pd
        rows = []
        for lang, market in (("pt", "br"), ("en", "us"), ("es", "es")):
            for grupo in ("critica", "removida_positiva"):
                for store in ("google_play", "app_store"):
                    for i in range(25):
                        rows.append({
                            "market": market, "lang_group": lang, "store": store, "grupo": grupo,
                            "app_mask_id": "APP_001", "score": 2, "sentiment": "neg" if grupo == "critica" else "pos",
                            "compound": -0.3 if grupo == "critica" else 0.4,
                            "content": f"avaliacao {lang} {grupo} {store} numero {i}",
                        })
        sheet = manual_check.sample_stratified(pd.DataFrame(rows))
        self.assertEqual(len(sheet), 100)
        self.assertEqual(sheet["grupo"].value_counts().to_dict(), {"critica": 50, "removida_positiva": 50})
        self.assertEqual(sheet["lang_group"].value_counts().to_dict(), {"pt": 34, "en": 33, "es": 33})
        self.assertTrue((sheet["store"] == "app_store").sum() >= 18)

    def test_compute_error_metrics_counts_fp_fn_and_rejects_incomplete(self):
        import pandas as pd
        col = manual_check.ANSWER_COL
        df = pd.DataFrame([
            {"lang_group": "pt", "store": "google_play", "grupo": "critica", col: "s"},
            {"lang_group": "pt", "store": "google_play", "grupo": "critica", col: "n"},  # FP
            {"lang_group": "en", "store": "app_store", "grupo": "removida_positiva", col: "n"},
            {"lang_group": "en", "store": "app_store", "grupo": "removida_positiva", col: "s"},  # FN
        ])
        m = manual_check.compute_error_metrics(df)
        self.assertEqual(m["overall"], {"n": 4, "errors": 2, "error_rate_pct": 50.0})
        self.assertEqual(m["false_positives_in_critical"], {"n": 2, "errors": 1, "error_rate_pct": 50.0})
        self.assertEqual(m["false_negatives_in_removed_positive"], {"n": 2, "errors": 1, "error_rate_pct": 50.0})
        df.loc[0, col] = ""
        with self.assertRaisesRegex(ValueError, "1 linha"):
            manual_check.compute_error_metrics(df)


class BertopicHelpersTests(unittest.TestCase):
    def test_clean_for_embedding_lowercases_and_strips_redaction_markers_only(self):
        raw = "O [APP] cobrou de [NOME] no [LOCAL] via [EMAIL] sem avisar!"
        cleaned = bertopic_mod.clean_for_embedding(raw)
        self.assertEqual(cleaned, "o cobrou de no via sem avisar!")
        for marker in ("[app]", "[nome]", "[local]", "[email]"):
            self.assertNotIn(marker, cleaned)

    def test_deduplicate_group_removes_es_mx_cross_market_duplicates(self):
        import pandas as pd
        rows = pd.DataFrame([
            {"review_id": "R00001", "market": "es", "lang_group": "es", "store": "google_play",
             "app_mask_id": "APP_026", "at": "2026-01-01", "score": 1,
             "content": "La app cobra sin avisar nada", "text_embed": "la app cobra sin avisar nada"},
            {"review_id": "R00002", "market": "mx", "lang_group": "es", "store": "google_play",
             "app_mask_id": "APP_026", "at": "2026-01-01", "score": 1,
             "content": "La app cobra sin avisar nada", "text_embed": "la app cobra sin avisar nada"},
            {"review_id": "R00003", "market": "mx", "lang_group": "es", "store": "google_play",
             "app_mask_id": "APP_026", "at": "2026-01-02", "score": 2,
             "content": "No me deja cancelar la cuenta", "text_embed": "no me deja cancelar la cuenta"},
            {"review_id": "R00004", "market": "mx", "lang_group": "es", "store": "google_play",
             "app_mask_id": "APP_026", "at": "2026-01-03", "score": 1,
             "content": "[NOME] [APP]", "text_embed": ""},
        ])
        out, stats = bertopic_mod.deduplicate_group(rows)
        self.assertEqual(stats, {
            "n_raw_redacted": 4,
            "removed_cross_market_duplicates": 1,
            "removed_empty_after_marker_strip": 1,
            "n_input": 2,
        })
        self.assertEqual(out["review_id"].tolist(), ["R00001", "R00003"])

    def test_build_triage_table_excludes_outliers_and_leaves_decisions_blank(self):
        import pandas as pd
        topic_info = pd.DataFrame([
            {"topic": -1, "n": 50, "palavras_chave": "", "c_v": None},
            {"topic": 0, "n": 120, "palavras_chave": "assinatura, cancelar, cobranca", "c_v": 0.61},
            {"topic": 1, "n": 30, "palavras_chave": "erro, senha, login", "c_v": 0.55},
        ])
        rep = pd.DataFrame([
            {"topic": 0, "rank": 1, "content": "ex 0a"},
            {"topic": 0, "rank": 2, "content": "ex 0b"},
            {"topic": 1, "rank": 1, "content": "ex 1a"},
        ])
        triage = bertopic_mod.build_triage_table(topic_info, rep)
        self.assertEqual(triage["topic"].tolist(), [0, 1])
        self.assertEqual(triage["exemplo_1"].tolist(), ["ex 0a", "ex 1a"])
        self.assertEqual(triage["exemplo_3"].tolist(), ["", ""])
        self.assertTrue((triage["decisao"] == "").all())
        self.assertTrue((triage["categoria_exclusao"] == "").all())
        self.assertTrue((triage["motivo"] == "").all())

    def test_compute_cv_numpy_returns_bounded_coherence(self):
        docs = [
            ["assinatura", "cancelar", "cobranca", "cartao"],
            ["assinatura", "cancelar", "plano", "valor"],
            ["erro", "senha", "login", "conta"],
            ["erro", "login", "acesso", "bloqueado"],
        ]
        scores = bertopic_mod.compute_cv_numpy([["assinatura", "cancelar"], ["erro", "login"]], docs)
        self.assertEqual(len(scores), 2)
        for s in scores:
            self.assertIsNotNone(s)
            self.assertGreaterEqual(s, 0.0)
            self.assertLessEqual(s, 1.0)


class TopicTriageTests(unittest.TestCase):
    def test_build_second_rater_sample_is_blind_and_stratified(self):
        import pandas as pd
        tables = {}
        for lang, n_t in (("pt", 20), ("en", 16), ("es", 8)):
            tables[lang] = pd.DataFrame([
                {
                    "topic": i, "n": 25, "palavras_chave": f"kw{i}",
                    "exemplo_1": "ex1", "exemplo_2": "ex2", "exemplo_3": "ex3", "c_v": 0.5,
                    "decisao": "manter", "categoria_exclusao": "", "motivo": "",
                    "sugestao_ia": "manter", "categoria_sugerida_ia": "", "justificativa_ia": "teste",
                }
                for i in range(n_t)
            ])
        sample = triage_mod.build_second_rater_sample(tables, frac=0.25, seed=42)
        self.assertEqual(len(sample), 11)  # 5 + 4 + 2
        self.assertNotIn("decisao", sample.columns)
        self.assertNotIn("sugestao_ia", sample.columns)
        self.assertNotIn("justificativa_ia", sample.columns)
        self.assertTrue((sample["decisao_pesquisador_2"] == "").all())

    def test_compute_interrater_calculates_kappa_and_disagreements(self):
        import pandas as pd
        tables = {
            "pt": pd.DataFrame([
                {"topic": 0, "decisao": "manter", "categoria_exclusao": ""},
                {"topic": 1, "decisao": "excluir", "categoria_exclusao": "bugs_sincronizacao"},
                {"topic": 2, "decisao": "excluir", "categoria_exclusao": "nao_informativas"},
                {"topic": 3, "decisao": "manter", "categoria_exclusao": ""},
            ]),
        }
        second = pd.DataFrame([
            {"amostra_id": "S001", "idioma": "pt", "topic": 0, "n": 20, "palavras_chave": "a",
             "decisao_pesquisador_2": "manter", "categoria_exclusao_2": "", "motivo_2": ""},
            {"amostra_id": "S002", "idioma": "pt", "topic": 1, "n": 20, "palavras_chave": "b",
             "decisao_pesquisador_2": "excluir", "categoria_exclusao_2": "bugs_sincronizacao", "motivo_2": "bug"},
            {"amostra_id": "S003", "idioma": "pt", "topic": 2, "n": 20, "palavras_chave": "c",
             "decisao_pesquisador_2": "excluir", "categoria_exclusao_2": "nao_informativas", "motivo_2": "vago"},
            {"amostra_id": "S004", "idioma": "pt", "topic": 3, "n": 20, "palavras_chave": "d",
             "decisao_pesquisador_2": "excluir", "categoria_exclusao_2": "usabilidade_funcionalidades", "motivo_2": "ui"},
        ])
        metrics, disagreements = triage_mod.compute_interrater(tables, second)
        self.assertEqual(metrics["overall_decision"]["agreements"], 3)
        self.assertEqual(metrics["overall_decision"]["percent_agreement"], 75.0)
        self.assertEqual(metrics["overall_decision"]["cohen_kappa"], 0.5)
        self.assertEqual(len(disagreements), 1)

    def test_validate_and_summarize_triage_closes_funnel_and_exports_tags(self):
        import pandas as pd
        tables = {
            "pt": pd.DataFrame([
                {"topic": 0, "n": 2, "palavras_chave": "cobranca, cancelar",
                 "decisao": "manter", "categoria_exclusao": "", "motivo": ""},
                {"topic": 1, "n": 1, "palavras_chave": "erro, trava",
                 "decisao": "excluir", "categoria_exclusao": "bugs_sincronizacao", "motivo": "bug técnico"},
            ]),
        }
        rt = {
            "pt": pd.DataFrame([
                {"review_id": "R00001", "market": "br", "store": "google_play", "app_mask_id": "APP_001",
                 "score": 1, "at": "2026-01-01", "compound": -0.5, "content": "texto 1", "topic": 0, "probability": 0.9},
                {"review_id": "R00002", "market": "br", "store": "app_store", "app_mask_id": "APP_002",
                 "score": 2, "at": "2026-01-02", "compound": -0.4, "content": "texto 2", "topic": 0, "probability": 0.8},
                {"review_id": "R00003", "market": "br", "store": "google_play", "app_mask_id": "APP_003",
                 "score": 1, "at": "2026-01-03", "compound": -0.3, "content": "texto 3", "topic": 1, "probability": 0.7},
                {"review_id": "R00004", "market": "br", "store": "google_play", "app_mask_id": "APP_003",
                 "score": 1, "at": "2026-01-04", "compound": -0.2, "content": "outlier", "topic": -1, "probability": 0.0},
            ]),
        }
        summary, frames = triage_mod.validate_and_summarize_triage(tables, rt)
        self.assertEqual(summary["total"]["n4_before_triage"], 3)
        self.assertEqual(summary["total"]["reviews_excluded"], 1)
        self.assertEqual(summary["total"]["n5_final"], 2)
        self.assertEqual(frames[0][1]["citacao_tag"].tolist(), ["[T0, R00001]", "[T0, R00002]"])
        # Rejeita se decisao estiver vazia (não usa sugestao_ia)
        tables["pt"].loc[0, "decisao"] = ""
        with self.assertRaisesRegex(ValueError, "incompleta ou inválida"):
            triage_mod.validate_and_summarize_triage(tables, rt)


class ThematicAnalysisEtapa5Tests(unittest.TestCase):
    def test_validate_gray_mapping_enforces_hierarchy_and_non_explicit_rules(self):
        ok, err = thematic_mod.validate_gray_mapping(
            "explicit", "Obstruction", "Roach Motel", "Immortal Accounts"
        )
        self.assertTrue(ok, err)
        # Meso sem Low (ex.: Forced Continuity) é válido
        ok2, err2 = thematic_mod.validate_gray_mapping(
            "explicit", "Forced Action", "Forced Continuity", ""
        )
        self.assertTrue(ok2, err2)
        # Combinação hierárquica inválida deve falhar
        bad, _ = thematic_mod.validate_gray_mapping(
            "explicit", "Sneaking", "Roach Motel", ""
        )
        self.assertFalse(bad)
        # Status não explícito não pode preencher gray_*
        bad2, _ = thematic_mod.validate_gray_mapping(
            "not_a_dark_pattern", "Forced Action", "Nagging", ""
        )
        self.assertFalse(bad2)
        ok3, err3 = thematic_mod.validate_gray_mapping("insufficient_evidence", "", "", "")
        self.assertTrue(ok3, err3)

    def test_build_dossier_and_sample_keep_human_columns_blank(self):
        import pandas as pd
        triage = {
            "pt": pd.DataFrame([
                {"topic": 7, "n": 2, "c_v": "0.65", "palavras_chave": "assinatura, cancelar",
                 "decisao": "manter", "motivo": "cobrança pós-cancelamento"},
            ]),
            "en": pd.DataFrame(columns=["topic", "n", "c_v", "palavras_chave", "decisao", "motivo"]),
            "es": pd.DataFrame(columns=["topic", "n", "c_v", "palavras_chave", "decisao", "motivo"]),
        }
        corpus = pd.DataFrame([
            {"citacao_tag": "[T7, R00001]", "review_id": "R00001", "idioma": "pt", "market": "br",
             "store": "google_play", "app_mask_id": "APP_001", "score": 1, "at": "2026-01-01",
             "topic": 7, "probability": 0.95, "palavras_chave_topico": "assinatura, cancelar",
             "content": "Cancelei a assinatura e continuam cobrando no cartão"},
            {"citacao_tag": "[T7, R00002]", "review_id": "R00002", "idioma": "pt", "market": "br",
             "store": "app_store", "app_mask_id": "APP_002", "score": 1, "at": "2026-01-02",
             "topic": 7, "probability": 0.85, "palavras_chave_topico": "assinatura, cancelar",
             "content": "Muito caro"},
        ])
        dossier = thematic_mod.build_topic_dossier(triage, corpus)
        sample = thematic_mod.build_stratified_review_sample(corpus, per_topic=2, seed=42)
        self.assertEqual(len(dossier), 1)
        self.assertEqual(len(sample), 2)
        self.assertTrue((dossier["evidencia_dark_pattern"] == "").all())
        self.assertTrue((dossier["gray_high"] == "").all())
        self.assertTrue((sample["evidencia_dark_pattern"] == "").all())
        self.assertTrue((sample["tema"] == "").all())
        # Verificar que apoio *_ia diferencia relato explícito vs. puro preço
        ev_ia = dict(zip(sample["review_id"], sample["evidencia_sugerida_ia"]))
        self.assertEqual(ev_ia["R00001"], "explicit")
        self.assertEqual(ev_ia["R00002"], "not_a_dark_pattern")

    def test_build_second_rater_sheets_strip_human_and_ai_columns(self):
        import pandas as pd
        dossier = pd.DataFrame([
            {"topic_uid": f"PT-T{i:03d}", "idioma": "pt", "topic": i, "n": 20, "c_v": "0.5",
             "palavras_chave": "kw", "motivo_triagem_etapa4": "m", "exemplo_1": "e1",
             "exemplo_2": "e2", "exemplo_3": "e3", "exemplo_4": "e4", "exemplo_5": "e5",
             "evidencia_dark_pattern": "", "evidencia_sugerida_ia": "explicit"}
            for i in range(8)
        ])
        sample = pd.DataFrame([
            {"amostra_id": f"E5-{i:03d}", "topic_uid": "PT-T001", "citacao_tag": f"[T1, R{i:05d}]",
             "idioma": "pt", "market": "br", "store": "google_play", "app_mask_id": "APP_001",
             "score": 1, "at": "2026-01-01", "palavras_chave_topico": "kw", "content": "txt",
             "evidencia_dark_pattern": "", "evidencia_sugerida_ia": "explicit"}
            for i in range(8)
        ])
        d_blind, s_blind = thematic_mod.build_second_rater_sheets(dossier, sample, frac=0.25, seed=42)
        self.assertEqual(len(d_blind), 2)
        self.assertEqual(len(s_blind), 2)
        self.assertFalse(any(c.endswith("_ia") for c in d_blind.columns))
        self.assertFalse(any(c.endswith("_ia") for c in s_blind.columns))
        self.assertNotIn("evidencia_dark_pattern", d_blind.columns)
        self.assertIn("evidencia_dark_pattern_2", d_blind.columns)

    def test_validate_and_summarize_etapa5_rejects_blank_and_aggregates_themes(self):
        import pandas as pd
        dossier = pd.DataFrame([
            {"topic_uid": "PT-T007", "idioma": "pt", "topic": 7, "n": 2,
             "codigos_indutivos": "", "evidencia_dark_pattern": "",
             "gray_high": "", "gray_meso": "", "gray_low": "",
             "tema_candidato": "", "citacao_exemplo_tag": "[T7, R00001]",
             "evidencia_sugerida_ia": "explicit", "gray_high_sugerido_ia": "Forced Action"},
        ])
        sample = pd.DataFrame([
            {"amostra_id": "E5-001", "topic_uid": "PT-T007", "citacao_tag": "[T7, R00001]",
             "codigos_iniciais": "", "evidencia_dark_pattern": "",
             "gray_high": "", "gray_meso": "", "gray_low": "", "tema": ""},
        ])
        corpus = pd.DataFrame([
            {"citacao_tag": "[T7, R00001]", "idioma": "pt", "topic": 7, "app_mask_id": "APP_001"},
            {"citacao_tag": "[T7, R00002]", "idioma": "pt", "topic": 7, "app_mask_id": "APP_002"},
        ])
        # Deve recusar colunas humanas vazias mesmo com *_ia preenchido
        with self.assertRaisesRegex(ValueError, "incompleta ou inválida"):
            thematic_mod.validate_and_summarize_etapa5(dossier, sample, corpus)

        # Preenchendo colunas humanas, deve consolidar temas e prevalência por app
        dossier.loc[0, ["codigos_indutivos", "evidencia_dark_pattern", "gray_high", "gray_meso", "tema_candidato"]] = [
            "cobrança pós-cancelamento", "explicit", "Forced Action", "Forced Continuity", "Armadilhas de assinatura"
        ]
        sample.loc[0, ["codigos_iniciais", "evidencia_dark_pattern", "gray_high", "gray_meso", "tema"]] = [
            "cobrança pós-cancelamento", "explicit", "Forced Action", "Forced Continuity", "Armadilhas de assinatura"
        ]
        metrics, themes_tbl, app_prev = thematic_mod.validate_and_summarize_etapa5(dossier, sample, corpus)
        self.assertEqual(metrics["corpus_reviews_in_explicit_topics"], 2)
        self.assertEqual(metrics["themes_count"], 1)
        self.assertEqual(len(themes_tbl), 1)
        self.assertEqual(len(app_prev), 2)


if __name__ == "__main__":
    unittest.main()
