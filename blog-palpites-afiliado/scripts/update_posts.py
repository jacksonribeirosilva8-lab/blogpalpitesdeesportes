#!/usr/bin/env python3
"""
Atualiza o blog com palpites gerados a partir de odds reais.

Fluxo:
  1. Busca jogos das próximas horas e as odds na The Odds API.
  2. Calcula a probabilidade do mercado (média das casas, sem a margem).
  3. Escolhe o palpite pela probabilidade; o campo "conf" vem desse número,
     nunca do texto gerado.
  4. Pede ao Claude só o texto, baseado apenas nos dados enviados.
  5. Grava data/posts.json (fonte da verdade) e js/posts.js (lido pelo site).

Só usa a biblioteca padrão do Python. Chaves vêm de variáveis de ambiente:
  ODDS_API_KEY        chave da The Odds API (https://the-odds-api.com)
  ANTHROPIC_API_KEY   chave da API da Anthropic (sem ela, usa texto-modelo)

Uso:
  python3 scripts/update_posts.py                 # roda de verdade
  python3 scripts/update_posts.py --dry-run       # mostra o que faria, sem gravar
  python3 scripts/update_posts.py --mock tests/fixture_odds.json --no-llm
  python3 scripts/update_posts.py --build-only    # só regenera js/posts.js
"""
import argparse
import hashlib
import html
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib import error, parse, request

ROOT = Path(__file__).resolve().parent.parent
POSTS_JSON = ROOT / "data" / "posts.json"
ARCHIVE_JSON = ROOT / "data" / "archive.json"
UPCOMING_JSON = ROOT / "data" / "upcoming.json"
POSTS_JS = ROOT / "js" / "posts.js"

BRT = timezone(timedelta(hours=-3))  # Brasília, sem horário de verão desde 2019


def env_int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def env_float(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


HORIZON_HOURS = env_int("HORIZON_HOURS", 48)    # janela de jogos buscados
MAX_NEW = env_int("MAX_NEW", 6)                 # posts novos por execução
MAX_SPORTS = env_int("MAX_SPORTS", 6)           # esportes consultados (cada um gasta créditos)
MAX_AUTO = env_int("MAX_AUTO", 12)              # posts automáticos mantidos no site
EXPIRE_HOURS = env_int("EXPIRE_HOURS", 6)       # tira o post X horas depois do início do jogo
MIN_BOOKS = env_int("MIN_BOOKS", 3)             # mínimo de casas para confiar na média
MIN_ODDS = env_float("MIN_ODDS", 1.30)          # evita palpite "óbvio demais" (odd muito baixa)
REGIONS = os.environ.get("ODDS_REGIONS", "eu")
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")
AUTHOR = "Redação Palpite · análise automatizada"

# Ordem de prioridade dos esportes (o que vier primeiro é consultado primeiro).
SPORT_PRIORITY = [
    "soccer_brazil_campeonato",
    "soccer_conmebol_copa_libertadores",
    "soccer_conmebol_copa_sudamericana",
    "soccer_uefa_champs_league",
    "soccer_epl",
    "soccer_spain_la_liga",
    "soccer_italy_serie_a",
    "soccer_germany_bundesliga",
    "soccer_france_ligue_one",
    "basketball_nba",
    "americanfootball_nfl",
    "mma_mixed_martial_arts",
    "soccer_uefa_europa_league",
    "basketball_euroleague",
    "icehockey_nhl",
]
TENNIS_PREFIX = "tennis_"  # as chaves de tênis mudam por torneio; entram se estiverem ativas

MONTHS_ABBR = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
MONTHS_FULL = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
               "agosto", "setembro", "outubro", "novembro", "dezembro"]
WEEKDAYS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]

FORBIDDEN = re.compile(
    r"garantid|garantia de|certeza|sem risco|risco zero|aposta segura|lucro certo|ganho certo|não tem como perder",
    re.IGNORECASE,
)

SYSTEM_PROMPT = """Você é redator de um blog brasileiro de análises esportivas.
Escreva SOMENTE com base nos dados JSON que o usuário enviar.

Regras rígidas:
- Não invente nada fora dos dados: lesões, escalações, forma recente, histórico de confrontos, estatísticas, notícias, clima, posição na tabela, artilheiros. Se não está nos dados, não mencione.
- Explique como ler as odds: probabilidade implícita sem a margem, diferença entre as casas, margem média, o que o mercado espera, onde está o risco.
- Diga o que o leitor deve conferir antes de decidir (escalações confirmadas, movimento das odds).
- Nunca prometa ganho. Não use "garantido", "certeza", "sem risco", "aposta segura". Não incentive apostar dinheiro necessário.
- Tom editorial, direto, português do Brasil, sem emojis, sem markdown, sem HTML.
- Use os números dos dados exatamente como vierem; não crie números novos.

Responda apenas com JSON válido, sem texto antes ou depois, neste formato:
{"title": "...", "excerpt": "...", "body": ["...", "...", "...", "..."]}

- title: até 90 caracteres, cita os dois lados do jogo.
- excerpt: 1 a 2 frases, até 260 caracteres.
- body: exatamente 4 parágrafos de 70 a 130 palavras. O 3º parágrafo trata do que pode mudar o palpite. O 4º fecha lembrando que probabilidade não é garantia."""


# ----------------------------------------------------------------- utilidades
class ApiError(Exception):
    pass


def log(*a):
    print(*a, file=sys.stderr)


def http_json(url, headers=None, data=None, timeout=45):
    req = request.Request(url, data=data, headers=headers or {})
    try:
        with request.urlopen(req, timeout=timeout) as r:
            return json.load(r), r.headers
    except error.HTTPError as e:
        raise ApiError("HTTP %s em %s: %s" % (e.code, url.split("?")[0], e.read()[:300].decode("utf-8", "replace")))
    except error.URLError as e:
        raise ApiError("Falha de rede em %s: %s" % (url.split("?")[0], e.reason))


def esc(s):
    return html.escape(str(s), quote=True)


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def iso_z(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def fmt_date(dt):
    d = dt.astimezone(BRT)
    return "%d de %s de %d" % (d.day, MONTHS_ABBR[d.month - 1], d.year)


def fmt_date_full(dt):
    d = dt.astimezone(BRT)
    return "%d de %s de %d" % (d.day, MONTHS_FULL[d.month - 1], d.year)


def fmt_when(dt):
    d = dt.astimezone(BRT)
    return "%s - %d %s - %dh%02d" % (WEEKDAYS[d.weekday()], d.day, MONTHS_ABBR[d.month - 1], d.hour, d.minute)


def fmt_when_long(dt):
    d = dt.astimezone(BRT)
    return "%s, %d de %s às %dh%02d (horário de Brasília)" % (
        WEEKDAYS[d.weekday()].lower(), d.day, MONTHS_ABBR[d.month - 1], d.hour, d.minute)


def comma(x):
    return str(x).replace(".", ",")


def category_of(sport_key):
    if sport_key.startswith("soccer_"):
        return "Futebol"
    if sport_key.startswith("basketball_"):
        return "Basquete"
    if sport_key.startswith(TENNIS_PREFIX):
        return "Tênis"
    return "Outros esportes"


def unit_of(sport_key):
    if sport_key.startswith("soccer_") or sport_key.startswith("icehockey_"):
        return "gols"
    if sport_key.startswith(("basketball_", "americanfootball_")):
        return "pontos"
    return None  # tênis / MMA: não usamos totais


# ------------------------------------------------------------- The Odds API
def odds_active_sports(key):
    data, _ = http_json("https://api.the-odds-api.com/v4/sports/?" + parse.urlencode({"apiKey": key}))
    return {s["key"] for s in data if s.get("active")}


def odds_events(key, sport, horizon_h):
    now = datetime.now(timezone.utc)
    markets = "h2h,totals" if unit_of(sport) else "h2h"
    q = {
        "apiKey": key, "regions": REGIONS, "markets": markets, "oddsFormat": "decimal",
        "dateFormat": "iso", "commenceTimeFrom": iso_z(now),
        "commenceTimeTo": iso_z(now + timedelta(hours=horizon_h)),
    }
    data, headers = http_json("https://api.the-odds-api.com/v4/sports/%s/odds/?%s" % (sport, parse.urlencode(q)))
    log("  %s: %d jogos (créditos restantes: %s)" % (sport, len(data), headers.get("x-requests-remaining", "?")))
    return data


def load_mock(path):
    """Fixture no formato {sport_key: [eventos]}; '_in_hours' vira commence_time."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    for events in raw.values():
        for ev in events:
            h = ev.pop("_in_hours", 12)
            ev["commence_time"] = iso_z(now + timedelta(hours=h))
    return raw


# ------------------------------------------------------------------ análise
def mean(xs):
    return sum(xs) / len(xs)


def analyze(event, sport):
    """Devolve a análise de mercado do jogo ou None se não houver dados suficientes."""
    home, away = event["home_team"], event["away_team"]
    unit = unit_of(sport)
    soccer = sport.startswith("soccer_")

    h2h_p, h2h_prices, margins = defaultdict(list), defaultdict(list), []
    totals = defaultdict(lambda: {"Over": [], "Under": [], "o_price": [], "u_price": [], "n": 0})
    n_h2h = 0

    for bm in event.get("bookmakers", []):
        for mk in bm.get("markets", []):
            outs = [o for o in mk.get("outcomes", []) if o.get("price", 0) > 1]
            if mk["key"] == "h2h" and len(outs) >= 2:
                inv = {o["name"]: 1.0 / o["price"] for o in outs}
                tot = sum(inv.values())
                margins.append(tot - 1)
                n_h2h += 1
                for o in outs:
                    h2h_p[o["name"]].append(inv[o["name"]] / tot)
                    h2h_prices[o["name"]].append(o["price"])
            elif mk["key"] == "totals" and unit:
                by_pt = defaultdict(dict)
                for o in outs:
                    if o["name"] in ("Over", "Under") and "point" in o:
                        by_pt[o["point"]][o["name"]] = o["price"]
                for pt, d in by_pt.items():
                    if "Over" in d and "Under" in d:
                        io, iu = 1 / d["Over"], 1 / d["Under"]
                        t = io + iu
                        s = totals[pt]
                        s["Over"].append(io / t)
                        s["Under"].append(iu / t)
                        s["o_price"].append(d["Over"])
                        s["u_price"].append(d["Under"])
                        s["n"] += 1

    if n_h2h < MIN_BOOKS:
        return None

    cands, table = [], []
    for name, probs in h2h_p.items():
        prices = h2h_prices[name]
        if name == home:
            label = "%s vence" % home
        elif name == away:
            label = "%s vence" % away
        else:
            label = "Empate"
        market = "Resultado final (1X2)" if soccer else "Vencedor da partida"
        cands.append({"pick": label, "market": market, "prob": mean(probs), "best": max(prices), "books": len(probs)})
        table.append({"opcao": label, "prob_media_pct": round(mean(probs) * 100, 1),
                      "odd_min": round(min(prices), 2), "odd_max": round(max(prices), 2),
                      "odd_media": round(mean(prices), 2)})

    totals_info = None
    if unit and totals:
        pt = sorted(totals, key=lambda p: (-totals[p]["n"], abs(mean(totals[p]["Over"]) - 0.5)))[0]
        t = totals[pt]
        if t["n"] >= MIN_BOOKS:
            totals_info = {"linha": pt, "unidade": unit, "casas": t["n"],
                           "over_prob_pct": round(mean(t["Over"]) * 100, 1),
                           "under_prob_pct": round(mean(t["Under"]) * 100, 1),
                           "over_odd_melhor": max(t["o_price"]), "under_odd_melhor": max(t["u_price"])}
            cands.append({"pick": "Mais de %s %s" % (comma(pt), unit), "market": "Total de %s (over)" % unit,
                          "prob": mean(t["Over"]), "best": max(t["o_price"]), "books": t["n"]})
            cands.append({"pick": "Menos de %s %s" % (comma(pt), unit), "market": "Total de %s (under)" % unit,
                          "prob": mean(t["Under"]), "best": max(t["u_price"]), "books": t["n"]})

    ok = [c for c in cands if c["books"] >= MIN_BOOKS and c["best"] >= MIN_ODDS]
    if not ok:
        return None
    chosen = max(ok, key=lambda c: c["prob"])
    return {
        "chosen": chosen, "table": table, "totals": totals_info,
        "margin_pct": round(mean(margins) * 100, 1), "books": n_h2h,
    }


# ----------------------------------------------------------------- texto
def event_payload(event, sport, an):
    c = an["chosen"]
    kick = parse_iso(event["commence_time"])
    return {
        "competicao": event.get("sport_title", sport),
        "mandante": event["home_team"], "visitante": event["away_team"],
        "inicio": fmt_when_long(kick),
        "palpite": c["pick"], "mercado": c["market"],
        "probabilidade_do_mercado_pct": round(c["prob"] * 100),
        "melhor_odd": round(c["best"], 2),
        "casas_consultadas": an["books"],
        "margem_media_das_casas_pct": an["margin_pct"],
        "odds_resultado": an["table"],
        "total": an["totals"],
    }


def template_text(p):
    pct = p["probabilidade_do_mercado_pct"]
    ro = sorted(p["odds_resultado"], key=lambda r: -r["prob_media_pct"])
    spread = ""
    for r in ro:
        if r["opcao"] == p["palpite"]:
            spread = " Entre as casas, essa odd vai de %s a %s." % (comma(r["odd_min"]), comma(r["odd_max"]))
    tot = ""
    if p["total"]:
        t = p["total"]
        tot = (" No total de %s, a linha mais comum é %s, com %s%% para mais e %s%% para menos."
               % (t["unidade"], comma(t["linha"]), comma(t["over_prob_pct"]), comma(t["under_prob_pct"])))
    return {
        "title": "%s x %s: o que as odds dizem" % (p["mandante"], p["visitante"]),
        "excerpt": "O mercado dá %d%% para \"%s\". Veja de onde vem esse número e o que conferir antes de decidir."
                   % (pct, p["palpite"]),
        "body": [
            "%s e %s se enfrentam %s, pelo %s. Esta análise parte das odds de %d casas de apostas, convertidas em probabilidade e já sem a margem de cada casa. Não há achismo aqui: é uma leitura do que o mercado espera."
            % (p["mandante"], p["visitante"], p["inicio"], p["competicao"], p["casas_consultadas"]),
            "No mercado \"%s\", a opção \"%s\" aparece com probabilidade média de %d%%. A melhor odd encontrada é %s e a margem média das casas fica em %s%%.%s%s"
            % (p["mercado"], p["palpite"], pct, comma(p["melhor_odd"]), comma(p["margem_media_das_casas_pct"]), spread, tot),
            "O que pode mudar o palpite: as odds se mexem até a bola rolar. Confira escalações e desfalques de última hora e veja se a odd continua compatível com a probabilidade acima. Se a odd cair muito, o que parecia valor deixa de existir.",
            "Lembre que probabilidade não é garantia: um evento de %d%% não acontece em cerca de %d vezes a cada 100. Esta análise é opinião editorial baseada em dados de mercado. Apenas para maiores de 18 anos; aposte só o que não faz falta." % (pct, 100 - pct),
        ],
    }


def claude_text(payload, api_key):
    body = {"model": MODEL, "max_tokens": 1800, "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]}
    resp, _ = http_json(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        data=json.dumps(body).encode("utf-8"), timeout=120)
    text = "".join(b.get("text", "") for b in resp.get("content", []) if b.get("type") == "text").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        a, b = text.find("{"), text.rfind("}")
        if a < 0 or b < 0:
            raise ApiError("resposta sem JSON")
        return json.loads(text[a:b + 1])


def valid_text(t):
    if not isinstance(t, dict):
        return False
    if not isinstance(t.get("title"), str) or not isinstance(t.get("excerpt"), str):
        return False
    body = t.get("body")
    if not isinstance(body, list) or len(body) != 4 or not all(isinstance(x, str) and x.strip() for x in body):
        return False
    whole = " ".join([t["title"], t["excerpt"]] + body)
    if FORBIDDEN.search(whole):
        return False
    return 0 < len(t["title"]) <= 140 and 0 < len(t["excerpt"]) <= 360


def write_text(payload, use_llm):
    if use_llm:
        key = os.environ.get("ANTHROPIC_API_KEY")
        for attempt in (1, 2):
            try:
                t = claude_text(payload, key)
                if valid_text(t):
                    return t
                log("    texto reprovado na validação (tentativa %d)" % attempt)
            except ApiError as e:
                log("    erro ao gerar texto (tentativa %d): %s" % (attempt, e))
        return None  # sem texto bom, melhor não publicar
    return template_text(payload)


# ------------------------------------------------------------------ posts
def pick_image(manual, cat, seed):
    pool = [p for p in manual if p.get("cat") == cat and p.get("img")] or [p for p in manual if p.get("img")]
    if not pool:
        return "", ""
    p = pool[int(hashlib.md5(seed.encode()).hexdigest(), 16) % len(pool)]
    return p["img"], p.get("alt", "")


def build_post(event, sport, an, text, manual, now, taken_ids):
    c = an["chosen"]
    kick = parse_iso(event["commence_time"])
    base = "%s-x-%s-%s" % (slugify(event["home_team"]), slugify(event["away_team"]),
                           kick.astimezone(BRT).strftime("%Y%m%d"))
    pid, n = base, 2
    while pid in taken_ids:
        pid, n = "%s-%d" % (base, n), n + 1
    cat = category_of(sport)
    img, alt = pick_image(manual, cat, event["id"])
    words = sum(len(x.split()) for x in text["body"])
    return {
        "id": pid, "eventId": event["id"], "source": "auto", "sport": sport, "cat": cat,
        "title": esc(text["title"].strip()), "excerpt": esc(text["excerpt"].strip()),
        "author": AUTHOR, "date": fmt_date(now), "read": "%d min de leitura" % max(2, round(words / 200)),
        "img": img, "alt": esc(alt),
        "pick": esc(c["pick"]), "market": esc(c["market"]),
        "conf": max(1, min(99, round(c["prob"] * 100))), "books": an["books"],
        "kickoff": iso_z(kick),
        "body": [esc(x.strip()) for x in text["body"]],
    }


def write_js(posts, upcoming, now):
    out = [
        "/* Arquivo gerado por scripts/update_posts.py a partir de data/posts.json.",
        "   Não edite à mão: rode o script (ou edite data/posts.json e use --build-only). */",
        "var POSTS = " + json.dumps(posts, ensure_ascii=False, indent=1) + ";",
        "",
        "var UPCOMING = " + json.dumps(upcoming, ensure_ascii=False, indent=1) + ";",
        "",
        "var SITE_UPDATED = " + json.dumps(fmt_date_full(now), ensure_ascii=False) + ";",
        "",
    ]
    POSTS_JS.write_text("\n".join(out), encoding="utf-8")


def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def public_upcoming(items):
    if not items:
        return [{"when": "Sem jogos mapeados", "teams": "Volte mais tarde", "pick": ""}]
    return [{"when": i["when"], "teams": i["teams"], "pick": i["pick"]} for i in items]


# ------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="não grava nada")
    ap.add_argument("--no-llm", action="store_true", help="usa texto-modelo em vez do Claude")
    ap.add_argument("--mock", metavar="ARQUIVO", help="usa um fixture em vez da The Odds API")
    ap.add_argument("--build-only", action="store_true", help="só regenera js/posts.js")
    args = ap.parse_args()

    now = datetime.now(timezone.utc)
    posts = read_json(POSTS_JSON, [])
    manual = [p for p in posts if p.get("source") != "auto"]
    auto = [p for p in posts if p.get("source") == "auto"]
    upcoming = read_json(UPCOMING_JSON, [])

    if args.build_only:
        write_js(posts, public_upcoming(upcoming), now)
        log("js/posts.js regenerado (%d posts)." % len(posts))
        return 0

    use_llm = not args.no_llm and bool(os.environ.get("ANTHROPIC_API_KEY"))
    if not use_llm:
        log("Aviso: sem ANTHROPIC_API_KEY (ou --no-llm); usando texto-modelo, que é mais simples.")

    # 1) jogos e odds
    fetched = []  # (sport, event)
    if args.mock:
        raw = load_mock(args.mock)
        sports = list(raw)[:MAX_SPORTS]
        for s in sports:
            fetched += [(s, e) for e in raw[s]]
    else:
        key = os.environ.get("ODDS_API_KEY")
        if not key:
            log("Erro: defina ODDS_API_KEY (ou use --mock).")
            return 2
        try:
            active = odds_active_sports(key)
        except ApiError as e:
            log("Erro ao listar esportes:", e)
            return 1
        wanted = [s for s in SPORT_PRIORITY if s in active]
        tennis = sorted(s for s in active if s.startswith(TENNIS_PREFIX))
        # reserva 1 vaga para tênis (as chaves mudam por torneio) quando houver torneio ativo
        sports = wanted[:MAX_SPORTS - 1] + tennis[:1] if tennis else wanted[:MAX_SPORTS]
        log("Consultando:", ", ".join(sports) or "(nenhum esporte ativo)")
        for s in sports:
            try:
                fetched += [(s, e) for e in odds_events(key, s, HORIZON_HOURS)]
            except ApiError as e:
                log("  erro em %s: %s" % (s, e))

    # 2) análise de mercado de cada jogo
    analyzed = []
    for sport, ev in fetched:
        an = analyze(ev, sport)
        if an:
            analyzed.append((sport, ev, an))
    analyzed.sort(key=lambda t: (-t[2]["books"], t[1]["commence_time"]))
    log("%d jogos com dados suficientes (de %d)." % (len(analyzed), len(fetched)))

    # 3) expira posts de jogos que já começaram
    cutoff = now - timedelta(hours=EXPIRE_HOURS)
    keep = [p for p in auto if parse_iso(p["kickoff"]) > cutoff]
    expired = [p for p in auto if p not in keep]

    # 4) gera posts novos (um por jogo, balanceando as categorias)
    have = {p["eventId"] for p in keep}
    taken = {p["id"] for p in posts}
    queue = [t for t in analyzed if t[1]["id"] not in have]
    by_cat = defaultdict(list)
    for t in queue:
        by_cat[category_of(t[0])].append(t)
    order = []
    while any(by_cat.values()) and len(order) < MAX_NEW:
        for cat in list(by_cat):
            if by_cat[cat] and len(order) < MAX_NEW:
                order.append(by_cat[cat].pop(0))

    created = []
    for sport, ev, an in order:
        payload = event_payload(ev, sport, an)
        log("Gerando: %s x %s (%s)" % (ev["home_team"], ev["away_team"], an["chosen"]["pick"]))
        text = write_text(payload, use_llm)
        if not text:
            log("  pulado: sem texto aprovado.")
            continue
        post = build_post(ev, sport, an, text, manual, now, taken)
        taken.add(post["id"])
        created.append(post)

    new_auto = sorted(keep + created, key=lambda p: p["kickoff"])[:MAX_AUTO]

    # 5) "Próximos jogos": só os jogos analisados, por horário
    up = []
    for sport, ev, an in sorted(analyzed, key=lambda t: t[1]["commence_time"])[:6]:
        kick = parse_iso(ev["commence_time"])
        up.append({"kickoff": iso_z(kick), "when": fmt_when(kick),
                   "teams": "%s x %s" % (esc(ev["home_team"]), esc(ev["away_team"])),
                   "pick": "Mercado: <b>%s</b>" % esc(an["chosen"]["pick"])})
    if not up:  # sem dados novos: mantém os anteriores que ainda não aconteceram
        up = [u for u in upcoming if parse_iso(u["kickoff"]) > now][:6]

    final = new_auto + manual
    log("Resumo: +%d novos, %d mantidos, %d expirados, %d manuais." % (len(created), len(keep), len(expired), len(manual)))
    for p in created:
        log("  + [%s] %s | %s | %d%%" % (p["cat"], p["title"], p["pick"], p["conf"]))

    if args.dry_run:
        log("(dry-run: nada foi gravado)")
        return 0

    POSTS_JSON.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    UPCOMING_JSON.write_text(json.dumps(up, ensure_ascii=False, indent=2), encoding="utf-8")
    if expired:
        old = read_json(ARCHIVE_JSON, [])
        ARCHIVE_JSON.write_text(json.dumps(old + expired, ensure_ascii=False, indent=2), encoding="utf-8")
    write_js(final, public_upcoming(up), now)
    log("Gravado: data/posts.json e js/posts.js")
    return 0


if __name__ == "__main__":
    sys.exit(main())
