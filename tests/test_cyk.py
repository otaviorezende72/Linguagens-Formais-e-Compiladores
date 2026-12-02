import unittest

from tests.auxiliares import comparar, montar, reconhecer
from glc import arvore

ANBN = "S -> aSb | ab"


class TestCYK(unittest.TestCase):
    def test_anbn(self):
        m = montar(ANBN)
        self.assertTrue(reconhecer(m, "aabb").aceita)
        self.assertTrue(reconhecer(m, "ab").aceita)
        self.assertFalse(reconhecer(m, "aab").aceita)
        self.assertFalse(reconhecer(m, "ba").aceita)
        self.assertFalse(reconhecer(m, "").aceita)

    def test_tabela_de_aabb(self):
        r = reconhecer(montar(ANBN), "aabb")
        self.assertEqual(len(r.passos), 4 + 3 + 2 + 1)          # n(n+1)/2 células
        self.assertIn("S", r.celulas[(4, 1)].conjunto)

    def test_sentenca_vazia_so_e_aceita_se_epsilon_pertence(self):
        self.assertTrue(reconhecer(montar("S -> aSa | ε"), "").aceita)
        self.assertFalse(reconhecer(montar("S -> aSa | a"), "").aceita)

    def test_simbolo_desconhecido(self):
        r = reconhecer(montar(ANBN), "axb")
        self.assertFalse(r.aceita)
        self.assertEqual(r.desconhecidos, ["x"])

    def test_linguagem_vazia_com_simbolo_inicial_esteril(self):
        m = montar("S -> aSb | A\nA -> aA | B\nB -> bBc | E\nC -> cD | dC\nD -> dC | cd\nE -> eE")
        self.assertTrue(m.simp.linguagem_vazia)
        self.assertFalse(reconhecer(m, "abc").aceita)

    def test_gramatica_ambigua_tem_duas_arvores(self):
        m = montar("E -> E + E | E * E | id")
        r = reconhecer(m, "id + id * id")
        self.assertTrue(r.aceita)
        self.assertEqual(r.num_arvores, 2)
        self.assertEqual(reconhecer(m, "id + id").num_arvores, 1)

    def test_parenteses_com_recursao_a_esquerda(self):
        m = montar("S -> (S) | S+S | S-S | i")
        self.assertTrue(reconhecer(m, "(i+i)+i").aceita)
        self.assertTrue(reconhecer(m, "i+(i-i)").aceita)
        self.assertFalse(reconhecer(m, "(i+i").aceita)
        self.assertFalse(reconhecer(m, "i+").aceita)


class TestEquivalenciaComForcaBruta(unittest.TestCase):
    """O CYK (depois de todas as transformações) tem de concordar com a gramática ORIGINAL em todas as cadeias curtas."""

    CASOS = {
        "a^n b^n": (ANBN, 6),
        "palíndromos (com ε)": ("S -> aSa | bSb | a | b | ε", 6),
        "ε-produções e unitárias": ("S -> XZ | YZ\nX -> + | ε\nY -> - | ε\nZ -> ZZ | 0 | 1", 5),
        "unitárias": ("S -> aSb | A\nA -> aA | B\nB -> bBc | bc", 7),
        "ε-livre": ("S -> bDCe\nD -> dD | ε\nC -> cC | ε", 6),
        "inúteis": ("S -> aA\nA -> a | bB\nB -> b | dD\nC -> cC | c\nD -> dD", 5),
        "parênteses/expressões": ("S -> (S) | S+S | S-S | i", 5),
        "ε em cadeia": ("S -> AB\nA -> B | a\nB -> ε | b", 5),
        "unitárias cíclicas": ("S -> A\nA -> B | a\nB -> A | b", 3),
    }

    def test_todos_os_casos(self):
        for nome, (gramatica, max_len) in self.CASOS.items():
            with self.subTest(nome):
                self.assertEqual(comparar(gramatica, max_len), [])


class TestArvore(unittest.TestCase):
    def test_derivacao_mais_a_esquerda_termina_na_sentenca(self):
        r = reconhecer(montar(ANBN), "aabb")
        linhas = arvore.derivacao_mais_a_esquerda(arvore.construir_arvore(r))
        self.assertEqual(linhas[0][0], "S")
        self.assertEqual(linhas[-1][0], "aabb")
        self.assertTrue(all("→" in regra for _, regra in linhas[1:]))

    def test_sem_arvore_quando_rejeita_ou_vazia(self):
        m = montar(ANBN)
        self.assertIsNone(arvore.construir_arvore(reconhecer(m, "aab")))
        self.assertIsNone(arvore.construir_arvore(reconhecer(montar("S -> aSa | ε"), "")))

    def test_posicionar_folhas_na_ordem_da_sentenca(self):
        no = arvore.construir_arvore(reconhecer(montar(ANBN), "aabb"))
        folhas, altura = arvore.posicionar(no)
        self.assertEqual(folhas, 4)
        terminais = [n.simbolo for n in arvore.percorrer(no) if n.terminal]
        self.assertEqual("".join(terminais), "aabb")
        self.assertGreater(altura, 0)


if __name__ == "__main__":
    unittest.main()
