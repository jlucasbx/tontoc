from dataclasses import dataclass
from typing import cast

from ply import lex

from tontoc.lexer.diagnose import LexerDiagnostic
from tontoc.lexer.rules import LexerRules
from tontoc.lexer.types import Token
from tontoc.reader import SourceFile


class TokenStream:
    def __init__(self, tokens: list[Token]) -> None:
        self._tokens = tokens
        self._idx: int = 0
        self.lineno: int = 1
        self.lexpos: int = 0

    def token(self) -> Token | None:
        if self._idx < len(self._tokens):
            tok = self._tokens[self._idx]
            self._idx += 1
            self.lineno = tok.lineno
            self.lexpos = tok.lexpos
            return tok
        return None

    def push_back(self, tok: Token | None) -> None:
        if tok is not None and self._idx > 0:
            self._idx -= 1


@dataclass
class LexerResult:
    source_file: SourceFile
    tokens: list[Token]
    errors: list[LexerDiagnostic]

    def token_stream(self) -> TokenStream:
        return TokenStream(self.tokens)


class LexerAnalyzer(LexerRules):
    def __init__(self) -> None:
        self._errors: list[LexerDiagnostic] = []
        self._source_file: SourceFile | None = None
        self._lexer = lex.lex(object=self)

    def reset(self) -> None:
        self._errors.clear()
        self._lexer.lineno = 1

    def load_source(self, source: SourceFile) -> None:
        self.reset()
        self._source_file = source
        self._lexer.input(source.source_code)

    def _analyze_file(self, item: SourceFile) -> LexerResult:
        self.load_source(item)
        tokens: list[Token] = []
        while tok := self._lexer.token():
            tok.column = item.find_column(tok.lexpos)
            tokens.append(cast(Token, tok))
        return LexerResult(
            source_file=item,
            tokens=tokens,
            errors=list(self._errors),
        )

    def analyze(self, sources: list[SourceFile]) -> list[LexerResult]:
        self.reset()
        results: list[LexerResult] = []
        for item in sources:
            results.append(self._analyze_file(item))
        return results

    def handle_malformed_identifier(self, t: Token) -> None:
        assert self._source_file is not None
        t.column = self._source_file.find_column(t.lexpos)
        error = LexerDiagnostic(
            lineno=t.lineno,
            column=t.column,
            source_file=self._source_file,
            value=t.value,
        )
        self._errors.append(error)

    def t_error(self, t: Token) -> None:
        assert self._source_file is not None
        col = self._source_file.find_column(t.lexpos)
        char = t.value[0]
        error = LexerDiagnostic(
            lineno=t.lineno,
            column=col,
            source_file=self._source_file,
            value=char,
            message=f"Caractere ilegal '{char}'",
            suggestion=f"Remova o caractere '{char}' ou substitua-o por um caractere válido na especificação.",
        )
        self._errors.append(error)
        t.lexer.skip(1)
