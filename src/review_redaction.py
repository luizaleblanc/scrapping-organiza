"""Conservative, deterministic redaction for public review text before storage/sharing."""
import re

import pandas as pd

REDACTION_PATTERNS = {
    "email": re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
    "url": re.compile(r"(?i)\b(?:https?://|www\.)\S+"),
    "cpf": re.compile(r"(?<!\d)(?:\d{3}\.?){2}\d{3}-?\d{2}(?!\d)"),
    "phone": re.compile(
        r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)|\d{2,4})"
        r"[\s.-]\d{3,5}[\s.-]\d{4}(?!\w)"
    ),
    "handle": re.compile(r"(?<![\w.+-])@[A-Za-z0-9_][A-Za-z0-9_.-]{1,30}"),
    # Nome que o próprio avaliador escreve ("Meu nome é Fulano de Tal", "Att. Fulano").
    # Troca só o nome (até 5 palavras com maiúscula, aceitando de/da/do/dos/das/del/y/e).
    "name": re.compile(
        r"(\b(?:[Mm]eu nome (?:é|e)|[Mm]e chamo|[Mm]y name is|[Mm]e llamo|[Mm]i nombre es|"
        r"[Aa]tt\.?|[Aa]ss\.?|[Aa]tenciosamente,?|[Aa]tentamente,?|[Ss]incerely,?|[Rr]egards,?) )"
        r"[A-ZÁÉÍÓÚÂÊÔÃÕÇÑ][a-záéíóúâêôãõçñ'-]+"  # minúsculas depois da inicial: siglas (CPF) não contam
        r"(?: (?:(?:de|da|do|dos|das|del|y|e) )?[A-ZÁÉÍÓÚÂÊÔÃÕÇÑ][a-záéíóúâêôãõçñ'-]+){0,4}"
    ),
}
REDACTION_LABELS = {
    "email": "[EMAIL]",
    "url": "[URL]",
    "cpf": "[CPF]",
    "phone": "[PHONE]",
    "handle": "[HANDLE]",
    "name": r"\g<1>[NOME]",  # mantém "Meu nome é", troca só o nome
}
POSSIBLE_NUMBER = re.compile(r"(?<!\d)(?:\d[ .-]{0,2}){7,10}\d(?!\d)")
DATE_SHAPE = re.compile(r"^(?:\d{4}[.-]\d{2}[.-]\d{2}|\d{2}[.-]\d{2}[.-]\d{4})$")
MONEY_MARKER = re.compile(r"(?i)(?:R\$|[$€£])")


def _is_ambiguous_phone_or_number(candidate, text, start, end):
    digit_count = sum(character.isdigit() for character in candidate)
    surrounding = text[max(0, start - 6):min(len(text), end + 6)]
    return (
        8 <= digit_count <= 11
        and not DATE_SHAPE.fullmatch(candidate)
        and not MONEY_MARKER.search(surrounding)
    )


def redact_text(value, counters=None):
    """Redact direct identifiers and ambiguous phone-like number strings."""
    text = "" if pd.isna(value) else str(value)
    if counters is None:
        counters = {}
    for kind, pattern in REDACTION_PATTERNS.items():
        text, count = pattern.subn(REDACTION_LABELS[kind], text)
        counters[kind] = counters.get(kind, 0) + count

    def replace_possible_number(match):
        if _is_ambiguous_phone_or_number(match.group(0), text, match.start(), match.end()):
            kind = "possible_phone_or_number"
            counters[kind] = counters.get(kind, 0) + 1
            return "[POSSIBLE_PHONE_OR_NUMBER]"
        return match.group(0)

    return POSSIBLE_NUMBER.sub(replace_possible_number, text)


def possible_number_counts(series):
    """Count ambiguous phone-like patterns without returning their text."""
    rows = matches = 0
    for value in series.fillna("").astype(str):
        row_matches = 0
        for match in POSSIBLE_NUMBER.finditer(value):
            if _is_ambiguous_phone_or_number(
                match.group(0), value, match.start(), match.end()
            ):
                row_matches += 1
        matches += row_matches
        rows += int(row_matches > 0)
    return {"matches": matches, "rows": rows}


# ---------------------------------------------------------------------------
# Nomes de pessoas em qualquer lugar do texto (pt, en, es): modelo de NER multilíngue.
# Regras não pegam nome solto ("o atendente Carlos me ignorou"). O modelo às vezes marca
# nome de app como pessoa; nesse caso censura a mais, o que não expõe ninguém.
# ---------------------------------------------------------------------------
NER_MODEL = "Davlan/bert-base-multilingual-cased-ner-hrl"
NER_MIN_SCORE = 0.6
NER_LABELS = {"PER": "[NOME]", "ORG": "[MARCA]", "LOC": "[LOCAL]"}  # pessoas, marcas/empresas e lugares
_ner = None


def redact_person_names(texts, counters=None, batch_size=32, ner_cache=None):
    """Troca pessoas por [NOME], empresas (ORG) por [MARCA] e lugares (LOC) por [LOCAL].

    Para lotes grandes (> 64 trechos), deduplica e ordena trechos por comprimento
    antes de chamar o pipeline NER (reduz padding em CPU) e opcionalmente reaproveita
    predições de trechos idênticos via `ner_cache`.
    """
    global _ner
    if counters is None:
        counters = {}
    if _ner is None:
        from transformers import pipeline
        _ner = pipeline("ner", model=NER_MODEL, aggregation_strategy="simple")
    texts = ["" if pd.isna(t) else str(t) for t in texts]
    # Pedaços de até ~800 caracteres (cortados em espaço) para caber no limite do modelo
    # e nenhum trecho de review longa ficar sem verificação.
    pieces = []  # (índice do texto, deslocamento, trecho)
    for i, t in enumerate(texts):
        pos = 0
        while pos < len(t):
            end = len(t) if len(t) - pos <= 800 else (t.rfind(" ", pos, pos + 800) if t.rfind(" ", pos, pos + 800) > pos else pos + 800)
            if t[pos:end].strip():
                pieces.append((i, pos, t[pos:end]))
            pos = end
    if not pieces:
        results = []
    elif len(pieces) <= 64 and ner_cache is None:
        results = _ner([p[2] for p in pieces], batch_size=batch_size)
    else:
        cache = ner_cache if ner_cache is not None else {}
        missing = sorted({p[2] for p in pieces if p[2] not in cache}, key=len)
        if missing:
            chunk = 1024
            for k in range(0, len(missing), chunk):
                part = missing[k:k + chunk]
                for txt, ents in zip(part, _ner(part, batch_size=batch_size)):
                    cache[txt] = ents
                done = min(k + chunk, len(missing))
                if len(missing) > chunk:
                    print(f"  [NER] {done}/{len(missing)} trechos únicos processados", flush=True)
        results = [cache[p[2]] for p in pieces]
    spans = {}
    for (i, off, _), ents in zip(pieces, results):
        spans.setdefault(i, []).extend((off + e["start"], off + e["end"], NER_LABELS[e["entity_group"]])
                                       for e in ents
                                       if e["entity_group"] in NER_LABELS and e["score"] >= NER_MIN_SCORE
                                       and texts[i][off + e["start"]:off + e["end"]] not in ("[APP]", "APP"))
    out = list(texts)
    for i, sp in spans.items():
        t = texts[i]
        widened = set()
        for start, end, label in sp:  # o modelo às vezes marca só parte da palavra: cobre a palavra inteira
            while start > 0 and (t[start - 1].isalnum() or t[start - 1] in "'-"):
                start -= 1
            while end < len(t) and (t[end].isalnum() or t[end] in "'-"):
                end += 1
            widened.add((start, end, label))
        merged = []  # junta trechos sobrepostos
        for start, end, label in sorted(widened):
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(end, merged[-1][1]), merged[-1][2])
            else:
                merged.append((start, end, label))
        sp = merged
        for start, end, label in sorted(sp, reverse=True):
            out[i] = out[i][:start] + label + out[i][end:]
            key = {"[NOME]": "person_name", "[MARCA]": "other_brand", "[LOCAL]": "place"}[label]
            counters[key] = counters.get(key, 0) + 1
    return out


# ---------------------------------------------------------------------------
# Marcas dos apps da amostra dentro do texto ("o Mobills cobra caro" -> "o [APP] cobra caro").
# Nomes que também são palavras ou expressões comuns (GENERIC_BRANDS) e nomes com menos de
# 4 letras não podem ser trocados em qualquer grafia: "perdi minhas economias" e "era bom"
# perderiam o sentido. Para eles só se troca a grafia de nome próprio (ver `brand_regex`).
# Residual conhecido: o nome genérico escrito todo em minúsculas não é trocado.
# ---------------------------------------------------------------------------
GENERIC_BRANDS = {
    "all", "era", "origin", "wallet", "sia", "efe", "fing", "w1", "s1nc", "pierre", "monee", "expend",
    "meus gastos", "minhas financas", "minhas economias", "gastos diarios", "gastos diarios 4", "mis gastos",
    "finanzas personales", "spending tracker", "registro contable", "contabilidad personal",
    "dinero y control de gastos", "ganhos e gastos", "minhas contas e despesas", "mis cuentas y gastos",
    "despesas financas pessoais", "money manager expense budget", "assistente financeiro ia",
    "ai personal finance tracker", "everything money", "cash coach ai", "beyond budget", "orcamento facil",
    "presupuesto rapido", "cofrinho", "ai office", "money pro", "wealthy", "rolly", "fortuno",
    "meu dinheiro",  # app citado por avaliadores, fora da amostra; também é a expressão "meu dinheiro"
}
_ACCENTS = {"a": "[aáàâãä]", "e": "[eéèêë]", "i": "[iíìîï]", "o": "[oóòôõö]", "u": "[uúùûü]",
            "c": "[cç]", "n": "[nñ]", " ": r"[\s\-_.]?"}


_MID_SENTENCE = r"(?<=[a-záàâãäéèêëíìîïóòôõöúùûüçñ0-9,;:]\s)"  # palavra solta só no meio da frase


def _char_class(ch, upper):
    if ch == " ":
        return _ACCENTS[" "]  # separador opcional; não pode virar \S ao subir para maiúscula
    if not upper:
        return _ACCENTS.get(ch, re.escape(ch))
    cls = _ACCENTS.get(ch)
    return cls.upper() if cls else re.escape(ch.upper())


def _after(*words):
    """Lookbehinds (largura fixa cada um) para 'palavra + espaço' sem diferenciar maiúsculas."""
    return "(?i:" + "|".join(rf"(?<=\b{w}\s)" for w in words) + ")"


# Frase genérica logo depois de "app"/"site" ou entre aspas é o nome do app.
_APP_CONTEXT = (
    r"(?:(?<=[\"“”'‘’])|"
    + _after("app", "aplicativo", "aplicação", "aplicacion", "aplicación", "site",
             *(f"{n} {a}" for n in ("app", "aplicativo") for a in ("da", "das", "do", "dos")))
    + ")"
)
# "o minhas economias", "do meus gastos", "el mis gastos": artigo no singular antes de possessivo
# no plural não é a frase comum (que pede "as/dos/los"); só pode ser o nome do app.
_PLURAL_POSSESSIVES = {"minhas", "meus", "mis"}
_ARTICLE_MISMATCH = _after("o", "do", "no", "ao", "pelo", "um", "el", "del")


def _proper_noun_alts(term):
    """Grafias de nome próprio de um termo genérico: 'Minhas Economias' e 'MINHAS ECONOMIAS'.

    Palavra única: só a forma Capitalizada e só no meio da frase (início de frase é
    "Era bom", "All good"); a forma toda em maiúsculas só vale para palavras de 5+ letras.
    Frase: também em qualquer caixa quando o contexto (`_APP_CONTEXT`, `_ARTICLE_MISMATCH`)
    indica que é o nome do app. Esses contextos usam lookbehind, então o prefixo é mantido.
    """
    words = term.split(" ")
    sep = _ACCENTS[" "]
    title = sep.join("".join(_char_class(c, i == 0) for i, c in enumerate(w)) for w in words)
    upper = sep.join("".join(_char_class(c, True) for c in w) for w in words)
    if len(words) == 1:
        alts = [_MID_SENTENCE + title]
        if len(term) >= 5:
            alts.append(_MID_SENTENCE + upper)
        return alts
    contexts = [_APP_CONTEXT] + ([_ARTICLE_MISMATCH] if words[0] in _PLURAL_POSSESSIVES else [])
    anycase = sep.join("".join(_ACCENTS.get(c, re.escape(c)) for c in w) for w in words)
    # Só a 1ª palavra Capitalizada ("Minhas economias, por exemplo"): censura a mais é aceitável.
    first_cap = _char_class(words[0][0], True) + "(?i:" + anycase[len(_ACCENTS.get(words[0][0], re.escape(words[0][0]))):] + ")"
    return [title, upper, first_cap, "(?:" + "|".join(contexts) + ")(?i:" + anycase + ")"]


def brand_regex(terms):
    """Regex única com as marcas, palavra inteira.

    Marcas distintivas (4+ letras): sem diferenciar maiúsculas e acentos. Marcas genéricas
    (`GENERIC_BRANDS`) e com menos de 4 letras: só em grafia de nome próprio (Capitalizada ou
    MAIÚSCULAS, diferenciando maiúsculas), para não destruir palavras comuns.
    """
    terms = {t for t in terms if t}
    loose = sorted({t for t in terms if len(t) >= 4 and t not in GENERIC_BRANDS}, key=len, reverse=True)
    strict = sorted({t for t in terms if t not in loose}, key=len, reverse=True)
    parts = []
    if loose:
        alts = ["".join(_ACCENTS.get(ch, re.escape(ch)) for ch in t) for t in loose]
        parts.append(r"(?i:(?<![\w])(?:" + "|".join(alts) + r")(?![\w]))")
    strict_alts = [alt for t in strict for alt in _proper_noun_alts(t)]
    if strict_alts:
        parts.append(r"(?<![\w])(?:" + "|".join(a for a in strict_alts) + r")(?![\w])")
    return re.compile("|".join(parts)) if parts else None


def redact_brands(texts, pattern, counters=None):
    if counters is None:
        counters = {}
    out = []
    for t in texts:
        t = "" if pd.isna(t) else str(t)
        if pattern is not None:
            t, n = pattern.subn("[APP]", t)
            counters["app_brand"] = counters.get("app_brand", 0) + n
        out.append(t)
    return out
