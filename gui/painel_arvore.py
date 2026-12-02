"""
painel_arvore.py — Aba da árvore de derivação e da derivação mais à esquerda.
"""
import tkinter as tk
from tkinter import ttk

from glc import arvore as ar
from glc.cyk import ResultadoCYK

GAP_X, GAP_Y, RAIO, MARGEM = 48, 58, 17, 34


class PainelArvore(ttk.Frame):
    def __init__(self, mestre):
        super().__init__(mestre)
        self.lbl_info = ttk.Label(self, text="", wraplength=800, justify="left")
        self.lbl_info.pack(anchor="w", padx=10, pady=(8, 4))
        self.bind("<Configure>", lambda e: self.lbl_info.configure(wraplength=max(200, e.width - 30)))

        moldura = ttk.Frame(self)
        moldura.pack(fill="both", expand=True, padx=10)
        self.canvas = tk.Canvas(moldura, background="white", highlightthickness=1, highlightbackground="#dcd8ef")
        sb_x = ttk.Scrollbar(moldura, orient="horizontal", command=self.canvas.xview)
        sb_y = ttk.Scrollbar(moldura, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=sb_x.set, yscrollcommand=sb_y.set)
        sb_y.pack(side="right", fill="y")
        sb_x.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)

        ttk.Label(self, text="Derivação mais à esquerda (Leftmost)", font=("TkDefaultFont", 10, "bold")).pack(anchor="w", padx=10, pady=(8, 2))
        self.lista = ttk.Treeview(self, columns=("n", "forma", "regra"), show="headings", height=8)
        for col, titulo, larg in (("n", "#", 40), ("forma", "Forma sentencial", 340), ("regra", "Regra aplicada", 200)):
            self.lista.heading(col, text=titulo)
            self.lista.column(col, width=larg, anchor="w")
        self.lista.pack(fill="x", padx=10, pady=(0, 8))

    def _limpar(self) -> None:
        self.canvas.delete("all")
        self.lista.delete(*self.lista.get_children())

    def mostrar(self, res: ResultadoCYK, concluido: bool) -> None:
        self._limpar()
        if res is None or not concluido:
            self.lbl_info.configure(text="Conclua o passo a passo do CYK (“Executar tudo”) para ver o resultado.")
            return
        if res.n == 0:
            self.lbl_info.configure(text="Sentença vazia: não há árvore a desenhar.")
            return
        if not res.aceita:
            self.lbl_info.configure(text="A sentença foi rejeitada, então não existe árvore de derivação.")
            return

        raiz = ar.construir_arvore(res)
        folhas, altura = ar.posicionar(raiz)
        aviso = ("\n⚠ Mais de uma árvore: a sentença tem derivações distintas (ambiguidade). "
                 "Mostramos a primeira encontrada." if res.num_arvores > 1 else "")
        self.lbl_info.configure(
            text=f"Árvore reconstruída seguindo, a partir de S ∈ T[1,n], os ponteiros “A veio de B C com corte k”. "
                 f"É a árvore da gramática EM FNC (equivalente à original).   ·   Árvores de derivação (na FNC): "
                 f"{res.num_arvores}   ·   Altura: {altura}{aviso}")
        self._desenhar(raiz, folhas, altura)
        for k, (forma, regra) in enumerate(ar.derivacao_mais_a_esquerda(raiz)):
            self.lista.insert("", "end", values=(k, forma, regra or "—"))

    def _desenhar(self, raiz: ar.No, folhas: int, altura: int) -> None:
        pos = lambda no: (MARGEM + no.x * GAP_X, MARGEM + no.nivel * GAP_Y)
        for no in ar.percorrer(raiz):                      # primeiro as linhas (ficam atrás dos nós)
            x, y = pos(no)
            for f in no.filhos:
                fx, fy = pos(f)
                self.canvas.create_line(x, y, fx, fy, fill="#8b87a8", width=2)
        for no in ar.percorrer(raiz):
            x, y = pos(no)
            if no.terminal:
                self.canvas.create_text(x, y, text=no.simbolo, font=("TkFixedFont", 14, "bold"), fill="#1d1b2e")
            else:
                self.canvas.create_oval(x - RAIO, y - RAIO, x + RAIO, y + RAIO, fill="white", outline="#4b34b8", width=2)
                self.canvas.create_text(x, y, text=no.simbolo, font=("TkFixedFont", 10, "bold"), fill="#2a1b6b")
        largura = MARGEM * 2 + max(folhas - 1, 0) * GAP_X
        self.canvas.configure(scrollregion=(0, 0, largura, MARGEM * 2 + altura * GAP_Y))
