import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path


@dataclass
class SourceFile:
    file_path: str
    source_code: str

    @cached_property
    def lines(self) -> list[str]:
        return self.source_code.splitlines()

    def get_line(self, lineno: int) -> str | None:
        if 1 <= lineno <= len(self.lines):
            return self.lines[lineno - 1]
        return None

    def find_line_start(self, pos: int) -> int:
        last_cr = self.source_code.rfind("\n", 0, pos)
        return 0 if last_cr < 0 else last_cr + 1

    def find_line_indent(self, pos: int) -> int:
        line_start = self.find_line_start(pos)
        segment = self.source_code[line_start:pos]
        return len(segment) - len(segment.lstrip())

    def find_column(self, pos: int) -> int:
        return pos - self.find_line_start(pos) + 1

    @property
    def eof_position(self) -> tuple[int, int]:
        if not self.lines:
            return (1, 1)
        return (len(self.lines), len(self.lines[-1]) + 1)

    def extract_word(self, pos: int) -> str:
        match = re.match(r"\S+", self.source_code[pos:])
        return match.group(0) if match else ""

    @property
    def is_blank(self) -> bool:
        return not self.source_code.strip()


def read_file(file_path: str) -> SourceFile:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo '{file_path}' não encontrado.")
    if path.is_dir():
        raise IsADirectoryError(f"'{file_path}' é um diretório.")
    return SourceFile(file_path=str(path), source_code=path.read_text(encoding="utf-8"))


def read_directory(dir_path: str) -> list[SourceFile]:
    path = Path(dir_path)
    if not path.exists():
        raise FileNotFoundError(f"Diretório '{dir_path}' não encontrado.")
    if not path.is_dir():
        raise NotADirectoryError(f"'{dir_path}' não é um diretório.")
    return [
        SourceFile(file_path=str(p), source_code=p.read_text(encoding="utf-8"))
        for p in sorted(path.rglob("*.tonto"))
    ]


def read_source(target_path: str) -> list[SourceFile]:
    path = Path(target_path)
    if not path.exists():
        raise FileNotFoundError(f"Caminho '{target_path}' não encontrado.")
    if path.is_dir():
        sources = read_directory(target_path)
        if not sources:
            raise FileNotFoundError(f"Nenhum arquivo .tonto encontrado em '{target_path}'.")
        return sources
    return [read_file(target_path)]
