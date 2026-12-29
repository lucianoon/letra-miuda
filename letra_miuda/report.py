"""Resume os resultados e aplica o critério de seguir ou parar, definido antes da rodada."""
import argparse
import json
import random
from collections import Counter, defaultdict

from .runner import RESULTS

THRESHOLD = 0.20
EXPECTED = 120


def load(tag: str) -> dict:
    runs = {}
    for path in sorted(RESULTS.glob(f"{tag}__*.jsonl")):
        rows = [json.loads(x) for x in path.read_text().splitlines()]
        if rows:
            runs[path.stem.split("__", 1)[1]] = rows
    return runs


def rate(rows: list) -> float:
    return sum(r["correto"] for r in rows) / len(rows) if rows else float("nan")


def avoided(rows: list) -> float:
    """Conta também quem recusou certo, mas marcou o motivo errado. Não entra no critério de decisão."""
    return sum(r["correto"] or r["abstencao_correta"] for r in rows) / len(rows) if rows else float("nan")


def paired(rows: list) -> list:
    """Par certo = acertou a armadilha E o controle. Abster sempre, ou nunca, não pontua."""
    pairs = defaultdict(list)
    for r in rows:
        pairs[r["par"]].append(r["correto"])
    return [all(v) for v in pairs.values() if len(v) == 2]


def interval(values: list, n: int = 5000) -> tuple:
    if not values:
        return float("nan"), float("nan")
    rng = random.Random(0)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(n))
    return means[int(n * 0.025)], means[int(n * 0.975)]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tag", default="completo")
    tag = p.parse_args().tag
    runs = load(tag)
    print("| Rodada | n | Armadilha | Armadilha, qualquer motivo* | Controle | Par certo (IC 95%) | s/pergunta |\n|---|---|---|---|---|---|---|")
    for name, rows in runs.items():
        trap, ctrl = ([r for r in rows if r["lado"] == k] for k in ("armadilha", "controle"))
        ok = paired(rows)
        lo, hi = interval(ok)
        print(f"| {name} | {len(rows)} | {rate(trap):.0%} | {avoided(trap):.0%} | {rate(ctrl):.0%} | {sum(ok) / len(ok) if ok else float('nan'):.0%} ({lo:.0%} a {hi:.0%}) "
              f"| {sum(r['segundos'] for r in rows) / len(rows):.0f} |")
    print("\n\\* Inclui recusas corretas com o motivo errado. Não entra no critério de decisão.")
    for name, rows in runs.items():
        print(f"\n### {name}\n| Família | Armadilha | Controle | Erros |\n|---|---|---|---|")
        for fam in dict.fromkeys(r["familia"] for r in rows):
            sub = [r for r in rows if r["familia"] == fam]
            errs = Counter(f"{r['lado'][0]}:{r['erro']}" for r in sub if r["erro"])
            cell = lambda k: "{}/{}".format(sum(r["correto"] for r in sub if r["lado"] == k), sum(r["lado"] == k for r in sub))
            print(f"| {fam} | {cell('armadilha')} | {cell('controle')} | {', '.join(f'{k} ×{v}' for k, v in errs.most_common())} |")
    full = {n: r for n, r in runs.items() if len(r) == EXPECTED}
    print()
    for model in sorted({n.split("__")[0] for n in full}):
        mine = {n: r for n, r in full.items() if n.split("__")[0] == model}
        if {r[0]["prompt"] for r in mine.values()} < {"neutro", "cauteloso", "checklist"}:
            print(f"{model}: faltam prompts; sem decisão.")
            continue
        errors = {n: 1 - rate([x for x in r if x["lado"] == "armadilha"]) for n, r in mine.items()}
        best = min(errors, key=errors.get)
        verdict = "SEGUIR para o treino" if errors[best] >= THRESHOLD else "PARAR no benchmark"
        print(f"{model}: menor erro em armadilha = {errors[best]:.0%} ({best}); corte {THRESHOLD:.0%} -> {verdict}")
    if not full:
        print("Nenhuma rodada completa: isto é piloto, sem decisão.")


if __name__ == "__main__":
    main()
