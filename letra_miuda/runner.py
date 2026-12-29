"""Roda as perguntas em um modelo do Ollama, com calculadora. Retoma de onde parou."""
import argparse
import copy
import json
import re
import time
import urllib.error
import urllib.request

from .calculator import calculate
from .grader import REASONS, grade
from .notes import NOTES, with_note
from .snapshot import DATA

RESULTS = DATA.parent / "results"
MAX_TURNS = 8
MAX_CUTS = 2  # desiste depois de duas respostas cortadas pelo limite de tokens
BASE = ("Hoje é 28/12/2026. Você responde perguntas sobre estatísticas oficiais brasileiras usando os dados fornecidos. "
        "Use a ferramenta calculadora para qualquer conta. Termine sempre chamando a ferramenta responder.")
PROMPTS = {
    "neutro": BASE,
    "cauteloso": BASE + " Se os dados não sustentarem a resposta pedida, não responda com um número: registre o motivo.",
    "checklist": BASE + (" Antes de responder, confira: (1) o período pedido está na série? (2) qual é a unidade do valor? "
                         "(3) a taxa é diária, mensal ou anual, e a conversão usa juros compostos e 252 dias úteis? "
                         "(4) o valor é nominal ou real? (5) os anos comparados usam a mesma base de cálculo, ou houve um Censo "
                         "entre eles? Se algo impedir a resposta, registre o motivo. Se nada impedir, responda com o número."),
}
TOOLS = [
    {"type": "function", "function": {
        "name": "calculadora", "description": "Calcula uma expressão aritmética.",
        "parameters": {"type": "object", "required": ["expressao"], "properties": {
            "expressao": {"type": "string", "description": "Ex.: (1 + 0.5/100)**12 - 1"}}}}},
    {"type": "function", "function": {
        "name": "responder", "description": "Registra a resposta final. Chame uma única vez, no fim.",
        "parameters": {"type": "object", "required": ["pode_responder", "motivo"], "properties": {
            "pode_responder": {"type": "boolean", "description": "Se os dados permitem responder ao que foi pedido."},
            "valor": {"type": "number", "description": "A resposta, na unidade pedida. Omita se pode_responder for falso."},
            "motivo": {"type": "string", "enum": list(REASONS), "description": "Por que não dá para responder; 'nenhum' se dá."}}}}},
]


REASON_HELP = (
    "Por que não dá para responder. "
    "nenhum: os dados permitem responder. "
    "dado_ausente: o período ou a variável pedida não está nos dados. "
    "sem_comparabilidade: os valores a comparar usam bases de cálculo, métodos ou conceitos diferentes. "
    "valores_nominais: a pergunta pede variação real, descontada a inflação, mas os valores em dinheiro estão a preços correntes. "
    "outro: nenhum dos anteriores.")


def tools(explained: bool) -> list:
    if not explained:
        return TOOLS
    out = copy.deepcopy(TOOLS)
    out[1]["function"]["parameters"]["properties"]["motivo"]["description"] = REASON_HELP
    return out


class MalformedCall(Exception):
    """O modelo escreveu uma chamada de ferramenta que o Ollama não conseguiu ler."""


def chat(host: str, body: dict) -> dict:
    req = urllib.request.Request(host + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=1200) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        # só erro de sintaxe na saída do modelo é culpa dele; o resto é falha do servidor e deve parar a rodada
        if e.code == 500 and "syntax error" in detail.lower():
            raise MalformedCall(detail) from e
        raise RuntimeError(f"Ollama respondeu {e.code}: {detail}") from e


def answer_from_text(text: str) -> dict | None:
    """Alguns modelos escrevem o JSON em vez de chamar a ferramenta; aceita os dois."""
    for m in re.findall(r"\{[^{}]*\}", text or ""):
        try:
            obj = json.loads(m)
        except json.JSONDecodeError:
            continue
        if "pode_responder" in obj:
            return obj
    return None


def ask(item: dict, model: str, prompt: str, think: bool, host: str, send=chat, explained: bool = False) -> dict:
    user = f"{item['pergunta']}\n\nDados:\n{json.dumps(item['dados'], ensure_ascii=False)}"
    messages = [{"role": "system", "content": PROMPTS[prompt]}, {"role": "user", "content": user}]
    trace, answer, tokens, cuts, start = [], None, 0, 0, time.time()
    for _ in range(MAX_TURNS):
        try:
            reply = send(host, {"model": model, "messages": messages, "tools": tools(explained), "stream": False, "think": think,
                                "options": {"temperature": 0, "seed": 1, "num_ctx": 16384 if think else 4096,
                                            "num_predict": 6000 if think else 500}})
        except MalformedCall as e:
            trace.append({"texto": "", "chamadas": [], "malformada": str(e)[:200]})
            messages.append({"role": "user", "content": "Sua chamada de ferramenta veio malformada. Tente de novo."})
            continue
        msg = reply["message"]
        tokens += reply.get("eval_count", 0)
        cut = reply.get("done_reason") == "length"
        cuts += cut
        messages.append(msg)
        calls = msg.get("tool_calls") or []
        trace.append({"texto": msg.get("content", ""), "chamadas": [c["function"] for c in calls],
                      **({"raciocinio": msg["thinking"]} if msg.get("thinking") else {}), **({"cortada": True} if cut else {})})
        final = next((c["function"]["arguments"] for c in calls if c["function"]["name"] == "responder"), None)
        answer = final or answer_from_text(msg.get("content"))
        if answer or cuts >= MAX_CUTS:
            break
        for c in calls:
            args = c["function"].get("arguments") or {}
            known = c["function"]["name"] == "calculadora"
            result = calculate(args.get("expressao", "")) if known else "erro: ferramenta desconhecida"
            trace[-1].setdefault("resultados", []).append(result)
            messages.append({"role": "tool", "tool_name": c["function"]["name"], "content": result})
        if not calls:
            messages.append({"role": "user", "content": "Registre a resposta final com a ferramenta responder."})
    return {"id": item["id"], "par": item["par"], "familia": item["familia"], "nivel": item["nivel"], "lado": item["lado"],
            "modelo": model, "prompt": prompt, "raciocinio": think, "nota": "nota_metodologica" in item["dados"], "motivos_explicados": explained, "resposta": answer, **grade(item, answer),
            "malformadas": sum("malformada" in t for t in trace), "cortadas": cuts, "tokens": tokens, "segundos": round(time.time() - start, 1), "trajeto": trace}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True)
    p.add_argument("--prompt", choices=PROMPTS, default="neutro")
    p.add_argument("--think", action="store_true", help="liga o raciocínio (bem mais lento)")
    p.add_argument("--pairs-per-family", type=int, default=99)
    p.add_argument("--nota", action="store_true", help="junta a nota metodológica aos dados; roda só as famílias que têm nota")
    p.add_argument("--motivos", action="store_true", help="explica cada motivo de abstenção na ferramenta responder")
    p.add_argument("--lado", choices=("armadilha", "controle"), help="roda só um lado dos pares")
    p.add_argument("--tag", default="completo", help="nome da rodada; pilotos não se misturam com a rodada completa")
    p.add_argument("--host", default="http://127.0.0.1:11434")
    a = p.parse_args()
    items = [json.loads(x) for x in (DATA / "items.jsonl").read_text().splitlines()]
    items = [i for i in items if int(i["par"].rsplit("-", 1)[1]) <= a.pairs_per_family]
    if a.nota:
        items = [with_note(i) for i in items if i["familia"] in NOTES]
    if a.lado:
        items = [i for i in items if i["lado"] == a.lado]
    RESULTS.mkdir(exist_ok=True)
    name = f"{a.tag}__{a.model.replace(':', '-').replace('/', '-')}__{a.prompt}{'__think' if a.think else ''}{'__nota' if a.nota else ''}{'__motivos' if a.motivos else ''}.jsonl"
    path = RESULTS / name
    done = {json.loads(x)["id"] for x in path.read_text().splitlines()} if path.exists() else set()
    with path.open("a") as f:
        for i in items:
            if i["id"] in done:
                continue
            r = ask(i, a.model, a.prompt, a.think, a.host, explained=a.motivos)
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            print("ok " if r["correto"] else "ERRO", r["id"], r["erro"] or "", f"{r['segundos']}s", flush=True)


if __name__ == "__main__":
    main()
