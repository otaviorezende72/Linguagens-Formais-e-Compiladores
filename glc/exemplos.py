"""
exemplos.py — Gramáticas de exemplo para testar o programa.
`sentenca` é a sentença sugerida para o CYK.
"""
from typing import List, NamedTuple


class Exemplo(NamedTuple):
    nome: str
    gramatica: str
    sentenca: str


EXEMPLOS: List[Exemplo] = [
    Exemplo("a^n b^n (clássica)", "S -> aSb | ab", "aabb"),
    Exemplo("Símbolos inúteis (estéreis e inalcançáveis)", "S -> aA\nA -> a | bB\nB -> b | dD\nC -> cC | c\nD -> dD", "abb"),
    Exemplo("GLC ε-livre", "S -> bDCe\nD -> dD | ε\nC -> cC | ε", "bdce"),
    Exemplo("Produções simples (unitárias)", "S -> aSb | A\nA -> aA | B\nB -> bBc | bc", "abcb"),
    Exemplo(
        "Linguagem vazia (S estéril)",
        "S -> aSb | A\nA -> aA | B\nB -> bBc | E\nC -> cD | dC\nD -> dC | cd\nE -> eE",
        "abc",
    ),
    Exemplo("ε-produções e unitárias", "S -> XZ | YZ\nX -> + | ε\nY -> - | ε\nZ -> ZZ | 0 | 1", "+01"),
    Exemplo("Expressões e parênteses", "S -> (S) | S+S | S-S | i", "(i+i)+i"),
    Exemplo('Ambígua (terminal "id")', "E -> E + E | E * E | id", "id + id * id"),
    Exemplo("Palíndromos (aceita ε)", "S -> aSa | bSb | a | b | ε", "abba"),
]
