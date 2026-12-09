"""Etapa 13 — Análise Temática Reflexiva e codificação dedutiva (Etapa 5).

Referencial aprovado pelas autoras:
  - Recorte A estrito (fiel a Alsebayel et al., 2025)
  - Análise Temática Reflexiva (Braun & Clarke, 2006, 2019)
  - Ontologia hierárquica de 3 níveis de Gray et al. (2024, CHI '24, DOI 10.1145/3613904.3642436)

IMPORTANTE: Este script NUNCA copia colunas auxiliares `*_ia` para as colunas oficiais humanas.
Toda codificação final (`codigos_iniciais`/`codigos_indutivos`, `evidencia_dark_pattern`,
`gray_high`, `gray_meso`, `gray_low`, `tema`/`tema_candidato`) exige preenchimento humano.

Modos de uso:
  python src/13_thematic_analysis.py --prepare [--per-topic 5] [--second-rater-frac 0.25]
      Gera em `data/topicos/etapa5/`:
        1. `dossie_63_topicos_N5.csv` (63 tópicos mantidos, colunas humanas em branco + apoio `*_ia`)
        2. `amostra_codificacao_avaliacoes_N5.csv` (amostra estratificada de avaliações com `[T_ID, R_ID]`)
        3. `dossie_segundo_pesquisador_etapa5.csv` e `amostra_segundo_pesquisador_etapa5.csv` (cegas, 25%)
  python src/13_thematic_analysis.py --interrater
      Calcula concordância percentual e Kappa de Cohen entre 1º e 2º pesquisador na Etapa 5.
  python src/13_thematic_analysis.py --summarize
      Valida 100% da codificação humana, consolida `tabela_temas_etapa5.csv` e
      `prevalencia_temas_por_app.csv`, e grava `13_thematic_analysis_etapa5` em `outputs/funnel_metrics.json`.
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
from rules import update_metrics, write_csv  # noqa: E402

SEED = getattr(C, "SEED", 42)
LANGS = ("pt", "en", "es")
TOPICS_ROOT = C.DATA / "topicos"
ETAPA5_DIR = TOPICS_ROOT / "etapa5"

DOSSIER_PATH = ETAPA5_DIR / "dossie_63_topicos_N5.csv"
SAMPLE_PATH = ETAPA5_DIR / "amostra_codificacao_avaliacoes_N5.csv"
SECOND_DOSSIER_PATH = ETAPA5_DIR / "dossie_segundo_pesquisador_etapa5.csv"
SECOND_SAMPLE_PATH = ETAPA5_DIR / "amostra_segundo_pesquisador_etapa5.csv"
DISAGREEMENTS_DOSSIER_PATH = ETAPA5_DIR / "divergencias_dossie_etapa5.csv"
DISAGREEMENTS_SAMPLE_PATH = ETAPA5_DIR / "divergencias_amostra_etapa5.csv"
THEMES_TABLE_PATH = ETAPA5_DIR / "tabela_temas_etapa5.csv"
APP_PREVALENCE_PATH = ETAPA5_DIR / "prevalencia_temas_por_app.csv"

VALID_EVIDENCE = {"explicit", "insufficient_evidence", "not_a_dark_pattern"}

# Árvore oficial de Gray, Santos, Bielova & Mildner (2024, CHI '24 Ontology Reference Sheet)
GRAY_ONTOLOGY = {
    "Obstruction": {
        "Roach Motel": {"Immortal Accounts", "Dead End"},
        "Creating Barriers": {"Price Comparison Prevention", "Intermediate Currency"},
        "Adding Steps": {"Privacy Maze"},
    },
    "Sneaking": {
        "Bait and Switch": {"Disguised Ad"},
        "Hiding Information": {
            "Sneak into Basket",
            "Drip Pricing, Hidden Costs, or Partitioned Pricing",
            "Reference Pricing",
        },
        "(De)contextualizing Cues": {"Conflicting Information", "Information without Context"},
    },
    "Interface Interference": {
        "Manipulating Choice Architecture": {
            "False Hierarchy",
            "Visual Prominence",
            "Bundling",
            "Pressured Selling",
        },
        "Bad Defaults": set(),
        "Emotional or Sensory Manipulation": {"Cuteness", "Positive or Negative Framing"},
        "Trick Questions": set(),
        "Choice Overload": set(),
        "Hidden Information": set(),
        "Language Inaccessibility": {"Wrong Language", "Complex Language"},
        "Feedforward Ambiguity": set(),
    },
    "Forced Action": {
        "Nagging": set(),
        "Forced Continuity": set(),
        "Forced Registration": set(),
        "Forced Communication or Disclosure": {
            "Privacy Zuckering",
            "Friend Spam",
            "Address Book Leeching",
            "Social Pyramid",
        },
        "Gamification": {"Pay-to-Play", "Grinding"},
        "Attention Capture": {"Auto-Play"},
    },
    "Social Engineering": {
        "Scarcity and Popularity Claims": {"High Demand", "Low Stock"},
        "Social Proof": {"Endorsements and Testimonials", "Parasocial Pressure", "Activity Messages"},
        "Urgency": {"Countdown Timer", "Limited Time Message"},
        "Shaming": {"Confirmshaming"},
        "Personalization": set(),
    },
}

CANDIDATE_THEMES = {
    "T1": "Armadilhas de período de teste, renovação silenciosa e obstrução ao cancelamento",
    "T2": "Falsa gratuidade, paywalls coercitivos e revogação de recursos adquiridos",
    "T3": "Publicidade intrusiva, condicionamento de registros por anúncios e interrupção forçada",
    "T4": "Coleta opaca de dados sensíveis e aprisionamento de conta",
}

# Apoio preliminar não vinculante (`*_ia`) para os 63 tópicos mantidos na Etapa 4.
# Formato: (idioma, topic): (codigos_ia, evidencia_ia, high_ia, meso_ia, low_ia, tema_ia, racional_ia)
TOPIC_AI_SUGGESTIONS = {
    # === PORTUGUÊS (29 tópicos) ===
    ("pt", 3): (
        "paywall sobre dados próprios; assinatura paga não liberada",
        "explicit", "Forced Action", "Gamification", "Pay-to-Play", CANDIDATE_THEMES["T2"],
        "Bloqueio de acesso aos gastos já registrados sem assinatura, misturado a relatos de plano pago não ativado.",
    ),
    ("pt", 7): (
        "cobrança após cancelamento; conversão de trial em cobrança",
        "explicit", "Forced Action", "Forced Continuity", "", CANDIDATE_THEMES["T1"],
        "Continuidade de cobrança mesmo após cancelamento durante ou após o período de teste.",
    ),
    ("pt", 8): (
        "paywall integral para funções básicas; restrição de múltiplas contas",
        "explicit", "Forced Action", "Gamification", "Pay-to-Play", CANDIDATE_THEMES["T2"],
        "Funções essenciais de controle financeiro condicionadas a pagamento obrigatório (avaliar casos de mera queixa de preço).",
    ),
    ("pt", 10): (
        "transações condicionadas a anúncios; anúncio redireciona para pagamento",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T3"],
        "Promessa de liberar lançamentos via anúncio que falha ou desvia diretamente para a tela de assinatura.",
    ),
    ("pt", 19): (
        "migração abrupta de gratuito para pago; restrição de lançamentos manuais",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Usuários antigos relatam remoção de funções básicas gratuitas para forçar assinatura mensal.",
    ),
    ("pt", 24): (
        "cobrança inesperada para uso básico; barreira de preço",
        "insufficient_evidence", "", "", "", CANDIDATE_THEMES["T2"],
        "Mistura frustração com exigência de pagamento inesperado e críticas gerais ao preço; requer leitura individual.",
    ),
    ("pt", 29): (
        "divulgado como gratuito mas exige pagamento; sensação de engano",
        "explicit", "Sneaking", "Hiding Information", "Drip Pricing, Hidden Costs, or Partitioned Pricing", CANDIDATE_THEMES["T2"],
        "Expectativa de gratuidade quebrada pela revelação tardia de cobrança obrigatória.",
    ),
    ("pt", 30): (
        "anúncio obrigatório inoperante; funil coercitivo para plano pago",
        "explicit", "Forced Action", "Gamification", "Grinding", CANDIDATE_THEMES["T3"],
        "Exigência de assistir anúncios por operação, cuja falha deixa apenas a opção de pagar.",
    ),
    ("pt", 31): (
        "remoção de backup gratuito no Google Drive; indução à nuvem paga",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Retirada de backup gratuito externo percebida como manobra para forçar assinatura de plano.",
    ),
    ("pt", 39): (
        "propaganda exibida em plano Pro/Premium pago",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T3"],
        "Quebra da proposta do plano pago ao introduzir anúncios para assinantes ativos.",
    ),
    ("pt", 41): (
        "bombardeio de propagandas a cada ação; bloqueio prático de uso",
        "explicit", "Forced Action", "Nagging", "", CANDIDATE_THEMES["T3"],
        "Interrupções publicitárias repetitivas impedindo o lançamento completo de despesas.",
    ),
    ("pt", 49): (
        "cobrança obrigatória após 15 dias sem aviso prévio claro",
        "explicit", "Sneaking", "Hiding Information", "Drip Pricing, Hidden Costs, or Partitioned Pricing", CANDIDATE_THEMES["T1"],
        "Aplicativo aparenta gratuidade inicial e impõe mensalidade após quinzena de uso.",
    ),
    ("pt", 51): (
        "encerramento abrupto da versão gratuita",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Descontinuação unilateral do modo gratuito bloqueando usuários já cadastrados.",
    ),
    ("pt", 52): (
        "exigência opaca de CPF e dados pessoais; permissões excessivas",
        "explicit", "Forced Action", "Forced Communication or Disclosure", "Privacy Zuckering", CANDIDATE_THEMES["T4"],
        "Solicitação de dados sensíveis e permissões mal justificadas logo na criação da conta.",
    ),
    ("pt", 54): (
        "degradação da versão gratuita; upgrade pago não ativado",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Esvaziamento de funções antes acessíveis na versão gratuita combinado a falhas de upgrade.",
    ),
    ("pt", 56): (
        "versão gratuita artificialmente restrita",
        "insufficient_evidence", "", "", "", CANDIDATE_THEMES["T2"],
        "Relatos curtos sobre limitação severa da versão free; verificar caso a caso se há omissão ou apenas freemium restrito.",
    ),
    ("pt", 58): (
        "trial obrigatório de 7 dias descoberto só após cadastro completo",
        "explicit", "Sneaking", "Hiding Information", "Drip Pricing, Hidden Costs, or Partitioned Pricing", CANDIDATE_THEMES["T1"],
        "Ocultação da natureza paga até que o usuário conclua todo o cadastro inicial.",
    ),
    ("pt", 59): (
        "plano Premium pago não liberado ou invalidado após anos",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Perda de validade de compra anterior ou não entrega do acesso Premium adquirido.",
    ),
    ("pt", 62): (
        "atendimento inacessível a assinantes; código de verificação que nunca chega",
        "explicit", "Obstruction", "Roach Motel", "Dead End", CANDIDATE_THEMES["T1"],
        "Fricção severa e canal único quebrado impedindo assinantes pagos de resolver cobrança ou ativação.",
    ),
    ("pt", 63): (
        "bloqueio integral do app após 7 dias de teste",
        "explicit", "Sneaking", "(De)contextualizing Cues", "Information without Context", CANDIDATE_THEMES["T1"],
        "Período de teste apresentado como app funcional que trava toda ação após 7 dias.",
    ),
    ("pt", 80): (
        "limite rígido de 1 a 3 contas forçando upgrade",
        "explicit", "Forced Action", "Gamification", "Pay-to-Play", CANDIDATE_THEMES["T2"],
        "Restrição de carteiras/contas básicas para induzir contratação do plano pago.",
    ),
    ("pt", 82): (
        "exigência de Premium para recursos elementares; corte de funções",
        "explicit", "Forced Action", "Gamification", "Pay-to-Play", CANDIDATE_THEMES["T2"],
        " Monetização percebida como coercitiva sobre operações básicas do cotidiano financeiro.",
    ),
    ("pt", 87): (
        "ausência de opção para excluir conta e dados pessoais",
        "explicit", "Obstruction", "Roach Motel", "Immortal Accounts", CANDIDATE_THEMES["T4"],
        "Impossibilidade de encerrar a conta e remover dados cadastrais diretamente no aplicativo.",
    ),
    ("pt", 94): (
        "cobrança elevada incompatível com app de economia pessoal",
        "not_a_dark_pattern", "", "", "", CANDIDATE_THEMES["T2"],
        "Tópico de fronteira centrado em crítica ao preço/modelo pago sem descrever engano de interface na maioria dos exemplos.",
    ),
    ("pt", 95): (
        "cobrança recorrente no cartão após cancelamento confirmado",
        "explicit", "Forced Action", "Forced Continuity", "", CANDIDATE_THEMES["T1"],
        "Tentativas contínuas de débito em cartão mesmo após o usuário cancelar a assinatura.",
    ),
    ("pt", 98): (
        "nova versão redesenhada para forçar migração ao plano pago",
        "explicit", "Interface Interference", "Manipulating Choice Architecture", "Pressured Selling", CANDIDATE_THEMES["T2"],
        "Fluxos manuais dificultados na atualização para empurrar usuários antigos à assinatura paga.",
    ),
    ("pt", 100): (
        "omissão sobre bloqueio total pós-teste; impossível testar sem pagar",
        "explicit", "Sneaking", "(De)contextualizing Cues", "Information without Context", CANDIDATE_THEMES["T1"],
        "Falta de aviso claro de que o término do trial encerra todo o acesso, não apenas funções extras.",
    ),
    ("pt", 103): (
        "assinatura Premium vendida com promessa de integração bancária inoperante",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Contratação paga motivada por funcionalidade anunciada que não é entregue na prática.",
    ),
    ("pt", 109): (
        "cobrança sem uso efetivo; pedido de estorno/reembolso",
        "explicit", "Forced Action", "Forced Continuity", "", CANDIDATE_THEMES["T1"],
        "Débito inesperado sem utilização do serviço gerando sensação de engano e demanda de reembolso.",
    ),
    # === INGLÊS (21 tópicos) ===
    ("en", 1): (
        "pop-up ads interrompendo registro de despesas",
        "explicit", "Forced Action", "Nagging", "", CANDIDATE_THEMES["T3"],
        "Anúncios pop-up recorrentes interrompem o fluxo no exato momento de lançar transações.",
    ),
    ("en", 5): (
        "mensalidade oculta não informada; bloqueio de visualização dos próprios gastos",
        "explicit", "Sneaking", "Hiding Information", "Drip Pricing, Hidden Costs, or Partitioned Pricing", CANDIDATE_THEMES["T2"],
        "Omissão inicial da cobrança recorrente e bloqueio posterior da consulta às despesas registradas.",
    ),
    ("en", 6): (
        "paywall obrigatório e preço considerado abusivo",
        "insufficient_evidence", "", "", "", CANDIDATE_THEMES["T2"],
        "Combina bloqueio total sem pagamento com críticas diretas de preço alto; requer distinção por avaliação.",
    ),
    ("en", 7): (
        "botão de cancelamento oculto no trial; cobrança anual após cancelar",
        "explicit", "Obstruction", "Roach Motel", "Dead End", CANDIDATE_THEMES["T1"],
        "Ausência de botão visível para encerrar free trial seguida de cobrança anual integral (Forced Continuity associado).",
    ),
    ("en", 9): (
        "assinatura mensal obrigatória para funções básicas",
        "explicit", "Forced Action", "Gamification", "Pay-to-Play", CANDIDATE_THEMES["T2"],
        "Impossibilidade de uso sem assinatura recorrente em aplicativo buscado como gratuito.",
    ),
    ("en", 11): (
        "compra anterior da versão Pro não reconhecida exigindo novo pagamento",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Usuários que já adquiriram versão Pro são solicitados a pagar novamente para acessar recursos.",
    ),
    ("en", 12): (
        "barreiras e falta de suporte para cancelar assinatura",
        "explicit", "Obstruction", "Roach Motel", "Dead End", CANDIDATE_THEMES["T1"],
        "Fluxo de cancelamento difícil, inoperante ou sem auxílio do suporte.",
    ),
    ("en", 16): (
        "spam contínuo após unsubscribe; alegação de venda de dados pessoais",
        "explicit", "Forced Action", "Forced Communication or Disclosure", "Privacy Zuckering", CANDIDATE_THEMES["T4"],
        "Envio persistente de e-mails/chamadas após descadastro e relatos de compartilhamento não autorizado de dados.",
    ),
    ("en", 23): (
        "app trava ao tentar cancelar; promessa falha de cancelamento de assinaturas",
        "explicit", "Obstruction", "Roach Motel", "Dead End", CANDIDATE_THEMES["T1"],
        "Falha recorrente no fluxo de cancelamento mantendo o usuário cobrado por meses.",
    ),
    ("en", 44): (
        "avaliação em estrelas forçada; preço mensal anunciado com cobrança anual única",
        "explicit", "Sneaking", "(De)contextualizing Cues", "Information without Context", CANDIDATE_THEMES["T3"],
        "Combina nagging por avaliação e apresentação enganosa de preço mensal faturado anualmente.",
    ),
    ("en", 46): (
        "migração de recursos gratuitos para paywall/anúncios; aprisionamento em plano anual",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Usuários antigos relatam retirada de funções gratuitas (limite de transações/anúncios) e retenção anual sem suporte.",
    ),
    ("en", 47): (
        "cobranças recorrentes meses após cancelamento da conta",
        "explicit", "Forced Action", "Forced Continuity", "", CANDIDATE_THEMES["T1"],
        "Persistência de débitos mensais mesmo após encerramento explícito da assinatura.",
    ),
    ("en", 58): (
        "taxa antecipada não reembolsável sobre economia de contas inexistente ou efêmera",
        "explicit", "Sneaking", "(De)contextualizing Cues", "Conflicting Information", CANDIDATE_THEMES["T2"],
        "Cobrança upfront baseada em suposta economia anual que desaparece ou já existia.",
    ),
    ("en", 60): (
        "opção de cancelamento impossível de localizar",
        "explicit", "Obstruction", "Roach Motel", "Dead End", CANDIDATE_THEMES["T1"],
        "Usuários não conseguem encontrar onde cancelar a assinatura dentro do aplicativo.",
    ),
    ("en", 68): (
        "bloqueio ou quase impossibilidade de excluir a própria conta",
        "explicit", "Obstruction", "Roach Motel", "Immortal Accounts", CANDIDATE_THEMES["T4"],
        "Barreiras severas impedindo a exclusão definitiva da conta do usuário.",
    ),
    ("en", 80): (
        "coleta de dados antes de revelar taxa alta; assinatura impossível de localizar para cancelar",
        "explicit", "Obstruction", "Roach Motel", "Dead End", CANDIDATE_THEMES["T1"],
        "Combina coleta prévia de dados + paywall oculto (Drip Pricing) com ocultação do vínculo de cancelamento.",
    ),
    ("en", 82): (
        "compra vitalícia/Pro desconsiderada; exigência de pagamento sem teste prévio",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Não reconhecimento de licença paga anteriormente e dificuldade de reembolso.",
    ),
    ("en", 83): (
        "garantia de reembolso de 30 dias negada; cobrança vitalícia pulando o free trial",
        "explicit", "Obstruction", "Adding Steps", "", CANDIDATE_THEMES["T1"],
        "Jogo de empurra entre app e loja para negar reembolso prometido e cobrança direta sem o trial anunciado.",
    ),
    ("en", 86): (
        "solicitação excessiva e suspeita de dados pessoais sensíveis",
        "explicit", "Forced Action", "Forced Communication or Disclosure", "Privacy Zuckering", CANDIDATE_THEMES["T4"],
        "Coleta desproporcional de informações pessoais percebida como invasiva para a função do app.",
    ),
    ("en", 87): (
        "cobrança mensal contínua mesmo após cancelar e desinstalar",
        "explicit", "Forced Action", "Forced Continuity", "", CANDIDATE_THEMES["T1"],
        "Manutenção de faturamento recorrente após cancelamento formal do serviço.",
    ),
    ("en", 90): (
        "anunciado como gratuito mas exige pagamento imediato",
        "explicit", "Sneaking", "Hiding Information", "Drip Pricing, Hidden Costs, or Partitioned Pricing", CANDIDATE_THEMES["T2"],
        "Quebra direta da promessa de gratuidade na listagem/entrada do aplicativo.",
    ),
    # === ESPANHOL (13 tópicos) ===
    ("es", 3): (
        "remoção de funções gratuitas; cobrança para consultar gastos anteriores próprios",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Conversão de recursos antes gratuitos em pagos, bloqueando acesso ao histórico pessoal.",
    ),
    ("es", 7): (
        "versão gratuita inoperante obrigando compra do Premium",
        "explicit", "Forced Action", "Gamification", "Pay-to-Play", CANDIDATE_THEMES["T2"],
        "Inviabilização prática do plano gratuito para forçar aquisição da versão paga.",
    ),
    ("es", 9): (
        "assinatura permanente revogada exigindo novo pagamento; Premium pago não ativado",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Revogação unilateral de assinatura permanente já paga e falhas graves na entrega do plano cobrado.",
    ),
    ("es", 11): (
        "publicidade obrigatória para sincronizar ou registrar cada operação",
        "explicit", "Forced Action", "Gamification", "Grinding", CANDIDATE_THEMES["T3"],
        "Monetização abrupta que condiciona cada transação financeira à visualização de anúncio (muitas vezes travado).",
    ),
    ("es", 13): (
        "paywall até para segurança biométrica e funções básicas",
        "explicit", "Forced Action", "Gamification", "Pay-to-Play", CANDIDATE_THEMES["T2"],
        "Restrição de funções elementares e de proteção (biometria) exclusivamente ao plano pago caro.",
    ),
    ("es", 20): (
        "saturação extrema de anúncios inviabilizando o uso",
        "explicit", "Forced Action", "Nagging", "", CANDIDATE_THEMES["T3"],
        "Frequência excessiva de publicidade interrompendo continuamente a navegação.",
    ),
    ("es", 28): (
        "anúncios mantidos mesmo após pagamento da versão Premium",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T3"],
        "Continuidade de exibição publicitária para usuários que pagaram especificamente pelo plano Premium.",
    ),
    ("es", 31): (
        "licença vitalícia invalidada em nova versão exigindo recompra",
        "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
        "Descarte da licença 'de por vida' adquirida anteriormente ao atualizar de versão.",
    ),
    ("es", 34): (
        "valor da assinatura descontado sem liberação das funções Premium",
        "insufficient_evidence", "", "", "", CANDIDATE_THEMES["T2"],
        "Relatos centrados em pagamento debitado sem ativação após compra/reinstalação; verificar falha técnica vs. obstrução.",
    ),
    ("es", 37): (
        "impossibilidade de excluir a própria conta no aplicativo",
        "explicit", "Obstruction", "Roach Motel", "Immortal Accounts", CANDIDATE_THEMES["T4"],
        "Bloqueio direto à tentativa do usuário de eliminar sua conta.",
    ),
    ("es", 38): (
        "vídeo publicitário obrigatório para lançar cada gasto ou receita",
        "explicit", "Forced Action", "Gamification", "Grinding", CANDIDATE_THEMES["T3"],
        "Imposição de visualização de vídeo comercial a cada registro financeiro (com bloqueio quando o vídeo falha).",
    ),
    ("es", 42): (
        "apresentado como grátis mas cobra logo após o registro",
        "explicit", "Sneaking", "Hiding Information", "Drip Pricing, Hidden Costs, or Partitioned Pricing", CANDIDATE_THEMES["T2"],
        "Cobrança imediata revelada apenas depois que o usuário baixa e se registra esperando app gratuito.",
    ),
    ("es", 44): (
        "limite rígido de 3 contas na versão gratuita forçando assinatura",
        "explicit", "Forced Action", "Gamification", "Pay-to-Play", CANDIDATE_THEMES["T2"],
        "Teto artificial baixo de contas para compelir migração ao plano pago.",
    ),
}


def _load_cohen_kappa():
    spec = importlib.util.spec_from_file_location(
        "triage_topics_12", Path(__file__).resolve().parent / "12_triage_topics.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.cohen_kappa


cohen_kappa = _load_cohen_kappa()


def norm_str(val):
    return "" if pd.isna(val) else str(val).strip()


def validate_gray_mapping(evidencia, high, meso, low):
    """Valida consistência estrita com a árvore de 3 níveis de Gray et al. (2024)."""
    ev = norm_str(evidencia)
    h, m, lo = norm_str(high), norm_str(meso), norm_str(low)
    if ev not in VALID_EVIDENCE:
        return False, f"evidencia_dark_pattern inválida ({ev!r}); use {sorted(VALID_EVIDENCE)}"
    if ev != "explicit":
        if h or m or lo:
            return False, f"Para {ev!r}, gray_high/gray_meso/gray_low devem ficar vazios (recebido: {h!r}/{m!r}/{lo!r})"
        return True, ""
    if h not in GRAY_ONTOLOGY:
        return False, f"gray_high inválido ({h!r}); válidos: {sorted(GRAY_ONTOLOGY)}"
    if m not in GRAY_ONTOLOGY[h]:
        return False, f"gray_meso inválido ({m!r}) para gray_high={h!r}; válidos: {sorted(GRAY_ONTOLOGY[h])}"
    valid_lows = GRAY_ONTOLOGY[h][m]
    if lo and lo not in valid_lows:
        return False, f"gray_low inválido ({lo!r}) para {h!r} > {m!r}; válidos: {sorted(valid_lows)} ou vazio"
    return True, ""


# Validar todas as 63 sugestões de tópicos em tempo de importação
for _k, _v in TOPIC_AI_SUGGESTIONS.items():
    _ok, _err = validate_gray_mapping(_v[1], _v[2], _v[3], _v[4])
    assert _ok, f"Erro interno em TOPIC_AI_SUGGESTIONS[{_k}]: {_err}"


_RE_DELETE_ACCOUNT = re.compile(
    r"\b(excluir .{0,20}conta|apagar .{0,20}conta|deletar .{0,20}conta|"
    r"delete .{0,20}account|eliminar .{0,20}cuenta|borrar .{0,20}cuenta)\b",
    re.I,
)
_RE_CHARGED_AFTER_CANCEL = re.compile(
    r"\b(cancelei .{0,45}(cobr|debit|tax)|cancelamento .{0,35}continu.{0,20}cobr|"
    r"cancel(?:ed|led) .{0,45}(?:still )?(?:charg|bill)|uninstalled .{0,35}still .{0,20}charg|"
    r"cancel[eé] .{0,45}(?:siguen |contin[uú]an )?cobr)\b",
    re.I,
)
_RE_HARD_TO_CANCEL = re.compile(
    r"\b(how do i cancel|can'?t find .{0,25}cancel|hard to cancel|impossible to cancel|"
    r"try to cancel .{0,25}crash|n[aã]o consigo cancelar|onde cancela|no me deja cancelar)\b",
    re.I,
)
_RE_PRIVACY_DATA = re.compile(
    r"\b(cpf|dados pessoais|privacidade|permiss[oõ]es|personal info|sell your data|"
    r"spam .{0,25}unsubscribe|unsubscribe .{0,25}still get)\b",
    re.I,
)
_RE_ADS_ON_PAID = re.compile(
    r"\b(propaganda .{0,30}(?:pro|premium|pago)|pagando .{0,25}propaganda|"
    r"premium .{0,35}(?:siguen|apareciendo) anuncios|pague .{0,30}siguen apareciendo anuncios)\b",
    re.I,
)
_RE_VIDEO_AD_GATE = re.compile(
    r"\b(assistir .{0,20}(?:an[uú]ncio|v[ií]deo) .{0,35}(?:liberar|transa|lan[cç])|"
    r"ver .{0,20}(?:publicidad|v[ií]deo|video) .{0,35}(?:agregar|cargar|transacci|operaci)|"
    r"watch(?:ing)? ad .{0,30}transaction)\b",
    re.I,
)
_RE_POPUP_ADS_NAGGING = re.compile(
    r"\b(made me rate|too many ads|ad pops up|cheio de propaganda|s[oó] tem propaganda|"
    r"llena de publicidad|demasiada publicidad|a cada clique .{0,20}propaganda)\b",
    re.I,
)
_RE_BAIT_SWITCH = re.compile(
    r"\b(antes era .{0,25}gr[aá]tis|passou a ser pago|quitaron features|"
    r"licencia .{0,25}(?:por vida|vital[ií]cia)|lifetime .{0,30}not recogni|"
    r"purchased .{0,25}asking me to pay again|mudan[cç]a for[cç]ada do backup)\b",
    re.I,
)
_RE_HIDDEN_FEE_TRIAL = re.compile(
    r"\b(n[aã]o [eé] gr[aá]tis|n[aã]o [eé] gratuito|it is not free|this is not free|"
    r"mentira que es gratis|periodo de teste ativado|after they take your information|"
    r"monthly price .{0,30}yearly|depois de (?:15|quinze|7|sete) dias .{0,20}pagar)\b",
    re.I,
)
_RE_ACTIVATION_BUG_ONLY = re.compile(
    r"\b(comprei .{0,30}n[aã]o liberou|paguei .{0,30}n[aã]o atualiza|"
    r"purchased pro version\.? but application is not updated|"
    r"compre la versi[oó]n premium .{0,35}no se me volvio premium|"
    r"abone la suscripci[oó]n .{0,35}no se actualiza)\b",
    re.I,
)
_RE_PURE_PRICE_ONLY = re.compile(
    r"^\s*(?:muito caro|caro demais|overpriced|muy caro|too expensive|not worth the price)[.!?\s]*$",
    re.I,
)


def suggest_review_coding_ia(text, lang, topic_id):
    """Gera sugestão preliminar conservadora (`*_ia`) para uma avaliação individual."""
    txt = norm_str(text)
    t_sug = TOPIC_AI_SUGGESTIONS.get((lang, int(topic_id)))
    fallback_theme = t_sug[5] if t_sug else CANDIDATE_THEMES["T2"]

    if _RE_PURE_PRICE_ONLY.search(txt):
        return (
            "insatisfação isolada com preço",
            "not_a_dark_pattern", "", "", "", fallback_theme,
            "Comentário restrito ao valor cobrado, sem descrever omissão, coerção ou armadilha de interface.",
        )
    if _RE_DELETE_ACCOUNT.search(txt):
        return (
            "bloqueio ou ausência de opção para excluir conta",
            "explicit", "Obstruction", "Roach Motel", "Immortal Accounts", CANDIDATE_THEMES["T4"],
            "Relato explícito de impedimento à exclusão da própria conta ou dados.",
        )
    if _RE_CHARGED_AFTER_CANCEL.search(txt):
        return (
            "cobrança mantida após cancelamento",
            "explicit", "Forced Action", "Forced Continuity", "", CANDIDATE_THEMES["T1"],
            "Relato explícito de débito recorrente persistindo após pedido de cancelamento.",
        )
    if _RE_HARD_TO_CANCEL.search(txt):
        return (
            "obstrução ao fluxo de cancelamento",
            "explicit", "Obstruction", "Roach Motel", "Dead End", CANDIDATE_THEMES["T1"],
            "Relato explícito de dificuldade ou bloqueio para localizar/concluir o cancelamento.",
        )
    if _RE_PRIVACY_DATA.search(txt):
        return (
            "coleta excessiva de dados ou spam pós-descadastro",
            "explicit", "Forced Action", "Forced Communication or Disclosure", "Privacy Zuckering", CANDIDATE_THEMES["T4"],
            "Relato explícito sobre exigência opaca de dados sensíveis/permissões ou violação de descadastro.",
        )
    if _RE_ADS_ON_PAID.search(txt):
        return (
            "exibição de anúncios em plano pago",
            "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T3"],
            "Quebra de expectativa em assinatura Pro/Premium com manutenção de publicidade.",
        )
    if _RE_VIDEO_AD_GATE.search(txt):
        return (
            "anúncio/vídeo obrigatório por transação registrada",
            "explicit", "Forced Action", "Gamification", "Grinding", CANDIDATE_THEMES["T3"],
            "Condicionamento repetitivo de lançamentos financeiros à exibição de anúncios.",
        )
    if _RE_POPUP_ADS_NAGGING.search(txt):
        return (
            "interrupção repetitiva por anúncios ou prompt de avaliação",
            "explicit", "Forced Action", "Nagging", "", CANDIDATE_THEMES["T3"],
            "Interrupções persistentes durante o fluxo principal do usuário.",
        )
    if _RE_BAIT_SWITCH.search(txt):
        return (
            "revogação de recurso gratuito ou de licença já comprada",
            "explicit", "Sneaking", "Bait and Switch", "", CANDIDATE_THEMES["T2"],
            "Mudança unilateral retirando funcionalidade gratuita/vitalícia já estabelecida.",
        )
    if _RE_HIDDEN_FEE_TRIAL.search(txt):
        return (
            "cobrança ou trial obrigatório revelado tardiamente",
            "explicit", "Sneaking", "Hiding Information",
            "Drip Pricing, Hidden Costs, or Partitioned Pricing", fallback_theme,
            "Apresentação inicial como gratuito com exigência tardia de assinatura ou cobrança anual oculta.",
        )
    if _RE_ACTIVATION_BUG_ONLY.search(txt):
        return (
            "assinatura paga sem liberação imediata do plano",
            "insufficient_evidence", "", "", "", fallback_theme,
            "Relato de falha na ativação do plano pago sem evidência textual suficiente para distinguir bug técnico de engano.",
        )
    if t_sug:
        return t_sug
    return (
        "revisar relato no contexto do tópico",
        "insufficient_evidence", "", "", "", fallback_theme,
        "Sem pista lexical específica; requer leitura humana integral.",
    )


def make_topic_uid(lang, topic_id):
    return f"{str(lang).upper()}-T{int(topic_id):03d}"


def build_topic_dossier(triage_by_lang, corpus_df):
    """Monta `dossie_63_topicos_N5.csv` com colunas humanas 100% em branco e apoio `*_ia`."""
    n5_total = len(corpus_df)
    rows = []
    for lang in LANGS:
        tdf = triage_by_lang[lang].copy()
        kept = tdf[tdf["decisao"].astype(str).str.strip().str.lower() == "manter"].copy()
        kept["n_int"] = kept["n"].astype(int)
        kept = kept.sort_values(["n_int", "topic"], ascending=[False, True])
        lang_corpus = corpus_df[corpus_df["idioma"] == lang]

        for r in kept.itertuples():
            tid = int(r.topic)
            sub = lang_corpus[lang_corpus["topic"].astype(int) == tid].copy()
            sub_sorted = sub.sort_values(
                ["probability", "review_id"], ascending=[False, True]
            )
            ex_texts = []
            for ex_row in sub_sorted.head(5).itertuples():
                clean_txt = norm_str(ex_row.content).replace("\r", " ").replace("\n", " ")
                ex_texts.append(f"{ex_row.citacao_tag} ({ex_row.app_mask_id}, {ex_row.store}, ★{ex_row.score}): {clean_txt}")
            while len(ex_texts) < 5:
                ex_texts.append("")

            app_counts = sub["app_mask_id"].value_counts()
            top_apps = "; ".join(f"{app} ({cnt})" for app, cnt in app_counts.head(3).items())

            sug = TOPIC_AI_SUGGESTIONS.get(
                (lang, tid),
                ("revisar tópico", "insufficient_evidence", "", "", "", CANDIDATE_THEMES["T2"], "Revisão manual."),
            )
            n_val = int(len(sub))
            rows.append({
                "topic_uid": make_topic_uid(lang, tid),
                "idioma": lang,
                "topic": tid,
                "n": n_val,
                "pct_n5": round(100.0 * n_val / n5_total, 2) if n5_total else 0.0,
                "n_apps": int(sub["app_mask_id"].nunique()),
                "top_apps_masked": top_apps,
                "c_v": r.c_v,
                "palavras_chave": r.palavras_chave,
                "motivo_triagem_etapa4": r.motivo,
                "exemplo_1": ex_texts[0],
                "exemplo_2": ex_texts[1],
                "exemplo_3": ex_texts[2],
                "exemplo_4": ex_texts[3],
                "exemplo_5": ex_texts[4],
                # Colunas oficiais humanas (SEMPRE em branco na preparação)
                "codigos_indutivos": "",
                "evidencia_dark_pattern": "",
                "gray_high": "",
                "gray_meso": "",
                "gray_low": "",
                "tema_candidato": "",
                "citacao_exemplo_tag": "",
                "memorando_analitico": "",
                # Colunas auxiliares não vinculantes (`*_ia`)
                "codigos_sugeridos_ia": sug[0],
                "evidencia_sugerida_ia": sug[1],
                "gray_high_sugerido_ia": sug[2],
                "gray_meso_sugerido_ia": sug[3],
                "gray_low_sugerido_ia": sug[4],
                "tema_sugerido_ia": sug[5],
                "racional_ia": sug[6],
            })
    out = pd.DataFrame(rows)
    for col in (
        "codigos_indutivos", "evidencia_dark_pattern", "gray_high", "gray_meso",
        "gray_low", "tema_candidato", "citacao_exemplo_tag", "memorando_analitico",
    ):
        assert (out[col] == "").all(), f"Coluna humana {col} não está vazia!"
    return out


def build_stratified_review_sample(corpus_df, per_topic=5, seed=SEED):
    """Seleciona amostra estratificada determinística por tópico (`per_topic` avaliações/tópico)."""
    parts = []
    for lang in LANGS:
        lang_df = corpus_df[corpus_df["idioma"] == lang].copy()
        for tid in sorted(lang_df["topic"].astype(int).unique()):
            sub = lang_df[lang_df["topic"].astype(int) == tid].copy()
            sub = sub.sort_values(["probability", "review_id"], ascending=[False, True])
            n_target = min(per_topic, len(sub))
            n_rep = min(2, n_target)

            # Até 2 representativas priorizando apps distintos quando possível
            rep_indices = []
            seen_apps = set()
            for idx, r in sub.iterrows():
                if r["app_mask_id"] not in seen_apps:
                    rep_indices.append(idx)
                    seen_apps.add(r["app_mask_id"])
                if len(rep_indices) == n_rep:
                    break
            if len(rep_indices) < n_rep:
                for idx in sub.index:
                    if idx not in rep_indices:
                        rep_indices.append(idx)
                    if len(rep_indices) == n_rep:
                        break

            rep_df = sub.loc[rep_indices].copy()
            rep_df["selecao"] = "representativa"

            rem = sub.drop(index=rep_indices)
            n_rand = n_target - len(rep_df)
            if n_rand > 0 and len(rem) > 0:
                # Estratificar entre lojas quando houver ambas no tópico
                stores = sorted(rem["store"].unique())
                rand_chunks = []
                if len(stores) > 1 and n_rand >= 2:
                    as_rem = rem[rem["store"] == "app_store"]
                    if len(as_rem) > 0:
                        pick_as = as_rem.sample(1, random_state=seed + tid)
                        rand_chunks.append(pick_as)
                        rem = rem.drop(index=pick_as.index)
                        n_rand -= 1
                if n_rand > 0 and len(rem) > 0:
                    rand_chunks.append(rem.sample(min(n_rand, len(rem)), random_state=seed + tid))
                rand_df = pd.concat(rand_chunks, ignore_index=False).copy()
                rand_df["selecao"] = "aleatoria_estratificada"
                chosen = pd.concat([rep_df, rand_df], ignore_index=True)
            else:
                chosen = rep_df.reset_index(drop=True)

            chosen["topic_uid"] = make_topic_uid(lang, tid)
            parts.append(chosen)

    sampled = pd.concat(parts, ignore_index=True)
    rows = []
    for i, r in enumerate(sampled.itertuples(), start=1):
        sug = suggest_review_coding_ia(r.content, r.idioma, int(r.topic))
        rows.append({
            "amostra_id": f"E5-{i:03d}",
            "topic_uid": r.topic_uid,
            "citacao_tag": r.citacao_tag,
            "review_id": r.review_id,
            "idioma": r.idioma,
            "market": r.market,
            "store": r.store,
            "app_mask_id": r.app_mask_id,
            "score": r.score,
            "at": r.at,
            "topic": int(r.topic),
            "probability": r.probability,
            "selecao": r.selecao,
            "palavras_chave_topico": r.palavras_chave_topico,
            "content": r.content,
            # Colunas oficiais humanas (SEMPRE em branco na preparação)
            "codigos_iniciais": "",
            "evidencia_dark_pattern": "",
            "gray_high": "",
            "gray_meso": "",
            "gray_low": "",
            "tema": "",
            "trecho_evidencia": "",
            "observacao": "",
            # Colunas auxiliares não vinculantes (`*_ia`)
            "codigos_sugeridos_ia": sug[0],
            "evidencia_sugerida_ia": sug[1],
            "gray_high_sugerido_ia": sug[2],
            "gray_meso_sugerido_ia": sug[3],
            "gray_low_sugerido_ia": sug[4],
            "tema_sugerido_ia": sug[5],
            "justificativa_ia": sug[6],
        })
    out = pd.DataFrame(rows)
    for col in (
        "codigos_iniciais", "evidencia_dark_pattern", "gray_high", "gray_meso",
        "gray_low", "tema", "trecho_evidencia", "observacao",
    ):
        assert (out[col] == "").all(), f"Coluna humana {col} não está vazia!"
    return out


def build_second_rater_sheets(dossier_df, sample_df, frac=0.25, seed=SEED):
    """Gera planilhas cegas (25% estratificadas por idioma, sem colunas humanas do 1º nem `*_ia`)."""
    d_parts = []
    for lang in LANGS:
        sub = dossier_df[dossier_df["idioma"] == lang]
        if len(sub) == 0:
            continue
        k = max(1, round(len(sub) * frac))
        d_parts.append(sub.sample(min(k, len(sub)), random_state=seed))
    d_blind = pd.concat(d_parts, ignore_index=True).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    d_cols = [
        "topic_uid", "idioma", "topic", "n", "c_v", "palavras_chave",
        "motivo_triagem_etapa4", "exemplo_1", "exemplo_2", "exemplo_3", "exemplo_4", "exemplo_5",
    ]
    d_blind = d_blind[d_cols].copy()
    for col in (
        "codigos_indutivos_2", "evidencia_dark_pattern_2", "gray_high_2",
        "gray_meso_2", "gray_low_2", "tema_candidato_2", "memorando_2",
    ):
        d_blind[col] = ""

    s_parts = []
    for lang in LANGS:
        sub = sample_df[sample_df["idioma"] == lang]
        if len(sub) == 0:
            continue
        k = max(1, round(len(sub) * frac))
        s_parts.append(sub.sample(min(k, len(sub)), random_state=seed))
    s_blind = pd.concat(s_parts, ignore_index=True).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    s_cols = [
        "amostra_id", "topic_uid", "citacao_tag", "idioma", "market", "store",
        "app_mask_id", "score", "at", "palavras_chave_topico", "content",
    ]
    s_blind = s_blind[s_cols].copy()
    for col in (
        "codigos_iniciais_2", "evidencia_dark_pattern_2", "gray_high_2",
        "gray_meso_2", "gray_low_2", "tema_2", "observacao_2",
    ):
        s_blind[col] = ""

    assert not any(c.endswith("_ia") for c in d_blind.columns)
    assert not any(c.endswith("_ia") for c in s_blind.columns)
    return d_blind, s_blind


def compute_interrater_pair(df1, df2, key_col, pairs):
    """Calcula Kappa de Cohen e concordância para múltiplos campos entre 1º e 2º pesquisador."""
    merged = df2.merge(df1, on=key_col, how="left", suffixes=("_r2", "_r1"))
    results = {}
    disagree_mask = pd.Series(False, index=merged.index)
    for col1, col2, label in pairs:
        v1 = merged[col1].map(norm_str)
        v2 = merged[col2].map(norm_str)
        miss1 = int((v1 == "").sum())
        miss2 = int((v2 == "").sum())
        if label == "evidencia_dark_pattern" and (miss1 or miss2):
            raise ValueError(
                f"[{key_col}] Preenchimento incompleto em {label}: "
                f"{miss1} faltando no 1º pesquisador, {miss2} faltando no 2º pesquisador."
            )
        both_filled = (v1 != "") & (v2 != "")
        results[label] = cohen_kappa(v1[both_filled].tolist(), v2[both_filled].tolist())
        if label in ("evidencia_dark_pattern", "gray_high", "gray_meso"):
            disagree_mask = disagree_mask | (v1 != v2)
    return results, merged[disagree_mask].copy()


def validate_and_summarize_etapa5(dossier_df, sample_df, corpus_df):
    """Valida 100% das colunas humanas (sem ler `*_ia`) e gera tabelas consolidadas da Etapa 5."""
    errors = []

    # 1. Validar dossiê dos 63 tópicos
    for r in dossier_df.itertuples():
        ev = norm_str(r.evidencia_dark_pattern)
        ok, err = validate_gray_mapping(ev, r.gray_high, r.gray_meso, r.gray_low)
        if not ok:
            errors.append(f"[Dossiê {r.topic_uid}] {err}")
        if not norm_str(r.codigos_indutivos):
            errors.append(f"[Dossiê {r.topic_uid}] codigos_indutivos vazio")
        if ev == "explicit" and not norm_str(r.tema_candidato):
            errors.append(f"[Dossiê {r.topic_uid}] tema_candidato vazio para tópico explicit")

    # 2. Validar amostra estratificada de avaliações
    for r in sample_df.itertuples():
        ev = norm_str(r.evidencia_dark_pattern)
        ok, err = validate_gray_mapping(ev, r.gray_high, r.gray_meso, r.gray_low)
        if not ok:
            errors.append(f"[Amostra {r.amostra_id}] {err}")
        if not norm_str(r.codigos_iniciais):
            errors.append(f"[Amostra {r.amostra_id}] codigos_iniciais vazio")
        if ev == "explicit" and not norm_str(r.tema):
            errors.append(f"[Amostra {r.amostra_id}] tema vazio para avaliação explicit")

    if errors:
        preview = "\n  ".join(errors[:20])
        more = f"\n  ... e mais {len(errors) - 20} erro(s)." if len(errors) > 20 else ""
        raise ValueError(f"Codificação humana da Etapa 5 incompleta ou inválida ({len(errors)} erro(s)):\n  {preview}{more}")

    # 3. Métricas na amostra de avaliações
    s_work = sample_df.copy()
    s_work["ev"] = s_work["evidencia_dark_pattern"].map(norm_str)
    n_sample = int(len(s_work))
    n_exp_sample = int((s_work["ev"] == "explicit").sum())
    n_ins_sample = int((s_work["ev"] == "insufficient_evidence").sum())
    n_not_sample = int((s_work["ev"] == "not_a_dark_pattern").sum())

    # 4. Consolidar corpus N5 via mapeamento humano do dossiê de tópicos
    d_work = dossier_df.copy()
    d_work["ev"] = d_work["evidencia_dark_pattern"].map(norm_str)
    d_work["tema_clean"] = d_work["tema_candidato"].map(norm_str)
    d_work["high_clean"] = d_work["gray_high"].map(norm_str)
    d_work["meso_clean"] = d_work["gray_meso"].map(norm_str)
    d_work["low_clean"] = d_work["gray_low"].map(norm_str)

    c_work = corpus_df.copy()
    c_work["topic_uid"] = [make_topic_uid(l, t) for l, t in zip(c_work["idioma"], c_work["topic"])]
    c_merged = c_work.merge(
        d_work[["topic_uid", "ev", "tema_clean", "high_clean", "meso_clean", "low_clean", "codigos_indutivos", "citacao_exemplo_tag"]],
        on="topic_uid",
        how="left",
    )
    n5_total = int(len(c_merged))
    mapped_corpus = c_merged[c_merged["ev"] == "explicit"].copy()
    insuff_corpus = c_merged[c_merged["ev"] == "insufficient_evidence"]
    not_dp_corpus = c_merged[c_merged["ev"] == "not_a_dark_pattern"]
    k_corpus = int(len(mapped_corpus))
    k_insuff_corpus = int(len(insuff_corpus))
    k_not_dp_corpus = int(len(not_dp_corpus))

    explicit_by_lang = {}
    for lang in LANGS:
        d_l = d_work[(d_work["idioma"] == lang) & (d_work["ev"] == "explicit")]
        c_l = mapped_corpus[mapped_corpus["idioma"] == lang]
        if len(d_l) or len(c_l):
            explicit_by_lang[lang] = {"topics": int(len(d_l)), "reviews": int(len(c_l))}

    sample_by_lang = {}
    if "idioma" in s_work.columns:
        for lang, g_l in s_work.groupby("idioma"):
            sample_by_lang[str(lang)] = g_l["ev"].value_counts().to_dict()

    # Tabela de temas
    theme_rows = []
    for tema, g in mapped_corpus.groupby("tema_clean"):
        t_sub = d_work[(d_work["ev"] == "explicit") & (d_work["tema_clean"] == tema)]
        codes_set = []
        for raw_codes in t_sub["codigos_indutivos"]:
            for c in str(raw_codes).split(";"):
                c_clean = c.strip()
                if c_clean and c_clean not in codes_set:
                    codes_set.append(c_clean)
        strats = sorted({
            f"{r.high_clean} > {r.meso_clean}" + (f" > {r.low_clean}" if r.low_clean else "")
            for r in t_sub.itertuples()
        })
        ex_tags = [norm_str(x) for x in t_sub["citacao_exemplo_tag"] if norm_str(x)]
        sample_tag = ex_tags[0] if ex_tags else norm_str(g["citacao_tag"].iloc[0])
        s_theme_cnt = int(((s_work["ev"] == "explicit") & (s_work["tema"].map(norm_str) == tema)).sum())
        theme_rows.append({
            "tema": tema,
            "codigos_indutivos": "; ".join(codes_set[:12]),
            "estrategias_gray": "; ".join(strats),
            "n_topicos": int(len(t_sub)),
            "n_avaliacoes": int(len(g)),
            "pct_n5": round(100.0 * len(g) / n5_total, 2) if n5_total else 0.0,
            "n_amostra_explicita": s_theme_cnt,
            "pct_amostra_explicita": round(100.0 * s_theme_cnt / n_sample, 2) if n_sample else 0.0,
            "n_apps": int(g["app_mask_id"].nunique()),
            "exemplo_citacao_tag": sample_tag,
        })
    themes_table = pd.DataFrame(theme_rows)
    if len(themes_table):
        themes_table = themes_table.sort_values("n_avaliacoes", ascending=False).reset_index(drop=True)

    # Prevalência de temas por app mascarado (insumo para Etapa 6)
    if len(mapped_corpus):
        piv = (
            mapped_corpus.groupby(["app_mask_id", "tema_clean"])
            .size()
            .unstack(fill_value=0)
            .reset_index()
        )
        piv["total_mapeadas_app"] = piv.drop(columns=["app_mask_id"]).sum(axis=1)
        piv = piv.sort_values("total_mapeadas_app", ascending=False).reset_index(drop=True)
    else:
        piv = pd.DataFrame(columns=["app_mask_id", "total_mapeadas_app"])

    metrics = {
        "referencial_dedutivo": "Gray et al. (2024) — An Ontology of Dark Patterns Knowledge (CHI '24)",
        "n5_total": n5_total,
        "topics_total_n5": int(len(d_work)),
        "topics_mapped_explicit": int((d_work["ev"] == "explicit").sum()),
        "topics_insufficient_evidence": int((d_work["ev"] == "insufficient_evidence").sum()),
        "topics_not_dark_pattern": int((d_work["ev"] == "not_a_dark_pattern").sum()),
        "corpus_reviews_in_explicit_topics": k_corpus,
        "corpus_pct_in_explicit_topics": round(100.0 * k_corpus / n5_total, 2) if n5_total else 0.0,
        "corpus_reviews_in_insufficient_topics": k_insuff_corpus,
        "corpus_pct_in_insufficient_topics": round(100.0 * k_insuff_corpus / n5_total, 2) if n5_total else 0.0,
        "corpus_reviews_in_not_dark_pattern_topics": k_not_dp_corpus,
        "corpus_pct_in_not_dark_pattern_topics": round(100.0 * k_not_dp_corpus / n5_total, 2) if n5_total else 0.0,
        "explicit_topics_by_language": explicit_by_lang,
        "apps_in_explicit_topics": int(mapped_corpus["app_mask_id"].nunique()) if len(mapped_corpus) else 0,
        "sample_evaluation_audit": {
            "n_sample": n_sample,
            "explicit": n_exp_sample,
            "pct_explicit": round(100.0 * n_exp_sample / n_sample, 2) if n_sample else 0.0,
            "insufficient_evidence": n_ins_sample,
            "pct_insufficient": round(100.0 * n_ins_sample / n_sample, 2) if n_sample else 0.0,
            "not_a_dark_pattern": n_not_sample,
            "pct_not_dark_pattern": round(100.0 * n_not_sample / n_sample, 2) if n_sample else 0.0,
            "by_language": sample_by_lang,
            "by_gray_high": s_work[s_work["ev"] == "explicit"]["gray_high"].map(norm_str).value_counts().to_dict(),
            "by_gray_meso": s_work[s_work["ev"] == "explicit"]["gray_meso"].map(norm_str).value_counts().to_dict(),
            "by_gray_low": s_work[s_work["ev"] == "explicit"]["gray_low"].map(norm_str).replace("", "(apenas Meso-Level)").value_counts().to_dict(),
        },
        "themes_count": int(len(themes_table)),
        "themes": themes_table.to_dict(orient="records") if len(themes_table) else [],
    }
    return metrics, themes_table, piv


def _read_csv_str(path):
    return pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)


def main():
    if C.MARKET != "br":
        raise SystemExit("Rode este script sem MARKET (ou MARKET=br).")
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", action="store_true", help="gera dossiê dos 63 tópicos, amostra estratificada e planilhas cegas")
    mode.add_argument("--interrater", action="store_true", help="calcula concordância entre 1º e 2º pesquisador na Etapa 5")
    mode.add_argument("--summarize", action="store_true", help="valida codificação humana e gera tabela de temas e prevalência por app")
    ap.add_argument("--per-topic", type=int, default=5, help="avaliações por tópico na amostra estratificada (padrão: 5)")
    ap.add_argument("--second-rater-frac", type=float, default=0.25, help="fração para revisão cega do 2º pesquisador (padrão: 0.25)")
    args = ap.parse_args()

    corpus_path = TOPICS_ROOT / "corpus_final_N5_todos.csv"
    if not corpus_path.exists():
        raise SystemExit(f"Arquivo ausente: {corpus_path}. Rode `python src/12_triage_topics.py --finalize` primeiro.")
    corpus_df = pd.read_csv(corpus_path, encoding="utf-8-sig", dtype={"at": str})

    if args.prepare:
        triage_by_lang = {}
        for lang in LANGS:
            p = TOPICS_ROOT / lang / "triagem_topicos.csv"
            if not p.exists():
                raise SystemExit(f"Arquivo ausente: {p}")
            triage_by_lang[lang] = _read_csv_str(p)

        dossier_df = build_topic_dossier(triage_by_lang, corpus_df)
        sample_df = build_stratified_review_sample(corpus_df, per_topic=args.per_topic, seed=SEED)
        d_blind, s_blind = build_second_rater_sheets(
            dossier_df, sample_df, frac=args.second_rater_frac, seed=SEED
        )

        write_csv(dossier_df, DOSSIER_PATH)
        write_csv(sample_df, SAMPLE_PATH)
        write_csv(d_blind, SECOND_DOSSIER_PATH)
        write_csv(s_blind, SECOND_SAMPLE_PATH)

        prep_metrics = {
            "seed": SEED,
            "n5_total": int(len(corpus_df)),
            "dossier_topics": int(len(dossier_df)),
            "dossier_by_language": dossier_df["idioma"].value_counts().to_dict(),
            "sample_reviews": int(len(sample_df)),
            "sample_per_topic": int(args.per_topic),
            "sample_by_language": sample_df["idioma"].value_counts().to_dict(),
            "sample_by_store": sample_df["store"].value_counts().to_dict(),
            "second_rater_topics": int(len(d_blind)),
            "second_rater_reviews": int(len(s_blind)),
        }
        update_metrics("13_etapa5_prepare", prep_metrics)
        print("Arquivos de trabalho da Etapa 5 gerados com sucesso:")
        print(json.dumps(prep_metrics, ensure_ascii=False, indent=2))
        return

    if args.interrater:
        for p in (DOSSIER_PATH, SAMPLE_PATH, SECOND_DOSSIER_PATH, SECOND_SAMPLE_PATH):
            if not p.exists():
                raise SystemExit(f"Arquivo ausente: {p}. Rode `--prepare` antes.")
        d1, s1 = _read_csv_str(DOSSIER_PATH), _read_csv_str(SAMPLE_PATH)
        d2, s2 = _read_csv_str(SECOND_DOSSIER_PATH), _read_csv_str(SECOND_SAMPLE_PATH)
        try:
            d_res, d_dis = compute_interrater_pair(
                d1, d2, "topic_uid",
                [
                    ("evidencia_dark_pattern", "evidencia_dark_pattern_2", "evidencia_dark_pattern"),
                    ("gray_high", "gray_high_2", "gray_high"),
                    ("gray_meso", "gray_meso_2", "gray_meso"),
                    ("tema_candidato", "tema_candidato_2", "tema_candidato"),
                ],
            )
            s_res, s_dis = compute_interrater_pair(
                s1, s2, "amostra_id",
                [
                    ("evidencia_dark_pattern", "evidencia_dark_pattern_2", "evidencia_dark_pattern"),
                    ("gray_high", "gray_high_2", "gray_high"),
                    ("gray_meso", "gray_meso_2", "gray_meso"),
                    ("tema", "tema_2", "tema"),
                ],
            )
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc

        write_csv(d_dis, DISAGREEMENTS_DOSSIER_PATH)
        write_csv(s_dis, DISAGREEMENTS_SAMPLE_PATH)
        out_metrics = {
            "seed": SEED,
            "dossier_agreement": d_res,
            "dossier_disagreements": int(len(d_dis)),
            "sample_agreement": s_res,
            "sample_disagreements": int(len(s_dis)),
        }
        update_metrics("13_interrater_etapa5", out_metrics)
        print("Concordância Etapa 5:")
        print(json.dumps(out_metrics, ensure_ascii=False, indent=2))
        return

    # --summarize
    for p in (DOSSIER_PATH, SAMPLE_PATH):
        if not p.exists():
            raise SystemExit(f"Arquivo ausente: {p}. Rode `--prepare` antes.")
    dossier_df = _read_csv_str(DOSSIER_PATH)
    sample_df = _read_csv_str(SAMPLE_PATH)
    try:
        metrics, themes_table, app_prev = validate_and_summarize_etapa5(dossier_df, sample_df, corpus_df)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    write_csv(themes_table, THEMES_TABLE_PATH)
    write_csv(app_prev, APP_PREVALENCE_PATH)
    update_metrics("13_thematic_analysis_etapa5", metrics)
    print("Etapa 5 consolidada com sucesso:")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
