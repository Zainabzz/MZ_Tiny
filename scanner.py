"""
Stage 1: the scanner, lexical analyzer, for MZ Tiny.

What it does: turn the text (one long string) into a list of tokens, each with
a type, the text it came from, and a line number. Characters that match no
pattern are labeled as lexical errors.

How: every token type has one reg expression (TOKEN_SPEC). We
join them into a big regex with named groups, joined by "|".
"""

import re
from dataclasses import dataclass

class TinyError(Exception):
    """Base error shared by the compiler stages."""


    def __init__(self, messages):
        if isinstance(messages, str):
            messages = [messages]

        self.messages = messages
        super().__init__("\n".join(messages))

# these are the words that look like identifiers but have a special meaning.
KEYWORDS = {"int", "bool", "true", "false", "if", "else", "while", "print"}

# token name, regular expression. Order matters here
#     we made it so that two-character operators (==, !=, <=, >=, &&, ||) come
#     before one-character (=, !, <, >).
#     otherwise "<=" would be scanned as "<" "=".
#     Mismatch is last: it matches any single leftover character, which means
#     "this character is not part of the language".
TOKEN_SPEC = [
    ("COMMENT",  r"//[^\n]*"),          # // to end of line
    ("NEWLINE",  r"\n"),                # counted for line numbers
    ("SKIP",     r"[ \t\r]+"),          # spaces and tabs
    ("INTLIT",   r"[0-9]+"),            # 10
    ("ID",       r"[A-Za-z_][A-Za-z0-9_]*"),   # square or a keyword
    ("EQ",       r"=="),
    ("NEQ",      r"!="),
    ("LE",       r"<="),
    ("GE",       r">="),
    ("AND",      r"&&"),
    ("OR",       r"\|\|"),              # | must be escaped in a regex
    ("LT",       r"<"),
    ("GT",       r">"),
    ("NOT",      r"!"),
    ("ASSIGN",   r"="),
    ("PLUS",     r"\+"),
    ("MINUS",    r"-"),
    ("STAR",     r"\*"),
    ("SLASH",    r"/"),
    ("LPAREN",   r"\("),
    ("RPAREN",   r"\)"),
    ("LBRACE",   r"\{"),
    ("RBRACE",   r"\}"),
    ("SEMI",     r";"),
    ("MISMATCH", r"."),                 # anything else = lexical error
]

# builds the single combined regex
MASTER_REGEX = re.compile(
    "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC)
)


@dataclass
class Token:
    type: str    # like "INTLIT", "ID", "PLUS", "WHILE", "EOF"
    value: str   # the exact text from the source, such as "42" or "<="
    line: int    # line number where it appears (starts at 1)

    def __repr__(self):
        return f"{self.type}({self.value}) @ line {self.line}"


def scan(source):
    """ Scan the whole source string.

        Returns (tokens, errors):
          tokens: ist of token, always ending with an EOF token
          errors: list of lexical error messages

    """
    tokens = []
    errors = []
    line = 1

    for match in MASTER_REGEX.finditer(source):
        kind = match.lastgroup      # which named group matched
        text = match.group()

        if kind == "NEWLINE":
            line += 1               # new line: count it
        elif kind in ("SKIP", "COMMENT"):
            continue                # whitespace and comments get no token
        elif kind == "MISMATCH":
            errors.append(
                f"Lexical error at line {line}: unexpected character '{text}'"
            )
        elif kind == "ID" and text in KEYWORDS:
            # A keyword gets its own token type: "while" > WHILE, "int" > INT
            tokens.append(Token(text.upper(), text, line))
        else:
            tokens.append(Token(kind, text, line))

    tokens.append(Token("EOF", "", line))   # tells the parser that no more input
    return tokens, errors
