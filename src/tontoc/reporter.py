from __future__ import annotations

from dataclasses import dataclass, field

from tontoc.colors import Style
from tontoc.diagnose import Diagnose
from tontoc.frontend import CompilationResult
from tontoc.parser.ast import (
    ASTNode,
    ClassDecl,
    DatatypeDecl,
    EnumDecl,
    GensetDecl,
    Identifier,
    InstanceDecl,
    PackageDecl,
    RelationDecl,
)


@dataclass
class InternalRelationSummary:
    class_name: str
    relation: str


@dataclass
class ModelSummary:
    classes_by_package: dict[str | None, list[ClassDecl]] = field(default_factory=dict)
    datatypes: list[DatatypeDecl] = field(default_factory=list)
    enums: list[EnumDecl] = field(default_factory=list)
    gensets: list[GensetDecl] = field(default_factory=list)
    internal_relations: list[InternalRelationSummary] = field(default_factory=list)
    external_relations: list[str] = field(default_factory=list)
    instances: list[InstanceDecl] = field(default_factory=list)

    @classmethod
    def collect(
        cls, ast: list[ASTNode] | list[list[ASTNode]] | None
    ) -> ModelSummary:
        model = cls()
        if not ast:
            return model

        files: list[list[ASTNode]] = []
        if any(isinstance(x, list) for x in ast):
            for x in ast:
                if isinstance(x, list):
                    files.append(x)
                elif isinstance(x, ASTNode):
                    files.append([x])
        else:
            current_group: list[ASTNode] = []
            last_file = object()
            for item in ast:
                if item is None:
                    continue
                item_file = getattr(item, "source_file", None) or getattr(
                    getattr(item, "loc", None), "source_file", None
                )
                if item_file is not None:
                    if last_file is not object() and item_file != last_file:
                        files.append(current_group)
                        current_group = []
                    last_file = item_file
                if isinstance(item, ASTNode):
                    current_group.append(item)
            if current_group:
                files.append(current_group)

        for file_nodes in files:
            current_pkg: str | None = None
            for item in filter(None, file_nodes):
                match item:
                    case PackageDecl(name=pkg):
                        current_pkg = pkg
                        model.classes_by_package.setdefault(current_pkg, [])

                    case ClassDecl(name=name, internal_relations=rels):
                        model.classes_by_package.setdefault(current_pkg, []).append(item)
                        for rel in rels:
                            model.internal_relations.append(
                                InternalRelationSummary(class_name=name, relation=rel.text)
                            )

                    case DatatypeDecl():
                        model.datatypes.append(item)

                    case EnumDecl(name=name, instances=instances):
                        model.enums.append(item)
                        for inst in instances:
                            model.instances.append(
                                InstanceDecl(name=Identifier(inst), class_name=name)
                            )

                    case GensetDecl():
                        model.gensets.append(item)

                    case RelationDecl(text=text):
                        model.external_relations.append(text)

        return model


class Reporter:
    def __init__(self, result: CompilationResult, color: bool = True):
        self._result: CompilationResult = result
        self.color: bool = color

    @property
    def result(self) -> list[ASTNode]:
        return self._result.result

    @property
    def errors(self) -> list[Diagnose]:
        return self._result.errors

    def _resolve_color(self, color: bool | None) -> bool:
        return self.color if color is None else color

    def report(self, color: bool | None = None) -> str:
        c = self._resolve_color(color)
        sections = [self.summary_report(color=c)]
        if self.errors:
            sections.append(self.errors_report(color=c))
        return "\n".join(sections)

    @staticmethod
    def format_error(err: Diagnose, color: bool = True) -> str:
        return err.format(color=color)

    def errors_report(self, color: bool | None = None) -> str:
        if not self.errors:
            return ""
        c = self._resolve_color(color)
        lines = [
            Style.BOLD(
                "\n--- Lista de Erros e Sugestões ---\n", Style.BRIGHT_RED, enabled=c
            )
        ]
        for err in self.errors:
            lines.append(f"{self.format_error(err, color=c)}\n")
        return "\n".join(lines)

    @staticmethod
    def _section(
        title: str, empty_msg: str, items: list[str], color: bool
    ) -> list[str]:
        lines = [Style.BOLD(f"\n• {title}:", Style.CYAN, enabled=color)]
        if not items:
            lines.append(Style.DIM(f"  ({empty_msg})", enabled=color))
        else:
            lines.extend(items)
        return lines

    def summary_report(self, color: bool | None = None) -> str:
        c = self._resolve_color(color)
        model = ModelSummary.collect(self.result)
        all_classes = [
            cls for classes in model.classes_by_package.values() for cls in classes
        ]
        packages_count = sum(1 for p in model.classes_by_package if p is not None)

        lines: list[str] = [
            Style.BOLD(
                "\n--- Tabela de Síntese Sintática ---\n", Style.BRIGHT_CYAN, enabled=c
            ),
            Style.BOLD(f"{'Categoria':<42} {'Quantidade':<10}", enabled=c),
            Style.DIM("-" * 54, enabled=c),
        ]

        table_rows = [
            ("Pacotes declarados", packages_count),
            ("Classes declaradas", len(all_classes)),
            ("Classes enumeradas (enum)", len(model.enums)),
            ("Declarações de tipos (datatype)", len(model.datatypes)),
            ("Generalizações (genset)", len(model.gensets)),
            ("Relações internas (em classes)", len(model.internal_relations)),
            ("Relações externas", len(model.external_relations)),
            ("Instâncias identificadas", len(model.instances)),
        ]
        for label, count in table_rows:
            lines.append(
                f"{label:<42} {Style.BOLD(f'{count:<10}', Style.BRIGHT_YELLOW, enabled=c)}"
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

        lines.append(
            Style.BOLD(
                "\n--- Detalhamento dos Construtos (Quantos e Quais) ---\n",
                Style.BRIGHT_CYAN,
                enabled=c,
            )
        )

        lines.extend(self._format_packages_and_classes(model.classes_by_package, c))
        lines.extend(self._format_datatypes(model.datatypes, c))
        lines.extend(self._format_internal_relations(model.internal_relations, c))
        lines.extend(self._format_external_relations(model.external_relations, c))
        lines.extend(self._format_gensets(model.gensets, c))
        lines.extend(self._format_enums(model.enums, c))

        return "\n".join(lines)

    def _format_packages_and_classes(
        self, classes_by_package: dict[str | None, list[ClassDecl]], c: bool
    ) -> list[str]:
        lines: list[str] = [Style.BOLD("• Pacotes e Classes:", Style.CYAN, enabled=c)]
        if not classes_by_package:
            lines.append(Style.DIM("  (nenhum pacote ou classe encontrada)", enabled=c))
            return lines

        for pkg, pkg_classes in classes_by_package.items():
            if pkg is None:
                continue
            header = Style.BOLD(f"  [Pacote] {pkg}", Style.BRIGHT_MAGENTA, enabled=c)
            lines.append(f"{header} ({len(pkg_classes)} classe(s)):")
            if pkg_classes:
                lines.extend(
                    f"    - {cls.name} [{cls.stereotype}]" for cls in pkg_classes
                )
            else:
                lines.append(Style.DIM("    (sem classes declaradas)", enabled=c))

        orphan = classes_by_package.get(None, [])
        if orphan:
            header = Style.BOLD(
                "  [Escopo Global / Sem Pacote]", Style.BRIGHT_MAGENTA, enabled=c
            )
            lines.append(f"{header} ({len(orphan)} classe(s)):")
            lines.extend(f"    - {cls.name} [{cls.stereotype}]" for cls in orphan)

        return lines

    def _format_datatypes(self, datatypes: list[DatatypeDecl], c: bool) -> list[str]:
        items: list[str] = []
        for dt in datatypes:
            dt_title = Style.BOLD(dt.name, Style.GREEN, enabled=c)
            items.append(f"  - datatype {dt_title} ({len(dt.attributes)} atributo(s))")
            for attr in dt.attributes:
                items.append(f"      {attr.name}: {attr.type_name}")
        return self._section(
            "Declarações de Tipos (datatype)", "nenhum datatype declarado", items, c
        )

    def _format_internal_relations(
        self, rels: list[InternalRelationSummary], c: bool
    ) -> list[str]:
        items = [
            f"  - Na classe {Style.BOLD(r.class_name, Style.BLUE, enabled=c)}: {r.relation}"
            for r in rels
        ]
        return self._section(
            "Relações Internas (declaradas nas classes)",
            "nenhuma relação interna declarada",
            items,
            c,
        )

    def _format_external_relations(self, rels: list[str], c: bool) -> list[str]:
        items = [f"  - {rel}" for rel in rels]
        return self._section(
            "Relações Externas", "nenhuma relação externa declarada", items, c
        )

    def _format_gensets(self, gensets: list[GensetDecl], c: bool) -> list[str]:
        items: list[str] = []
        for g in gensets:
            flags = [
                f
                for f, active in (
                    ("disjoint", g.disjoint),
                    ("complete", g.complete),
                    ("overlapping", g.overlapping),
                    ("incomplete", g.incomplete),
                )
                if active
            ]
            flag_str = f" [{', '.join(flags)}]" if flags else ""
            specs = ", ".join(g.specifics)
            g_name = Style.BOLD(g.name, Style.BRIGHT_YELLOW, enabled=c)
            items.append(
                f"  - genset {g_name}: general={g.general}, specifics=({specs}){flag_str}"
            )
        return self._section(
            "Generalizações (gensets)", "nenhum genset declarado", items, c
        )

    def _format_enums(self, enums: list[EnumDecl], c: bool) -> list[str]:
        items = [
            f"  - enum {Style.BOLD(e.name, Style.BRIGHT_YELLOW, enabled=c)}: {{{', '.join(e.instances)}}}"
            for e in enums
        ]
        return self._section(
            "Classes Enumeradas (enum)", "nenhuma classe enumerada declarada", items, c
        )
