"""
Stage 4: bytecode generation for MZ Tiny.

Walk the checked AST and produce stack-machine instructions.

Each instruction is a tuple:
    (opcode, argument, source_line)

Run semantic.check(program) before calling generate(program).
"""

import ast_nodes as AST


class CodeGenerator:
    def __init__(self):
        self.code = []

    def emit(self, opcode, argument=None, line=0):
        """Append an instruction and return its index."""
        index = len(self.code)
        self.code.append((opcode, argument, line))
        return index

    def patch_jump(self, index):
        """Make a previous jump target the next instruction."""
        opcode, _, line = self.code[index]
        self.code[index] = (opcode, len(self.code), line)

    def generate(self, program):
        """Generate bytecode for the whole checked program."""
        self.code = []
        for statement in program.statements:
            self.statement(statement)

        self.emit("HALT", line=program.line)
        return self.code

    def statement(self, node):
        if isinstance(node, AST.Decl):
            # Initialize each time the declaration executes.
            default = 0 if node.var_type == "int" else False
            self.emit("PUSH", default, node.line)
            self.emit("STORE", self.checked_slot(node), node.line)

        elif isinstance(node, AST.Assign):
            self.expression(node.value)
            self.emit("STORE", self.checked_slot(node), node.line)

        elif isinstance(node, AST.Print):
            self.expression(node.value)
            self.emit("PRINT", line=node.line)

        elif isinstance(node, AST.Block):
            for statement in node.statements:
                self.statement(statement)

        elif isinstance(node, AST.If):
            self.expression(node.condition)

            # JUMP_IF_FALSE removes the condition from the stack.
            false_jump = self.emit(
                "JUMP_IF_FALSE", None, node.condition.line
            )

            self.statement(node.then_block)

            if node.else_block is None:
                self.patch_jump(false_jump)
            else:
                # Skip the else branch after executing the then branch.
                end_jump = self.emit("JUMP", None, node.line)
                self.patch_jump(false_jump)
                self.statement(node.else_block)
                self.patch_jump(end_jump)

        elif isinstance(node, AST.While):
            # The loop returns here to evaluate its condition again.
            loop_start = len(self.code)
            self.expression(node.condition)

            exit_jump = self.emit(
                "JUMP_IF_FALSE", None, node.condition.line
            )

            self.statement(node.body)
            self.emit("JUMP", loop_start, node.line)
            self.patch_jump(exit_jump)

        else:
            raise ValueError(
                f"Unsupported statement: {type(node).__name__}"
            )

    def expression(self, node):
        if isinstance(node, (AST.IntLit, AST.BoolLit)):
            self.emit("PUSH", node.value, node.line)

        elif isinstance(node, AST.Var):
            self.emit("LOAD", self.checked_slot(node), node.line)

        elif isinstance(node, AST.UnaryOp):
            self.expression(node.operand)
            self.emit("UNARY", node.op, node.line)

        elif isinstance(node, AST.BinOp):
            if node.op == "&&":
                self.logical_and(node)
            elif node.op == "||":
                self.logical_or(node)
            else:
                # Operand order matters for subtraction and division.
                self.expression(node.left)
                self.expression(node.right)
                self.emit("BINARY", node.op, node.line)

        else:
            raise ValueError(
                f"Unsupported expression: {type(node).__name__}"
            )

    def logical_and(self, node):
        """If the left side is false, skip the right side."""
        self.expression(node.left)
        false_jump = self.emit("JUMP_IF_FALSE", None, node.line)

        self.expression(node.right)
        end_jump = self.emit("JUMP", None, node.line)

        self.patch_jump(false_jump)
        self.emit("PUSH", False, node.line)
        self.patch_jump(end_jump)

    def logical_or(self, node):
        """If the left side is true, skip the right side."""
        self.expression(node.left)
        right_jump = self.emit("JUMP_IF_FALSE", None, node.line)

        self.emit("PUSH", True, node.line)
        end_jump = self.emit("JUMP", None, node.line)

        self.patch_jump(right_jump)
        self.expression(node.right)
        self.patch_jump(end_jump)

    def checked_slot(self, node):
        """Require the variable slot supplied by semantic analysis."""
        if node.slot is None:
            raise ValueError(
                f"Variable '{node.name}' on line {node.line} "
                "has no storage slot. Run semantic.check() first."
            )
        return node.slot


def generate(program):
    """Return bytecode for a semantically checked Program."""
    return CodeGenerator().generate(program)


def format_bytecode(code):
    """Return a numbered bytecode listing."""
    lines = []

    for index, (opcode, argument, source_line) in enumerate(code):
        instruction = opcode

        if argument is not None:
            if isinstance(argument, bool):
                argument_text = str(argument).lower()
            else:
                argument_text = str(argument)

            instruction += f" {argument_text}"

        lines.append(
            f"{index:>3}  {instruction:<24} ; line {source_line}"
        )

    return "\n".join(lines)