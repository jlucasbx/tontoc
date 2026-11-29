from __future__ import annotations

from dataclasses import dataclass, field

from tontoc.diagnose import Diagnose
from tontoc.parser.analyzer import ParserResult
from tontoc.parser.ast import ASTNode
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.patterns import PatternFinding
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.rules import build_rules


@dataclass
class SemanticResult:
    result: list[ASTNode]
    errors: list[Diagnose]
    warnings: list[Diagnose] = field(default_factory=list)
    patterns: list[PatternFinding] = field(default_factory=list)


class SemanticAnalyzer:
    def __init__(self) -> None:
        self.rules: tuple[SemanticRule, ...] = build_rules()
        self.context: SemanticContext = SemanticContext()
        self._rules_by_type: dict[type[ASTNode], list[SemanticRule]] = {}

    def _get_rules_for_node(self, node_type: type[ASTNode]) -> list[SemanticRule]:
        if node_type in self._rules_by_type:
            return self._rules_by_type[node_type]

        matching_rules: list[SemanticRule] = []
        for rule in self.rules:
            for target in rule.target_nodes:
                if issubclass(node_type, target):
                    matching_rules.append(rule)
                    break

        self._rules_by_type[node_type] = matching_rules
        return matching_rules

    def analyze(
        self,
        files: list[ParserResult],
    ) -> SemanticResult:
        self.context.clear()

        for parsed in files:
            self._analyze_file(parsed)

        self._run_post_rules()

        all_nodes: list[ASTNode] = []
        for source_file, nodes in self.context.file_units:
            for node in nodes:
                if getattr(node, "source_file", None) is None:
                    node.source_file = source_file
                all_nodes.append(node)

        return SemanticResult(
            result=all_nodes,
            errors=list(self.context.errors),
            warnings=list(self.context.warnings),
            patterns=list(self.context.patterns),
        )

    def _analyze_file(
        self,
        parsed_file: ParserResult,
    ) -> list[ASTNode]:
        self.context.reset_file(parsed_file.source_file)
        self._run_file_rules(parsed_file.nodes)
        valid_nodes = self._get_valid_nodes(parsed_file.nodes)
        self.context.register_file(parsed_file.source_file, valid_nodes)
        return valid_nodes

    def _get_valid_nodes(
        self,
        nodes: list[ASTNode],
    ) -> list[ASTNode]:
        valid_nodes: list[ASTNode] = []
        for node in nodes:
            if self._run_node_rules(node):
                valid_nodes.append(node)
        return valid_nodes

    def _run_file_rules(self, nodes: list[ASTNode]) -> None:
        for rule in self.rules:
            rule.check_file(nodes, self.context)

    def _run_node_rules(self, node: ASTNode) -> bool:
        rules = self._get_rules_for_node(type(node))
        if not rules:
            return node is not None
        for rule in rules:
            if not rule.check_node(node, self.context):
                return False
        return True

    def _run_post_rules(self) -> None:
        for rule in self.rules:
            rule.check_post(self.context)


__all__ = ["SemanticAnalyzer", "SemanticResult"]
