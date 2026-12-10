"""
Stage 5: virtual machine for MZ Tiny.

Execute bytecode instructions in the format:
    (opcode, argument, source_line)

Integer division truncates toward zero.
Boolean values print as true or false.
"""

from scanner import TinyError


class TinyRuntimeError(TinyError):
    """An error encountered while executing bytecode."""


def fail(line, message):
    raise TinyRuntimeError(
        f"Runtime error at line {line}: {message}"
    )


def binary_operation(operator, left, right, line):
    """Evaluate an arithmetic or comparison operation."""
    if operator == "+":
        return left + right
    if operator == "-":
        return left - right
    if operator == "*":
        return left * right
    if operator == "/":
        if right == 0:
            fail(line, "division by zero")

        # Use integer arithmetic to avoid floating-point rounding.
        quotient = abs(left) // abs(right)
        if (left < 0) != (right < 0):
            quotient = -quotient
        return quotient

    if operator == "<":
        return left < right
    if operator == ">":
        return left > right
    if operator == "<=":
        return left <= right
    if operator == ">=":
        return left >= right
    if operator == "==":
        return left == right
    if operator == "!=":
        return left != right

    fail(line, f"unknown binary operator '{operator}'")


def run(code, variable_count):
    """Execute checked bytecode and print the program's output."""
    stack = []
    variables = [None] * variable_count
    instruction_pointer = 0

    while instruction_pointer < len(code):
        opcode, argument, line = code[instruction_pointer]
        instruction_pointer += 1

        if opcode == "PUSH":
            stack.append(argument)

        elif opcode == "LOAD":
            value = variables[argument]
            if value is None:
                fail(line, "variable has not been initialized")
            stack.append(value)

        elif opcode == "STORE":
            variables[argument] = stack.pop()

        elif opcode == "BINARY":
            right = stack.pop()
            left = stack.pop()
            result = binary_operation(argument, left, right, line)
            stack.append(result)

        elif opcode == "UNARY":
            operand = stack.pop()

            if argument == "-":
                stack.append(-operand)
            elif argument == "!":
                stack.append(not operand)
            else:
                fail(line, f"unknown unary operator '{argument}'")

        elif opcode == "JUMP":
            instruction_pointer = argument

        elif opcode == "JUMP_IF_FALSE":
            condition = stack.pop()
            if not condition:
                instruction_pointer = argument

        elif opcode == "PRINT":
            value = stack.pop()
            if isinstance(value, bool):
                print(str(value).lower())
            else:
                print(value)

        elif opcode == "HALT":
            return

        else:
            fail(line, f"unknown instruction '{opcode}'")