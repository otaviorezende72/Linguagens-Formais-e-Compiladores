"""
fnc.py — Forma Normal de Chomsky (FNC).

O CYK só funciona com gramáticas em que TODA produção tem um destes dois formatos:
      A → B C      (dois não-terminais)
      A → a        (um terminal)

Pré-requisito: a gramática já passou pelas transformações de simplificação
(sem símbolos inúteis, ε-livre e sem produções simples). Sobram dois problemas:

  TERM — produção com 2+ símbolos que contém terminal:   A → aB    vira   A → X1 B   e   X1 → a
  BIN  — produção com 3+ símbolos:                       A → B C D  vira   A → B Y1   e   Y1 → C D
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from glc.gramatica import Gramatica, Passo, Producao, eh_nao_terminal, montar_gramatica, producao_para_texto


def esta_em_fnc(g: Gramatica) -> bool:
    """Toda produção é A → BC ou A → a ?"""
    for p in g.P:
        um_terminal = len(p.dir) == 1 and not eh_nao_terminal(p.dir[0])
        dois_nao_terminais = len(p.dir) == 2 and all(eh_nao_terminal(s) for s in p.dir)
        if not (um_terminal or dois_nao_terminais):
            return False
    return True


@dataclass
class ResFNC:
    gramatica: Gramatica
    passos: List[Passo]
    esta_em_fnc: bool
    mapa_terminais: Dict[str, str]      # terminal -> não-terminal Xi que o substitui


def converter_fnc(g: Gramatica) -> ResFNC:
    if any(not p.dir or (len(p.dir) == 1 and eh_nao_terminal(p.dir[0])) for p in g.P):
        raise ValueError("converter_fnc exige uma gramática ε-livre e sem produções simples (rode a simplificação antes).")

    usados = set(g.N)

    def novo_nome(prefixo: str) -> str:
        """X1, X2... (ou Y1, Y2...) pulando os nomes que já existem na gramática."""
        i = 1
        while f"{prefixo}{i}" in usados:
            i += 1
        usados.add(f"{prefixo}{i}")
        return f"{prefixo}{i}"

    passos: List[Passo] = []

    # ---- TERM: isolar terminais em produções com 2+ símbolos -------------------------------
    mapa: Dict[str, str] = {}
    P1: List[Producao] = []
    alteracoes: List[str] = []
    for p in g.P:
        if len(p.dir) >= 2 and any(not eh_nao_terminal(s) for s in p.dir):
            nova = []
            for s in p.dir:
                if eh_nao_terminal(s):
                    nova.append(s)
                else:
                    if s not in mapa:
                        mapa[s] = novo_nome("X")
                    nova.append(mapa[s])
            q = Producao(p.esq, tuple(nova))
            P1.append(q)
            alteracoes.append(f"{producao_para_texto(p)}   ⇒   {producao_para_texto(q)}")
        else:
            P1.append(p)
    P1.extend(Producao(X, (a,)) for a, X in mapa.items())
    g1 = montar_gramatica(P1, g.S)
    passos.append(
        Passo(
            "fnc-term",
            "4. FNC — isolar terminais (TERM)",
            [
                "Em toda produção com 2 ou mais símbolos, cada terminal a é trocado por um novo não-terminal Xi, "
                "e criamos Xi → a.",
                "Assim, produções com mais de um símbolo passam a ter apenas não-terminais; "
                "terminais só aparecem em produções A → a.",
            ],
            ([f'{X} substitui o terminal "{a}"   (nova regra {X} → {a})' for a, X in mapa.items()]
             or ["Nenhum terminal precisou ser isolado."]) + alteracoes,
            g1,
        )
    )

    # ---- BIN: quebrar produções com 3+ símbolos em produções de 2 --------------------------
    P2: List[Producao] = []
    quebras: List[str] = []
    for p in g1.P:
        if len(p.dir) <= 2:
            P2.append(p)
            continue
        saida: List[Producao] = []
        esq = p.esq
        for i in range(len(p.dir) - 2):
            Y = novo_nome("Y")
            saida.append(Producao(esq, (p.dir[i], Y)))
            esq = Y
        saida.append(Producao(esq, (p.dir[-2], p.dir[-1])))
        P2.extend(saida)
        quebras.append(f"{producao_para_texto(p)}   ⇒   " + " ;  ".join(producao_para_texto(q) for q in saida))
    g2 = montar_gramatica(P2, g1.S)
    passos.append(
        Passo(
            "fnc-bin",
            "4. FNC — quebrar produções longas (BIN)",
            [
                "Produção com k ≥ 3 símbolos  A → B1 B2 … Bk  vira uma cadeia de produções binárias:  "
                "A → B1 Y1 ,  Y1 → B2 Y2 , … ,  Yk-2 → Bk-1 Bk."
            ],
            quebras or ["Nenhuma produção com mais de 2 símbolos."],
            g2,
        )
    )
    return ResFNC(g2, passos, esta_em_fnc(g2), mapa)
