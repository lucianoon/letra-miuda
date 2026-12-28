"""Baixa e congela as séries oficiais usadas nas perguntas (IBGE e Banco Central).

Rodar de novo muda os dados e, portanto, os gabaritos: faça isso só de propósito.
"""
import gzip
import json
import urllib.request
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
IBGE = "https://servicodados.ibge.gov.br/api/v3/agregados"
SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados?formato=json&dataInicial=01/01/2020&dataFinal=28/12/2026"

# Códigos do IBGE; os nomes vêm da própria API, para não depender de digitação.
CITIES = """3550308 3304557 5300108 2304400 2927408 3106200 1302603 4106902 2611606 5208707 1501402 4314902
3518800 3509502 2111300 3304904 2704302 3301702 5002704 2408102 2211001 3548708 3303500 2507507
3549904 3543402 3170206 3552205 3118601 2800308 2910800 5103403 4209102 4113700 3136702 4205407""".split()


def fetch(url: str):
    req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip", "User-Agent": "letra-miuda"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
    return json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)


def ibge_url(table: int, variables: str, periods: str, places: str) -> str:
    return f"{IBGE}/{table}/periodos/{periods}/variaveis/{variables}?localidades={places}"


def by_city(url: str) -> dict:
    series = fetch(url)[0]["resultados"][0]["series"]
    return {s["localidade"]["id"]: {"nome": s["localidade"]["nome"], "serie": s["serie"]} for s in series}


def main() -> None:
    places = f"N6%5B{','.join(CITIES)}%5D"
    urls = {
        "populacao": ibge_url(6579, "9324", "2020%7C2021%7C2024%7C2025", places),
        "pib": ibge_url(5938, "37", "2021%7C2022%7C2023", places),
        "ipca": ibge_url(1737, "63%7C2265", "201901-202611", "N1%5Ball%5D"),
    }
    out = {"coletado_em": date.today().isoformat(), "urls": urls}
    out["populacao"] = by_city(urls["populacao"])
    out["pib"] = by_city(urls["pib"])
    out["ipca"] = {v["id"]: v["resultados"][0]["series"][0]["serie"] for v in fetch(urls["ipca"])}
    out["sgs"] = {}
    for code in ("11", "1178", "12", "4389"):
        urls[f"sgs_{code}"] = SGS.format(code)
        out["sgs"][code] = {r["data"]: r["valor"] for r in fetch(SGS.format(code))}
    DATA.mkdir(exist_ok=True)
    (DATA / "snapshot.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print({k: len(v) for k, v in out.items() if isinstance(v, dict)})


if __name__ == "__main__":
    main()
