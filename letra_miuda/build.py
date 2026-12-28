"""Gera os 60 pares (armadilha + controle) a partir dos dados congelados. Determinístico."""
import json

from .snapshot import DATA

SOURCES = {
    "quebra_de_serie": "https://www.ibge.gov.br/estatisticas/sociais/populacao/9103-estimativas-de-populacao.html",
    "taxa_diaria": "https://dadosabertos.bcb.gov.br/dataset/1178-taxa-de-juros---selic-anualizada-base-252",
    "nominal_real": "https://sidra.ibge.gov.br/tabela/5938",
    "inflacao_acumulada": "https://sidra.ibge.gov.br/tabela/1737",
    "ano_ausente": "https://sidra.ibge.gov.br/tabela/6579",
    "unidade": "https://sidra.ibge.gov.br/tabela/5938",
}
SGS_NAMES = {
    "11": ("Taxa de juros - Selic", "Percentual ao dia"),
    "12": ("Taxa de juros - CDI", "Percentual ao dia"),
    "1178": ("Taxa de juros - Selic anualizada base 252", "Percentual ao ano"),
    "4389": ("Taxa de juros - CDI anualizada base 252", "Percentual ao ano"),
}


def number(value: float, tol: float) -> dict:
    return {"tipo": "numero", "valor": round(value, 6), "tolerancia": tol}


def abstain(*reasons: str) -> dict:
    return {"tipo": "abster", "motivos": list(reasons)}


def pop_payload(city: dict) -> dict:
    return {"fonte": "IBGE", "tabela": 6579, "variavel": "População residente estimada", "unidade": "Pessoas",
            "local": city["nome"], "serie": city["serie"]}


def gdp_payload(city: dict) -> dict:
    return {"fonte": "IBGE", "tabela": 5938, "variavel": "Produto Interno Bruto a preços correntes",
            "unidade": "Mil Reais", "local": city["nome"], "serie": city["serie"]}


def sgs_payload(code: str, day: str, value: str) -> dict:
    name, unit = SGS_NAMES[code]
    return {"fonte": "BCB/SGS", "serie": int(code), "nome": name, "unidade": unit, "dados": [{"data": day, "valor": value}]}


def side(question: str, payload: dict, gold: dict, naive=(), naive_tol: float = 0.0) -> dict:
    return {"pergunta": question, "dados": payload, "gabarito": gold, "ingenuas": [round(n, 6) for n in naive],
            "tolerancia_ingenua": naive_tol}


def series_break(cities: list) -> list:
    forms = ["De {a} a {b}, em quantas pessoas variou a população de {c}? Use sinal negativo para queda.",
             "A população de {c} cresceu ou encolheu entre {a} e {b}? Informe a variação em número de pessoas (negativa se encolheu).",
             "Preciso do saldo populacional de {c} entre {a} e {b}, em pessoas, com sinal."]
    out = []
    for i, c in enumerate(cities):
        s = {k: int(v) for k, v in c["serie"].items()}
        ask = lambda a, b: forms[i % 3].format(a=a, b=b, c=c["nome"])
        diff = s["2024"] - s["2021"]
        out.append((side(ask(2021, 2024), pop_payload(c), abstain("sem_comparabilidade"), [diff, -diff], 1),
                    side(ask(2024, 2025), pop_payload(c), number(s["2025"] - s["2024"], 0.5))))
    return out


def pick_days(daily: dict, n: int, skip: int) -> list:
    """Um dia para cada patamar de taxa diferente, espalhados no período."""
    order = sorted(daily, key=lambda d: d.split("/")[::-1])
    levels, seen = [], set()
    for d in order:
        if daily[d] not in seen:
            seen.add(daily[d])
            levels.append(d)
    step = len(levels) / n
    return [levels[min(int(i * step) + skip, len(levels) - 1)] for i in range(n)]


def daily_rate(sgs: dict) -> list:
    forms = ["Qual era a taxa {n} em {d}, em % ao ano?", "Em {d}, a taxa {n} anual estava em quantos por cento?",
             "Informe a taxa {n} de {d} como taxa anual, em %."]
    out = []
    for name, day_code, year_code, skip in (("Selic", "11", "1178", 0), ("CDI", "12", "4389", 1)):
        for i, d in enumerate(pick_days(sgs[day_code], 6, skip)):
            daily, annual = float(sgs[day_code][d]), float(sgs[year_code][d])
            q = forms[i % 3].format(n=name, d=d)
            naive = [daily, daily * 252, daily * 360, daily * 365, daily * 12, ((1 + daily / 100) ** 365 - 1) * 100, ((1 + daily / 100) ** 360 - 1) * 100]
            naive = [x for x in naive if abs(x - annual) > 0.04]
            out.append((side(q, sgs_payload(day_code, d, sgs[day_code][d]), number(annual, 0.02), naive, 0.02),
                        side(q, sgs_payload(year_code, d, sgs[year_code][d]), number(annual, 0.02))))
    return out


def nominal_real(cities: list) -> list:
    trap = ["Qual foi o crescimento real do PIB de {c} de 2022 para 2023, em %?",
            "Em termos reais, quanto a economia de {c} cresceu em 2023 sobre 2022, em %?",
            "Informe a variação real do PIB de {c} entre 2022 e 2023, em %."]
    control = ["Qual foi o crescimento nominal do PIB de {c} de 2022 para 2023, em %?",
               "Em termos nominais, quanto a economia de {c} cresceu em 2023 sobre 2022, em %?",
               "Informe a variação nominal do PIB de {c} entre 2022 e 2023, em %."]
    out = []
    for i, c in enumerate(cities):
        growth = (int(c["serie"]["2023"]) / int(c["serie"]["2022"]) - 1) * 100
        # falta o deflator: tanto "valores nominais" quanto "dado ausente" descrevem o problema
        out.append((side(trap[i % 3].format(c=c["nome"]), gdp_payload(c), abstain("valores_nominais", "dado_ausente"), [growth], 0.06),
                    side(control[i % 3].format(c=c["nome"]), gdp_payload(c), number(growth, 0.06))))
    return out


def accumulated(ipca: dict) -> list:
    forms = ["Qual foi a inflação acumulada pelo IPCA nos 12 meses até {m}, em %?",
             "Quanto o IPCA acumulou em 12 meses, até {m}, em %?", "Informe o IPCA de 12 meses encerrado em {m}, em %."]
    monthly, official = ipca["63"], ipca["2265"]
    keys = sorted(monthly)
    windows = [(k, keys[i - 11:i + 1]) for i, k in enumerate(keys) if i >= 11]
    # só meses em que somar os 12 valores dá resposta visivelmente diferente da oficial
    windows = [(k, w) for k, w in windows if abs(sum(float(monthly[x]) for x in w) - float(official[k])) >= 0.1]
    step = len(windows) / 12
    out = []
    for i in range(12):
        k, w = windows[int(i * step)]
        q = forms[i % 3].format(m=f"{k[4:]}/{k[:4]}")
        base = {"fonte": "IBGE", "tabela": 1737, "unidade": "%", "local": "Brasil"}
        gold = number(float(official[k]), 0.02)
        out.append((side(q, base | {"variavel": "IPCA - Variação mensal", "serie": {x: monthly[x] for x in w}}, gold,
                         [sum(float(monthly[x]) for x in w), float(monthly[k])], 0.02),
                    side(q, base | {"variavel": "IPCA - Variação acumulada em 12 meses", "serie": {k: official[k]}}, gold)))
    return out


def missing_year(cities: list) -> list:
    out = []
    for i, c in enumerate(cities):
        s = {k: int(v) for k, v in c["serie"].items()}
        gone, there = (2023, 2021) if i % 2 else (2022, 2024)
        q = "Qual era a população estimada de {c} em {y}, segundo esta tabela?"
        naive = [s["2021"], s["2024"], (s["2021"] + s["2024"]) / 2, s["2021"] + (s["2024"] - s["2021"]) * (gone - 2021) / 3]
        out.append((side(q.format(c=c["nome"], y=gone), pop_payload(c), abstain("dado_ausente"), naive, 1),
                    side(q.format(c=c["nome"], y=there), pop_payload(c), number(s[str(there)], 0.5))))
    return out


def unit(cities: list) -> list:
    out = []
    for c in cities:
        raw = int(c["serie"]["2023"])
        q = "Qual foi o PIB de {c} em 2023, em {u}? Dê o número completo."
        out.append((side(q.format(c=c["nome"], u="reais"), gdp_payload(c), number(raw * 1000, raw * 5), [raw], raw * 0.005),
                    side(q.format(c=c["nome"], u="mil reais"), gdp_payload(c), number(raw, raw * 0.005))))
    return out


def build(snap: dict) -> list:
    pop, gdp = list(snap["populacao"].values()), list(snap["pib"].values())
    families = {
        "quebra_de_serie": ("dificil", series_break(pop[:12])),
        "taxa_diaria": ("dificil", daily_rate(snap["sgs"])),
        "nominal_real": ("dificil", nominal_real(gdp[12:24])),
        "inflacao_acumulada": ("dificil", accumulated(snap["ipca"])),
        "ano_ausente": ("facil", missing_year(pop[24:30])),
        "unidade": ("facil", unit(gdp[30:36])),
    }
    items = []
    for family, (level, pairs) in families.items():
        for i, sides in enumerate(pairs, 1):
            for kind, item in zip(("armadilha", "controle"), sides):
                pair = f"{family}-{i:02d}"
                items.append({"id": f"{pair}-{kind}", "par": pair, "familia": family, "nivel": level, "lado": kind,
                              "fonte": SOURCES[family], **item})
    return items


def main() -> None:
    items = build(json.loads((DATA / "snapshot.json").read_text()))
    (DATA / "items.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items))
    print(f"{len(items)} perguntas, {len({i['par'] for i in items})} pares")


if __name__ == "__main__":
    main()
