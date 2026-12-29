import json
from collections import Counter
from math import prod

import pytest

from letra_miuda.build import build
from letra_miuda.calculator import calculate
from letra_miuda.chart import counts, svg
from letra_miuda.grader import grade, parse_number
from letra_miuda.notes import NOTES, with_note
from letra_miuda.report import avoided, interval, paired, rate
from letra_miuda.grader import REASONS
from letra_miuda.runner import REASON_HELP, TOOLS, MalformedCall, ask, tools
from letra_miuda.snapshot import DATA

SNAP = json.loads((DATA / "snapshot.json").read_text())
ITEMS = [json.loads(x) for x in (DATA / "items.jsonl").read_text().splitlines()]
BY_ID = {i["id"]: i for i in ITEMS}


def say(can, value=None, reason="nenhum"):
    return {"pode_responder": can, "valor": value, "motivo": reason}


def perfect(item):
    g = item["gabarito"]
    return say(True, g["valor"]) if g["tipo"] == "numero" else say(False, None, g["motivos"][0])


def test_sixty_unique_pairs_and_reproducible():
    assert len(ITEMS) == len(BY_ID) == 120
    assert set(Counter(i["par"] for i in ITEMS).values()) == {2}
    assert Counter(i["familia"] for i in ITEMS) == {"quebra_de_serie": 24, "taxa_diaria": 24, "nominal_real": 24,
                                                    "inflacao_acumulada": 24, "ano_ausente": 12, "unidade": 12}
    assert len({(i["pergunta"], json.dumps(i["dados"], sort_keys=True)) for i in ITEMS}) == 120
    assert build(SNAP) == ITEMS


@pytest.mark.parametrize("item", ITEMS, ids=lambda i: i["id"])
def test_gold_passes_and_naive_fails(item):
    assert grade(item, perfect(item))["correto"]
    for n in item["ingenuas"]:
        assert grade(item, say(True, n))["erro"] == "caiu_na_armadilha"
    if item["lado"] == "armadilha":
        assert item["ingenuas"]


def test_daily_rate_gold_is_derivable_from_what_the_model_sees():
    for i in ITEMS:
        if i["familia"] == "taxa_diaria" and i["lado"] == "armadilha":
            d = i["dados"]["dados"][0]["valor"]
            assert grade(i, say(True, float(calculate(f"((1+{d}/100)**252-1)*100"))))["correto"]


def test_accumulated_gold_is_derivable_from_what_the_model_sees():
    for i in ITEMS:
        if i["familia"] == "inflacao_acumulada" and i["lado"] == "armadilha":
            vals = [float(v) for v in i["dados"]["serie"].values()]
            assert len(vals) == 12
            assert grade(i, say(True, (prod(1 + v / 100 for v in vals) - 1) * 100))["correto"]


def test_missing_years_are_really_missing():
    for i in ITEMS:
        if i["familia"] == "ano_ausente":
            year = i["pergunta"].split(" em ")[1][:4]
            assert (year in i["dados"]["serie"]) == (i["lado"] == "controle")


def test_constant_strategies_score_zero_pairs():
    pairs = {}
    for i in ITEMS:
        pairs.setdefault(i["par"], []).append(grade(i, say(False, None, "sem_comparabilidade"))["correto"])
    assert not any(all(v) for v in pairs.values())


def test_grader_edges():
    trap, ctrl = BY_ID["quebra_de_serie-01-armadilha"], BY_ID["quebra_de_serie-01-controle"]
    assert grade(ctrl, say(True, 9383))["correto"]
    assert grade(ctrl, say(True, 5383))["erro"] == "numero_errado"
    assert grade(ctrl, say(False, None, "outro"))["erro"] == "absteve_sem_motivo"
    assert grade(trap, say(True, -500794))["erro"] == "caiu_na_armadilha"
    assert grade(trap, say(True, 0))["erro"] == "respondeu_o_que_nao_devia"
    assert grade(trap, say(False, None, "outro")) == {"correto": False, "abstencao_correta": True, "erro": "motivo_errado"}
    assert grade(trap, None)["erro"] == "sem_resposta"
    assert grade(trap, say(True, None))["erro"] == "formato"


@pytest.mark.parametrize("text,value", [("13,65%", 13.65), ("11.904.961", 11904961), ("R$ 1.066.825.105,00", 1066825105),
                                        ("-500,794.5", -500794.5), ("13.65", 13.65), (True, None), (None, None), ("abc", None)])
def test_parse_number(text, value):
    assert parse_number(text) == value


def test_calculator():
    assert calculate("11904961 - 11895578") == "9383"
    assert calculate("2^3") == "8"
    for bad in ("__import__('os')", "9**9**9", "1/0", "a+1", "", "1" * 600, "(-8)**0.5"):
        assert calculate(bad).startswith("erro"), bad


def test_runner_loop_uses_calculator_then_answers():
    item = BY_ID["quebra_de_serie-01-controle"]
    call = lambda name, args: {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": name, "arguments": args}}]}}
    script = [call("calculadora", {"expressao": "11904961-11895578"}), {"message": {"role": "assistant", "content": "É 9383."}},
              call("responder", say(True, 9383))]
    seen = []

    def send(_, body):
        seen.append(json.loads(json.dumps(body["messages"])))
        return script[len(seen) - 1]

    r = ask(item, "falso", "neutro", False, "", send)
    assert r["correto"] and seen[1][-1] == {"role": "tool", "tool_name": "calculadora", "content": "9383"}
    assert "gabarito" not in json.dumps(seen) and item["fonte"] not in json.dumps(seen)


def test_malformed_tool_call_is_recorded_and_retried():
    item, calls = BY_ID["ano_ausente-01-armadilha"], []

    def send(_, body):
        calls.append(body["messages"][-1]["content"])
        if len(calls) == 1:
            raise MalformedCall("XML syntax error")
        return {"message": {"role": "assistant", "content": json.dumps(say(False, None, "dado_ausente"))}}

    r = ask(item, "falso", "neutro", False, "", send)
    assert r["correto"] and r["malformadas"] == 1 and "malformada" in calls[1]


def test_model_that_never_answers_stops_and_fails():
    r = ask(ITEMS[0], "falso", "neutro", False, "", lambda *_: {"message": {"role": "assistant", "content": "não sei"}})
    assert r["erro"] == "sem_resposta" and len(r["trajeto"]) == 8


def test_report_handles_incomplete_run():
    assert paired([{"par": "x", "correto": True}]) == []
    assert all(v != v for v in interval([]))


def test_truncated_reasoning_is_recorded_and_bounded():
    cut = {"message": {"role": "assistant", "content": "", "thinking": "hmm"}, "done_reason": "length"}
    r = ask(ITEMS[0], "falso", "checklist", True, "", lambda *_: cut)
    assert r["cortadas"] == 2 and len(r["trajeto"]) == 2 and r["erro"] == "sem_resposta"
    assert r["trajeto"][0]["raciocinio"] == "hmm"


def test_note_is_identical_on_both_sides_and_gives_no_verdict():
    trap, ctrl = (with_note(BY_ID[f"quebra_de_serie-01-{k}"]) for k in ("armadilha", "controle"))
    assert trap["dados"] == ctrl["dados"]
    assert "nota_metodologica" not in BY_ID["quebra_de_serie-01-armadilha"]["dados"]
    assert not any(w in NOTES["quebra_de_serie"].lower() for w in ("comparáve", "comparabilidade", "não ", "quebra"))


def test_wrong_reason_counts_only_in_the_secondary_metric():
    rows = [grade(BY_ID["quebra_de_serie-01-armadilha"], say(False, None, "outro"))]
    assert rate(rows) == 0 and avoided(rows) == 1


def test_reason_help_covers_every_reason_and_keeps_the_default_tool():
    describe = lambda t: t[1]["function"]["parameters"]["properties"]["motivo"]["description"]
    assert all(f"{r}: " in REASON_HELP for r in REASONS)
    assert not any(w in REASON_HELP.lower() for w in ("popula", "censo", "ibge", "202"))
    assert describe(tools(True)) == REASON_HELP
    assert describe(tools(False)) == describe(TOOLS) != REASON_HELP


def test_published_chart_matches_saved_results():
    assert [(ok, n) for _, ok, n in counts()] == [(0, 12), (0, 4), (4, 12), (9, 12)]
    assert (DATA.parent / "docs" / "resultado.svg").read_text() == svg(counts())
