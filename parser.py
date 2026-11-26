"""
Stage 2: top-down recursive descent parser

What it does: take the token list from the scanner and build an AST.
If the tokens don't follow the grammar, report a syntax error with a line
number.

The grammar from our proposal:

    program   -> stmt* EOF
    stmt      -> decl | assign | printStmt | block | ifStmt | whileStmt
    decl      -> type ID ";"
    type      -> "int" | "bool"
    assign    -> ID "=" expr ";"
    printStmt -> "print" expr ";"
    block     -> "{" stmt* "}"
    ifStmt    -> "if" "(" expr ")" block ("else" block)?
    whileStmt -> "while" "(" expr ")" block

    expr      -> orExpr
    orExpr    -> andExpr ( "||" andExpr )*
    andExpr   -> equality ( "&&" equality )*
    equality  -> compare ( ("==" | "!=") compare )*
    compare   -> sumExpr ( ("<" | ">" | "<=" | ">=") sumExpr )?
    sumExpr   -> term ( ("+" | "-") term )*
    term      -> unary ( ("*" | "/") unary )*
    unary     -> ("!" | "-") unary | primary
    primary   -> INTLIT | "true" | "false" | ID | "(" expr ")"


The grammar has no left recursion (we use loops "( ... )*" instead), which
is what our parser needs.
"""

from scanner import TinyError
from ast_nodes import (
    Program, Decl, Assign, Print, Block, If, While,
    BinOp, UnaryOp, IntLit, BoolLit, Var,
)


class ParseError(TinyError):
    """At the first syntax error."""


def describe(token):
    """readable name for a token, used inside error messages."""
    return "end of file" if token.type == "EOF" else f"'{token.value}'"


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens   # list of Token from scanner.scan()
        self.pos = 0           # index of the token

    # ------------------------------------------------------------------
    # Small helper methods

    def peek(self):
        return self.tokens[self.pos]

    def check(self, *types):
        """checking type of token"""
        return self.peek().type in types

    def advance(self):
        """take the current token and return it"""
        token = self.tokens[self.pos]
        if token.type != "EOF":
            self.pos += 1
        return token

    def match(self, *types):
        """If the current token is one of the types, consume and return it.
        Otherwise return None and dotn consume."""
        if self.check(*types):
            return self.advance()
        return None

    def error(self, message, line=None):
        """Stop parsing with a syntax error."""
        if line is None:
            line = self.peek().line
        raise ParseError([f"Syntax error at line {line}: {message}"])

    def expect(self, token_type, description):
        """The current token must be 'token_type'. consume it or fail."""
        if self.check(token_type):
            return self.advance()
        line = self.peek().line
        # missing ';' Blame the line where the statement ended.
        if token_type == "SEMI" and self.pos > 0:
            line = self.tokens[self.pos - 1].line
        self.error(
            f"expected {description} but found {describe(self.peek())}", line
        )

    # ------------------------------------------------------------------
    # Statements

    def parse_program(self):
        """Returns a Program node."""
        statements = []
        while not self.check("EOF"):
            statements.append(self.parse_statement())
        return Program(statements, line=1)

    def parse_statement(self):

        if self.check("INT", "BOOL"):
            return self.parse_decl()
        if self.check("ID"):
            return self.parse_assign()
        if self.check("PRINT"):
            return self.parse_print()
        if self.check("LBRACE"):
            return self.parse_block()
        if self.check("IF"):
            return self.parse_if()
        if self.check("WHILE"):
            return self.parse_while()
        self.error(f"expected a statement but found {describe(self.peek())}")

    def parse_decl(self):
        """decl -> type ID ";" """
        type_token = self.advance()                       # "int" or "bool"
        name = self.expect("ID", "a variable name")
        self.expect("SEMI", "';'")
        return Decl(type_token.value, name.value, line=type_token.line)

    def parse_assign(self):
        """assign -> ID "=" expr ";" """
        name = self.advance()                             # the ID
        self.expect("ASSIGN", "'='")
        value = self.parse_expr()
        self.expect("SEMI", "';'")
        return Assign(name.value, value, line=name.line)

    def parse_print(self):
        """printStmt -> "print" expr ";" """
        keyword = self.advance()
        value = self.parse_expr()
        self.expect("SEMI", "';'")
        return Print(value, line=keyword.line)

    def parse_block(self):
        """block -> "{" stmt* "}" """
        lbrace = self.expect("LBRACE", "'{'")
        statements = []
        # read statements until the closing brace.
        # We also stop at EOF so that a missing '}' gives an error instead of looping forever.
        while not self.check("RBRACE", "EOF"):
            statements.append(self.parse_statement())
        self.expect("RBRACE", "'}'")
        return Block(statements, line=lbrace.line)

    def parse_if(self):
        """ifStmt -> "if" "(" expr ")" block ("else" block)? """
        keyword = self.advance()
        self.expect("LPAREN", "'(' after 'if'")
        condition = self.parse_expr()
        self.expect("RPAREN", "')' after the condition")
        then_block = self.parse_block()
        else_block = None
        if self.match("ELSE"):
            else_block = self.parse_block()
        return If(condition, then_block, else_block, line=keyword.line)

    def parse_while(self):
        """whileStmt -> "while" "(" expr ")" block"""
        keyword = self.advance()
        self.expect("LPAREN", "'(' after 'while'")
        condition = self.parse_expr()
        self.expect("RPAREN", "')' after the condition")
        body = self.parse_block()
        return While(condition, body, line=keyword.line)

    # ------------------------------------------------------------------
    # Expressions: one method per precedence level, loosest to tightest.

    def parse_expr(self):
        """expr -> orExpr"""
        return self.parse_or()

    def parse_or(self):
        """orExpr -> andExpr ( "||" andExpr )*"""
        left = self.parse_and()
        while self.check("OR"):
            op = self.advance()
            right = self.parse_and()
            left = BinOp(op.value, left, right, line=op.line)
        return left

    def parse_and(self):
        """andExpr -> equality ( "&&" equality )*"""
        left = self.parse_equality()
        while self.check("AND"):
            op = self.advance()
            right = self.parse_equality()
            left = BinOp(op.value, left, right, line=op.line)
        return left

    def parse_equality(self):
        """equality -> compare ( ("==" | "!=") compare )*"""
        left = self.parse_compare()
        while self.check("EQ", "NEQ"):
            op = self.advance()
            right = self.parse_compare()
            left = BinOp(op.value, left, right, line=op.line)
        return left

    def parse_compare(self):
        """compare -> sumExpr ( ("<" | ">" | "<=" | ">=") sumExpr )?"""
        left = self.parse_sum()
        if self.check("LT", "GT", "LE", "GE"):
            op = self.advance()
            right = self.parse_sum()
            left = BinOp(op.value, left, right, line=op.line)
        return left

    def parse_sum(self):
        """sumExpr -> term ( ("+" | "-") term )*"""
        left = self.parse_term()
        while self.check("PLUS", "MINUS"):
            op = self.advance()
            right = self.parse_term()
            left = BinOp(op.value, left, right, line=op.line)
        return left

    def parse_term(self):
        """term -> unary ( ("*" | "/") unary )*"""
        left = self.parse_unary()
        while self.check("STAR", "SLASH"):
            op = self.advance()
            right = self.parse_unary()
            left = BinOp(op.value, left, right, line=op.line)
        return left

    def parse_unary(self):
        """unary -> ("!" | "-") unary | primary
        Calls itself, so "!!p" and "- -3" is fine."""
        if self.check("NOT", "MINUS"):
            op = self.advance()
            operand = self.parse_unary()
            return UnaryOp(op.value, operand, line=op.line)
        return self.parse_primary()

    def parse_primary(self):
        """primary -> INTLIT | "true" | "false" | ID | "(" expr ")" """
        token = self.peek()
        if self.match("INTLIT"):
            return IntLit(int(token.value), line=token.line)
        if self.match("TRUE"):
            return BoolLit(True, line=token.line)
        if self.match("FALSE"):
            return BoolLit(False, line=token.line)
        if self.match("ID"):
            return Var(token.value, line=token.line)
        if self.match("LPAREN"):
            # Parentheses control grouping while parsing.
            inner = self.parse_expr()
            self.expect("RPAREN", "')'")
            return inner
        self.error(f"expected an expression but found {describe(token)}")


def parse(tokens):
    """Parse a token list from scanner.tokenize and return the AST"""
    return Parser(tokens).parse_program()
