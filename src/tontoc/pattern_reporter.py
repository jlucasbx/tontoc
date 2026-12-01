from __future__ import annotations

from tontoc.colors import Style
from tontoc.diagnose import Diagnose
from tontoc.frontend import CompilationResult
from tontoc.semantics.patterns import PatternFinding, PatternStatus


class PatternReporter:
    def __init__(self, result: CompilationResult, color: bool = True):
        self._result: CompilationResult = result
        self.color: bool = color

    @property
    def errors(self) -> list[Diagnose]:
        return self._result.errors

    @property
    def warnings(self) -> list[Diagnose]:
        return self._result.warnings

    @property
    def patterns(self) -> list[PatternFinding]:
        return self._result.patterns

    def _resolve_color(self, color: bool | None) -> bool:
        return self.color if color is None else color

    def report(self, color: bool | None = None) -> str:
        c = self._resolve_color(color)
        sections = [self.summary_report(color=c)]
        if self.warnings:
            sections.append(self.warnings_report(color=c))
        if self.errors:
            sections.append(self.errors_report(color=c))
        return "\n".join(sections)

    def _diagnostics_report(
        self,
        title: str,
        diagnostics: list[Diagnose],
        title_color: Style,
        color: bool | None = None,
    ) -> str:
        if not diagnostics:
            return ""
        c = self._resolve_color(color)
        lines = [Style.BOLD(f"\n--- {title} ---\n", title_color, enabled=c)]
        for item in diagnostics:
            lines.append(f"{item.format(color=c)}\n")
        return "\n".join(lines)

    def warnings_report(self, color: bool | None = None) -> str:
        return self._diagnostics_report(
            "Lista de Avisos (Coerções e Sobrecarregamentos)",
            self.warnings,
            Style.BRIGHT_YELLOW,
            color=color,
        )

    def errors_report(self, color: bool | None = None) -> str:
        return self._diagnostics_report(
            "Lista de Erros e Sugestões",
            self.errors,
            Style.BRIGHT_RED,
            color=color,
        )

    @staticmethod
    def _format_pattern_group(
        title: str,
        empty_msg: str,
        findings: list[PatternFinding],
        status_color: Style,
        c: bool,
    ) -> list[str]:
        lines = [Style.BOLD(f"\n• {title}:", status_color, enabled=c)]
        if not findings:
            lines.append(Style.DIM(f"  ({empty_msg})", enabled=c))
            return lines

        for p in findings:
            coerced_label = (
                f" {Style.BOLD('[coergido]', Style.BRIGHT_YELLOW, enabled=c)}"
                if p.coerced
                else ""
            )
            overloaded_label = (
                f" {Style.BOLD('[sobrecarregado]', Style.BRIGHT_MAGENTA, enabled=c)}"
                if p.overloaded
                else ""
            )
            elems = ", ".join(p.elements)
            lines.append(
                f"  - {p.pattern} ({Style.BOLD(p.anchor, Style.BLUE, enabled=c)}){coerced_label}{overloaded_label}: [{elems}]"
            )
            for detail in p.coercions:
                lines.append(f"      coerção: {detail}")
            for detail in p.overloadings:
                lines.append(f"      sobrecarregamento: {detail}")
        return lines

    def summary_report(self, color: bool | None = None) -> str:
        c = self._resolve_color(color)
        complete = [p for p in self.patterns if p.status == PatternStatus.COMPLETE]
        incomplete = [p for p in self.patterns if p.status == PatternStatus.INCOMPLETE]
        coercions_count = sum(len(p.coercions) for p in self.patterns)
        overloadings_count = sum(len(p.overloadings) for p in self.patterns)

        lines: list[str] = [
            Style.BOLD(
                "\n--- Análise Semântica de Padrões (ODPs) ---\n",
                Style.BRIGHT_CYAN,
                enabled=c,
            ),
            Style.BOLD(f"{'Categoria':<42} {'Quantidade':<10}", enabled=c),
            Style.DIM("-" * 54, enabled=c),
        ]

        rows = [
            ("Padrões completos identificados", len(complete), Style.BRIGHT_GREEN),
            ("Padrões incompletos identificados", len(incomplete), Style.BRIGHT_YELLOW),
            ("Coerções aplicadas", coercions_count, Style.BRIGHT_YELLOW),
            (
                "Sobrecarregamentos identificados",
                overloadings_count,
                Style.BRIGHT_MAGENTA,
            ),
        ]
        for label, count, count_color in rows:
            lines.append(
                f"{label:<42} {Style.BOLD(f'{count:<10}', count_color, enabled=c)}"
            )

        err_count = len(self.errors)
        err_style = Style.BRIGHT_RED if err_count > 0 else Style.BRIGHT_GREEN
        cat_styled = (
            Style.BOLD(f"{'Erros':<42}", err_style, enabled=c)
            if err_count > 0
            else f"{'Erros':<42}"
        )
        lines.append(
            f"{cat_styled} {Style.BOLD(f'{err_count:<10}', err_style, enabled=c)}"
        )

        lines.extend(
            self._format_pattern_group(
                "Padrões Completos Identificados",
                "nenhum padrão completo identificado",
                complete,
                Style.BRIGHT_GREEN,
                c,
            )
        )
        lines.extend(
            self._format_pattern_group(
                "Padrões Incompletos Identificados (Sobrecarregamento)",
                "nenhum padrão incompleto identificado",
                incomplete,
                Style.BRIGHT_YELLOW,
                c,
            )
        )
        return "\n".join(lines)


__all__ = ["PatternReporter"]
