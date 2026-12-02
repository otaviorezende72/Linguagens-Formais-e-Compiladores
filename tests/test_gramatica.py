import unittest

from glc import gramatica as gr


def linhas(g):
    return gr.linhas_gramatica(g)


class TestLeitura(unittest.TestCase):
    def test_alternativas_epsilon_e_continuacao(self):
        r = gr.ler_gramatica("S -> aSb | ε\n| ab")
        self.assertTrue(r.ok)
        self.assertEqual(linhas(r.gramatica), ["S → aSb | ε | ab"])
        self.assertEqual(gr.notacao_formal(r.gramatica), "G = ({S}, {a, b}, P, S)")

    def test_nao_terminais_com_apostrofo_e_digitos(self):
        r = gr.ler_gramatica("E -> TE'\nE' -> +TE' | ε\nT -> a")
        self.assertTrue(r.ok)
        self.assertEqual(r.gramatica.N, ["E", "E'", "T"])
        self.assertEqual(r.gramatica.T, ["+", "a"])

    def test_modo_com_espacos_permite_terminal_id(self):
        r = gr.ler_gramatica("E -> E + E | E * E | id")
        self.assertEqual(r.gramatica.T, ["+", "*", "id"])
        self.assertEqual(gr.tokenizar_sentenca("id + id * id"), ["id", "+", "id", "*", "id"])
        self.assertEqual(gr.tokenizar_sentenca("abc"), ["a", "b", "c"])
        self.assertEqual(gr.tokenizar_sentenca("ε"), [])

    def test_comentario_com_espacos_nao_ativa_modo_com_espacos(self):
        r = gr.ler_gramatica("# isto é um comentário longo\nS -> ab")
        self.assertEqual(r.gramatica.T, ["a", "b"])

    def test_rejeita_lado_esquerdo_que_nao_e_um_nao_terminal(self):
        r = gr.ler_gramatica("DD -> dDD")
        self.assertFalse(r.ok)
        self.assertIn("livre de contexto", r.erros[0])

    def test_erros_comuns(self):
        self.assertFalse(gr.ler_gramatica("S aSb").ok)             # sem seta
        self.assertFalse(gr.ler_gramatica("S -> a |").ok)          # alternativa vazia
        self.assertFalse(gr.ler_gramatica("S -> a", "X").ok)       # inicial inexistente
        self.assertFalse(gr.ler_gramatica("   ").ok)               # nada digitado
        self.assertFalse(gr.ler_gramatica("| a").ok)               # | sem produção anterior

    def test_simbolo_inicial_escolhido(self):
        r = gr.ler_gramatica("A -> a\nB -> b", "B")
        self.assertEqual(r.gramatica.S, "B")
        self.assertEqual(r.gramatica.N[0], "B")

    def test_aviso_para_nao_terminal_sem_regras(self):
        r = gr.ler_gramatica("S -> aB")
        self.assertTrue(r.ok)
        self.assertEqual(len(r.avisos), 1)


class TestImpressao(unittest.TestCase):
    def test_dir_para_texto_evita_ambiguidade(self):
        self.assertEqual(gr.dir_para_texto(("A", "0")), "A 0")          # "A0" seria lido como UM não-terminal
        self.assertEqual(gr.dir_para_texto(("a", "S", "b")), "aSb")
        self.assertEqual(gr.dir_para_texto(("X1", "Y1")), "X1 Y1")
        self.assertEqual(gr.dir_para_texto(()), "ε")

    def test_ida_e_volta(self):
        """Imprimir e ler de volta devolve a mesma gramática."""
        texto = "S -> aSb | ab\nA -> A 0 | ε"
        g1 = gr.ler_gramatica(texto).gramatica
        g2 = gr.ler_gramatica("\n".join(gr.linhas_gramatica(g1))).gramatica
        self.assertEqual(g1.P, g2.P)


if __name__ == "__main__":
    unittest.main()
