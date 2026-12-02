"""
janela.py — Janela principal (Tkinter).

Esquerda: entrada (exemplos, gramática, símbolo inicial, sentença e botões).
Direita : abas com o resultado de cada etapa.

Aqui NÃO há regra de gramática: cada botão só lê os campos, chama o pacote `glc` e desenha o resultado.
Cada etapa reaproveita a anterior (Reconhecer = Analisar → Simplificar → FNC → CYK).
"""
import tkinter as tk
from tkinter import messagebox, ttk

from glc import gramatica as gr
from glc.exemplos import EXEMPLOS
from gui.escritor import COR_MARCA, Escritor
from glc import simplificacao
from glc import fnc
from glc import cyk
from gui.painel_cyk import PainelCYK
from gui.painel_arvore import PainelArvore

AJUDA = (
    "• Não-terminal: letra MAIÚSCULA, com dígitos/apóstrofos opcionais (S, E', T1).\n"
    "• Terminal: qualquer outro símbolo (a, 0, +, (, ...).\n"
    "• Seta: ->, → ou =>.  Alternativas com |.  Sentença vazia: ε.\n"
    "• SEM espaços, lê caractere a caractere (aSb = a S b).\n"
    "  COM espaços, lê palavra a palavra (E + E | id) e permite terminais como id.\n"
    "• O lado esquerdo precisa ser UM único não-terminal (senão não é GLC — ex.: DD -> dDD).\n"
    "• Linhas começando com # são comentários."
)


class Janela(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simplificação de GLC e reconhecimento por CYK")
        self.geometry("1280x800")
        self.minsize(1000, 640)
        self.configure(background="#f5f4fb")

        # resultado da última execução (cada etapa reaproveita a anterior)
        self.g = None
        self.simp = None
        self.fnc = None
        self.res_cyk = None

        self._montar_cabecalho()
        corpo = ttk.Frame(self)
        corpo.pack(fill="both", expand=True, padx=10, pady=8)
        corpo.columnconfigure(1, weight=1)
        corpo.rowconfigure(0, weight=1)
        self._montar_entrada(corpo)
        self._montar_resultados(corpo)
        self.combo.current(0)
        self._carregar_exemplo()

    # ------------------------------------------------------------------ montagem da tela
    def _montar_cabecalho(self) -> None:
        topo = tk.Frame(self, background=COR_MARCA)
        topo.pack(fill="x")
        tk.Label(topo, text="Simplificação de GLC & Reconhecimento por CYK", foreground="white", background=COR_MARCA,
                 font=("TkDefaultFont", 15, "bold")).pack(anchor="w", padx=16, pady=(10, 0))
        tk.Label(topo, text="Linguagens Formais e Compiladores · UNISC", foreground="#cfc8f5",
                 background=COR_MARCA).pack(anchor="w", padx=16, pady=(0, 10))

    def _montar_entrada(self, pai) -> None:
        quadro = ttk.LabelFrame(pai, text=" Entrada ", padding=10)
        quadro.grid(row=0, column=0, sticky="ns", padx=(0, 10))

        ttk.Label(quadro, text="Exemplos").pack(anchor="w")
        self.combo = ttk.Combobox(quadro, state="readonly", width=42, values=[e.nome for e in EXEMPLOS])
        self.combo.pack(fill="x", pady=(2, 8))
        self.combo.bind("<<ComboboxSelected>>", lambda e: self._carregar_exemplo())

        ttk.Label(quadro, text="Gramática — uma produção por linha").pack(anchor="w")
        self.txt_gramatica = tk.Text(quadro, width=42, height=10, font=("TkFixedFont", 11), undo=True, wrap="none")
        self.txt_gramatica.pack(fill="x", pady=(2, 8))

        linha = ttk.Frame(quadro)
        linha.pack(fill="x", pady=(0, 8))
        ttk.Label(linha, text="Símbolo inicial (opcional):").pack(side="left")
        self.var_inicial = tk.StringVar()
        ttk.Entry(linha, textvariable=self.var_inicial, width=6).pack(side="left", padx=6)

        ttk.Label(quadro, text="Sentença a reconhecer (vazio ou ε = sentença vazia)").pack(anchor="w")
        self.var_sentenca = tk.StringVar()
        entrada = ttk.Entry(quadro, textvariable=self.var_sentenca, font=("TkFixedFont", 11))
        entrada.pack(fill="x", pady=(2, 8))
        entrada.bind("<Return>", lambda e: self.reconhecer())

        ttk.Button(quadro, text="1 · Analisar gramática", command=self.analisar).pack(fill="x", pady=2)
        ttk.Button(quadro, text="2 · Simplificar", command=self.simplificar).pack(fill="x", pady=2)
        ttk.Button(quadro, text="3 · Forma Normal de Chomsky", command=self.converter_fnc).pack(fill="x", pady=2)
        ttk.Button(quadro, text="4 · Reconhecer (CYK)", command=self.reconhecer).pack(fill="x", pady=2)
        ttk.Button(quadro, text="Como escrever a gramática?", command=lambda: messagebox.showinfo("Ajuda", AJUDA)
                   ).pack(fill="x", pady=(10, 2))

        self.area_mensagens = tk.Frame(quadro)
        self.area_mensagens.pack(fill="x", pady=(8, 0))

    def _nova_aba(self, titulo: str):
        quadro = ttk.Frame(self.abas)
        self.abas.add(quadro, text=titulo)
        texto = tk.Text(quadro)
        barra = ttk.Scrollbar(quadro, command=texto.yview)
        texto.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        texto.pack(side="left", fill="both", expand=True)
        escritor = Escritor(texto)
        escritor.suave("Clique no botão correspondente à esquerda.")
        return quadro, escritor

    def _montar_resultados(self, pai) -> None:
        quadro = ttk.LabelFrame(pai, text=" Resultado ", padding=6)
        quadro.grid(row=0, column=1, sticky="nsew")
        self.abas = ttk.Notebook(quadro)
        self.abas.pack(fill="both", expand=True)
        self.aba_gramatica, self.esc_gramatica = self._nova_aba("Gramática")
        self.aba_simplificacao, self.esc_simplificacao = self._nova_aba("Simplificação")
        self.aba_fnc, self.esc_fnc = self._nova_aba("FNC")
        self.painel_cyk = PainelCYK(self.abas)
        self.abas.add(self.painel_cyk, text="CYK")
        self.painel_arvore = PainelArvore(self.abas)
        self.abas.add(self.painel_arvore, text="Árvore")
        self.painel_cyk.ao_mudar = lambda: self.painel_arvore.mostrar(self.res_cyk, self.painel_cyk.concluido)
        self.painel_arvore.mostrar(None, False)

    # ------------------------------------------------------------------ utilidades
    def _carregar_exemplo(self) -> None:
        ex = EXEMPLOS[self.combo.current()]
        self.txt_gramatica.delete("1.0", "end")
        self.txt_gramatica.insert("1.0", ex.gramatica)
        self.var_inicial.set("")
        self.var_sentenca.set(ex.sentenca)

    def _mostrar_mensagens(self, erros, avisos) -> None:
        for w in self.area_mensagens.winfo_children():
            w.destroy()
        for texto, fundo, cor in [(e, "#fde7e5", "#8c1d18") for e in erros] + [(a, "#fff6d6", "#6b5300") for a in avisos]:
            tk.Label(self.area_mensagens, text=texto, background=fundo, foreground=cor, wraplength=330,
                     justify="left", anchor="w", padx=6, pady=4).pack(fill="x", pady=2)

    def _ler(self):
        """Lê o que o usuário digitou. Devolve a gramática ou None (mostrando os erros)."""
        r = gr.ler_gramatica(self.txt_gramatica.get("1.0", "end"), self.var_inicial.get())
        self._mostrar_mensagens(r.erros, r.avisos)
        return r.gramatica if r.ok else None

    # ------------------------------------------------------------------ etapa 1: analisar
    def analisar(self, silencioso: bool = False):
        g = self._ler()
        e = self.esc_gramatica
        e.limpar()
        if g is None:
            e.paragrafo("Corrija os erros indicados à esquerda.")
            self.abas.select(self.aba_gramatica)
            return None
        self.g = g
        e.titulo("Gramática lida")
        e.paragrafo("Notação formal G = (N, T, P, S). Todas as regras têm exatamente um não-terminal à "
                    "esquerda, logo é uma GLC (Tipo 2).")
        e.caixa_gramatica(g, "Gramática de entrada")
        e.indicadores([("Não-terminais", len(g.N)), ("Terminais", len(g.T)), ("Produções", len(g.P)),
                       ("Símbolo inicial", g.S)])
        if not silencioso:
            self.abas.select(self.aba_gramatica)
        return g

    # ------------------------------------------------------------------ etapa 2: simplificar
    def simplificar(self, silencioso: bool = False):
        g = self.analisar(silencioso=True)
        if g is None:
            return None
        self.simp = simplificacao.simplificar_tudo(g)
        e = self.esc_simplificacao
        e.limpar()
        e.titulo("Simplificação da GLC")
        e.paragrafo("Transformações aplicadas nesta ordem. A linguagem gerada NÃO muda.")
        e.caixa_gramatica(g, "Gramática de entrada")
        for p in self.simp.passos:
            e.passo(p)
        e.subtitulo("Gramática simplificada")
        e.caixa_gramatica(self.simp.gramatica)
        e.indicadores([("L(G) vazia?", "sim" if self.simp.linguagem_vazia else "não"),
                       ("ε ∈ L(G)?", "sim" if self.simp.gera_epsilon else "não")])
        if not silencioso:
            self.abas.select(self.aba_simplificacao)
        return self.simp

    # ------------------------------------------------------------------ etapa 3: FNC
    def converter_fnc(self, silencioso: bool = False):
        simp = self.simplificar(silencioso=True)
        if simp is None:
            return None
        self.fnc = fnc.converter_fnc(simp.gramatica)
        e = self.esc_fnc
        e.limpar()
        e.titulo("Forma Normal de Chomsky (FNC)")
        e.paragrafo("O CYK exige que toda produção seja A → B C ou A → a. São "
                    "dois passos a mais sobre a gramática já simplificada. Os símbolos novos (X1, Y1...) existem "
                    "só para a análise.")
        e.caixa_gramatica(simp.gramatica, "Entrada: gramática simplificada")
        for p in self.fnc.passos:
            e.passo(p)
        e.subtitulo("Gramática em FNC")
        e.caixa_gramatica(self.fnc.gramatica)
        e.indicadores([("Está em FNC?", "sim" if self.fnc.esta_em_fnc else "não"),
                       ("Produções", len(self.fnc.gramatica.P))])
        if not silencioso:
            self.abas.select(self.aba_fnc)
        return self.fnc

    # ------------------------------------------------------------------ etapa 4: CYK
    def reconhecer(self) -> None:
        f = self.converter_fnc(silencioso=True)
        if f is None:
            return
        tokens = gr.tokenizar_sentenca(self.var_sentenca.get())
        self.res_cyk = cyk.executar_cyk(f.gramatica, tokens, self.simp.gera_epsilon)
        self.painel_cyk.mostrar(self.res_cyk)
        self.painel_arvore.mostrar(self.res_cyk, self.painel_cyk.concluido)
        self.abas.select(self.painel_cyk)
