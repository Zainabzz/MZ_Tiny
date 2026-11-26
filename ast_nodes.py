"""
Abstract Syntax Tree node classes for MZ Tiny.

The parser builds a tree out of these classes. The semantic
analyzer then walks the tree and fills in extra information
like types and variable slots. The code generator walks it afterwards.

"""

from dataclasses import dataclass, field, fields
from typing import List, Optional

# ---------------------------------------------------------------------------
# Base classes

@dataclass
class Node:
    """Base class of every AST node. kw_only means always write line=xyz
    as a keyword argument. Example: IntLit(5, line=3)."""
    line: int = field(default=0, kw_only=True)


@dataclass
class Stmt(Node):
    """Base class for statements (things that DO)."""


@dataclass
class Expr(Node):
    """Base class for expressions (things that have VALUE)."""
    type: Optional[str] = field(default=None, kw_only=True)


# ---------------------------------------------------------------------------
# Statements

@dataclass
class Program(Node):
    """The whole program is a list of statements.

    'variable_count' is filled by semantic.check() with the total number of
    variable slots, which is what vm.run(code, variable_count) needs."""
    statements: List[Node]
    variable_count: int = field(default=0, kw_only=True)


@dataclass
class Decl(Stmt):
    """Declaration, like int x; var_type is "int" or "bool".

    'slot' is filled in by the semantic analyzer. The code generator uses slot
    in STORE/LOAD, and the VM keeps its variables in a list indexed by slot.
    Every declaration gets its own slot, so two variables
    with the same name in different scopes dont get mixed up."""
    var_type: str
    name: str
    slot: Optional[int] = field(default=None, kw_only=True)


@dataclass
class Assign(Stmt):
    """Assignment, likr  x = a + 1;"""
    name: str
    value: Expr
    slot: Optional[int] = field(default=None, kw_only=True)  # see Decl


@dataclass
class Print(Stmt):
    """print expr;"""
    value: Expr


@dataclass
class Block(Stmt):
    """{ ... } a list of statements gets own scope."""
    statements: List[Node]


@dataclass
class If(Stmt):
    """if (condition) { ... } else { ... }"""
    condition: Expr
    then_block: Block
    else_block: Optional[Block] = None


@dataclass
class While(Stmt):
    """while (condition) { ... }"""
    condition: Expr
    body: Block


# ---------------------------------------------------------------------------
# Expressions

@dataclass
class BinOp(Expr):
    """Binary operation, duch as a + b, x <= 10, p && q.
    op is the operator text: + - * / < > <= >= == != && ||"""
    op: str
    left: Expr
    right: Expr


@dataclass
class UnaryOp(Expr):
    """Unary operation: -x (negate an int) or !p (not a bool)."""
    op: str
    operand: Expr


@dataclass
class IntLit(Expr):
    value: int


@dataclass
class BoolLit(Expr):
    value: bool


@dataclass
class Var(Expr):
    """variable inside an expression."""
    name: str
    slot: Optional[int] = field(default=None, kw_only=True)  # see Decl



# bookkeeping
_HIDDEN_FIELDS = {"line", "type", "slot", "variable_count"}

# 'If' two Block child, label them to tell them apart.
_BRANCH_LABELS = {"then_block": "then:", "else_block": "else:"}


def format_ast(node, indent=0):
    pad = "  " * indent
    simple_parts = []     # things printed on the same line as the node name
    child_fields = []     # field name, [child nodes]

    for f in fields(node):
        if f.name in _HIDDEN_FIELDS:
            continue
        value = getattr(node, f.name)
        if isinstance(value, Node):
            child_fields.append((f.name, [value]))
        elif isinstance(value, list):
            child_fields.append((f.name, value))
        elif isinstance(value, bool):          # check bool before int and str
            simple_parts.append(str(value).lower())   # True > true
        elif value is not None:
            simple_parts.append(str(value))

    header = type(node).__name__
    if simple_parts:
        header += " " + " ".join(simple_parts)
    node_type = getattr(node, "type", None)
    if node_type:
        header += f" : {node_type}"

    lines = [pad + header]
    for field_name, children in child_fields:
        child_indent = indent + 1
        label = _BRANCH_LABELS.get(field_name)
        if label:
            lines.append("  " * (indent + 1) + label)
            child_indent = indent + 2
        for child in children:
            lines.append(format_ast(child, child_indent))
    return "\n".join(lines)
