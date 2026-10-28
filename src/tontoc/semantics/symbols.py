from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from tontoc.reader import SourceFile


class SymbolCategory(StrEnum):
    PACKAGE = "package"
    CLASS = "class"
    DATATYPE = "datatype"
    ENUM = "enum"


class ReferenceContext(StrEnum):
    CLASS = "class"
    TYPE = "type"

    def allows(self, category: SymbolCategory) -> bool:
        match self:
            case ReferenceContext.CLASS:
                return category in (SymbolCategory.CLASS, SymbolCategory.ENUM)
            case ReferenceContext.TYPE:
                return category in (
                    SymbolCategory.CLASS,
                    SymbolCategory.ENUM,
                    SymbolCategory.DATATYPE,
                )


@dataclass
class Symbol:
    name: str
    category: SymbolCategory


@dataclass
class SymbolReference:
    name: str
    lineno: int
    column: int
    source_file: SourceFile
    context: ReferenceContext
    package: str | None = None


@dataclass(eq=False)
class PackageScope:
    name: str | None = None
    symbols: dict[str, Symbol] = field(default_factory=dict)
    imports: set[PackageScope] = field(default_factory=set)
    is_defined: bool = False

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, PackageScope):
            return NotImplemented
        return self.name == other.name

    def __hash__(self) -> int:
        return hash(self.name)

    def add_symbol(self, symbol: Symbol) -> None:
        self.symbols[symbol.name] = symbol

    def add_import(self, scope: PackageScope) -> None:
        self.imports.add(scope)

    def has_import(self, package_name: str) -> bool:
        return any(scope.name == package_name for scope in self.imports)

    def has_undefined_imports(self) -> bool:
        return any(not imp.is_defined for imp in self.imports)

    def has_symbol(self, name: str) -> bool:
        return name in self.symbols

    def get_symbol(self, name: str) -> Symbol | None:
        return self.symbols.get(name)

    def lookup_imported(self, name: str) -> Symbol | None:
        for scope in self.imports:
            sym = scope.get_symbol(name)
            if sym is not None:
                return sym
        return None

    def lookup(self, name: str) -> Symbol | None:
        return self.get_symbol(name) or self.lookup_imported(name)


class SymbolTable:
    def __init__(self) -> None:
        self.packages: dict[str | None, PackageScope] = {}
        self.references: list[SymbolReference] = []

    def _get_or_create_scope(self, package: str | None) -> PackageScope:
        if package not in self.packages:
            self.packages[package] = PackageScope(name=package)
        return self.packages[package]

    def clear(self) -> None:
        self.packages.clear()
        self.references.clear()

    def is_package_defined(self, name: str) -> bool:
        scope = self.packages.get(name)
        return scope is not None and scope.is_defined

    def add_symbol(
        self,
        name: str,
        category: SymbolCategory,
        package: str | None = None,
    ) -> None:
        if category == SymbolCategory.PACKAGE:
            scope = self._get_or_create_scope(name)
            scope.is_defined = True
            return

        sym = Symbol(
            name=name,
            category=category,
        )
        scope = self._get_or_create_scope(package)
        scope.add_symbol(sym)

    def add_import(self, package: str | None, imported: str) -> None:
        pkg_scope = self._get_or_create_scope(package)
        imp_scope = self._get_or_create_scope(imported)
        pkg_scope.add_import(imp_scope)

    def has_import(self, package: str | None, imported: str) -> bool:
        scope = self.packages.get(package)
        return scope is not None and scope.has_import(imported)

    def add_reference(
        self,
        name: str,
        lineno: int,
        column: int,
        source_file: SourceFile,
        context: ReferenceContext,
        package: str | None = None,
    ) -> None:
        self.references.append(
            SymbolReference(
                name=name,
                lineno=lineno,
                column=column,
                source_file=source_file,
                context=context,
                package=package,
            )
        )

    def is_defined(self, name: str, package: str | None = None) -> bool:
        scope = self.packages.get(package)
        return scope is not None and scope.has_symbol(name)

    def lookup(
        self,
        name: str,
        package: str | None = None,
    ) -> Symbol | None:
        scope = self.packages.get(package)
        if scope is not None:
            return scope.lookup(name)
        return None


__all__ = [
    "PackageScope",
    "ReferenceContext",
    "Symbol",
    "SymbolCategory",
    "SymbolReference",
    "SymbolTable",
]
