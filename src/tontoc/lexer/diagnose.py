from __future__ import annotations

from tontoc.diagnose import Diagnose


class LexerDiagnostic(Diagnose):
    def _diagnose(self) -> None:
        val = self.value
        if val.startswith("_") or val.endswith("_"):
            self.message = f"Identificador malformado '{val}'"
            self.suggestion = (
                "Identificadores não podem iniciar ou terminar com sublinhado."
            )
        elif "__" in val:
            self.message = f"Identificador malformado '{val}'"
            self.suggestion = (
                "Identificadores não podem conter sublinhados consecutivos."
            )
        elif val[0].isdigit():
            self.message = f"Identificador malformado '{val}'"
            self.suggestion = "Identificadores não podem iniciar com dígitos numéricos."
        else:
            self.message = f"Identificador malformado '{val}'"


__all__ = ["Diagnose", "LexerDiagnostic"]
