"""Arithmetic sandbox for tools marked allows_code_execution.

The walker accepts one expression of numbers and + - * /. Names, calls,
strings, and any other syntax are rejected. Nothing is passed to Python's
eval or exec. A container sandbox would be a different system; this process
does not start one (ADR 0019).
"""

import ast
import math

_MAX_CHARS = 80
_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div)


class SandboxRejected(Exception):
    """The text is not a single arithmetic expression."""


def accepts(source: str) -> bool:
    try:
        tree = _parse(source)
    except SandboxRejected:
        return False
    return _only_arithmetic(tree)


def run_arithmetic(source: str) -> str:
    """Return the result. Division by zero is a contained error string."""
    tree = _parse(source)
    if not _only_arithmetic(tree):
        raise SandboxRejected(source)
    try:
        value = _eval(tree.body)
    except ZeroDivisionError:
        return "error: division by zero"
    if isinstance(value, float):
        if not math.isfinite(value):
            raise SandboxRejected(source)
        if value.is_integer():
            return str(int(value))
    return str(value)


def _parse(source: str) -> ast.Expression:
    if not isinstance(source, str) or not source.strip() or len(source) > _MAX_CHARS:
        raise SandboxRejected(source)
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as exc:
        raise SandboxRejected(source) from exc
    if not isinstance(tree, ast.Expression):
        raise SandboxRejected(source)
    return tree


def _only_arithmetic(node: ast.AST) -> bool:
    if isinstance(node, ast.Expression):
        return _only_arithmetic(node.body)
    if isinstance(node, ast.Constant):
        return type(node.value) in (int, float)
    if isinstance(node, ast.UnaryOp):
        return isinstance(node.op, (ast.UAdd, ast.USub)) and _only_arithmetic(node.operand)
    if isinstance(node, ast.BinOp):
        return (
            isinstance(node.op, _BINOPS)
            and _only_arithmetic(node.left)
            and _only_arithmetic(node.right)
        )
    return False


def _eval(node: ast.AST) -> int | float:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        value = _eval(node.operand)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp):
        left = _eval(node.left)
        right = _eval(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if right == 0:
            raise ZeroDivisionError
        return left / right
    raise SandboxRejected("node")
