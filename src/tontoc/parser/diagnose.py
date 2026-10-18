from __future__ import annotations

from tontoc.diagnose import Diagnose
from tontoc.parser.kinds import ParserErrorKind


class ParserDiagnostic(Diagnose):
    kind: ParserErrorKind | None = None
    genset_name: str | None = None
    is_block: bool = False

    def _diagnose(self) -> None:
        match self.kind:
            case ParserErrorKind.INCOMPLETE_GENSET:
                name = self.genset_name or self.value
                if self.is_block:
                    self.message = f"Declaração de genset '{name}' incompleta: superclasse 'general' ausente"
                    self.suggestion = "Especifique a superclasse geral dentro do bloco usando 'general NomeClasse'."
                else:
                    self.message = f"Declaração de genset '{name}' incompleta: cláusula 'specializes' ausente"
                    self.suggestion = f"Informe a superclasse após as subclasses (ex.: 'genset {name} where A, B specializes NomeClasse')."
            case ParserErrorKind.MISSING_GENSET_SPECIFICS:
                name = self.genset_name or self.value
                self.message = f"Declaração de genset '{name}' incompleta: cláusula 'specifics' ausente"
                self.suggestion = "Especifique as subclasses dentro do bloco usando 'specifics SubclasseA, SubclasseB'."
            case ParserErrorKind.UNEXPECTED_EOF:
                self.message = "Fim inesperado de arquivo"
                self.suggestion = (
                    "Estrutura de declaração incompleta antes do fim do arquivo."
                )
            case _:
                if not self.value:
                    self.message = "Fim inesperado de arquivo"
                    self.suggestion = (
                        "Estrutura de declaração incompleta antes do fim do arquivo."
                    )
                else:
                    self.message = f"Erro de sintaxe próximo a '{self.value}'"
                    self.suggestion = f"Símbolo ou palavra-chave inesperada '{self.value}'. Verifique a especificação da gramática."


__all__ = ["Diagnose", "ParserDiagnostic", "ParserErrorKind"]
