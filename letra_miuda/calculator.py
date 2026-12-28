"""Calculadora segura: só aritmética, sem eval, nomes ou chamadas de função."""
import ast
import operator

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}
_UNARY = {ast.USub: operator.neg, ast.UAdd: operator.pos}


def _eval(node) -> float:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 1000 or abs(left) > 1e6):
            raise ValueError("potência grande demais")
        return _BIN[type(node.op)](left, right)
    raise ValueError("use apenas números, parênteses e + - * / **")


def calculate(expression) -> str:
    """Devolve o resultado como texto; erros também viram texto, para o modelo poder corrigir."""
    text = str(expression).strip().replace("^", "**").replace("×", "*").replace("÷", "/")
    if len(text) > 500:
        return "erro: expressão longa demais"
    try:
        value = _eval(ast.parse(text, mode="eval"))
        if isinstance(value, complex):
            return "erro: resultado não é real"
        return f"{value:.12g}"
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError) as e:
        return f"erro: {e}"
