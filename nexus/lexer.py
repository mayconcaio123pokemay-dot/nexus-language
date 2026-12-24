"""Leitor (lexer) da Nexus: tokens simples, digitáveis no teclado do celular."""
import re
from dataclasses import dataclass
from .errors import err

TOKEN_RE = re.compile(r"""
    (?P<WS>[ \t\r]+)
  | (?P<COMMENT>\#[^\n]*)
  | (?P<STRING>"(?:[^"\\]|\\.)*")
  | (?P<NUMBER>-?\d+(?:\.\d+)?)
  | (?P<IDENT>[A-Za-z_À-ÿ][A-Za-z0-9_À-ÿ]*)
  | (?P<SYM>[{}()=,:?+\-*/])
  | (?P<NEWLINE>\n)
""", re.VERBOSE)


@dataclass
class Token:
    kind: str
    value: str
    line: int
    file: str


def tokenize(source: str, filename: str) -> list[Token]:
    tokens: list[Token] = []
    line = 1
    pos = 0
    for m in TOKEN_RE.finditer(source):
        if m.start() > pos:
            bad = source[pos:m.start()]
            if '"' in bad:
                raise err("E001", f"{filename}, linha {line}",
                          "um texto entre aspas não foi fechado.",
                          "faltou a aspa de fechamento antes do fim da linha.",
                          'feche o texto com aspas, por exemplo: name "Vila do Hub".')
            raise err("E002", f"{filename}, linha {line}",
                      f"o símbolo {bad.strip()!r} não faz parte da Nexus.",
                      "provavelmente foi digitado um símbolo de outra linguagem.",
                      "use apenas letras, números, aspas e os símbolos { } ( ) = , : ? + - * /.")
        pos = m.end()
        kind = m.lastgroup
        text = m.group()
        if kind == "NEWLINE":
            tokens.append(Token("NEWLINE", "\n", line, filename))
            line += 1
        elif kind in ("WS", "COMMENT"):
            continue
        elif kind == "STRING":
            tokens.append(Token("STRING", text[1:-1].replace('\\"', '"'), line, filename))
        elif kind == "NUMBER":
            tokens.append(Token("NUMBER", text, line, filename))
        elif kind == "IDENT":
            tokens.append(Token("IDENT", text, line, filename))
        else:
            tokens.append(Token(text, text, line, filename))
    if pos < len(source):
        bad = source[pos:]
        if '"' in bad:
            raise err("E001", f"{filename}, linha {line}",
                      "um texto entre aspas não foi fechado.",
                      "faltou a aspa de fechamento antes do fim do arquivo.",
                      'feche o texto com aspas, por exemplo: name "Vila do Hub".')
        raise err("E002", f"{filename}, linha {line}",
                  f"o símbolo {bad.strip()!r} não faz parte da Nexus.",
                  "provavelmente foi digitado um símbolo de outra linguagem.",
                  "use apenas letras, números, aspas e os símbolos { } ( ) = , : ? + - * /.")
    tokens.append(Token("EOF", "", line, filename))
    return tokens
