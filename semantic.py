"""
Stage 3: semantic analysis for MZ Tiny.

What it does: walk the AST and check the rules the grammar cannot express:
  * a variable must be declared before it is used
  * no duplicate declaration in the SAME scope
  * operators and assignments must use matching types (link int / bool)
  * the condition of `if` and `while` must be bool

"""

from scanner import TinyError

INT = "int"
BOOL = "bool"
ERROR = "error"

ARITHMETIC = {"+", "-", "*", "/"}        # int, int -> int
COMPARISON = {"<", ">", "<=", ">="}      # int, int -> bool
EQUALITY = {"==", "!="}                  # same type, same type -> bool
LOGICAL = {"&&", "||"}                   # bool, bool -> bool


class SemanticError(TinyError):
    """Raised by check when the program has semantic or type errors."""


class SemanticAnalyzer:
    def __init__(self):
        self.scopes = []        # stack of {name: (type, slot)}
        self.errors = []        # ready-to-print messages
        self.next_slot = 0      # next free variable slot number

    # ------------------------------------------------------------------
    # Entry

    def analyze(self, program):
        """Check the whole program. Returns the list of error messages."""
        self.scopes = [{}]      # the global scope
        self.errors = []
        self.next_slot = 0
        self.visit(program)
        program.variable_count = self.next_slot
        return self.errors

    # ------------------------------------------------------------------
    # Helpers: errors and the symbol table

    def error(self, kind, line, message):
        self.errors.append(f"{kind} error at line {line}: {message}")

    def push_scope(self):
        self.scopes.append({})

    def pop_scope(self):
        self.scopes.pop()

    def declare(self, name, var_type, line):
        """Add a variable to the current scope. Returns its slot number."""
        current = self.scopes[-1]
        if name in current:
            self.error(
                "Semantic", line,
                f"variable '{name}' is already declared in this scope",
            )
            return current[name][1]          # keep the first declaration
        slot = self.next_slot                # every declaratio gets a new slot
        self.next_slot += 1
        current[name] = (var_type, slot)
        return slot

    def lookup(self, name):
        """Search scopes from innermost to outermost."""
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    # ------------------------------------------------------------------
    # The visitor: visit() picks method named visit_<NodeClass>.
    # Expression visitors return the expression type.

    def visit(self, node):
        method = getattr(self, "visit_" + type(node).__name__)
        return method(node)

    #statements

    def visit_Program(self, node):
        for statement in node.statements:
            self.visit(statement)

    def visit_Block(self, node):
        # A block is a new scope.
        self.push_scope()
        for statement in node.statements:
            self.visit(statement)
        self.pop_scope()

    def visit_Decl(self, node):
        node.slot = self.declare(node.name, node.var_type, node.line)

    def visit_Assign(self, node):
        value_type = self.visit(node.value)
        entry = self.lookup(node.name)
        if entry is None:
            self.error("Semantic", node.line,
                       f"variable '{node.name}' is not declared")
            return
        var_type, node.slot = entry
        if value_type != ERROR and value_type != var_type:
            self.error(
                "Type", node.line,
                f"cannot assign {value_type} to {var_type} "
                f"variable '{node.name}'",
            )

    def visit_Print(self, node):
        self.visit(node.value)

    def visit_If(self, node):
        self.check_condition(node.condition, "if")
        self.visit(node.then_block)
        if node.else_block is not None:
            self.visit(node.else_block)

    def visit_While(self, node):
        self.check_condition(node.condition, "while")
        self.visit(node.body)

    def check_condition(self, condition, keyword):
        cond_type = self.visit(condition)
        if cond_type not in (BOOL, ERROR):
            self.error(
                "Type", condition.line,
                f"condition of '{keyword}' must be bool, found {cond_type}",
            )

    # expressions (each one sets node.type and returns it)

    def visit_IntLit(self, node):
        node.type = INT
        return INT

    def visit_BoolLit(self, node):
        node.type = BOOL
        return BOOL

    def visit_Var(self, node):
        entry = self.lookup(node.name)
        if entry is None:
            self.error("Semantic", node.line,
                       f"variable '{node.name}' is not declared")
            node.type = ERROR
        else:
            node.type, node.slot = entry
        return node.type

    def visit_UnaryOp(self, node):
        operand_type = self.visit(node.operand)
        if node.op == "-":
            expected, result = INT, INT
        else:
            expected, result = BOOL, BOOL
        if operand_type not in (expected, ERROR):
            self.error(
                "Type", node.line,
                f"operator '{node.op}' requires {expected} operand, "
                f"found {operand_type}",
            )
        node.type = result
        return result

    def visit_BinOp(self, node):
        left = self.visit(node.left)
        right = self.visit(node.right)
        op = node.op

        # The result type depends only on operator.
        if op in ARITHMETIC:
            expected, result = INT, INT
        elif op in COMPARISON:
            expected, result = INT, BOOL
        elif op in LOGICAL:
            expected, result = BOOL, BOOL
        else:
            expected, result = None, BOOL

        if ERROR not in (left, right):          # skip if already reported
            if expected is None:
                if left != right:
                    self.error(
                        "Type", node.line,
                        f"operator '{op}' requires operands of the same "
                        f"type, found {left} and {right}",
                    )
            elif left != expected or right != expected:
                self.error(
                    "Type", node.line,
                    f"operator '{op}' requires {expected} operands, "
                    f"found {left} and {right}",
                )
        node.type = result
        return result


def check(program):
    """Check scopes and types, and assign variable slots.

    Success would annotate the tree
        > (.type expressions, .slot variables)
    and returns the number of variable slots
        > (stored in program.variable_count)
    pass this to vm.run
        > (code, variable_count).
    Failure raises SemanticError containing every error found.
    """
    errors = SemanticAnalyzer().analyze(program)
    if errors:
        raise SemanticError(errors)
    return program.variable_count
