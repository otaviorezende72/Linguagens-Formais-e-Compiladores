"""
arvore.py — Árvore de derivação a partir da tabela do CYK.

Cada célula guarda "de onde veio" cada não-terminal (A veio de B C com corte k). Seguindo esses
ponteiros a partir de S ∈ T[1,n] reconstruímos UMA árvore de derivação. Depois geramos a
derivação mais à esquerda (Leftmost Derivation).

Atenção: a árvore é da gramática EM FNC (equivalente à original, mas com símbolos extras X1, Y1...).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from glc.cyk import ResultadoCYK
from glc.gramatica import dir_para_texto


@dataclass
class No:
    simbolo: str
    filhos: List["No"] = field(default_factory=list)
    terminal: bool = False
    x: float = 0.0          # posição horizontal (em "colunas de folha") — preenchida por posicionar()
    nivel: int = 0          # profundidade — preenchida por posicionar()


def construir_arvore(res: ResultadoCYK) -> Optional[No]:
    """Árvore da primeira derivação encontrada. None se a sentença foi rejeitada (ou é vazia)."""
    if not res.aceita or res.n == 0:
        return None

    def construir(A: str, i: int, l: int) -> No:
        o = res.celulas[(l, i)].origens[A][0]
        if o.terminal is not None:
            return No(A, [No(o.terminal, [], True)])
        return No(A, [construir(o.B, i, o.k), construir(o.C, i + o.k, l - o.k)])

    return construir(res.gramatica.S, 1, res.n)


def derivacao_mais_a_esquerda(arvore: No) -> List[Tuple[str, Optional[str]]]:
    """Lista de (forma sentencial, regra aplicada). A 1ª linha é só o símbolo inicial."""
    texto = lambda forma: dir_para_texto(tuple(n.simbolo for n in forma))
    fronteira = [arvore]
    linhas: List[Tuple[str, Optional[str]]] = [(texto(fronteira), None)]
    while True:
        # o não-terminal mais à esquerda é o primeiro nó que ainda não é folha terminal
        idx = next((k for k, n in enumerate(fronteira) if not n.terminal), None)
        if idx is None:
            break
        no = fronteira[idx]
        fronteira = fronteira[:idx] + no.filhos + fronteira[idx + 1:]
        regra = f"{no.simbolo} → {dir_para_texto(tuple(f.simbolo for f in no.filhos))}"
        linhas.append((texto(fronteira), regra))
    return linhas


def posicionar(arvore: No) -> Tuple[int, int]:
    """Calcula x (folhas igualmente espaçadas) e nível de cada nó. Devolve (nº de folhas, altura)."""
    folhas = 0
    altura = 0

    def visitar(no: No, nivel: int) -> None:
        nonlocal folhas, altura
        no.nivel = nivel
        altura = max(altura, nivel)
        if not no.filhos:
            no.x = float(folhas)
            folhas += 1
        else:
            for f in no.filhos:
                visitar(f, nivel + 1)
            no.x = (no.filhos[0].x + no.filhos[-1].x) / 2

    visitar(arvore, 0)
    return folhas, altura


def percorrer(arvore: No):
    """Gera todos os nós (pré-ordem)."""
    yield arvore
    for f in arvore.filhos:
        yield from percorrer(f)
