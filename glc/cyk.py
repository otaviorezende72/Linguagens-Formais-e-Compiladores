"""
cyk.py — Algoritmo de Cocke–Younger–Kasami (reconhecimento de sentenças).

Entrada : gramática em FNC  +  sentença  w = w1 w2 ... wn
Saída   : tabela triangular  T[i, l]  e a resposta  "w ∈ L(G)?"

  T[i, l] = conjunto dos não-terminais que derivam a subcadeia de COMPRIMENTO l que começa na posição i
            (ou seja, w_i ... w_{i+l-1}).

  l = 1 :  T[i,1] = { A | A → w_i }
  l ≥ 2 :  T[i,l] = { A | A → B C  e existe k (1 ≤ k < l) com  B ∈ T[i,k]  e  C ∈ T[i+k, l-k] }
  Aceita se  S ∈ T[1, n].

Complexidade: O(n³ · |P|)  — três laços (l, i, k) e, para cada um, olhamos as produções binárias.
Diferente das análises preditiva (LL) e ascendente (LR), o CYK aceita QUALQUER GLC (depois de virar FNC):
recursão à esquerda e ambiguidade não são problema.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, NamedTuple, Optional, Tuple

from glc.gramatica import Gramatica


class Origem(NamedTuple):
    """De onde veio um não-terminal numa célula:  A → terminal   ou   A → B C  com corte k."""

    terminal: Optional[str] = None
    B: Optional[str] = None
    C: Optional[str] = None
    k: int = 0


@dataclass
class Celula:
    i: int
    l: int
    conjunto: set = field(default_factory=set)
    origens: Dict[str, List[Origem]] = field(default_factory=dict)   # A -> maneiras de derivar

    def adicionar(self, A: str, origem: Origem) -> None:
        self.origens.setdefault(A, []).append(origem)
        self.conjunto.add(A)


@dataclass
class Corte:
    """Um corte k testado ao calcular T[i,l]:  T[i,k] × T[i+k,l-k]."""

    k: int
    esq: Tuple[int, int, List[str]]          # (i, l, conjunto) da subcélula esquerda
    dir: Tuple[int, int, List[str]]          # (i, l, conjunto) da subcélula direita
    casamentos: List[Tuple[str, str, str]]   # produções A → B C que serviram: (A, B, C)


@dataclass
class PassoCYK:
    """Preencher UMA célula da tabela."""

    tipo: str                    # "terminal" (l = 1)  ou  "celula" (l >= 2)
    i: int
    l: int
    subcadeia: str
    resultado: List[str]
    casamentos: List[str] = field(default_factory=list)   # (só l = 1) quais A → a casaram
    cortes: List[Corte] = field(default_factory=list)     # (só l >= 2) cada k testado


@dataclass
class ResultadoCYK:
    n: int
    tokens: List[str]
    gramatica: Gramatica
    desconhecidos: List[str]                      # símbolos da sentença que não estão em T
    celulas: Dict[Tuple[int, int], Celula]        # chave (l, i)
    passos: List[PassoCYK]
    aceita: bool
    gera_epsilon: bool
    num_arvores: int = 0                          # nº de árvores de derivação (na gramática em FNC)


def _juntar(tokens: List[str]) -> str:
    return "".join(tokens) if all(len(t) == 1 for t in tokens) else " ".join(tokens)


def executar_cyk(g: Gramatica, tokens: List[str], gera_epsilon: bool = False) -> ResultadoCYK:
    n = len(tokens)
    em_ordem = lambda conj: [x for x in g.N if x in conj]
    res = ResultadoCYK(n, tokens, g, [t for t in tokens if t not in g.T], {}, [], False, gera_epsilon)

    if n == 0:                                    # sentença vazia: não há tabela
        res.aceita = gera_epsilon                 # ε ∈ L(G) se S ∈ Ne (flag guardada na simplificação)
        return res

    regras_terminal = [p for p in g.P if len(p.dir) == 1]
    regras_binarias = [p for p in g.P if len(p.dir) == 2]

    cel = res.celulas
    for l in range(1, n + 1):
        for i in range(1, n - l + 2):
            cel[(l, i)] = Celula(i, l)

    # ---- l = 1 : regras A → a --------------------------------------------------------------
    for i in range(1, n + 1):
        c = cel[(1, i)]
        casaram = []
        for p in regras_terminal:
            if p.dir[0] == tokens[i - 1]:
                c.adicionar(p.esq, Origem(terminal=tokens[i - 1]))
                casaram.append(p.esq)
        res.passos.append(PassoCYK("terminal", i, 1, tokens[i - 1], em_ordem(c.conjunto), casamentos=casaram))

    # ---- l >= 2 : combinar duas subcélulas ---------------------------------------------------
    for l in range(2, n + 1):                     # comprimento da subcadeia
        for i in range(1, n - l + 2):             # posição inicial
            c = cel[(l, i)]
            cortes: List[Corte] = []
            for k in range(1, l):                 # ponto de corte: [i, i+k-1] | [i+k, i+l-1]
                esq, dir_ = cel[(k, i)], cel[(l - k, i + k)]
                casamentos = []
                for p in regras_binarias:         # A → B C  com  B ∈ T[i,k]  e  C ∈ T[i+k,l-k]
                    B, C = p.dir
                    if B in esq.conjunto and C in dir_.conjunto:
                        c.adicionar(p.esq, Origem(B=B, C=C, k=k))
                        casamentos.append((p.esq, B, C))
                cortes.append(
                    Corte(k, (i, k, em_ordem(esq.conjunto)), (i + k, l - k, em_ordem(dir_.conjunto)), casamentos)
                )
            res.passos.append(PassoCYK("celula", i, l, _juntar(tokens[i - 1: i - 1 + l]), em_ordem(c.conjunto), cortes=cortes))

    res.aceita = g.S in cel[(n, 1)].conjunto

    # ---- nº de árvores de derivação, por programação dinâmica (só informativo) ----------------
    memo: Dict[Tuple[str, int, int], int] = {}

    def contar(A: str, i: int, l: int) -> int:
        chave = (A, i, l)
        if chave not in memo:
            total = 0
            for o in cel[(l, i)].origens.get(A, []):
                total += 1 if o.terminal is not None else contar(o.B, i, o.k) * contar(o.C, i + o.k, l - o.k)
            memo[chave] = total
        return memo[chave]

    res.num_arvores = contar(g.S, 1, n) if res.aceita else 0
    return res
