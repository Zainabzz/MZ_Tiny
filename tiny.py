"""
MZ Tiny: run all five compiler stages.

Examples:
    python tiny.py tests/sample.tiny
    python tiny.py tests/sample.tiny --tokens
    python tiny.py tests/sample.tiny --tree
    python tiny.py tests/sample.tiny --code
    python tiny.py tests/sample.tiny --tokens --tree --code
"""

import argparse
import sys
from pathlib import Path

from scanner import scan, TinyError
from parser import parse
from ast_nodes import format_ast
from semantic import check
from codegen import generate, format_bytecode
from vm import run


def main():
    argument_parser = argparse.ArgumentParser(
        description="Compile and run an MZ Tiny source file."
    )
    argument_parser.add_argument(
        "filename",
        help="Path to the Tiny source file."
    )
    argument_parser.add_argument(
        "--tokens",
        action="store_true",
        help="Print scanner tokens."
    )
    argument_parser.add_argument(
        "--tree", "--ast",
        dest="tree",
        action="store_true",
        help="Print the abstract syntax tree."
    )
    argument_parser.add_argument(
        "--code",
        action="store_true",
        help="Print numbered bytecode."
    )
    args = argument_parser.parse_args()

    try:
        source = Path(args.filename).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        print(
            f"File error: cannot read '{args.filename}': {error}",
            file=sys.stderr
        )
        return 1

    try:
        # Stage 1: source text to tokens.
        tokens, lexical_errors = scan(source)

        if args.tokens:
            print("-- tokens --")
            for token in tokens:
                print(token)

        if lexical_errors:
            for error in lexical_errors:
                print(error, file=sys.stderr)
            return 1

        # Stage 2: tokens to an abstract syntax tree.
        program = parse(tokens)

        if args.tree:
            print("-- AST --")
            print(format_ast(program))

        # Stage 3: check scopes and types, then assign storage slots.
        variable_count = check(program)

        # Stage 4: checked AST to bytecode.
        code = generate(program)

        if args.code:
            print("-- bytecode --")
            print(format_bytecode(code))

        # Stage 5: execute the bytecode.
        if args.tokens or args.tree or args.code:
            print("-- output --")

        run(code, variable_count)

    except TinyError as error:
        print(error, file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())