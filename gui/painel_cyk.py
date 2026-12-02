"""
painel_cyk.py — Aba do CYK: tabela triangular, passo a passo e veredito.

A tabela é uma grade de Labels. Cada Label é a célula T[i,l]. Linha de cima = comprimento n (resposta);
linha de baixo = comprimento 1 (um terminal por coluna).
"""
import tkinter as tk
from tkinter import ttk

from glc.cyk import PassoCYK, ResultadoCYK
from glc.gramatica import fmt_conjunto

COR_PENDENTE = "#eeeeee"
COR_PRONTA = "#ffffff"
COR_ATUAL = "#fff3bf"        # célula que está sendo calculada agora
COR_ESQ = "#dff0ff"          # operando esquerdo  T[i,k]
COR_DIR = "#e6f7e9"          # operando direito   T[i+k,l-k]
COR_ACEITA = "#167a3e"
COR_REJEITA = "#b3261e"


def explicar(p: PassoCYK) -> str:
    """Texto do passo atual: mostra exatamente quais subcélulas foram combinadas e por quê."""
    if p.tipo == "terminal":
        achou = ", ".join(p.casamentos) or "nenhuma"
        return (f'T[{p.i},1] — símbolo "{p.subcadeia}": regras A → {p.subcadeia} encontradas: {achou}'
                f"  ⇒  T[{p.i},1] = {fmt_conjunto(p.resultado)}")
    linhas = []
    for c in p.cortes:
        (ei, el, ec), (di, dl, dc) = c.esq, c.dir
        serviu = ", ".join(f"{A} → {B} {C}" for A, B, C in c.casamentos) or "nenhuma regra A → B C serve"
        linhas.append(f"  k={c.k}:  T[{ei},{el}] = {fmt_conjunto(ec)}  ×  T[{di},{dl}] = {fmt_conjunto(dc)}   →   {serviu}")
    return (f'T[{p.i},{p.l}] — subcadeia "{p.subcadeia}" (comprimento {p.l}). Testamos todos os cortes k:\n'
            + "\n".join(linhas) + f"\n⇒  T[{p.i},{p.l}] = {fmt_conjunto(p.resultado)}")


class PainelCYK(ttk.Frame):
    def __init__(self, mestre):
        super().__init__(mestre)
        self.res: ResultadoCYK = None
        self.passo = 0                       # quantas células já foram calculadas (0 .. len(passos))
        self.ao_mudar = None                 # callback chamado quando o passo muda (a janela atualiza a árvore)
        self.rotulos = {}                    # (l, i) -> Label da célula
        self.fonte_mono = ("TkFixedFont", 10)

        self.lbl_info = ttk.Label(self, text="Clique em “Reconhecer (CYK)”.", wraplength=800, justify="left")
        self.lbl_info.pack(anchor="w", padx=10, pady=(8, 4))
        self.bind("<Configure>", lambda e: self.lbl_info.configure(wraplength=max(200, e.width - 30)))
        barra = ttk.Frame(self)
        barra.pack(anchor="w", padx=10, pady=2)
        self.btn_primeiro = ttk.Button(barra, text="⏮ Reiniciar", command=lambda: self.ir_para(0))
        self.btn_anterior = ttk.Button(barra, text="◀ Anterior", command=lambda: self.ir_para(self.passo - 1))
        self.btn_proximo = ttk.Button(barra, text="Próximo passo ▶", command=lambda: self.ir_para(self.passo + 1))
        self.btn_todos = ttk.Button(barra, text="⏭ Executar tudo", command=lambda: self.ir_para(10 ** 9))
        for b in (self.btn_primeiro, self.btn_anterior, self.btn_proximo, self.btn_todos):
            b.pack(side="left", padx=3)
        self.lbl_contador = ttk.Label(barra, text="")
        self.lbl_contador.pack(side="left", padx=10)
        legenda = ttk.Frame(self)
        legenda.pack(anchor="w", padx=10, pady=(0, 4))
        for cor, texto in ((COR_ATUAL, "célula calculada agora"), (COR_ESQ, "operando esquerdo T[i,k]"),
                           (COR_DIR, "operando direito T[i+k,l-k]")):
            tk.Label(legenda, text=" " + texto + " ", bg=cor, font=("TkDefaultFont", 9)).pack(side="left", padx=3)

        # área rolável com a tabela
        moldura = ttk.Frame(self)
        moldura.pack(fill="both", expand=True, padx=10)
        self.canvas = tk.Canvas(moldura, height=230, highlightthickness=0, background="white")
        sb_x = ttk.Scrollbar(moldura, orient="horizontal", command=self.canvas.xview)
        sb_y = ttk.Scrollbar(moldura, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=sb_x.set, yscrollcommand=sb_y.set)
        sb_y.pack(side="right", fill="y")
        sb_x.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.grade = tk.Frame(self.canvas, background="white")
        self.canvas.create_window((0, 0), window=self.grade, anchor="nw")
        self.grade.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        self.txt_explicacao = tk.Text(self, height=8, wrap="none", font=self.fonte_mono, background="#f1effb",
                                      relief="flat", state="disabled")
        self.txt_explicacao.pack(fill="x", padx=10, pady=(6, 2))
        self.log = ttk.Treeview(self, columns=("passo", "celula", "subcadeia", "resultado"), show="headings", height=5)
        for col, titulo, larg in (("passo", "Passo", 55), ("celula", "Célula", 80), ("subcadeia", "Subcadeia", 220),
                                  ("resultado", "Resultado", 260)):
            self.log.heading(col, text=titulo)
            self.log.column(col, width=larg, anchor="w")
        self.log.pack(fill="x", padx=10, pady=2)
        self.lbl_veredito = tk.Label(self, text="", font=("TkDefaultFont", 13, "bold"), anchor="w", background="white")
        self.lbl_veredito.pack(fill="x", padx=10, pady=6)

    # ------------------------------------------------------------------ API usada pela janela
    def mostrar(self, res: ResultadoCYK) -> None:
        self.res = res
        self.passo = len(res.passos)
        self.passo = 0                       # no passo a passo a tabela começa vazia
        kpis = [f"Sentença: {' '.join(res.tokens) if res.n else 'ε (vazia)'}", f"n = {res.n}",
                f"produções em FNC: {len(res.gramatica.P)}", f"células a calcular: {len(res.passos)}"]
        extra = ""
        if res.desconhecidos:
            extra = f"\n⚠ Símbolos que não pertencem a T: {', '.join(sorted(set(res.desconhecidos)))} — a sentença será rejeitada."
        self.lbl_info.configure(text="   ·   ".join(kpis) + extra)
        self._construir_tabela()
        self._atualizar()

    def _construir_tabela(self) -> None:
        for w in self.grade.winfo_children():
            w.destroy()
        self.rotulos.clear()
        r = self.res
        if r.n == 0:
            tk.Label(self.grade, text="Sentença vazia: não há tabela. Ela pertence à linguagem se, e somente se, "
                                      "S ∈ Ne (flag guardada pela transformação ε-livre).", background="white",
                     wraplength=700, justify="left").grid(padx=6, pady=6)
            return
        for linha, l in enumerate(range(r.n, 0, -1)):
            tk.Label(self.grade, text=f"l = {l}", background="white", foreground="#6b6884",
                     font=("TkDefaultFont", 9)).grid(row=linha, column=0, padx=4)
            for i in range(1, r.n + 1):
                if i + l - 1 > r.n:
                    continue
                rot = tk.Label(self.grade, text="·", width=12, height=2, relief="solid", borderwidth=1,
                               font=self.fonte_mono, background=COR_PENDENTE)
                rot.grid(row=linha, column=i, padx=1, pady=1)
                self.rotulos[(l, i)] = rot
        for i, tok in enumerate(r.tokens, start=1):
            tk.Label(self.grade, text=f"{tok}\ni={i}", background="white", font=("TkFixedFont", 10, "bold")
                     ).grid(row=r.n, column=i)

    def _atualizar(self) -> None:
        r = self.res
        ate = self.passo
        feitos = {(p.l, p.i) for p in r.passos[:ate]}
        atual = r.passos[ate - 1] if ate > 0 else None
        esq, dir_ = set(), set()
        if atual is not None and atual.tipo == "celula":
            for c in atual.cortes:
                esq.add((c.esq[1], c.esq[0]))
                dir_.add((c.dir[1], c.dir[0]))
        for (l, i), rot in self.rotulos.items():
            if (l, i) in feitos:
                conj = fmt_conjunto([x for x in r.gramatica.N if x in r.celulas[(l, i)].conjunto])
                rot.configure(text=conj, background=COR_PRONTA)
            else:
                rot.configure(text="·", background=COR_PENDENTE)
            if atual is not None and (atual.l, atual.i) == (l, i):
                rot.configure(background=COR_ATUAL)
            elif (l, i) in esq:
                rot.configure(background=COR_ESQ)
            elif (l, i) in dir_:
                rot.configure(background=COR_DIR)
            ok_final = (l == r.n and i == 1 and (l, i) in feitos and r.aceita)
            rot.configure(highlightthickness=3 if ok_final else 0, highlightbackground=COR_ACEITA,
                          highlightcolor=COR_ACEITA)
        self.lbl_contador.configure(text=f"passo {ate} de {len(r.passos)}")
        self.btn_anterior.state(["!disabled"] if ate > 0 else ["disabled"])
        self.btn_primeiro.state(["!disabled"] if ate > 0 else ["disabled"])
        self.btn_proximo.state(["!disabled"] if ate < len(r.passos) else ["disabled"])
        self.btn_todos.state(["!disabled"] if ate < len(r.passos) else ["disabled"])
        texto = explicar(atual) if atual else "Clique em “Próximo passo” para preencher a tabela célula por célula."
        self.txt_explicacao.configure(state="normal")
        self.txt_explicacao.delete("1.0", "end")
        self.txt_explicacao.insert("end", texto)
        self.txt_explicacao.configure(state="disabled")
        self.log.delete(*self.log.get_children())
        for k, p in enumerate(r.passos[:ate], start=1):
            self.log.insert("", "end", values=(k, f"T[{p.i},{p.l}]", p.subcadeia, fmt_conjunto(p.resultado)))
        if ate:
            self.log.see(self.log.get_children()[-1])
        terminou = ate == len(r.passos)
        if terminou and r.n == 0:
            self._veredito(r.aceita, "Sentença ACEITA — ε ∈ L(G)" if r.aceita else "Sentença REJEITADA — ε ∉ L(G)")
        elif terminou:
            self._veredito(r.aceita, f"Sentença ACEITA — S ∈ T[1,{r.n}]" if r.aceita
                           else f"Sentença REJEITADA — S ∉ T[1,{r.n}]")
        else:
            self.lbl_veredito.configure(text="")

    def ir_para(self, n: int) -> None:
        if self.res is None:
            return
        self.passo = max(0, min(len(self.res.passos), n))
        self._atualizar()
        if self.ao_mudar:
            self.ao_mudar()

    @property
    def concluido(self) -> bool:
        return self.res is not None and self.passo == len(self.res.passos)

    def _veredito(self, aceita: bool, texto: str) -> None:
        self.lbl_veredito.configure(text=("✔ " if aceita else "✘ ") + texto, foreground=COR_ACEITA if aceita else COR_REJEITA)
