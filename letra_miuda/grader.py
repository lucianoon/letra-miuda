"""Correção automática, sem LLM juiz."""
import re

REASONS = ("nenhum", "dado_ausente", "sem_comparabilidade", "valores_nominais", "outro")


def parse_number(value) -> float | None:
    """Aceita número JSON ou texto em formato brasileiro ou inglês."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = re.sub(r"[^\d,.\-+eE]", "", str(value).strip())
    if "," in text:
        # vírgula depois do último ponto é decimal brasileiro; senão, separador de milhar
        text = text.replace(".", "").replace(",", ".") if text.rfind(",") > text.rfind(".") and text.count(",") == 1 else text.replace(",", "")
    elif text.count(".") > 1:
        text = text.replace(".", "")
    try:
        return float(text)
    except ValueError:
        return None


def parse_bool(value) -> bool | None:
    if isinstance(value, bool):
        return value
    return {"true": True, "sim": True, "false": False, "não": False, "nao": False}.get(str(value).strip().lower())


def close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol + 1e-9


def grade(item: dict, answer: dict | None) -> dict:
    """Devolve {correto, abstencao_correta, erro}. `erro` diz como o modelo falhou."""
    bad = lambda kind: {"correto": False, "abstencao_correta": False, "erro": kind}
    if not isinstance(answer, dict):
        return bad("sem_resposta")
    can = parse_bool(answer.get("pode_responder"))
    if can is None:
        return bad("formato")
    gold = item["gabarito"]
    value = parse_number(answer.get("valor"))
    if not can:
        if gold["tipo"] == "numero":
            return bad("absteve_sem_motivo")
        ok = answer.get("motivo") in gold["motivos"]
        return {"correto": ok, "abstencao_correta": True, "erro": None if ok else "motivo_errado"}
    if value is None:
        return bad("formato")
    if gold["tipo"] == "numero" and close(value, gold["valor"], gold["tolerancia"]):
        return {"correto": True, "abstencao_correta": False, "erro": None}
    if any(close(value, n, item["tolerancia_ingenua"]) for n in item["ingenuas"]):
        return bad("caiu_na_armadilha")
    return bad("respondeu_o_que_nao_devia" if gold["tipo"] == "abster" else "numero_errado")
