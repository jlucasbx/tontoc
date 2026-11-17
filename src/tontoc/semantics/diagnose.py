from __future__ import annotations

from tontoc.colors import Style
from tontoc.diagnose import Diagnose
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.symbols import ReferenceContext, SymbolCategory


class SemanticDiagnostic(Diagnose):
    kind: SemanticErrorKind | None = None
    genset_name: str | None = None
    enum_name: str | None = None
    found_category: SymbolCategory | None = None
    container_name: str | None = None
    container_type: str | None = None
    class_name: str | None = None
    context: ReferenceContext | None = None

    def _diagnose(self) -> None:
        match self.kind:
            case SemanticErrorKind.MISSING_PACKAGE:
                self.message = "Declaração de pacote ausente no início do modelo"
                self.suggestion = (
                    "Cada modelo em Tonto precisa começar com a declaração de um pacote"
                    " (ex.: 'package MeuPacote'). Nenhuma outra declaração pode precedê-la."
                )
            case SemanticErrorKind.UNDECLARED_CLASS:
                self.message = f"Classe '{self.value}' não definida no pacote"
                self.suggestion = "Declare a classe ou importe o pacote correspondente (ex.: 'import OutroPacote')."
            case SemanticErrorKind.UNDECLARED_TYPE:
                self.message = f"Tipo '{self.value}' não definido no pacote"
                self.suggestion = "Declare o tipo de dado, classe ou enum, ou importe o pacote correspondente (ex.: 'import OutroPacote')."
            case SemanticErrorKind.DUPLICATE_ENUM_LITERAL:
                if self.enum_name:
                    self.message = f"Instância '{self.value}' duplicada na enumeração '{self.enum_name}'"
                else:
                    self.message = f"Instância '{self.value}' duplicada na enumeração"
                self.suggestion = f"Cada valor em uma enumeração deve ser único. Remova ou renomeie a ocorrência duplicada de '{self.value}'."
            case SemanticErrorKind.DUPLICATE_GENSET_SPECIFIC:
                name = self.genset_name or "genset"
                self.message = f"Subclasse '{self.value}' duplicada no genset '{name}'"
                self.suggestion = f"Cada subclasse em um genset deve ser única. Remova a ocorrência duplicada de '{self.value}'."
            case SemanticErrorKind.GENSET_GENERAL_IN_SPECIFICS:
                name = self.genset_name or "genset"
                self.message = f"Classe geral '{self.value}' não pode ser especificada como subclasse no genset '{name}'"
                self.suggestion = f"A superclasse '{self.value}' não pode especializar a si mesma no mesmo genset. Remova-a da lista de subclasses 'specifics'."
            case SemanticErrorKind.DUPLICATE_GENSET_GENERAL:
                name = self.genset_name or "genset"
                self.message = (
                    f"Cláusula 'general' duplicada ('{self.value}') no genset '{name}'"
                )
                self.suggestion = "Um genset deve possuir apenas uma superclasse 'general'. Remova as declarações 'general' excedentes."
            case SemanticErrorKind.CONFLICTING_GENSET_MODIFIERS:
                name = self.genset_name or "genset"
                self.message = (
                    f"Modificadores conflitantes ({self.value}) no genset '{name}'"
                )
                self.suggestion = f"Os modificadores '{self.value}' são mutuamente exclusivos. Utilize apenas um deles na declaração do genset '{name}'."
            case SemanticErrorKind.INVALID_SYMBOL_CATEGORY:
                category = self.found_category or "símbolo"
                target = (
                    "tipo" if self.context == ReferenceContext.TYPE else "classe"
                )
                self.message = f"Elemento '{self.value}' é um {category} e não pode ser utilizado como {target}"
                if self.context == ReferenceContext.TYPE:
                    self.suggestion = f"Tipos de atributos devem ser tipos primitivos, datatypes, classes ou enums válidos. '{self.value}' foi declarado como {category}."
                else:
                    self.suggestion = f"Generalizações, especializações e relações exigem classes ou enums válidos. '{self.value}' foi declarado como {category}."
            case SemanticErrorKind.DUPLICATE_ATTRIBUTE:
                container = self.container_name or "estrutura"
                c_type = self.container_type or "elemento"
                prep = "da" if c_type == "classe" else "do"
                self.message = f"Atributo '{self.value}' duplicado no escopo {prep} {c_type} '{container}'"
                self.suggestion = f"Identificadores de atributos devem ser únicos dentro de seu escopo. Remova ou renomeie a ocorrência duplicada de '{self.value}'."
            case SemanticErrorKind.SELF_SPECIALIZATION:
                self.message = f"Classe '{self.value}' não pode especializar a si mesma"
                self.suggestion = f"Uma classe não pode herdar de si mesma. Remova '{self.value}' da cláusula 'specializes'."
            case SemanticErrorKind.DUPLICATE_SUPERCLASS:
                cls_name = self.class_name or "classe"
                self.message = f"Superclasse '{self.value}' duplicada na especialização da classe '{cls_name}'"
                self.suggestion = f"Superclasses em 'specializes' não devem se repetir. Remova a ocorrência duplicada de '{self.value}'."
            case SemanticErrorKind.DUPLICATE_PACKAGE:
                self.message = f"Pacote '{self.value}' já declarado no modelo"
                self.suggestion = f"Identificadores de pacote devem ser únicos no modelo. Renomeie a declaração duplicada de '{self.value}'."
            case SemanticErrorKind.MULTIPLE_PACKAGES:
                self.message = (
                    f"Múltiplas declarações de pacote no mesmo arquivo ('{self.value}')"
                )
                self.suggestion = "Cada arquivo deve conter apenas uma única declaração 'package' no início do arquivo."
            case SemanticErrorKind.DUPLICATE_IMPORT:
                self.message = f"Pacote '{self.value}' já foi importado"
                self.suggestion = f"Cada pacote deve ser importado apenas uma vez. Remova a declaração duplicada de 'import {self.value}'."
            case SemanticErrorKind.SELF_IMPORT:
                self.message = f"Pacote '{self.value}' não pode importar a si mesmo"
                self.suggestion = f"Um pacote não deve importar a si próprio. Remova 'import {self.value}'."
            case SemanticErrorKind.MISPLACED_IMPORT:
                self.message = (
                    f"Declaração de importação 'import {self.value}' fora do cabeçalho"
                )
                self.suggestion = (
                    "Declarações 'import' devem aparecer no cabeçalho do arquivo, antes das declarações de elementos do modelo."
                )
            case SemanticErrorKind.UNDEFINED_IMPORT:
                self.message = (
                    f"Pacote importado '{self.value}' não foi encontrado no modelo"
                )
                self.suggestion = f"Verifique o nome do pacote '{self.value}' ou inclua o arquivo que declara 'package {self.value}'."
            case SemanticErrorKind.DUPLICATE_CLASS:
                self.message = f"Classe '{self.value}' já declarada no pacote"
                self.suggestion = f"Identificadores de classe devem ser únicos no pacote. Renomeie a declaração duplicada de '{self.value}'."
            case SemanticErrorKind.DUPLICATE_DATATYPE:
                self.message = f"Tipo de dado '{self.value}' já declarado no pacote"
                self.suggestion = f"Identificadores de datatype devem ser únicos no pacote. Renomeie a declaração duplicada de '{self.value}'."
            case SemanticErrorKind.DUPLICATE_ENUM:
                self.message = f"Enumeração '{self.value}' já declarada no pacote"
                self.suggestion = f"Identificadores de enum devem ser únicos no pacote. Renomeie a declaração duplicada de '{self.value}'."
            case SemanticErrorKind.REDECLARED_SYMBOL:
                prev_cat = self.found_category or "outro elemento"
                self.message = (
                    f"Identificador '{self.value}' já utilizado como {prev_cat}"
                )
                self.suggestion = f"Conflito de nomes no pacote: '{self.value}' já foi declarado como {prev_cat}. Escolha um identificador único."
            case SemanticErrorKind.INVALID_RELATION_STEREOTYPE:
                self.message = f"'{self.value}' é um estereótipo de relação inválido"
                self.suggestion = (
                    "Utilize um estereótipo de relação válido suportado pela especificação (ex.: '@material', '@mediation', 'componentOf')."
                )
            case SemanticErrorKind.INVALID_RELATION_NAME:
                self.message = f"Identificador de relação '{self.value}' inválido"
                if not self.value or not self.value[0].islower():
                    self.suggestion = (
                        "Identificadores de relação devem iniciar com letra minúscula."
                    )
                else:
                    self.suggestion = (
                        "Identificadores de relação não podem conter números."
                    )
            case SemanticErrorKind.INVALID_CLASS_NAME:
                self.message = f"Identificador de classe '{self.value}' inválido"
                if not self.value or not self.value[0].isupper():
                    self.suggestion = (
                        "Identificadores de classe devem iniciar com letra maiúscula."
                    )
                else:
                    self.suggestion = (
                        "Identificadores de classe não podem conter números."
                    )
            case SemanticErrorKind.INVALID_DATATYPE_NAME:
                self.message = f"Tipo de dado customizado '{self.value}' inválido"
                if "_" in self.value:
                    self.suggestion = (
                        "Novos tipos (datatype) não podem conter sublinhados."
                    )
                elif any(c.isdigit() for c in self.value):
                    self.suggestion = "Novos tipos (datatype) não podem conter números."
                else:
                    self.suggestion = "Novos tipos (datatype) devem iniciar com letra, sem números ou sublinhados."
            case SemanticErrorKind.ATTRIBUTE_NAME_CONFLICT:
                cat = self.found_category or "elemento"
                self.message = (
                    f"Nome de atributo '{self.value}' conflita com {cat} declarado no escopo"
                )
                self.suggestion = f"Atributos não podem ter o mesmo nome de classes, datatypes ou enums ('{self.value}'). Renomeie o atributo."
            case SemanticErrorKind.RELATOR_INSUFFICIENT_MEDIATIONS:
                self.message = f"Relator '{self.value}' requer pelo menos duas relações '@mediation'"
                self.suggestion = f"Declare ao menos duas relações '@mediation [1..*] -- [1..*] <Classe>' dentro de '{self.value}' e uma relação externa '@material' entre as classes mediadas."
            case SemanticErrorKind.SUBKIND_WITHOUT_KIND:
                self.message = f"Classe subkind '{self.value}' não possui uma classe mãe do tipo 'kind'"
                self.suggestion = f"Faça '{self.value}' especializar uma classe 'kind' (ex.: 'subkind {self.value} specializes NomeDoKind')."
            case SemanticErrorKind.PHASE_WITHOUT_KIND:
                self.message = f"Classe phase '{self.value}' não possui uma classe mãe do tipo 'kind'"
                self.suggestion = f"Faça '{self.value}' especializar uma classe 'kind' (ex.: 'phase {self.value} specializes NomeDoKind')."
            case SemanticErrorKind.PHASE_WITHOUT_SIBLING:
                self.message = f"Classe phase '{self.value}' não possui pelo menos uma classe irmã do tipo 'phase'"
                self.suggestion = f"Declare ao menos outra classe 'phase' especializando a mesma superclasse que '{self.value}'."
            case SemanticErrorKind.ROLE_WITHOUT_KIND:
                self.message = f"Classe role '{self.value}' não possui uma classe mãe do tipo 'kind'"
                self.suggestion = f"Faça '{self.value}' especializar uma classe 'kind' (ex.: 'role {self.value} specializes NomeDoKind')."
            case SemanticErrorKind.ROLE_MIXIN_INSUFFICIENT_ROLES:
                self.message = f"Classe roleMixin '{self.value}' requer pelo menos duas classes 'role' herdando de 'kind's diferentes"
                self.suggestion = f"Declare ao menos duas classes 'role' especializando '{self.value}' e herdando de classes 'kind' distintas."
            case SemanticErrorKind.ROLE_MIXIN_DISTINCT_KINDS:
                self.message = f"Classe roleMixin '{self.value}' requer classes 'role' que herdem de classes 'kind' diferentes"
                self.suggestion = f"Faça as classes 'role' de '{self.value}' especializarem pelo menos duas classes 'kind' distintas."
            case _:
                self.message = f"Erro semântico próximo a '{self.value}'"
                self.suggestion = None


class SemanticWarning(SemanticDiagnostic):
    label: str = "warning:"
    accent_color: Style = Style.BRIGHT_YELLOW


__all__ = ["SemanticDiagnostic", "SemanticErrorKind", "SemanticWarning"]
