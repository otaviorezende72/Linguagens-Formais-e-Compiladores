"""Funções auxiliares dos testes: pipeline completo e "força bruta" para conferir a linguagem."""
from itertools import product

from glc import cyk, fnc
from glc import gramatica as gr
from glc import simplificacao as sp


class Montagem:
    def __init__(self, original, simp, fnc_res):
        self.original, self.simp, self.fnc = original, simp, fnc_res


def montar(texto):
    """Gramática (texto) -> simplificação -> FNC."""
    g = gr.ler_gramatica(texto).gramatica
    simp = sp.simplificar_tudo(g)
    return Montagem(g, simp, fnc.converter_fnc(simp.gramatica))


def reconhecer(m, sentenca):
    tokens = gr.tokenizar_sentenca(sentenca) if isinstance(sentenca, str) else list(sentenca)
    return cyk.executar_cyk(m.fnc.gramatica, tokens, m.simp.gera_epsilon)


def forca_bruta(g, max_len):
    """Todas as sentenças de comprimento <= max_len da gramática ORIGINAL (BFS em formas sentenciais),
    sem usar CYK nem transformações — serve de "gabarito"."""
    saida, vistas, fila = set(), set(), [(g.S,)]
    while fila:
        forma = fila.pop(0)
        if forma in vistas:
            continue
        vistas.add(forma)
        if sum(1 for s in forma if not gr.eh_nao_terminal(s)) > max_len or len(forma) > max_len + 4:
            continue
        idx = next((k for k, s in enumerate(forma) if gr.eh_nao_terminal(s)), None)
        if idx is None:
            saida.add(forma)
            continue
        for p in g.P:
            if p.esq == forma[idx]:
                fila.append(forma[:idx] + p.dir + forma[idx + 1:])
    return saida


def todas_as_cadeias(terminais, max_len):
    for l in range(max_len + 1):
        yield from product(terminais, repeat=l)


def comparar(texto, max_len):
    """Confere CYK == força bruta para TODAS as cadeias até max_len. Devolve a lista de divergências."""
    m = montar(texto)
    gabarito = forca_bruta(m.original, max_len)
    ruins = []
    for w in todas_as_cadeias(m.original.T, max_len):
        obtido = cyk.executar_cyk(m.fnc.gramatica, list(w), m.simp.gera_epsilon).aceita
        esperado = tuple(w) in gabarito
        if obtido != esperado:
            ruins.append(f'"{"".join(w)}": CYK={obtido}, correto={esperado}')
    return ruins
