import unittest

from glc import gramatica as gr
from glc import simplificacao as sp


def ler(texto):
    return gr.ler_gramatica(texto).gramatica


def linhas(g):
    return gr.linhas_gramatica(g)


class TestSimbolosInuteis(unittest.TestCase):
    """Eliminação de símbolos estéreis e inalcançáveis."""

    EXEMPLO = "S -> aA\nA -> a | bB\nB -> b | dD\nC -> cC | c\nD -> dD"

    def test_estereis_removem_D(self):
        r = sp.eliminar_estereis(ler(self.EXEMPLO))
        self.assertEqual(r.removidos, ["D"])
        self.assertEqual(linhas(r.gramatica), ["S → aA", "A → a | bB", "B → b", "C → cC | c"])
        self.assertEqual(r.gramatica.T, ["a", "b", "c"])        # o terminal d deixa de existir

    def test_inalcancaveis_removem_C(self):
        g1 = sp.eliminar_estereis(ler(self.EXEMPLO)).gramatica
        r = sp.eliminar_inalcancaveis(g1)
        self.assertEqual(r.removidos_N, ["C"])
        self.assertEqual(r.removidos_T, ["c"])
        self.assertEqual(linhas(r.gramatica), ["S → aA", "A → a | bB", "B → b"])

    def test_simbolo_inicial_esteril_significa_linguagem_vazia(self):
        r = sp.eliminar_estereis(ler("S -> aS"))
        self.assertTrue(r.linguagem_vazia)
        self.assertEqual(r.gramatica.P, [])

    def test_simbolo_inicial_esteril_da_linguagem_vazia(self):
        g = ler("S -> aSb | A\nA -> aA | B\nB -> bBc | E\nC -> cD | dC\nD -> dC | cd\nE -> eE")
        r = sp.eliminar_estereis(g)
        # C e D são férteis (D → cd); os estéreis são S, A, B e E — e como S é estéril, L(G) = ∅
        self.assertEqual(r.removidos, ["S", "A", "B", "E"])
        self.assertTrue(r.linguagem_vazia)


class TestEpsilonLivre(unittest.TestCase):
    """Transformação em GLC ε-livre."""

    def test_exemplo_1(self):
        r = sp.eliminar_epsilon(ler("S -> aB\nB -> bB | ε"))
        self.assertEqual(r.ne, ["B"])
        self.assertEqual(linhas(r.gramatica), ["S → aB | a", "B → bB | b"])
        self.assertFalse(r.gera_epsilon)

    def test_exemplo_2_ordem_das_variacoes(self):
        r = sp.eliminar_epsilon(ler("S -> bDCe\nD -> dD | ε\nC -> cC | ε"))
        self.assertEqual(r.ne, ["D", "C"])
        self.assertEqual(linhas(r.gramatica), ["S → bDCe | bCe | bDe | be", "D → dD | d", "C → cC | c"])

    def test_S_em_Ne_marca_gera_epsilon(self):
        r = sp.eliminar_epsilon(ler("S -> aSa | ε"))
        self.assertTrue(r.gera_epsilon)
        self.assertEqual(linhas(r.gramatica), ["S → aSa | aa"])

    def test_Ne_e_transitivo(self):
        r = sp.eliminar_epsilon(ler("S -> AB\nA -> B\nB -> ε | b"))
        self.assertEqual(r.ne, ["S", "A", "B"])      # S → AB com A e B em Ne


class TestProducoesSimples(unittest.TestCase):
    """Remoção de produções simples."""

    def test_exemplo_1(self):
        r = sp.eliminar_simples(ler("S -> bS | A\nA -> aA | a"))
        self.assertEqual(linhas(r.gramatica), ["S → bS | aA | a", "A → aA | a"])

    def test_exemplo_2_fecho_transitivo(self):
        r = sp.eliminar_simples(ler("S -> aSb | A\nA -> aA | B\nB -> bBc | bc"))
        self.assertEqual(r.fecho["S"], ["S", "A", "B"])
        self.assertEqual(linhas(r.gramatica), ["S → aSb | aA | bBc | bc", "A → aA | bBc | bc", "B → bBc | bc"])

    def test_exige_gramatica_epsilon_livre(self):
        with self.assertRaises(ValueError):
            sp.eliminar_simples(ler("S -> A\nA -> ε"))

    def test_ciclo_de_unitarias_termina(self):
        r = sp.eliminar_simples(ler("S -> A\nA -> B | a\nB -> A | b"))
        self.assertEqual(r.fecho["A"], ["A", "B"])

    def test_pipeline_completo_epsilon_e_unitarias(self):
        out = sp.simplificar_tudo(ler("S -> XZ | YZ\nX -> + | ε\nY -> - | ε\nZ -> ZZ | 0 | 1"))
        # ε-livre: S → XZ | Z | YZ ;  depois a unitária S → Z vira ZZ | 0 | 1
        self.assertEqual(linhas(out.gramatica), ["S → XZ | YZ | ZZ | 0 | 1", "X → +", "Y → -", "Z → ZZ | 0 | 1"])
        self.assertFalse(out.gera_epsilon)


if __name__ == "__main__":
    unittest.main()
