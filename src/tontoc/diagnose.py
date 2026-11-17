from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from tontoc.colors import Style
from tontoc.reader import SourceFile


class Diagnose(ABC):
    label: str = "error:"
    accent_color: Style = Style.BRIGHT_RED

    def __init__(
        self,
        lineno: int,
        column: int,
        source_file: SourceFile,
        value: str = "",
        message: str | None = None,
        suggestion: str | None = None,
        **extra: Any,
    ):
        self.lineno = lineno
        self.column = column
        self.source_file = source_file
        self.value = value
        self.suggestion = suggestion
        self.source_line: str | None = source_file.get_line(lineno)
        for k, v in extra.items():
            setattr(self, k, v)
        if message is not None:
            self.message: str = message
        else:
            self.message = ""
            self._diagnose()

    @abstractmethod
    def _diagnose(self) -> None:
        pass

    def format(self, color: bool = False) -> str:
        error_prefix = Style.BOLD(self.label, self.accent_color, enabled=color)
        message_text = Style.BOLD(self.message, enabled=color)
        arrow = Style.BOLD("-->", Style.CYAN, enabled=color)
        gutter_bar = Style.BOLD("|", Style.CYAN, enabled=color)

        location = f"{self.source_file.file_path}: Linha {self.lineno}, Coluna {self.column}"
        lines = [
            f"{error_prefix} {message_text}",
            f"  {arrow} {location}",
        ]
        gutter_width = max(len(str(self.lineno)), 1)
        empty_gutter = " " * gutter_width
        lines.append(f" {empty_gutter} {gutter_bar}")
        if self.source_line is not None:
            line_no_str = Style.BOLD(
                f"{self.lineno:>{gutter_width}}", Style.CYAN, enabled=color
            )
            lines.append(f" {line_no_str} {gutter_bar} {self.source_line}")
        caret_padding = " " * max(self.column - 1, 0)
        carets = Style.BOLD(
            "^" * max(len(self.value), 1), self.accent_color, enabled=color
        )
        lines.append(f" {empty_gutter} {gutter_bar} {caret_padding}{carets}")
        if self.suggestion:
            suggestion_prefix = Style.BOLD("= Sugestão:", Style.GREEN, enabled=color)
            lines.append(f" {empty_gutter} {suggestion_prefix} {self.suggestion}")
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.format()
