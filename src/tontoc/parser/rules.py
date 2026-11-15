from abc import ABC, abstractmethod
from typing import Any, ClassVar

from tontoc.lexer.rules import LexerRules
from tontoc.parser.ast import (
    ASTNode,
    Attribute,
    ClassDecl,
    DatatypeDecl,
    EnumDecl,
    Identifier,
    ImportDecl,
    InternalRelation,
    Loc,
    PackageDecl,
    RelationDecl,
    TokenLike,
)
from tontoc.parser.builder import GensetSpec, RelationTail
from tontoc.parser.kinds import ParserErrorKind
from tontoc.parser.recovery import ParserRecovery
from tontoc.reader import SourceFile


class ParserRules(ABC):
    tokens: ClassVar[list[str]] = LexerRules.tokens
    # Operator precedence declarations to resolve shift/reduce conflicts
    precedence: ClassVar[tuple[tuple[str, ...], ...]] = (
        ("nonassoc", "LOWEST"),
        (
            "nonassoc",
            "LBRACKET",
            "LINK",
            "AGGREGATION_LEFT",
            "AGGREGATION_RIGHT",
        ),
    )

    _parsed_nodes: list[ASTNode]
    _source_file: SourceFile | None

    def p_program(self, p: Any) -> None:
        """program : statements
        | empty"""
        p[0] = p[1] if p[1] is not None else []

    def p_statements(self, p: Any) -> None:
        """statements : statements statement
        | statement"""
        if len(p) == 2:
            p[0] = [p[1]] if p[1] is not None else []
        else:
            p[0] = p[1] + ([p[2]] if p[2] is not None else [])

    # Error recovery synchronization point
    def p_statement(self, p: Any) -> None:
        """statement : package_decl
        | import_decl
        | datatype_decl
        | genset_decl
        | class_decl
        | relation_decl
        | enum_decl
        | error"""
        if self._is_error(p, 1):
            p.parser.errok()
            p[0] = None
            return
        item = p[1]
        if not isinstance(item, ASTNode):
            p[0] = None
            return
        span_line = p.linespan(1)
        span_lex = p.lexspan(1)
        val = (
            self._source_file.extract_word(span_lex[0])
            if self._source_file
            else ""
        )
        item.loc = Loc(
            lineno=span_line[0],
            lexpos=span_lex[0],
            value=val,
            source_file=self._source_file,
        )
        item.source_file = self._source_file
        p[0] = item
        self._parsed_nodes.append(item)

    def p_package_decl(self, p: Any) -> None:
        """package_decl : KW_PACKAGE ID"""
        p[0] = PackageDecl(name=Identifier.of(p.slice[2]))

    def p_import_decl(self, p: Any) -> None:
        """import_decl : KW_IMPORT ID"""
        p[0] = ImportDecl(name=Identifier.of(p.slice[2]))

    # Error recovery handles malformed datatype body
    def p_datatype_decl(self, p: Any) -> None:
        """datatype_decl : KW_DATATYPE datatype_name LBRACE datatype_members RBRACE
        | KW_DATATYPE datatype_name LBRACE error RBRACE"""
        if self._is_error(p, 4):
            p.parser.errok()
            attrs = []
        else:
            attrs = p[4]
        p[0] = DatatypeDecl(name=p[2], attributes=attrs)

    def p_datatype_name(self, p: Any) -> None:
        """datatype_name : ID"""
        p[0] = Identifier.of(p.slice[1])

    def p_datatype_members(self, p: Any) -> None:
        """datatype_members : datatype_members attribute
        | empty"""
        p[0] = p[1] + [p[2]] if len(p) == 3 else []

    def p_genset_decl(self, p: Any) -> None:
        """genset_decl : opt_genset_modifiers KW_GENSET genset_name opt_genset_modifiers genset_spec"""
        name = p[3]
        spec: GensetSpec = p[5]
        if not spec.error_handled:
            if not spec.generals:
                self.handle_error(
                    p.slice[3],
                    kind=ParserErrorKind.INCOMPLETE_GENSET,
                    genset_name=name,
                    is_block=spec.is_block,
                )
            if spec.is_block and not spec.specifics:
                self.handle_error(
                    p.slice[3],
                    kind=ParserErrorKind.MISSING_GENSET_SPECIFICS,
                    genset_name=name,
                )
        p[0] = spec.build_decl(name, p[1] + p[4])

    def p_genset_name(self, p: Any) -> None:
        """genset_name : ID"""
        p[0] = Identifier.of(p.slice[1])

    def p_opt_genset_modifiers(self, p: Any) -> None:
        """opt_genset_modifiers : opt_genset_modifiers genset_modifier
        | empty"""
        p[0] = p[1] + [p[2]] if len(p) == 3 else []

    def p_genset_modifier(self, p: Any) -> None:
        """genset_modifier : KW_DISJOINT
        | KW_COMPLETE
        | KW_OVERLAPPING
        | KW_INCOMPLETE"""
        p[0] = p[1]

    # Error recovery handles malformed genset block
    def p_genset_spec(self, p: Any) -> None:
        """genset_spec : KW_WHERE class_name_list KW_SPECIALIZES class_name
        | KW_WHERE class_name_list
        | LBRACE genset_block_members RBRACE
        | LBRACE error RBRACE"""
        if p[1] == "where":
            generals = [p[4]] if len(p) == 5 else []
            p[0] = GensetSpec(generals=generals, specifics=p[2])
        elif self._is_error(p, 2):
            p.parser.errok()
            p[0] = GensetSpec(is_block=True, error_handled=True)
        else:
            p[0] = p[2]

    def p_genset_block_members(self, p: Any) -> None:
        """genset_block_members : genset_block_members genset_block_member
        | empty"""
        if len(p) == 3:
            spec: GensetSpec = p[1]
            spec.add_block_member(p[2])
            p[0] = spec
        else:
            p[0] = GensetSpec(is_block=True)

    def p_genset_block_member(self, p: Any) -> None:
        """genset_block_member : KW_GENERAL class_name
        | KW_SPECIFICS class_name_list
        | genset_modifier"""
        if p[1] == "general":
            p[0] = ("general", p[2])
        elif p[1] == "specifics":
            p[0] = ("specifics", p[2])
        else:
            p[0] = ("modifier", p[1])

    def p_class_name_list(self, p: Any) -> None:
        """class_name_list : class_name_list COMMA class_name
        | class_name"""
        p[0] = p[1] + [p[3]] if len(p) == 4 else [p[1]]

    def p_attribute(self, p: Any) -> None:
        """attribute : attr_name COLON type_expr %prec LOWEST
        | attr_name COLON type_expr meta
        | attr_name COLON type_expr cardinality %prec LOWEST
        | attr_name COLON type_expr cardinality meta"""
        card = next((s.value for s in p.slice[4:] if s.type == "cardinality"), None)
        meta = next((s.value for s in p.slice[4:] if s.type == "meta"), None)
        p[0] = Attribute(
            name=p[1],
            type_name=p[3],
            cardinality=card,
            meta=meta,
        )

    def p_attr_name(self, p: Any) -> None:
        """attr_name : ID"""
        p[0] = Identifier.of(p.slice[1])

    def p_type_expr(self, p: Any) -> None:
        """type_expr : TYPE_NUMBER
        | TYPE_STRING
        | TYPE_BOOLEAN
        | TYPE_DATE
        | TYPE_TIME
        | TYPE_DATETIME
        | ID"""
        p[0] = Identifier.of(p.slice[1])

    def p_meta(self, p: Any) -> None:
        """meta : LBRACE meta_expr RBRACE"""
        p[0] = p[2]

    def p_meta_expr(self, p: Any) -> None:
        """meta_expr : META_CONST
        | META_DERIVED
        | META_ORDERED
        | META_SUBSETS ID
        | META_REDEFINES ID"""
        p[0] = p[1] if len(p) == 2 else f"{p[1]} {p[2]}"

    def p_class_stereotype(self, p: Any) -> None:
        """class_stereotype : ST_KIND
        | ST_COLLECTIVE
        | ST_QUANTITY
        | ST_QUALITY
        | ST_MODE
        | ST_INTRISIC_MODE
        | ST_EXTRINSIC_MODE
        | ST_SUBKIND
        | ST_PHASE
        | ST_ROLE
        | ST_HISTORICAL_ROLE
        | ST_CATEGORY
        | ST_MIXIN
        | ST_PHASE_MIXIN
        | ST_ROLE_MIXIN
        | ST_HISTORICAL_ROLE_MIXIN
        | ST_EVENT
        | ST_SITUATION
        | ST_PROCESS
        | ST_RELATOR"""
        p[0] = p[1]

    def p_class_decl(self, p: Any) -> None:
        """class_decl : class_stereotype class_name opt_specializes opt_class_body"""
        body = p[4]
        rels = [m for m in body if isinstance(m, InternalRelation)]
        attrs = [m for m in body if isinstance(m, Attribute)]
        nature = next((m for m in body if isinstance(m, str)), None)
        p[0] = ClassDecl(
            name=p[2],
            stereotype=p[1],
            attributes=attrs,
            internal_relations=rels,
            nature=nature,
            superclasses=p[3],
        )

    def p_opt_specializes(self, p: Any) -> None:
        """opt_specializes : KW_SPECIALIZES class_name_list
        | empty"""
        p[0] = p[2] if len(p) == 3 else None

    # Error recovery handles malformed class body
    def p_opt_class_body(self, p: Any) -> None:
        """opt_class_body : LBRACE class_members RBRACE
        | LBRACE error RBRACE
        | empty"""
        if len(p) == 4 and self._is_error(p, 2):
            p.parser.errok()
            p[0] = []
        else:
            p[0] = p[2] if len(p) == 4 else []

    def p_class_members(self, p: Any) -> None:
        """class_members : class_members class_member
        | empty"""
        p[0] = p[1] + p[2] if len(p) == 3 else []

    def p_class_member(self, p: Any) -> None:
        """class_member : internal_relation
        | attribute
        | KW_FUNCTIONAL_COMPLEXES
        | error"""
        if self._is_error(p, 1):
            p.parser.errok()
            p[0] = []
        else:
            p[0] = [p[1]]

    def p_internal_relation(self, p: Any) -> None:
        """internal_relation : rel_stereotype opt_cardinality relation_tail
        | cardinality relation_tail
        | relation_tail"""
        if len(p) == 4:
            tail: RelationTail = p[3]
            p[0] = tail.to_internal(stereotype=p[1], source_cardinality=p[2])
        elif len(p) == 3:
            tail: RelationTail = p[2]
            p[0] = tail.to_internal(source_cardinality=p[1])
        else:
            tail: RelationTail = p[1]
            p[0] = tail.to_internal()

    def p_relation_tail(self, p: Any) -> None:
        """relation_tail : rel_op cardinality class_name
        | rel_op ID %prec LOWEST
        | rel_op ID rel_op opt_cardinality class_name"""
        if len(p) == 4:
            p[0] = RelationTail(op=p[1], target_cardinality=p[2], target=p[3])
        elif len(p) == 3:
            p[0] = RelationTail(op=p[1], target=Identifier.of(p.slice[2]))
        else:
            p[0] = RelationTail(
                op=p[1],
                name=Identifier.of(p.slice[2]),
                second_op=p[3],
                target_cardinality=p[4],
                target=p[5],
            )

    def p_opt_rel_stereotype(self, p: Any) -> None:
        """opt_rel_stereotype : rel_stereotype
        | empty"""
        p[0] = p[1]

    def p_rel_stereotype(self, p: Any) -> None:
        """rel_stereotype : AT rel_stereotype_name"""
        p[0] = Identifier(f"@{p[2]}", Loc.of(p.slice[1]))

    def p_rel_stereotype_name(self, p: Any) -> None:
        """rel_stereotype_name : ST_MATERIAL
        | ST_DERIVATION
        | ST_COMPARATIVE
        | ST_MEDIATION
        | ST_CHARACTERIZATION
        | ST_EXTERNAL_DEPENDENCE
        | ST_COMPONENT_OF
        | ST_MEMBER_OF
        | ST_SUB_COLLECTION_OF
        | ST_SUB_QUALITY_OF
        | ST_INSTANTIATION
        | ST_TERMINATION
        | ST_PARTICIPATIONAL
        | ST_PARTICIPATION
        | ST_HISTORICAL_DEPENDENCE
        | ST_CREATION
        | ST_MANIFESTATION
        | ST_BRINGS_ABOUT
        | ST_TRIGGERS
        | ST_COMPOSITION
        | ST_AGGREGATION
        | ST_INHERENCE
        | ST_VALUE
        | ST_FORMAL
        | ST_CONSTITUTION
        | ID"""
        p[0] = p[1]

    def p_rel_op(self, p: Any) -> None:
        """rel_op : LINK
        | AGGREGATION_LEFT
        | AGGREGATION_RIGHT"""
        p[0] = p[1]

    def p_opt_cardinality(self, p: Any) -> None:
        """opt_cardinality : cardinality
        | empty"""
        p[0] = p[1]

    def p_cardinality(self, p: Any) -> None:
        """cardinality : LBRACKET card_expr RBRACKET"""
        p[0] = f"[{p[2]}]"

    def p_card_expr(self, p: Any) -> None:
        """card_expr : INT
        | ASTERISK
        | INT DOTDOT INT
        | INT DOTDOT ASTERISK"""
        p[0] = str(p[1]) if len(p) == 2 else f"{p[1]}..{p[3]}"

    def p_relation_decl(self, p: Any) -> None:
        """relation_decl : opt_rel_stereotype KW_RELATION rel_body"""
        decl: RelationDecl = p[3]
        decl.stereotype = p[1]
        p[0] = decl

    def p_rel_body(self, p: Any) -> None:
        """rel_body : class_name opt_cardinality relation_tail
        | rel_name LPAREN class_name opt_cardinality rel_op opt_cardinality class_name RPAREN"""
        if len(p) == 4:
            tail: RelationTail = p[3]
            p[0] = tail.to_decl(source=p[1], source_cardinality=p[2])
        else:
            p[0] = RelationDecl(
                name=p[1],
                source=p[3],
                source_cardinality=p[4],
                op=p[5],
                target_cardinality=p[6],
                target=p[7],
                parenthesized=True,
            )

    def p_rel_name(self, p: Any) -> None:
        """rel_name : ID"""
        p[0] = Identifier.of(p.slice[1])

    # Error recovery handles malformed enum body
    def p_enum_decl(self, p: Any) -> None:
        """enum_decl : KW_ENUM class_name LBRACE enum_list RBRACE
        | KW_ENUM class_name LBRACE error RBRACE"""
        if self._is_error(p, 4):
            p.parser.errok()
            literals = []
        else:
            literals = p[4]
        p[0] = EnumDecl(
            name=p[2], instances=[str(x) for x in literals], literals=literals
        )

    def p_enum_list(self, p: Any) -> None:
        """enum_list : enum_list COMMA enum_item
        | enum_item"""
        p[0] = [p[1]] if len(p) == 2 else p[1] + [p[3]]

    def p_enum_item(self, p: Any) -> None:
        """enum_item : ID"""
        p[0] = Identifier.of(p.slice[1])

    def p_class_name(self, p: Any) -> None:
        """class_name : ID"""
        p[0] = Identifier.of(p.slice[1])

    def p_empty(self, p: Any) -> None:
        """empty :"""
        p[0] = None

    # Error recovery handler for syntax errors and unexpected EOF
    def p_error(self, p: Any) -> None:
        if p is None:
            self.handle_error(None, kind=ParserErrorKind.UNEXPECTED_EOF)
            return

        self.handle_error(p)

        recovery = ParserRecovery(
            parser=getattr(self, "_parser", None),
            stream=getattr(self, "_current_stream", None),
        )
        recovery.recover(p)

    @abstractmethod
    def handle_error(
        self,
        t: TokenLike | None,
        kind: ParserErrorKind | None = None,
        message: str | None = None,
        suggestion: str | None = None,
        genset_name: str | None = None,
        is_block: bool = False,
    ) -> None:
        pass

    @staticmethod
    def _is_error(p: Any, index: int) -> bool:
        return p.slice[index].type == "error"
