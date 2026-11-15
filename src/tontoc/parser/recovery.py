from __future__ import annotations

from typing import Any

TOP_LEVEL_TOKENS: set[str] = {
    "KW_PACKAGE",
    "KW_IMPORT",
    "KW_DATATYPE",
    "KW_ENUM",
    "KW_GENSET",
    "KW_RELATION",
    "KW_DISJOINT",
    "KW_COMPLETE",
    "KW_OVERLAPPING",
    "KW_INCOMPLETE",
    "ST_KIND",
    "ST_COLLECTIVE",
    "ST_QUANTITY",
    "ST_QUALITY",
    "ST_MODE",
    "ST_INTRISIC_MODE",
    "ST_EXTRINSIC_MODE",
    "ST_SUBKIND",
    "ST_PHASE",
    "ST_ROLE",
    "ST_HISTORICAL_ROLE",
    "ST_CATEGORY",
    "ST_MIXIN",
    "ST_PHASE_MIXIN",
    "ST_ROLE_MIXIN",
    "ST_HISTORICAL_ROLE_MIXIN",
    "ST_EVENT",
    "ST_SITUATION",
    "ST_PROCESS",
    "ST_RELATOR",
    "AT",
}


class ParserRecovery:
    def __init__(self, parser: Any, stream: Any) -> None:
        self._parser = parser
        self._stream = stream

    def recover(self, token: Any) -> None:
        if self._stream is None:
            return

        lbrace_count = self._count_open_braces()
        if self._should_skip_resync(token, lbrace_count):
            return

        self._resync_stream(token, lbrace_count)
        token.type = "__DISCARD__"

    def _count_open_braces(self) -> int:
        symstack = getattr(self._parser, "symstack", [])
        return sum(1 for s in symstack if getattr(s, "type", None) == "LBRACE")

    def _should_skip_resync(self, token: Any, lbrace_count: int) -> bool:
        token_type = getattr(token, "type", None)
        if lbrace_count == 1 and token_type == "RBRACE":
            return True

        in_block = lbrace_count > 0
        symstack = getattr(self._parser, "symstack", [])
        keep = (
            2
            if len(symstack) > 1 and getattr(symstack[1], "type", None) == "statements"
            else 1
        )
        if not in_block and len(symstack) > keep:
            prev_line = getattr(symstack[-1], "lineno", token.lineno)
            if token_type in TOP_LEVEL_TOKENS and token.lineno > prev_line:
                return True

        return False

    def _resync_stream(self, token: Any, lbrace_count: int) -> None:
        in_block = lbrace_count > 0
        token_type = getattr(token, "type", None)
        depth = max(0, lbrace_count - 1)
        if token_type == "LBRACE":
            depth += 1
        elif token_type == "RBRACE" and depth > 0:
            depth -= 1

        err_line = token.lineno

        while True:
            tok = self._stream.token()
            if not tok:
                break

            if tok.type == "LBRACE":
                depth += 1
            elif tok.type == "RBRACE":
                if depth > 0:
                    depth -= 1
                    if depth == 0 and not in_block:
                        break
                else:
                    self._stream.push_back(tok)
                    break
            elif depth == 0:
                if in_block:
                    continue
                if tok.type in TOP_LEVEL_TOKENS or tok.lineno > err_line:
                    self._stream.push_back(tok)
                    break
