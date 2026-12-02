import unittest

from glc import fnc
from glc import gramatica as gr
from glc import simplificacao as sp


def ler(texto):
    return gr.ler_gramatica(texto).gramatica


def linhas(g):
    return gr.linhas_gramatica(g)


class TestFNC(unittest.TestCase):
    def test_term_isola_terminais(self):
        r = fnc.converter_fnc(sp.simplificar_tudo(ler("S -> aSb | ab")).gramatica)
        self.assertTrue(r.esta_em_fnc)
        self.assertEqual(linhas(r.gramatica), ["S → X1 Y1 | X1 X2", "Y1 → S X2", "X1 → a", "X2 → b"])

    def test_bin_quebra_producao_longa(self):
        r = fnc.converter_fnc(ler("S -> ABCD\nA -> a\nB -> b\nC -> c\nD -> d"))
        self.assertTrue(r.esta_em_fnc)
        self.assertEqual(linhas(r.gramatica)[:3], ["S → A Y1", "Y1 → B Y2", "Y2 → CD"])

    def test_nao_reaproveita_nomes_do_usuario(self):
        r = fnc.converter_fnc(ler("S -> X1 a b\nX1 -> a"))
        self.assertTrue(r.esta_em_fnc)
        self.assertNotIn("X1 → b", [gr.producao_para_texto(p) for p in r.gramatica.P])

    def test_recusa_epsilon_e_unitarias(self):
        with self.assertRaises(ValueError):
            fnc.converter_fnc(ler("S -> A\nA -> a"))
        with self.assertRaises(ValueError):
            fnc.converter_fnc(ler("S -> ε"))

    def test_esta_em_fnc(self):
        self.assertTrue(fnc.esta_em_fnc(ler("S -> AB | a\nA -> a\nB -> b")))
        self.assertFalse(fnc.esta_em_fnc(ler("S -> aB\nB -> b")))


if __name__ == "__main__":
    unittest.main()
