from __future__ import annotations

from dataclasses import dataclass

from tontoc.parser.ast import ClassDecl, GensetDecl, Identifier
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.patterns import PatternFinding, PatternStatus
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.rules.patterns.base import FilePatternScope, iter_file_scopes


@dataclass(frozen=True)
class GensetPatternSpec:
    pattern_name: str
    error_kind: SemanticErrorKind
    general_stereotype: str
    specific_stereotype: str
    requires_disjoint: bool
    forbids_disjoint: bool
    synthesized_suffix: str
    requires_complete: bool = False


class GensetPatternBase(SemanticRule):
    spec: GensetPatternSpec

    def _matches_genset(
        self,
        genset: GensetDecl,
        classes: dict[str, ClassDecl],
    ) -> bool:
        general_cls = classes.get(str(genset.general)) if genset.general else None
        if general_cls is None or general_cls.stereotype != self.spec.general_stereotype:
            return False
        if len({str(s) for s in genset.specifics}) < 2:
            return False
        for spec_id in genset.specifics:
            spec_cls = classes.get(str(spec_id))
            if spec_cls is None or spec_cls.stereotype != self.spec.specific_stereotype:
                return False
        return True

    def _coerce_modifiers(
        self,
        genset: GensetDecl,
        coercions: list[str],
        context: SemanticContext,
    ) -> None:
        genset_name = str(genset.name)
        if self.spec.requires_disjoint and not genset.disjoint:
            genset.disjoint = True
            coercions.append("modificador 'disjoint' adicionado por coerção")
            context.report_warning(
                genset.name,
                kind=self.spec.error_kind,
                value=genset_name,
                message=f"Genset '{genset_name}' do padrão {self.spec.pattern_name} não possui 'disjoint' (adicionado por coerção)",
                suggestion=f"Adicione o modificador 'disjoint' ao genset '{genset_name}'.",
            )
        elif self.spec.forbids_disjoint and genset.disjoint:
            genset.disjoint = False
            coercions.append("modificador 'disjoint' removido por coerção")
            context.report_warning(
                genset.name,
                kind=self.spec.error_kind,
                value=genset_name,
                message=f"Genset '{genset_name}' do padrão {self.spec.pattern_name} não permite 'disjoint' (removido por coerção)",
                suggestion=f"Remova o modificador 'disjoint' do genset '{genset_name}'.",
            )

        if self.spec.requires_complete and not genset.complete:
            genset.complete = True
            coercions.append("modificador 'complete' adicionado por coerção")
            context.report_warning(
                genset.name,
                kind=self.spec.error_kind,
                value=genset_name,
                message=f"Genset '{genset_name}' do padrão {self.spec.pattern_name} não possui 'complete' (adicionado por coerção)",
                suggestion=f"Adicione o modificador 'complete' ao genset '{genset_name}'.",
            )

    def _coerce_specific_superclass(
        self,
        spec_id: Identifier,
        spec_cls: ClassDecl,
        general_name: str,
        genset_name: str,
        local_classes: dict[str, ClassDecl],
        coercions: list[str],
        context: SemanticContext,
    ) -> None:
        spec_name = str(spec_id)
        supers = [str(s) for s in (spec_cls.superclasses or ())]
        if general_name in supers:
            return
        if spec_cls.superclasses is None:
            spec_cls.superclasses = []
        spec_cls.superclasses.append(Identifier(general_name))
        coercions.append(
            f"'{spec_name}' passou a especializar '{general_name}' por coerção"
        )
        warn_token = spec_cls.name if spec_name in local_classes else spec_id
        context.report_warning(
            warn_token,
            kind=self.spec.error_kind,
            value=spec_name,
            message=f"Subclasse '{spec_name}' não declara 'specializes {general_name}' (inferido do genset '{genset_name}')",
            suggestion=f"Adicione '{general_name}' em 'specializes' de '{spec_name}'.",
        )


    def _analyze_genset(
        self,
        genset: GensetDecl,
        classes: dict[str, ClassDecl],
        local_classes: dict[str, ClassDecl],
        context: SemanticContext,
    ) -> None:
        coercions: list[str] = []
        self._coerce_modifiers(genset, coercions, context)
        general_name = str(genset.general)
        for spec_id in genset.specifics:
            self._coerce_specific_superclass(
                spec_id=spec_id,
                spec_cls=classes[str(spec_id)],
                general_name=general_name,
                genset_name=str(genset.name),
                local_classes=local_classes,
                coercions=coercions,
                context=context,
            )

        elements = [
            general_name,
            *(str(s) for s in genset.specifics),
            str(genset.name),
        ]

        context.record_pattern(
            PatternFinding(
                pattern=self.spec.pattern_name,
                status=PatternStatus.COMPLETE,
                anchor=str(genset.name),
                elements=elements,
                coerced=bool(coercions),
                coercions=coercions,
                lineno=genset.name.lineno,
            )
        )

    def _find_missing_genset_groups(
        self,
        scope: FilePatternScope,
        all_scopes: list[FilePatternScope],
        covered_generals: set[int],
    ) -> list[tuple[ClassDecl, list[ClassDecl]]]:
        ordered_scopes = [scope, *(s for s in all_scopes if s is not scope)]
        groups: list[tuple[ClassDecl, list[ClassDecl]]] = []
        for cls in scope.local_classes.values():
            if cls.stereotype != self.spec.general_stereotype:
                continue
            if id(cls) in covered_generals:
                continue
            general_name = str(cls.name)
            specializing: list[ClassDecl] = []
            seen_names: set[str] = set()
            for candidate_scope in ordered_scopes:
                if candidate_scope.classes.get(general_name) is not cls:
                    continue
                for sub in candidate_scope.local_classes.values():
                    sub_name = str(sub.name)
                    if (
                        sub_name not in seen_names
                        and sub.stereotype == self.spec.specific_stereotype
                        and general_name in {str(s) for s in (sub.superclasses or ())}
                    ):
                        seen_names.add(sub_name)
                        specializing.append(sub)
            if len(specializing) >= 2:
                groups.append((cls, specializing))
        return groups

    def _synthesize_missing_gensets(
        self,
        scope: FilePatternScope,
        all_scopes: list[FilePatternScope],
        covered_generals: set[int],
        context: SemanticContext,
    ) -> None:
        mods = [
            mod
            for mod, required in (
                ("disjoint", self.spec.requires_disjoint),
                ("complete", self.spec.requires_complete),
            )
            if required
        ]
        mod_note = f" [{' '.join(mods)}]" if mods else ""
        for general_cls, specifics in self._find_missing_genset_groups(
            scope, all_scopes, covered_generals
        ):
            general_name = str(general_cls.name)
            genset_name = f"{general_name}{self.spec.synthesized_suffix}"
            synthesized = GensetDecl(
                name=Identifier(genset_name),
                generals=[Identifier(general_name)],
                specifics=[Identifier(str(s.name)) for s in specifics],
                disjoint=self.spec.requires_disjoint,
                complete=self.spec.requires_complete,
            )
            scope.nodes.append(synthesized)
            overloading_msg = (
                f"genset '{genset_name}'{mod_note} sintetizado para '{general_name}'"
            )
            context.report_warning(
                general_cls.name,
                kind=self.spec.error_kind,
                value=general_name,
                message=f"Padrão {self.spec.pattern_name} incompleto em '{general_name}': genset ausente (sintetizado '{genset_name}'{mod_note})",
                suggestion=f"Declare explicitamente o genset '{genset_name}' para '{general_name}'.",
            )
            context.record_pattern(
                PatternFinding(
                    pattern=self.spec.pattern_name,
                    status=PatternStatus.INCOMPLETE,
                    anchor=genset_name,
                    elements=[
                        general_name,
                        *(str(s.name) for s in specifics),
                        genset_name,
                    ],
                    overloaded=True,
                    overloadings=[overloading_msg],
                    lineno=general_cls.name.lineno,
                )
            )

    def check_post(self, context: SemanticContext) -> None:
        covered_generals: set[int] = set()
        all_scopes: list[FilePatternScope] = []
        for scope in iter_file_scopes(context):
            all_scopes.append(scope)
            gensets = [node for node in scope.nodes if isinstance(node, GensetDecl)]
            for genset in gensets:
                if not self._matches_genset(genset, scope.classes):
                    continue
                if genset.general is not None:
                    covered_generals.add(id(scope.classes[str(genset.general)]))
                self._analyze_genset(
                    genset, scope.classes, scope.local_classes, context
                )

        for scope in iter_file_scopes(context):
            self._synthesize_missing_gensets(
                scope=scope,
                all_scopes=all_scopes,
                covered_generals=covered_generals,
                context=context,
            )


__all__ = ["GensetPatternBase", "GensetPatternSpec"]
