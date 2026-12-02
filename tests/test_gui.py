"""Testes da interface. Precisam de ambiente gráfico (no Linux sem tela: xvfb-run python -m unittest)."""
import unittest

try:
    import tkinter as tk

    _teste = tk.Tk()
    _teste.destroy()
    TEM_TELA = True
except Exception:  # sem Tkinter ou sem display: os testes são ignorados
    TEM_TELA = False


@unittest.skipUnless(TEM_TELA, "sem ambiente gráfico")
class TestJanela(unittest.TestCase):
    def setUp(self):
        from gui.janela import Janela

        self.j = Janela()
        self.j.update()

    def tearDown(self):
        self.j.destroy()

    def escolher(self, indice, sentenca=None):
        self.j.combo.current(indice)
        self.j._carregar_exemplo()
        if sentenca is not None:
            self.j.var_sentenca.set(sentenca)

    def test_abas_existem(self):
        nomes = [self.j.abas.tab(t, "text") for t in self.j.abas.tabs()]
        self.assertEqual(nomes, ["Gramática", "Simplificação", "FNC", "CYK", "Árvore"])

    def test_passo_a_passo_e_veredito(self):
        self.j.reconhecer()                                   # exemplo 0: a^n b^n com "aabb"
        p = self.j.painel_cyk
        self.assertEqual(p.passo, 0)
        self.assertEqual(p.lbl_veredito.cget("text"), "")     # começa sem revelar a resposta
        p.ir_para(2)
        self.assertEqual(p.passo, 2)
        p.ir_para(1)
        self.assertEqual(p.passo, 1)
        p.ir_para(10 ** 9)
        self.assertTrue(p.concluido)
        self.assertIn("ACEITA", p.lbl_veredito.cget("text"))
        self.assertEqual(len(self.j.painel_arvore.lista.get_children()), 8)

    def test_sentenca_rejeitada(self):
        self.escolher(0, "aab")
        self.j.reconhecer()
        self.j.painel_cyk.ir_para(10 ** 9)
        self.assertIn("REJEITADA", self.j.painel_cyk.lbl_veredito.cget("text"))
        self.assertEqual(self.j.painel_arvore.lista.get_children(), ())

    def test_erro_de_glc_aparece_na_tela(self):
        self.j.txt_gramatica.delete("1.0", "end")
        self.j.txt_gramatica.insert("1.0", "DD -> dDD")
        self.j.reconhecer()
        textos = [w.cget("text") for w in self.j.area_mensagens.winfo_children()]
        self.assertTrue(any("livre de contexto" in t for t in textos))
        self.assertIsNone(self.j.res_cyk)

    def test_palindromos_aceita_sentenca_vazia(self):
        self.escolher(8, "")
        self.j.reconhecer()
        self.j.painel_cyk.ir_para(10 ** 9)
        self.assertIn("ACEITA", self.j.painel_cyk.lbl_veredito.cget("text"))

    def test_gramatica_ambigua_mostra_duas_arvores(self):
        self.escolher(7)                                      # E -> E + E | E * E | id
        self.j.reconhecer()
        self.j.painel_cyk.ir_para(10 ** 9)
        self.assertEqual(self.j.res_cyk.num_arvores, 2)

    def test_todos_os_exemplos_rodam_sem_erro(self):
        from glc.exemplos import EXEMPLOS

        for k in range(len(EXEMPLOS)):
            with self.subTest(EXEMPLOS[k].nome):
                self.escolher(k)
                self.j.reconhecer()
                self.j.painel_cyk.ir_para(10 ** 9)
                self.j.update()
                self.assertIsNotNone(self.j.res_cyk)


if __name__ == "__main__":
    unittest.main()
