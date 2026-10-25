from dataclasses import dataclass

from ply import yacc

from tontoc.diagnose import Diagnose
from tontoc.lexer import LexerResult
from tontoc.parser.ast import ASTNode, TokenLike
from tontoc.parser.diagnose import ParserDiagnostic
from tontoc.parser.kinds import ParserErrorKind
from tontoc.parser.rules import ParserRules
from tontoc.reader import SourceFile


@dataclass
class ParserResult:
    source_file: SourceFile
    nodes: list[ASTNode]
    errors: list[Diagnose]


class ParserAnalyzer(ParserRules):
    def __init__(self) -> None:
        self._errors: list[Diagnose] = []
        self._source_file: SourceFile | None = None
        self._parsed_nodes: list[ASTNode] = []
        self._parser = yacc.yacc(
            module=self,
            write_tables=False,
            debug=False,
            errorlog=yacc.NullLogger(),
        )
        self._configure_error_actions()

    def _configure_error_actions(self) -> None:
        incomplete_prods = {
            "empty",
            "opt_specializes",
            "class_name_list",
            "class_name",
        }
        for act in self._parser.action.values():
            kw_rule = act.get("KW_PACKAGE", 0)
            if (
                kw_rule < 0
                and self._parser.productions[-kw_rule].name
                in {"statement", "statements"}
            ):
                for tok_name in self.tokens:
                    act[tok_name] = kw_rule
            err = act.get("error", 0)
            if err < 0:
                prod = self._parser.productions[-err]
                if (
                    prod.name in incomplete_prods
                    or (prod.name == "opt_class_body" and prod.prod == ("empty",))
                    or any(v > 0 for v in act.values())
                ):
                    del act["error"]

    def _load_source(self, item: LexerResult) -> None:
        self._source_file = item.source_file
        self._parsed_nodes.clear()
        self._errors.clear()

    def _parse_file(self, item: LexerResult) -> ParserResult:
        self._load_source(item)
        self._current_stream = item.token_stream()

        result = self._parser.parse(
            lexer=self._current_stream,
            tracking=True,
        )

        if result is not None and isinstance(result, list):
            file_nodes = result
        else:
            file_nodes = list(self._parsed_nodes)

        return ParserResult(
            source_file=item.source_file,
            nodes=file_nodes,
            errors=list(self._errors),
        )

    def parse(self, sources: list[LexerResult]) -> list[ParserResult]:
        results: list[ParserResult] = []
        for item in sources:
            results.append(self._parse_file(item))
        return results

    def _extract_token_value(self, t: TokenLike) -> str:
        if isinstance(t.value, (tuple, list, dict)) or hasattr(t.value, "__dict__"):
            return self._source_file.extract_word(t.lexpos) if self._source_file else ""
        return str(t.value)

    def handle_error(
        self,
        t: TokenLike | None,
        kind: ParserErrorKind | None = None,
        message: str | None = None,
        suggestion: str | None = None,
        genset_name: str | None = None,
        is_block: bool = False,
    ) -> None:
        assert self._source_file is not None
        if t is not None:
            lineno = t.lineno
            col = self._source_file.find_column(t.lexpos)
            val = self._extract_token_value(t)
        else:
            lineno, col = self._source_file.eof_position
            val = ""

        self._errors.append(
            ParserDiagnostic(
                lineno=lineno,
                column=col,
                source_file=self._source_file,
                value=val,
                kind=kind,
                message=message,
                suggestion=suggestion,
                genset_name=genset_name,
                is_block=is_block,
            )
        )
