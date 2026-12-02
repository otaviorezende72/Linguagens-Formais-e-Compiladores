"""
gramatica.py — Representação, leitura (parser) e impressão de gramáticas.

Notação formal:   G = (N, T, P, S)
    N = não-terminais, T = terminais, P = produções, S = símbolo inicial.

Convenções de escrita:
  - Não-terminal   = letra MAIÚSCULA, opcionalmente seguida de dígitos e/ou apóstrofos (S, A, E', T1)
  - Terminal       = qualquer outro símbolo (a, b, 0, +, (, ), ...)
  - Sentença vazia = ε   (também aceitamos: eps, epsilon, &)
  - SEM espaços  -> a produção é lida caractere a caractere:   aSb  =  a  S  b
  - COM espaços  -> cada palavra é um símbolo:   E + E | id     (permite terminais de várias letras)
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, List, NamedTuple, Optional, Tuple

EPS = "ε"

_RE_NAO_TERMINAL = re.compile(r"^[A-Z][0-9]*'*$")
_RE_SETA = re.compile(r"->|→|=>")
_RE_SIMBOLO = re.compile(r"[A-Z][0-9]*'*|.", re.DOTALL)  # "E'" é UM símbolo; "aSb" são três
_PALAVRAS_EPSILON = {"ε", "eps", "epsilon", "&", "λ"}


# --------------------------------------------------------------------------- #
#  Estruturas de dados
# --------------------------------------------------------------------------- #
class Producao(NamedTuple):
    """Uma produção  esq → dir.  `dir` é uma tupla de símbolos; a tupla vazia () significa ε."""

    esq: str
    dir: Tuple[str, ...]


@dataclass
class Gramatica:
    """G = (N, T, P, S)."""

    N: List[str]            # não-terminais (S sempre primeiro)
    T: List[str]            # terminais
    P: List[Producao]       # produções
    S: str                  # símbolo inicial

    def producoes_de(self, A: str) -> List[Producao]:
        return [p for p in self.P if p.esq == A]


@dataclass
class Passo:
    """Um passo explicável de um algoritmo — é o que a interface mostra ao usuário."""

    id: str
    titulo: str
    explicacao: List[str]               # parágrafos com a teoria do passo
    detalhes: List[str]                 # linhas "mono": iterações, conjuntos, regras alteradas...
    gramatica: Optional[Gramatica] = None   # gramática resultante após o passo


@dataclass
class ResultadoLeitura:
    ok: bool
    erros: List[str]
    avisos: List[str]
    gramatica: Optional[Gramatica]


# --------------------------------------------------------------------------- #
#  Classificação de símbolos e tokenização
# --------------------------------------------------------------------------- #
def eh_nao_terminal(simbolo: str) -> bool:
    return bool(_RE_NAO_TERMINAL.match(simbolo))


def _eh_epsilon(texto: str) -> bool:
    return texto.strip().lower() in _PALAVRAS_EPSILON


def tokenizar_direita(texto: str, espacada: bool) -> Optional[Tuple[str, ...]]:
    """Quebra UMA alternativa do lado direito em símbolos.  None = alternativa vazia; () = ε."""
    t = texto.strip()
    if t == "":
        return None
    if _eh_epsilon(t):
        return ()
    if espacada:
        return tuple(t.split())
    return tuple(_RE_SIMBOLO.findall(t))


def tokenizar_sentenca(texto: str) -> List[str]:
    """Quebra a sentença de entrada em terminais (com espaços = palavra a palavra)."""
    t = texto.strip()
    if t == "" or _eh_epsilon(t):
        return []
    if re.search(r"\s", t):
        return t.split()
    return list(t)


def montar_gramatica(producoes: Iterable[Producao], S: str) -> Gramatica:
    """Cria a gramática sem produções repetidas, calculando N e T a partir das produções."""
    P: List[Producao] = []
    vistas = set()
    for p in producoes:
        p = Producao(p.esq, tuple(p.dir))
        if p not in vistas:
            vistas.add(p)
            P.append(p)

    N = [S]
    T: List[str] = []
    for p in P:
        if p.esq not in N:
            N.append(p.esq)
    for p in P:
        for s in p.dir:
            if eh_nao_terminal(s):
                if s not in N:
                    N.append(s)
            elif s not in T:
                T.append(s)
    return Gramatica(N, T, P, S)


# --------------------------------------------------------------------------- #
#  Leitura do texto digitado pelo usuário
# --------------------------------------------------------------------------- #
def _eh_comentario_ou_vazia(linha: str) -> bool:
    return linha == "" or linha.startswith("#") or linha.startswith("//")


def _usa_modo_com_espacos(linhas: List[str]) -> bool:
    """O modo vale para a gramática inteira: se alguma alternativa tem espaço ENTRE símbolos
    (ex.: "E + E"), todas as alternativas passam a ser lidas palavra por palavra."""
    for bruta in linhas:
        linha = bruta.strip()
        if _eh_comentario_ou_vazia(linha):
            continue
        m = _RE_SETA.search(linha)
        direita = linha[m.end():] if m else linha.lstrip("|")
        if any(re.search(r"\S\s+\S", alt.strip()) for alt in direita.split("|")):
            return True
    return False


def ler_gramatica(texto: str, simbolo_inicial: str = "") -> ResultadoLeitura:
    """Lê as produções digitadas.  Nunca lança exceção: devolve `erros` em português."""
    erros: List[str] = []
    avisos: List[str] = []
    producoes: List[Producao] = []
    ultimo_esq: Optional[str] = None
    linhas = texto.splitlines()
    espacada = _usa_modo_com_espacos(linhas)

    for numero, bruta in enumerate(linhas, start=1):
        linha = bruta.strip()
        if _eh_comentario_ou_vazia(linha):
            continue

        if linha.startswith("|"):  # continuação:   | outra alternativa
            if ultimo_esq is None:
                erros.append(f'Linha {numero}: "|" sem uma produção anterior.')
                continue
            esq, direita = ultimo_esq, linha[1:]
        else:
            m = _RE_SETA.search(linha)
            if not m:
                erros.append(f"Linha {numero}: falta a seta (->, → ou =>) entre os lados esquerdo e direito.")
                continue
            esq, direita = linha[: m.start()].strip(), linha[m.end():]
            if not eh_nao_terminal(esq):
                erros.append(
                    f'Linha {numero}: o lado esquerdo "{esq}" precisa ser exatamente UM não-terminal '
                    f"(ex.: S, A, E'). Caso contrário a gramática não é livre de contexto — "
                    f'por exemplo, "DD -> dDD" não é uma GLC.'
                )
                continue
            ultimo_esq = esq

        for alternativa in direita.split("|"):
            simbolos = tokenizar_direita(alternativa, espacada)
            if simbolos is None:
                erros.append(f'Linha {numero}: alternativa vazia em "{esq}". Use ε para a sentença vazia.')
            else:
                producoes.append(Producao(esq, simbolos))

    if not erros and not producoes:
        erros.append("Nenhuma produção encontrada. Digite pelo menos uma regra, ex.: S -> aSb | ab")

    inicial = simbolo_inicial.strip()
    if not erros:
        if not inicial:
            inicial = producoes[0].esq
        elif not eh_nao_terminal(inicial) or not any(p.esq == inicial for p in producoes):
            erros.append(f'O símbolo inicial "{inicial}" não é o lado esquerdo de nenhuma produção.')
    if erros:
        return ResultadoLeitura(False, erros, avisos, None)

    g = montar_gramatica(producoes, inicial)
    com_regras = {p.esq for p in g.P}
    for A in g.N:
        if A not in com_regras:
            avisos.append(f"O não-terminal {A} aparece nas produções mas não tem regras próprias (será eliminado como estéril).")
    return ResultadoLeitura(True, erros, avisos, g)


# --------------------------------------------------------------------------- #
#  Impressão
# --------------------------------------------------------------------------- #
def fmt_conjunto(itens: Iterable[str]) -> str:
    itens = list(itens)
    return "{" + ", ".join(itens) + "}" if itens else "∅"


def dir_para_texto(direita: Tuple[str, ...]) -> str:
    """Lado direito como texto. Só junta os símbolos sem espaço quando dá para ler de volta sem ambiguidade."""
    if not direita:
        return EPS
    precisa_espaco = any(len(s) > 1 for s in direita) or any(
        i > 0 and eh_nao_terminal(direita[i - 1]) and re.fullmatch(r"[0-9']", s) for i, s in enumerate(direita)
    )
    return (" " if precisa_espaco else "").join(direita)


def producao_para_texto(p: Producao) -> str:
    return f"{p.esq} → {dir_para_texto(p.dir)}"


def linhas_gramatica(g: Gramatica) -> List[str]:
    """Linhas "A → α | β" agrupadas por lado esquerdo, na ordem de N (S primeiro)."""
    linhas = []
    for A in g.N:
        alternativas = [dir_para_texto(p.dir) for p in g.P if p.esq == A]
        if alternativas:
            linhas.append(f"{A} → {' | '.join(alternativas)}")
    return linhas


def notacao_formal(g: Gramatica) -> str:
    """G = ({N}, {T}, P, S) — a notação formal da gramática."""
    return f"G = ({fmt_conjunto(g.N)}, {fmt_conjunto(g.T)}, P, {g.S})"
