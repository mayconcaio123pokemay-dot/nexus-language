"""Erro que ensina: toda falha da Nexus sai em português, em 4 partes."""
from dataclasses import dataclass


@dataclass
class NexusError(Exception):
    code: str          # código estável, ex.: "E006"
    where: str         # onde: arquivo, linha, entidade/evento
    what: str          # o que aconteceu, em frase simples
    cause: str         # causa provável
    fix: str           # correção sugerida, concreta

    def __str__(self) -> str:
        return (
            f"[{self.code}] Erro em {self.where}:\n"
            f"O que aconteceu: {self.what}\n"
            f"Causa provável: {self.cause}\n"
            f"Correção sugerida: {self.fix}"
        )


def err(code, where, what, cause, fix):
    return NexusError(code, where, what, cause, fix)
