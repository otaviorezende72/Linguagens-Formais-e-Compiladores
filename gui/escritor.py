"""
escritor.py — Pequeno auxiliar para escrever texto formatado (títulos, gramáticas, passos) num tk.Text.

A interface nunca monta strings de gramática por conta própria: pede ao pacote `glc` e usa o Escritor
só para desenhar.
"""
import tkinter as tk
from tkinter import font as tkfont

from glc.gramatica import Gramatica, Passo, linhas_gramatica, notacao_formal

COR_MARCA = "#2a1b6b"
COR_MARCA_2 = "#4b34b8"
COR_FUNDO_MONO = "#f1effb"
COR_SUAVE = "#6b6884"
COR_OK = "#167a3e"
COR_ERRO = "#b3261e"


class Escritor:
    def __init__(self, texto: tk.Text):
        self.t = texto
        self.fonte = tkfont.nametofont("TkDefaultFont").copy()
        self.fonte.configure(size=10)
        self.fonte_mono = tkfont.nametofont("TkFixedFont").copy()
        self.fonte_mono.configure(size=10)
        negrito = self.fonte.copy()
        negrito.configure(weight="bold")
        titulo = self.fonte.copy()
        titulo.configure(weight="bold", size=13)
        grande = self.fonte.copy()
        grande.configure(weight="bold", size=13)
        mono_negrito = self.fonte_mono.copy()
        mono_negrito.configure(weight="bold")
        self._fontes = (negrito, titulo, grande, mono_negrito)   # guarda referência (senão o Tk descarta)

        texto.configure(wrap="word", state="disabled", padx=12, pady=8, font=self.fonte,
                        background="white", relief="flat", borderwidth=0, highlightthickness=0)
        texto.tag_configure("titulo", font=titulo, foreground=COR_MARCA, spacing1=4, spacing3=6)
        texto.tag_configure("subtitulo", font=negrito, foreground=COR_MARCA, spacing1=14, spacing3=3)
        texto.tag_configure("p", spacing3=4)
        texto.tag_configure("suave", foreground=COR_SUAVE)
        texto.tag_configure("mono", font=self.fonte_mono, background=COR_FUNDO_MONO, lmargin1=14, lmargin2=14)
        texto.tag_configure("formal", font=mono_negrito, foreground=COR_MARCA, background=COR_FUNDO_MONO,
                            lmargin1=14, lmargin2=14, spacing1=4)
        texto.tag_configure("kpi", background="#e8e4fa", font=self.fonte)
        texto.tag_configure("ok", font=grande, foreground=COR_OK, spacing1=10)
        texto.tag_configure("ruim", font=grande, foreground=COR_ERRO, spacing1=10)

    # -- operações básicas ----------------------------------------------------------------
    def limpar(self) -> None:
        self.t.configure(state="normal")
        self.t.delete("1.0", "end")
        self.t.configure(state="disabled")

    def _escrever(self, texto: str, *tags: str) -> None:
        self.t.configure(state="normal")
        self.t.insert("end", texto, tags)
        self.t.configure(state="disabled")

    # -- blocos de conteúdo -----------------------------------------------------------------
    def titulo(self, texto: str) -> None:
        self._escrever(texto + "\n", "titulo")

    def subtitulo(self, texto: str) -> None:
        self._escrever(texto + "\n", "subtitulo")

    def paragrafo(self, texto: str) -> None:
        self._escrever(texto + "\n", "p")

    def suave(self, texto: str) -> None:
        self._escrever(texto + "\n", "suave")

    def mono(self, linhas) -> None:
        for linha in linhas:
            self._escrever(" " + linha + " \n", "mono")

    def caixa_gramatica(self, g: Gramatica, titulo: str = "") -> None:
        if titulo:
            self._escrever(titulo + "\n", "suave")
        self._escrever(" " + notacao_formal(g) + " \n", "formal")
        self.mono(linhas_gramatica(g) or ["(sem produções)"])
        self._escrever("\n")

    def indicadores(self, pares) -> None:
        for nome, valor in pares:
            self._escrever(f" {nome}: {valor} ", "kpi")
            self._escrever("  ")
        self._escrever("\n\n")

    def passo(self, p: Passo, mostrar_gramatica: bool = True) -> None:
        self.subtitulo(p.titulo)
        for par in p.explicacao:
            self.paragrafo(par)
        if p.detalhes:
            self.mono(p.detalhes)
        if mostrar_gramatica and p.gramatica is not None:
            self._escrever("\n")
            self.caixa_gramatica(p.gramatica, "Gramática após este passo")

    def veredito(self, aceita: bool, texto: str) -> None:
        self._escrever(("✔ " if aceita else "✘ ") + texto + "\n", "ok" if aceita else "ruim")
