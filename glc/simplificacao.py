"""
simplificacao.py — Transformações de simplificação de GLC.

    1. Eliminação de símbolos inúteis  (estéreis e inalcançáveis)
    2. Transformação em GLC ε-livre
    3. Remoção de produções simples (unitárias)

Regra de ouro: qualquer que seja a transformação, a LINGUAGEM GERADA continua a mesma.

Cada função devolve a nova gramática E os dados do passo a passo (iterações dos conjuntos,
o que foi removido etc.), para a interface poder mostrar o que aconteceu.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from glc.gramatica import (
    Gramatica,
    Passo,
    Producao,
    dir_para_texto,
    eh_nao_terminal,
    fmt_conjunto,
    montar_gramatica,
    producao_para_texto,
)


@dataclass
class Iteracao:
    entrou: List[str]       # símbolos que entraram no conjunto nesta iteração
    conjunto: List[str]     # conjunto completo após a iteração


def _em_ordem(g: Gramatica, conjunto) -> List[str]:
    """Não-terminais do conjunto, na ordem de N (para a saída ficar estável)."""
    return [x for x in g.N if x in conjunto]


def _linhas_iteracao(nome: str, inicio: str, iteracoes: List[Iteracao]) -> List[str]:
    """Linhas "Nf0 = ∅", "Nf1 = {A}   (entrou: A)"... usadas no passo a passo."""
    linhas = [f"{nome}0 = {inicio}"]
    for i, it in enumerate(iteracoes, start=1):
        linhas.append(f"{nome}{i} = {fmt_conjunto(it.conjunto)}   (entrou: {', '.join(it.entrou)})")
    return linhas


# =========================================================================== #
#  1a) Símbolos ESTÉREIS: não geram nenhuma sequência de terminais.
#      Nf = conjunto dos não-terminais FÉRTEIS (que geram terminais).
#      Nf0 = ∅ ; repita: se A → α e todo símbolo de α é terminal ou está em Nf, A entra em Nf.
# =========================================================================== #
@dataclass
class ResEstereis:
    gramatica: Gramatica
    iteracoes: List[Iteracao]
    ferteis: List[str]
    removidos: List[str]
    linguagem_vazia: bool


def eliminar_estereis(g: Gramatica) -> ResEstereis:
    ferteis: set = set()
    iteracoes: List[Iteracao] = []
    while True:
        novos: List[str] = []
        for p in g.P:
            if p.esq in ferteis or p.esq in novos:
                continue
            if all(not eh_nao_terminal(s) or s in ferteis for s in p.dir):
                novos.append(p.esq)
        if not novos:
            break
        ferteis.update(novos)
        iteracoes.append(Iteracao(novos, _em_ordem(g, ferteis)))

    vazia = g.S not in ferteis
    if vazia:
        P2: List[Producao] = []
    else:
        P2 = [p for p in g.P if p.esq in ferteis and all(not eh_nao_terminal(s) or s in ferteis for s in p.dir)]
    removidos = [x for x in g.N if x not in ferteis]
    return ResEstereis(montar_gramatica(P2, g.S), iteracoes, _em_ordem(g, ferteis), removidos, vazia)


# =========================================================================== #
#  1b) Símbolos INALCANÇÁVEIS: não aparecem em nenhuma forma sentencial derivada de S.
#      Vi0 = {S} ; repita: se A ∈ Vi e A → α, todos os símbolos de α entram em Vi.
# =========================================================================== #
@dataclass
class ResInalcancaveis:
    gramatica: Gramatica
    iteracoes: List[Iteracao]
    alcancaveis: List[str]
    removidos_N: List[str]
    removidos_T: List[str]


def eliminar_inalcancaveis(g: Gramatica) -> ResInalcancaveis:
    vi: List[str] = [g.S]
    iteracoes: List[Iteracao] = []
    while True:
        novos: List[str] = []
        for p in g.P:
            if p.esq not in vi:
                continue
            for s in p.dir:
                if s not in vi and s not in novos:
                    novos.append(s)
        if not novos:
            break
        vi.extend(novos)
        iteracoes.append(Iteracao(novos, list(vi)))

    P2 = [p for p in g.P if p.esq in vi]
    return ResInalcancaveis(
        montar_gramatica(P2, g.S),
        iteracoes,
        vi,
        [x for x in g.N if x not in vi],
        [x for x in g.T if x not in vi],
    )


def _passos_inuteis(g: Gramatica, rotulo: str) -> Tuple[List[Passo], Gramatica, bool, bool]:
    """Executa 1a e 1b e devolve (passos, nova gramática, algo mudou?, linguagem vazia?)."""
    a = eliminar_estereis(g)
    passo_a = Passo(
        "estereis",
        f"{rotulo}Símbolos estéreis",
        [
            "Estéril = não gera nenhuma sequência de terminais.",
            "Algoritmo: Nf0 = ∅; repita: se existe A → α em que todo símbolo de α é terminal ou já está em Nf, "
            "então A entra em Nf. Pare quando Nf não mudar.",
            "Tudo que não está em Nf é estéril; removemos esses não-terminais e as produções que os usam.",
        ],
        _linhas_iteracao("Nf", "∅", a.iteracoes)
        + [f"Estéreis removidos: {fmt_conjunto(a.removidos)}"]
        + ([f"O símbolo inicial {g.S} é estéril  ⇒  L(G) = ∅ (a linguagem é vazia)."] if a.linguagem_vazia else []),
        a.gramatica,
    )
    b = eliminar_inalcancaveis(a.gramatica)
    passo_b = Passo(
        "inalcancaveis",
        f"{rotulo}Símbolos inalcançáveis",
        [
            "Inalcançável = não aparece em nenhuma forma sentencial derivada de S.",
            "Algoritmo: Vi0 = {S}; repita: se A ∈ Vi e existe A → α, todos os símbolos de α entram em Vi. "
            "Pare quando Vi não mudar.",
            "Tudo que não está em Vi é inalcançável e é removido.",
        ],
        _linhas_iteracao("Vi", "{" + g.S + "}", b.iteracoes)
        + [f"Inalcançáveis removidos: {fmt_conjunto(b.removidos_N + b.removidos_T)}"],
        b.gramatica,
    )
    mudou = bool(a.removidos or b.removidos_N or b.removidos_T)
    return [passo_a, passo_b], b.gramatica, mudou, a.linguagem_vazia


# =========================================================================== #
#  2) GLC ε-LIVRE: remove as produções A → ε.
#     Ne = não-terminais que derivam ε.
#     Ne0 = ∅ ; repita: se A → α e todo símbolo de α está em Ne (ou α = ε), A entra em Ne.
#     Para cada produção, gera todas as variações apagando qualquer subconjunto de símbolos de Ne
#     (descartando a variação vazia). Se S ∈ Ne, então ε ∈ L(G): guardamos isso numa flag.
# =========================================================================== #
@dataclass
class ResEpsilon:
    gramatica: Gramatica
    iteracoes: List[Iteracao]
    ne: List[str]
    expansoes: List[Tuple[Producao, List[Tuple[str, ...]]]]   # (produção original, variações geradas)
    removidas: List[Producao]                                 # as produções A → ε
    gera_epsilon: bool


def eliminar_epsilon(g: Gramatica) -> ResEpsilon:
    ne: set = set()
    iteracoes: List[Iteracao] = []
    while True:
        novos: List[str] = []
        for p in g.P:
            if p.esq in ne or p.esq in novos:
                continue
            if all(eh_nao_terminal(s) and s in ne for s in p.dir):   # vale também para dir = () (ε)
                novos.append(p.esq)
        if not novos:
            break
        ne.update(novos)
        iteracoes.append(Iteracao(novos, _em_ordem(g, ne)))

    P2: List[Producao] = []
    expansoes = []
    for p in g.P:
        if not p.dir:           # A → ε : simplesmente não entra na nova gramática
            continue
        posicoes = [i for i, s in enumerate(p.dir) if eh_nao_terminal(s) and s in ne]
        variacoes: List[Tuple[str, ...]] = []
        # cada "máscara" escolhe quais símbolos anuláveis serão apagados (bit 0 = primeiro anulável)
        for mascara in range(1 << len(posicoes)):
            apagar = {posicoes[b] for b in range(len(posicoes)) if mascara >> b & 1}
            nova = tuple(s for i, s in enumerate(p.dir) if i not in apagar)
            if nova:            # descarta a variação vazia (seria A → ε)
                variacoes.append(nova)
        P2.extend(Producao(p.esq, v) for v in variacoes)
        if posicoes:
            expansoes.append((p, variacoes))

    removidas = [p for p in g.P if not p.dir]
    return ResEpsilon(montar_gramatica(P2, g.S), iteracoes, _em_ordem(g, ne), expansoes, removidas, g.S in ne)


# =========================================================================== #
#  3) PRODUÇÕES SIMPLES (unitárias): A → B com A, B ∈ N.   Pré-requisito: GLC ε-livre.
#     Unit(A) = {A} ∪ {B | A ⇒* B usando só produções unitárias}.
#     Nova P: para cada A e cada B ∈ Unit(A), toda produção NÃO-unitária B → α vira A → α.
# =========================================================================== #
def _eh_unitaria(p: Producao) -> bool:
    return len(p.dir) == 1 and eh_nao_terminal(p.dir[0])


@dataclass
class ResSimples:
    gramatica: Gramatica
    fecho: Dict[str, List[str]]          # Unit(A) para cada A
    removidas: List[Producao]            # as produções unitárias eliminadas


def eliminar_simples(g: Gramatica) -> ResSimples:
    if any(not p.dir for p in g.P):
        raise ValueError("eliminar_simples exige uma gramática ε-livre (aplique eliminar_epsilon antes).")
    fecho: Dict[str, List[str]] = {}
    for A in g.N:
        conj = [A]
        k = 0
        while k < len(conj):                      # busca em largura pelas unitárias
            for p in g.P:
                if p.esq == conj[k] and _eh_unitaria(p) and p.dir[0] not in conj:
                    conj.append(p.dir[0])
            k += 1
        fecho[A] = conj

    P2: List[Producao] = []
    for A in g.N:
        for B in fecho[A]:
            for p in g.P:
                if p.esq == B and not _eh_unitaria(p):
                    P2.append(Producao(A, p.dir))
    return ResSimples(montar_gramatica(P2, g.S), fecho, [p for p in g.P if _eh_unitaria(p)])


# =========================================================================== #
#  Pipeline completo, na ordem clássica
# =========================================================================== #
@dataclass
class ResSimplificacao:
    gramatica: Gramatica
    gera_epsilon: bool          # ε ∈ L(G)?  (a GLC ε-livre não consegue gerar ε, então guardamos a flag)
    linguagem_vazia: bool       # L(G) = ∅ ?
    passos: List[Passo]


def simplificar_tudo(g: Gramatica) -> ResSimplificacao:
    passos: List[Passo] = []
    atual = g
    gera_epsilon = False

    # 1. símbolos inúteis
    p_inuteis, atual, _, vazia = _passos_inuteis(atual, "1. Eliminação de símbolos inúteis — ")
    passos.extend(p_inuteis)

    # 2. ε-livre
    e = eliminar_epsilon(atual)
    detalhes = _linhas_iteracao("Ne", "∅", e.iteracoes)
    detalhes.append(
        "Produções A → ε removidas: " + (", ".join(producao_para_texto(p) for p in e.removidas) or "nenhuma")
    )
    for original, variacoes in e.expansoes:
        detalhes.append(f"{producao_para_texto(original)}   ⇒   " + " | ".join(dir_para_texto(v) for v in variacoes))
    if e.gera_epsilon:
        detalhes.append(
            f"{atual.S} ∈ Ne  ⇒  ε ∈ L(G). A sentença vazia fica guardada numa flag (a GLC ε-livre não pode gerá-la)."
        )
    passos.append(
        Passo(
            "epsilon",
            "2. Transformação em GLC ε-livre",
            [
                "Ne = conjunto dos não-terminais que derivam a sentença vazia (direta ou indiretamente).",
                "Mantemos todas as produções, exceto as que derivam ε; para cada ocorrência de um símbolo de Ne "
                "no lado direito, duplicamos a regra sem ele.",
            ],
            detalhes,
            e.gramatica,
        )
    )
    atual, gera_epsilon = e.gramatica, e.gera_epsilon
    # apagar ε-produções pode deixar não-terminais sem regras: reaplica a limpeza (só mostra se mudar algo)
    extra, g_limpa, mudou, _ = _passos_inuteis(atual, "Limpeza após ε-livre — ")
    if mudou:
        passos.extend(extra)
        atual = g_limpa

    # 3. produções simples
    s = eliminar_simples(atual)
    passos.append(
        Passo(
            "simples",
            "3. Remoção de produções simples",
            [
                "Produção simples (unitária) tem a forma A → B, com A e B não-terminais. "
                "A gramática já precisa ser ε-livre.",
                "Para cada A, calculamos Unit(A) = os não-terminais alcançáveis só por produções unitárias; "
                "depois A recebe todas as produções NÃO-unitárias de cada B ∈ Unit(A).",
            ],
            [f"Unit({A}) = {fmt_conjunto(s.fecho[A])}" for A in atual.N]
            + ["Produções unitárias removidas: " + (", ".join(producao_para_texto(p) for p in s.removidas) or "nenhuma")],
            s.gramatica,
        )
    )
    atual = s.gramatica
    extra, g_limpa, mudou, _ = _passos_inuteis(atual, "Limpeza após produções simples — ")
    if mudou:
        passos.extend(extra)
        atual = g_limpa

    return ResSimplificacao(atual, gera_epsilon, vazia, passos)
