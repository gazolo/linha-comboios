"""Recolha periódica ou manual do painel da IP para a Linha do Norte."""
import json
import os
import re
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright, Error as BrowserError

LISBON = ZoneInfo("Europe/Lisbon")
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "dados.json"
CP = json.loads((ROOT / "horarios.json").read_text(encoding="utf-8"))
BRAGA = json.loads((ROOT / "braga.json").read_text(encoding="utf-8"))
# Partidas publicadas pela CP para o IC diário Guimarães–Lisboa.
GUIMARAES = ["Guimarães", "Vizela", "Santo Tirso", "Trofa"]
VALENCA = ["Valença", "Vila Nova de Cerveira", "Caminha", "Âncora-Praia", "Viana do Castelo",
           "Barroselas", "Barcelos", "Nine", "Famalicão", "Trofa"]
SOUTH = {"620": GUIMARAES, "730": VALENCA}
EXTENSIONS = {**BRAGA, "620": ["16:40", "16:49", "17:06", "17:16"],
              "730": ["06:52", "07:01", "07:09", "07:15", "07:24",
                      "07:37", "07:51", "08:01", "08:07", "08:14"]}
IR = json.loads((ROOT / "ir.json").read_text(encoding="utf-8"))
NUMBERS = sorted(set(CP) | set(IR) | {"522", "525", "526", "527"})
IP = "https://servicos.infraestruturasdeportugal.pt/pt-pt/horarios"
READ = r"""() => ({
    n: document.querySelector('span.nComboioNumero')?.innerText.trim(),
    date: document.body.innerText.match(/Data:\s*(\d{4}-\d\d-\d\d)/)?.[1],
    status: document.querySelector('.nComboioSituacaoComboio')?.innerText.trim(),
    nodes: Array.from(document.querySelectorAll('.nodesPassagemComboio .nomeEstacao'), el =>
        [el.innerText.trim(), el.nextElementSibling?.classList.contains('passou-true'),
        el.nextElementSibling?.nextElementSibling?.innerText.trim()])})"""


def service_day(moment):
    local = moment.astimezone(LISBON)
    return (local.date() - timedelta(days=int(local.hour < 5))).isoformat()


def flat(txt):
    return "".join(c for c in unicodedata.normalize("NFD", txt.lower())
                   if not unicodedata.combining(c))


def key(txt):
    return re.sub("[^a-z]", "", flat(txt))


NAMES = {key(s[0]): s[0] for entry in CP.values() for s in entry["times"]}
NAMES.update({key(s): s for route in IR.values() for s, _, _ in route})
NAMES.update({key(s): s for s in GUIMARAES + VALENCA})
NAMES.update({"vncerveira": "Vila Nova de Cerveira", "vndecerveira": "Vila Nova de Cerveira",
              "vilanovacerveira": "Vila Nova de Cerveira", "ancora": "Âncora-Praia",
              "vilapraiadeancora": "Âncora-Praia", "vilapraiaancora": "Âncora-Praia",
              "vianacastelo": "Viana do Castelo", "vcastelo": "Viana do Castelo",
              "areia": "Areia - Darque", "moledo": "Moledo do Minho", "moledominho": "Moledo do Minho",
              "sraneves": "Senhora das Neves", "sradasneves": "Senhora das Neves",
              "portosbento": "Porto São Bento", "sbento": "Porto São Bento",
              "figueiradafoz": "Figueira da Foz", "figueirafoz": "Figueira da Foz"})
NAMES.update({"stotirso": "Santo Tirso", "reguengo": "Reguengo - Vale da Pedra", "reguengovpedra": "Reguengo - Vale da Pedra",
              "olivbairro": "Oliveira do Bairro", "oliveirabairro": "Oliveira do Bairro",
              "chaodemacas": "Chão de Maçãs - Fátima", "granjadoulmeiro": "Granja do Ulmeiro - Alfarelos",
              "alfarelosgranjadoulmeiro": "Granja do Ulmeiro - Alfarelos", "braga": "Braga", "nine": "Nine", "famalicao": "Famalicão",
              "vilanovadefamalicao": "Famalicão", "vnfamalicao": "Famalicão", "lisboaapolonia": "Lisboa Santa Apolónia", "lisboastapolonia": "Lisboa Santa Apolónia",
              "lisboastaapolonia": "Lisboa Santa Apolónia", "vilafrdexira": "Vila Franca de Xira",
              "vilafranca": "Vila Franca de Xira", "vfxira": "Vila Franca de Xira",
              "fatima": "Chão de Maçãs - Fátima", "alfarelos": "Granja do Ulmeiro - Alfarelos",
              "gaiadevesas": "Vila Nova de Gaia - Devesas", "vngaiadevesas": "Vila Nova de Gaia - Devesas",
              "campanha": "Porto Campanhã"})


def extend_route(n, ref, stops, nodes=None, names=None, passed=-1):
    """Use CP departures at intermediate stations and arrival at the terminus."""
    if n not in EXTENSIONS or not ref:
        return stops
    south = bool(ref["offset"])
    route = SOUTH.get(n, ["Braga", "Nine", "Famalicão"]).copy()
    if not south:
        route.reverse()
    if names is not None:
        extra = names[:len(route)] if south else names[-len(route):]
        if extra != route or len(names) != ref["length"]:
            return stops
        if nodes[0 if south else -1][2] != EXTENSIONS[n][0 if south else -1]:
            return stops
        if n in SOUTH and not times_match([(s, t, t) for s, t in zip(route, EXTENSIONS[n])], nodes[:len(route)]):
            return stops
    offset = 0 if south else len(stops)
    more = [[tm, name, offset+i <= passed] for i,(tm,name) in enumerate(zip(EXTENSIONS[n], route))]
    if south:
        return more + stops
    stops[-1][0] = ref["times"][-1][2]
    return stops + more


def times_match(times, nodes):
    # A IP pode indicar a chegada onde a CP só publica a partida.
    def minutes(t):
        return int(t[:2])*60 + int(t[3:])
    for (_, arrival, departure), (_, _, stamp) in zip(times, nodes, strict=True):
        if stamp not in (arrival, departure) and not (
                arrival == departure and 0 < minutes(departure)-minutes(stamp) <= 2):
            return False
    return True


def parse(n, day, raw, moment):
    if raw.get("n") != n or raw.get("date") != day or not isinstance(raw.get("status"), str):
        raise ValueError("Número, data ou campo de situação inválido")
    status = flat(raw["status"])
    cancelled = bool(re.search("suprim|supress|cancelad", status))
    nodes = raw.get("nodes", [])
    ref = CP.get(n)
    if n in IR:
        ref = dict(times=IR[n], length=len(IR[n]) + int(n in ("831", "930", "931", "932", "933")))
    if cancelled and not nodes and ref:
        return dict(n=n, k="s", delay="", at=moment.strftime("%H:%M:%S"), checked=moment.date().isoformat(),
                    partial=bool(re.search("parcial|entre ", status)),
                    longer=n not in EXTENSIONS and len(ref["times"]) < ref["length"],
                    stops=extend_route(n, ref, [[a if i == len(ref["times"])-1 else b, name, False]
                           for i, (name,a,b) in enumerate(ref["times"])]))
    if not nodes or any(not isinstance(p, bool) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", t or "")
                        for name,p,t in nodes):
        raise ValueError("Paragens incompletas")
    names = [NAMES.get(key(x[0])) for x in nodes]
    if n in IR:
        route = [x[0] for x in IR[n]]
        i, j = names.index(route[0]), names.index(route[-1])
        segment = names[i:j+1]
        if len(segment) < 3 or None in segment or segment != [s for s in route if s in segment]:
            raise ValueError("Percurso InterRegional inválido")
        use_cp = segment == route and times_match(IR[n], nodes[i:j+1])
    else:
        a = names.index("Porto Campanhã")
        b = names.index("Lisboa Santa Apolónia" if "Lisboa Santa Apolónia" in names else "Lisboa Oriente")
        i,j = sorted([a,b])
        if None in names[i:j+1] or "Coimbra-B" not in names[i:j+1] or "Lisboa Oriente" not in names[i:j+1]:
            raise ValueError("Percurso diferente da Linha do Norte")
        use_cp = bool(ref and [(s[0],s[1]) for s in ref["times"]] ==
                      [(names[p], nodes[p][2]) for p in range(i,j+1)])
    delay = re.search(r"atraso\s*(?:de|:)?\s*(\d{1,4})\s*min", status)
    start, end = nodes[0][2], nodes[-1][2]
    # Compare complete local dates, including arrivals on the following day.
    tm = moment.strftime("%Y-%m-%d %H:%M")
    finish = (datetime.fromisoformat(day) + timedelta(days=int(end < start))).date().isoformat()
    passed = max((p for p,x in enumerate(nodes) if x[1]), default=-1)
    if cancelled:
        k = "s"
    elif status.startswith(("realizad", "concluid", "chegou")) or passed == len(nodes)-1:
        k = "r"
        passed = len(nodes)-1
    elif delay and int(delay[1]) > 0:
        k = "d"
    elif re.search("circula|em curso|em marcha|em transito", status):
        k = "c"
    elif passed >= 0 and tm < f"{finish} {end}":
        k = "c"
    elif passed < 0 and (status.startswith(("programad","previst")) or (not status and tm < f"{day} {start}")):
        k = "p"
    else:
        k = "u"
    stops = []
    prev = -1
    for p in range(i,j+1):
        hhmm = ref["times"][p-i][2] if use_cp and p < j else nodes[p][2]
        minutes = int(hhmm[:2])*60 + int(hhmm[3:])
        if minutes < prev:
            minutes += 1440
        if minutes <= prev or (p > i and minutes-first >= 480):
            raise ValueError("Horário incoerente")
        if p == i:
            first = minutes
        prev = minutes
        stops.append([hhmm,names[p],p <= passed])
    if use_cp:
        stops = extend_route(n, ref, stops, nodes, names, passed)
    terminus = SOUTH[n][0] if n in SOUTH else "Braga"
    if n not in IR and terminus in names and len(stops) != len(nodes):
        # Alteração ao horário de referência: usar o percurso efetivo da IP.
        if None in names or terminus not in (names[0], names[-1]):
            raise ValueError(f"Percurso de {terminus} incompleto")
        stops = [[x[2], names[p], p <= passed] for p,x in enumerate(nodes)]
        use_cp = False
    return dict(n=n, k=k, at=moment.strftime("%H:%M:%S"), checked=moment.date().isoformat(),
                stops=stops, longer=len(stops)<len(nodes),
                delay=str(int(delay[1])) if k=="d" else "", reference=not use_cp,
                partial=cancelled and bool(re.search("parcial|entre ", status)))


def parse_ip(n, day, payload, now):
    """Converter a resposta pública da IP para o mesmo formato da ficha."""
    info = payload.get("response") if isinstance(payload, dict) else None
    if not isinstance(info, dict):
        raise ValueError("Formato desconhecido da IP")
    if {"DataHoraOrigem", "NodesPassagemComboio", "SituacaoComboio"} <= info.keys() and all(
            value is None for value in info.values()):
        return None
    origin = info["DataHoraOrigem"]
    if not isinstance(origin, str):
        raise ValueError("Sem data de origem")
    date = datetime.strptime(origin, "%d/%m/%Y %H:%M:%S").date().isoformat()
    if date != day or str(info.get("NComboio", n)) != n:
        raise ValueError("Data ou comboio diferente do pedido")
    status = info["SituacaoComboio"]
    stops = info["NodesPassagemComboio"]
    if not isinstance(status, str) or not isinstance(stops, list):
        raise ValueError("Resposta incompleta")
    nodes = []
    for stop in stops:
        name, passed, stamp = stop["NomeEstacao"], stop["ComboioPassou"], stop["HoraProgramada"]
        if not isinstance(name, str) or not isinstance(stamp, str) or not isinstance(passed, bool):
            raise ValueError("Paragem inválida")
        nodes.append([name.strip(), passed, stamp.strip()])
    return parse(n, day, dict(n=n, date=date, status=status.strip(), nodes=nodes), now)


def fetch_ip(page, host, n, day):
    url = f"https://{host}.infraestruturasdeportugal.pt/negocios-e-servicos/horarios-ncombio/{n}/{day}"
    response = page.request.get(url, timeout=12000, max_redirects=2)
    try:
        if response.status in (403, 429):
            raise SystemExit(f"Consulta recusada pela IP (HTTP {response.status}). Dados anteriores preservados.")
        if not response.ok:
            raise ValueError(f"HTTP {response.status}")
        data = response.json()
        now = datetime.now(LISBON)
        if service_day(now) != day:
            raise SystemExit("Mudou o dia de serviço.")
        return parse_ip(n, day, data, now)
    finally:
        response.dispose()


def collector(page, day):
    # Uma via indisponível não deve atrasar cada um dos comboios.
    sources = ["servicos", "www", "ficha"]
    failures = dict.fromkeys(sources, 0)
    def collect(n):
        for source in sources.copy():
            time.sleep(0.65)
            try:
                row = (scrape(page, n, day) if source == "ficha"
                       else fetch_ip(page, source, n, day))
            except (BrowserError, ValueError, KeyError, TypeError, IndexError) as err:
                failures[source] += 1
                reason = str(err).splitlines()[0][:130] if isinstance(err, ValueError) and str(err) else type(err).__name__
                print(f"IP {source} · {n} · {reason}", flush=True)
                if failures[source] >= 2 and len(sources) > 1:
                    sources.remove(source)
                continue
            failures[source] = 0
            if sources[0] != source:
                print(f"Consulta pela via {source} da IP.", flush=True)
                sources.remove(source)
                sources.insert(0, source)
            return row
        raise ValueError("Sem resposta válida da IP")
    return collect


def scrape(page, n, day):
    response = page.goto(f"{IP}?nComboio={n}&data={day}", wait_until="domcontentloaded", timeout=25000)
    if response and response.status in (403,429):
        raise SystemExit(f"Consulta recusada pela IP (HTTP {response.status}). Dados anteriores preservados.")
    if not response or not response.ok:
        raise ValueError("Página indisponível")
    page.wait_for_function(r"""num => {
       const el = document.querySelector('span.nComboioNumero')
       const ok = el && el.innerText.trim() === num && el.getClientRects().length
       return !!(ok || /não existem resultados para a pesquisa/i.test(document.body.innerText))
    }""", arg=n, timeout=16000)
    data = page.evaluate(READ)
    if not data.get("n") and re.search("não existem resultados para a pesquisa",
                                      page.locator("body").inner_text(), re.I):
        return None
    now = datetime.now(LISBON)
    if service_day(now) != day:
        raise SystemExit("Começou outro dia de serviço. A próxima execução usará a nova data.")
    return parse(n, day, data, now)


def gather(day, old, collect, scheduled=False):
    previous = {r["n"]:r for r in old["rows"]} if old.get("date")==day else {}
    rows, failed, fresh, confirmed = [], [], 0, 0
    for n in NUMBERS:
        prior = previous.get(n)
        needs_extension = (n in EXTENSIONS or n == "830") and prior and prior.get("longer")
        if scheduled and prior and prior["k"] == "r" and not needs_extension:
            # A confirmed arrival needs no further requests during this service day.
            rows.append(prior)
            confirmed += 1
            continue
        try:
            row = collect(n)
            if not row:
                if prior:
                    raise ValueError("Sem resposta para serviço anteriormente identificado")
                continue
            if prior and prior["k"]=="r" and row["k"] not in ("r","s"):
                raise ValueError("A IP já tinha confirmado a chegada")
            fresh += 1
            rows.append(row)
        except (ValueError, BrowserError, TypeError, IndexError, KeyError) as err:
            print(f"::warning::Comboio {n} sem confirmação ({type(err).__name__})")
            failed.append(n)
            if prior:
                rows.append(prior)
            if len(failed)>=5 and not fresh:
                raise SystemExit("A IP não devolveu dados suficientes. Registo anterior preservado.")
    if fresh + confirmed < 15 or (not fresh and any(n not in IR for n in failed)):
        raise SystemExit("Consulta insuficiente. Registo anterior preservado.")
    return dict(rev=1,date=day,rows=rows,failed=failed)


def main():
    day = service_day(datetime.now(LISBON))
    old = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(locale="pt-PT", timezone_id="Europe/Lisbon")
        collect = collector(page, day)
        automatic = os.getenv("LINHA_AUTO") == "1" or os.getenv("GITHUB_EVENT_NAME") == "schedule"
        payload = gather(day, old, collect, scheduled=automatic)
        browser.close()
    checked_at = datetime.now(LISBON)
    if service_day(checked_at) != day:
        raise SystemExit("A recolha ultrapassou a mudança do dia de serviço.")
    # Registar cada verificação válida, mesmo quando todas as chegadas já estão confirmadas.
    payload["verified_at"] = checked_at.isoformat(timespec="seconds")
    # A atualização manual preserva o ciclo automático em curso.
    for field in ("interval", "mode_at", "cycle_at"):
        if field in old:
            payload[field] = old[field]
    if automatic and os.getenv("LINHA_CICLO"):
        payload["cycle_at"] = int(os.environ["LINHA_CICLO"])
    tmp = DATA.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(DATA)
    summary = (f"### Linha do Norte · {day}\n\n{len(payload['rows'])} serviços na tabela. "
               f"Consultas sem confirmação — {', '.join(payload['failed']) or 'nenhuma'}.\n")
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(summary)


if __name__ == "__main__":
    main()
