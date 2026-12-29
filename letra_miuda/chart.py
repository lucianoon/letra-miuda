"""Gera docs/resultado.svg a partir dos resultados salvos."""
import json

from .snapshot import DATA

ROOT = DATA.parent
FAMILY = "quebra_de_serie"
STEPS = [
    ("Só o prompt com checklist", "completo__qwen3.5-9b__checklist"),
    ("+ raciocínio ligado", "raciocinio__qwen3.5-9b__checklist__think"),
    ("+ nota metodológica do IBGE", "nota__qwen3.5-9b__checklist__think__nota"),
    ("+ motivos de recusa explicados", "motivos__qwen3.5-9b__checklist__think__nota__motivos"),
]
LEFT, WIDTH, TOP, ROW, BAR = 270, 360, 92, 44, 22


def counts() -> list:
    out = []
    for label, name in STEPS:
        rows = [json.loads(x) for x in (ROOT / "results" / f"{name}.jsonl").read_text().splitlines()]
        traps = [r["correto"] for r in rows if r["familia"] == FAMILY and r["lado"] == "armadilha"]
        out.append((label, sum(traps), len(traps)))
    return out


def svg(data: list) -> str:
    bottom = TOP + ROW * len(data)
    parts = []
    for tick in (0, 25, 50, 75, 100):
        x = LEFT + WIDTH * tick / 100
        parts.append(f'<line class="{"axis" if tick == 0 else "grid"}" x1="{x}" x2="{x}" y1="{TOP - 6}" y2="{bottom}"/>'
                     f'<text class="soft" x="{x}" y="{bottom + 18}" text-anchor="middle">{tick}%</text>')
    for i, (label, ok, n) in enumerate(data):
        y, w = TOP + ROW * i + (ROW - BAR) / 2 - 3, WIDTH * ok / n
        mid = y + BAR / 2 + 5
        parts.append(f'<text class="ink" x="{LEFT - 12}" y="{mid - 7}" text-anchor="end">{label}</text>'
                     f'<text class="soft" x="{LEFT - 12}" y="{mid + 8}" text-anchor="end">{ok} de {n} armadilhas</text>')
        if w:
            parts.append(f'<path class="bar" d="M{LEFT} {y}h{w - 4}a4 4 0 0 1 4 4v{BAR - 8}a4 4 0 0 1 -4 4h-{w - 4}z"/>')
        parts.append(f'<text class="ink strong" x="{LEFT + w + 8}" y="{mid}">{ok / n:.0%}</text>')
    title = "De 0% a 75% de acerto, sem treinar o modelo"
    desc = "; ".join(f"{label}: {ok} de {n}" for label, ok, n in data)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 {bottom + 36}" role="img" aria-labelledby="t d">
<title id="t">{title}</title><desc id="d">{desc}</desc>
<style>
text{{font:13px system-ui,-apple-system,"Segoe UI",sans-serif}}
.bg{{fill:#fff}}.ink{{fill:#191919}}.soft{{fill:#666;font-size:12px}}.strong{{font-weight:600}}.title{{font-size:18px}}
.bar{{fill:#257de0}}.grid{{stroke:#e7e7e7}}.axis{{stroke:#c2c2c2}}
@media (prefers-color-scheme:dark){{.bg{{fill:#191919}}.ink{{fill:#efefef}}.soft{{fill:#9c9c9c}}.bar{{fill:#338ced}}.grid{{stroke:#303030}}.axis{{stroke:#474747}}}}
</style>
<rect class="bg" width="100%" height="100%" rx="8"/>
<text class="ink strong title" x="24" y="34">{title}</text>
<text class="soft" x="24" y="56">Qwen 3.5 9B recusando comparar a população de 2021 com a de 2024, com o motivo certo</text>
{chr(10).join(parts)}
</svg>
"""


def main() -> None:
    data = counts()
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "resultado.svg").write_text(svg(data))
    print(data)


if __name__ == "__main__":
    main()
