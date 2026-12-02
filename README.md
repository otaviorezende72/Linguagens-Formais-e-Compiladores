# Simplificação de GLC e reconhecimento por CYK

Trabalho da disciplina **Linguagens Formais e Compiladores** (UNISC).

Aplicação em **Python (Tkinter)** que recebe uma **Gramática Livre de Contexto (GLC)**, aplica as
**transformações de simplificação** e, com a gramática simplificada, **reconhece sentenças com o algoritmo
CYK**, mostrando cada etapa intermediária.

## Como executar

Só precisa do Python 3 (o Tkinter já vem com ele; no Linux: `sudo apt install python3-tk`). Nenhum `pip install`.

```bash
python main.py
```

Testes automatizados:

```bash
python -m unittest -v
```

## O que a aplicação faz

- Lê a gramática na notação `G = (N, T, P, S)` e valida que é uma GLC (um único não-terminal à esquerda).
- **Eliminação de símbolos inúteis** — estéreis e inalcançáveis.
- **Transformação em GLC ε-livre.**
- **Remoção de produções simples** (unitárias).
- **Forma Normal de Chomsky** (pré-requisito do CYK).
- **Algoritmo CYK**: tabela triangular e resposta aceita/rejeitada.
- **Passo a passo** do CYK (célula por célula), **árvore de derivação** e **derivação mais à esquerda**.

Documentação técnica em [`docs/DOCUMENTACAO.md`](docs/DOCUMENTACAO.md).

## Estrutura

```
main.py                   ponto de entrada
glc/                      LÓGICA (sem nada de interface)
  gramatica.py            leitura e impressão de gramáticas
  simplificacao.py        transformações de simplificação
  fnc.py                  Forma Normal de Chomsky
  cyk.py                  algoritmo CYK
  arvore.py               árvore de derivação e derivação mais à esquerda
  exemplos.py             gramáticas de exemplo
gui/                      INTERFACE (Tkinter)
  janela.py               janela principal
  escritor.py             escreve texto formatado nas abas
  painel_cyk.py           aba do CYK (tabela + passo a passo)
  painel_arvore.py        aba da árvore de derivação
tests/                    testes automatizados (unittest)
```

## Como escrever a gramática

- Não-terminal: letra maiúscula (`S`, `A`, `E'`, `T1`). Terminal: qualquer outro símbolo.
- Seta `->`, `→` ou `=>`; alternativas com `|`; sentença vazia `ε`.
- Sem espaços a produção é lida caractere a caractere (`aSb` = `a S b`). Com espaços, palavra a palavra (`E + E | id`).

## Integrantes

- Vitorio Simões, Gabriel Nascimento, Leonardo Trinks, João Victor Moreira Carilli, Jonathan Mickael Renz, Otávio Rezende da Silva, Guilherme Dutra Broquá, Samuel Rene Fischborn
