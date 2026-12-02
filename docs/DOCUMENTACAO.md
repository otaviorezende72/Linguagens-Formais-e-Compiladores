# Documentação — Simplificação de GLC e reconhecimento por CYK

> Este documento explica primeiro a **teoria** (com exemplos trabalhados), depois o **código**,
> função por função. Todos os exemplos numéricos foram gerados pelo próprio programa.

**Sumário**
1. [Visão geral](#1-visão-geral)
2. [Teoria](#2-teoria)
3. [Arquitetura do código](#3-arquitetura-do-código)
4. [O código, arquivo por arquivo](#4-o-código-arquivo-por-arquivo)
5. [Decisões de projeto e limitações](#5-decisões-de-projeto-e-limitações)
6. [Testes](#6-testes)
7. [Glossário](#7-glossário)

---

## 1. Visão geral

**O que o programa faz.** O usuário digita uma Gramática Livre de Contexto (GLC) e uma sentença. O programa:

```
 texto da gramática ──► [1] ler e validar ──► [2] simplificar ──► [3] Forma Normal de Chomsky
                                                                                      │
                                resposta + tabela + árvore  ◄── [5] árvore ◄── [4] CYK ◄┘
```

1. **Ler/validar**: converte o texto em `G = (N, T, P, S)` e confere se é mesmo uma GLC.
2. **Simplificar**: elimina símbolos inúteis, produções ε e produções simples (as 3 transformações clássicas de simplificação).
3. **FNC**: coloca a gramática na Forma Normal de Chomsky (pré-requisito do CYK).
4. **CYK**: preenche uma tabela triangular e responde "a sentença pertence a L(G)?".
5. **Árvore**: se aceita, reconstrói a árvore de derivação e a derivação mais à esquerda.

**Onde isso se encaixa.** O CYK é um **analisador sintático** (fase de análise sintática de um compilador). Diferente da análise preditiva (LL) e da ascendente (LR), ele aceita qualquer GLC, ao custo de ser mais lento (ver 2.8). A saída passo a passo usa a notação formal `G = (N, T, P, S)` e um histórico em tabela (PASSO / CÉLULA / RESULTADO).

> **Escopo:** o trabalho cobre a simplificação de GLC (símbolos inúteis, ε-livre, produções simples) e, a partir dela, a **Forma Normal de Chomsky** e o **algoritmo CYK** (a FNC é o passo extra que o CYK exige).


---

## 2. Teoria

### 2.1 GLC, derivação, árvore e ambiguidade

- **GLC**: toda produção tem a forma `A → α`, com **um único não-terminal** à esquerda e `α ∈ (N ∪ T)*` à direita.
  `DD → dDD` **não** é GLC (o programa recusa e avisa).
- **Derivação**: `S ⇒ α1 ⇒ α2 ⇒ … ⇒ w`. Na **derivação mais à esquerda** sempre se expande o não-terminal mais à esquerda.
- **Árvore de derivação**: raiz `S`, nós internos = não-terminais, folhas (da esquerda para a direita) = a sentença.
- **Ambígua**: existe sentença com **duas ou mais** árvores. `E → E+E | E*E | id` é ambígua para `id + id * id`
  (o programa mostra "Árvores de derivação: 2").

### 2.2 Por que simplificar?

Gramáticas escritas à mão têm "lixo": símbolos que nunca são usados, regras que geram a sentença vazia, regras
`A → B` que só renomeiam. Eles não mudam a linguagem, mas atrapalham os algoritmos. O CYK em especial **exige** uma
gramática sem ε, sem unitárias e com formato muito restrito (FNC).

**Regra de ouro:** toda transformação preserva a linguagem — `L(G') = L(G)` (com a ressalva da sentença
vazia, ver 2.4).

### 2.3 Símbolos inúteis

Um símbolo é **útil** se aparece em alguma derivação `S ⇒* w` com `w ∈ T*`. Duas condições, **nesta ordem**:

**(a) Estéreis** — não geram nenhuma sequência de terminais.

```
Nf0 = ∅
repita:  se existe A → α  e  todo símbolo de α é terminal ou está em Nf   →  A entra em Nf
até Nf não mudar
```
Remove-se tudo que não está em Nf (e as produções que o usam). Se `S ∉ Nf`, então **L(G) = ∅**.

**(b) Inalcançáveis** — não aparecem em nenhuma forma sentencial derivada de `S`.

```
Vi0 = {S}
repita:  se A ∈ Vi  e  existe A → α   →  todos os símbolos de α entram em Vi
até Vi não mudar
```

**Por que nesta ordem?** Remover estéreis pode tornar outros símbolos inalcançáveis, mas não o contrário.

**Exemplo** — `S → aA; A → a | bB; B → b | dD; C → cC | c; D → dD`. Saída do programa:

```
Nf0 = ∅
Nf1 = {A, B, C}   (entrou: A, B, C)        ← A→a, B→b, C→c só têm terminais
Nf2 = {S, A, B, C}   (entrou: S)           ← S → aA, e A já é fértil
Estéreis removidos: {D}                    ← D → dD nunca termina

Vi0 = {S}
Vi1 = {S, a, A}   (entrou: a, A)
Vi2 = {S, a, A, b, B}   (entrou: b, B)
Inalcançáveis removidos: {C, c}            ← C é fértil, mas ninguém chega nele
```
Resultado: `S → aA; A → a | bB; B → b`.

> **Caso interessante (linguagem vazia):** na gramática do exemplo "Linguagem vazia (S estéril)", `S` é **estéril** (todo caminho passa por `E → eE`, que nunca
> termina). Logo **L(G) = ∅**, e o programa mostra isso.

### 2.4 GLC ε-livre

Queremos eliminar todas as `A → ε`. **Ne** = não-terminais que derivam ε (direta ou indiretamente):

```
Ne0 = ∅
repita:  se existe A → α  e todo símbolo de α está em Ne (ou α = ε)   →  A entra em Ne
até Ne não mudar
```
Depois, para **cada produção**, geramos todas as variações apagando qualquer subconjunto dos símbolos de `Ne`
(descartando a variação vazia). Exemplo: `S → bDCe` com `D, C ∈ Ne` vira

```
S → bDCe | bCe | bDe | be
```
**A ressalva da sentença vazia.** Uma gramática ε-livre **não consegue** gerar ε. Se `S ∈ Ne` (ou seja, ε ∈ L(G)),
guardamos isso numa **flag** (`gera_epsilon`) e o CYK responde "aceita" para a sentença vazia olhando essa flag.
(Alternativa clássica: criar um novo símbolo inicial `S' → S | ε`. Preferimos a flag porque é mais simples de explicar.)

### 2.5 Produções simples

Produção **simples** (unitária) = `A → B` com `A, B ∈ N`. Pré-requisito: a gramática já é ε-livre.

```
Unit(A) = {A} ∪ { B | A ⇒* B usando só produções unitárias }
Nova P: para cada A e cada B ∈ Unit(A), toda produção NÃO-unitária B → α vira A → α
```
Exemplo: `S → aSb | A; A → aA | B; B → bBc | bc`. Aqui `Unit(S) = {S, A, B}` (S ⇒ A ⇒ B), então

```
S → aSb | aA | bBc | bc        A → aA | bBc | bc        B → bBc | bc
```
O fecho é **transitivo** e termina mesmo com ciclos (`A → B`, `B → A`), porque só adicionamos símbolos novos.

### 2.6 A ordem do pipeline e a "limpeza"

A ordem clássica é: **inúteis → ε-livre → simples**. Mas cada transformação pode **criar** inutilidade:
- tirar `B → ε` pode deixar `B` sem nenhuma regra (vira estéril);
- tirar `A → B` pode deixar `B` inalcançável.

Por isso, depois do passo ε e depois do passo "simples", o programa **reaplica a eliminação de símbolos inúteis**.
O passo só aparece na tela se realmente removeu algo ("Limpeza após …").

### 2.7 Forma Normal de Chomsky — FNC (extensão)

Uma GLC está na **FNC** se toda produção é de um destes tipos:

```
A → B C      (dois não-terminais)
A → a        (um terminal)
```
Partindo de uma gramática já simplificada, faltam dois ajustes:

| Passo | Problema | Solução | Exemplo |
|---|---|---|---|
| **TERM** | terminal misturado com outros símbolos | trocar `a` por um novo `Xi` e criar `Xi → a` | `S → aSb` ⇒ `S → X1 S X2`, `X1 → a`, `X2 → b` |
| **BIN** | produção com 3+ símbolos | quebrar em cadeia de produções binárias | `S → X1 S X2` ⇒ `S → X1 Y1`, `Y1 → S X2` |

Para `S → aSb | ab` o resultado é:

```
S  → X1 Y1 | X1 X2
Y1 → S X2
X1 → a
X2 → b
```

### 2.8 O algoritmo CYK (Cocke–Younger–Kasami)

**Problema que resolve:** dada uma GLC `G` e uma sentença `w` de tamanho `n`, decidir se `w ∈ L(G)`.

**Ideia (programação dinâmica).** Seja `T[i, l]` o conjunto dos não-terminais que derivam a **subcadeia de comprimento
`l` que começa na posição `i`** (`w_i … w_{i+l-1}`). Uma subcadeia longa é "um pedaço curto + outro pedaço curto",
porque cada regra da FNC `A → B C` parte a cadeia em **duas** partes:

```
l = 1 :  T[i,1] = { A | A → w_i }
l ≥ 2 :  T[i,l] = { A | A → B C  e existe k, 1 ≤ k < l,  com  B ∈ T[i,k]  e  C ∈ T[i+k, l-k] }
Aceita  ⇔  S ∈ T[1, n]
```

**Pseudocódigo:**

```
Procedimento CYK(G em FNC, w[1..n]) {
    para i de 1 até n:                         /* comprimento 1 */
        T[i,1] = { A | A → w[i] ∈ P }
    para l de 2 até n:                         /* comprimento da subcadeia */
        para i de 1 até n-l+1:                 /* posição inicial */
            T[i,l] = ∅
            para k de 1 até l-1:               /* ponto de corte */
                para cada A → B C ∈ P:
                    se B ∈ T[i,k] e C ∈ T[i+k, l-k] então
                        T[i,l] = T[i,l] ∪ {A}
    retorne  S ∈ T[1,n]
}
```

**Exemplo completo: `aabb` com a gramática FNC acima.** (Saída real do programa.)

| Célula | Subcadeia | Como se calcula | Resultado |
|---|---|---|---|
| T[1,1] | a | `X1 → a` | {X1} |
| T[2,1] | a | `X1 → a` | {X1} |
| T[3,1] | b | `X2 → b` | {X2} |
| T[4,1] | b | `X2 → b` | {X2} |
| T[1,2] | aa | k=1: {X1}×{X1} — nenhuma regra `A → X1 X1` | ∅ |
| T[2,2] | ab | k=1: {X1}×{X2} → `S → X1 X2` | {S} |
| T[3,2] | bb | k=1: {X2}×{X2} — nenhuma regra | ∅ |
| T[1,3] | aab | k=1: {X1}×T[2,2]={S} (nenhuma `A → X1 S`); k=2: T[1,2]=∅ | ∅ |
| T[2,3] | abb | k=1: {X1}×T[3,2]=∅; **k=2: T[2,2]={S}×T[4,1]={X2} → `Y1 → S X2`** | {Y1} |
| T[1,4] | aabb | **k=1: T[1,1]={X1}×T[2,3]={Y1} → `S → X1 Y1`**; k=2 e k=3 não casam | **{S}** |

Como `S ∈ T[1,4]`, **`aabb` é aceita**. Visualmente (linha de cima = resposta):

```
l=4 │ {S}
l=3 │  ∅    {Y1}
l=2 │  ∅    {S}    ∅
l=1 │ {X1}  {X1}  {X2}  {X2}
       a     a      b     b
```

**Árvore reconstruída** (seguindo os ponteiros "A veio de B C com corte k") e **derivação mais à esquerda**:

```
S ⇒ X1 Y1 ⇒ a Y1 ⇒ a S X2 ⇒ a X1 X2 X2 ⇒ a a X2 X2 ⇒ a a b X2 ⇒ a a b b
```

**Complexidade.** São 3 laços (`l`, `i`, `k`), cada um até `n`, e dentro deles percorremos as produções binárias:
**O(n³ · |P|)** de tempo e **O(n²)** células de memória. (O programa guarda também "de onde veio" cada símbolo, para a árvore.)

**Por que está correto (indução em `l`).** Para `l = 1` a tabela é exatamente as regras `A → a`. Para `l ≥ 2`: em FNC a
primeira regra usada em `A ⇒* w_i…w_{i+l-1}` é `A → B C`, e `B` deriva um prefixo de tamanho `k`, `C` o resto. Pela
hipótese de indução esses dois pedaços já estão em `T[i,k]` e `T[i+k,l-k]`. Testar **todos** os `k` cobre todas as divisões.

**CYK × análise preditiva/LR.**

| | Preditiva (LL(1)) / LR | CYK |
|---|---|---|
| Gramáticas aceitas | só as que passam nas restrições (sem recursão à esquerda, sem conflitos na tabela…) | **qualquer GLC** (após virar FNC) |
| Ambiguidade | precisa ser eliminada | tolera (e pode contar as árvores) |
| Tempo | O(n) | O(n³ · \|P\|) |
| Uso típico | compiladores reais | linguagem natural, teoria, gramáticas gerais |

É por isso que compiladores usam LL/LR (rápidos) e o CYK aparece onde a gramática é ambígua ou geral.

---

## 3. Arquitetura do código

```
main.py                    abre a janela
glc/   ← LÓGICA (nada de interface; dá para testar sem tela)
  gramatica.py             Gramatica, Producao, Passo; ler_gramatica(); impressão
  simplificacao.py         eliminar_estereis / _inalcancaveis / _epsilon / _simples; simplificar_tudo()
  fnc.py                   converter_fnc(), esta_em_fnc()
  cyk.py                   executar_cyk()
  arvore.py                construir_arvore(), derivacao_mais_a_esquerda(), posicionar()
  exemplos.py              EXEMPLOS
gui/   ← INTERFACE (só desenha; chama glc/)
  janela.py                Janela: entrada + abas + botões
  escritor.py              Escritor: escreve texto formatado numa aba
  painel_cyk.py            PainelCYK: tabela + passo a passo
  painel_arvore.py         PainelArvore: desenho da árvore + derivação
tests/                     unittest
```

**Princípio de design: separar lógica de interface.** `glc/` não importa Tkinter. Isso permite testar tudo
automaticamente e explicar "o algoritmo" sem falar de tela.

**Fluxo de dados** (cada seta é "devolve um objeto que a próxima função recebe"):

```
str ──ler_gramatica──► Gramatica ──simplificar_tudo──► ResSimplificacao.gramatica ──converter_fnc──► ResFNC.gramatica
                                                       (+ gera_epsilon, passos)                       (+ passos)
                                    str (sentença) ──tokenizar_sentenca──► list[str] ──┐
                                                                                       ▼
                                          ResFNC.gramatica + tokens + gera_epsilon ──executar_cyk──► ResultadoCYK
                                                                                       ▼
                                                                          construir_arvore ──► No (árvore)
```

**Estruturas principais** (todas `dataclass`/`NamedTuple`):

| Estrutura | Campos | Para quê |
|---|---|---|
| `Producao` | `esq: str`, `dir: tuple[str,...]` | Uma regra. `dir = ()` significa ε. É imutável e comparável — por isso dá para tirar duplicatas num `set`. |
| `Gramatica` | `N, T, P, S` | A 4-upla da notação formal. `N` sempre começa por `S`. |
| `Passo` | `titulo, explicacao, detalhes, gramatica` | Um passo explicável; a interface só imprime. |
| `Celula` | `conjunto`, `origens` | Uma célula `T[i,l]`: os não-terminais e **de onde veio** cada um. |
| `PassoCYK` | `tipo, i, l, subcadeia, resultado, cortes` | Preencher uma célula, com todos os cortes `k` testados. |
| `No` | `simbolo, filhos, terminal` | Nó da árvore. |

---

## 4. O código, arquivo por arquivo

### 4.1 `glc/gramatica.py`

**`eh_nao_terminal(s)`** — expressão regular `^[A-Z][0-9]*'*$`: maiúscula + dígitos/apóstrofos. Assim `E'` e `T1` são
**um** símbolo, e tudo o mais é terminal.

**`tokenizar_direita(texto, espacada)`** — quebra *uma alternativa* em símbolos.
- sem espaços: `re.findall(r"[A-Z][0-9]*'*|.", t)` → `aSb` vira `a`, `S`, `b`;
- com espaços: `t.split()` → `E + E` vira `E`, `+`, `E`, e `id` é **um** terminal.
- `ε` (ou `eps`, `epsilon`, `&`) vira a tupla vazia `()`.

**`_usa_modo_com_espacos(linhas)`** — decide o modo **para a gramática inteira**: se qualquer alternativa tiver
espaço *entre* símbolos, todas são lidas palavra a palavra. (Comentários e linhas vazias são ignorados.)

**`ler_gramatica(texto, inicial)`** — o parser. Para cada linha: acha a seta (`->`, `→`, `=>`), confere que o lado
esquerdo é **um** não-terminal (senão erro "não é GLC"), divide por `|` e tokeniza. Aceita linhas de continuação
começando por `|`. Devolve `ResultadoLeitura(ok, erros, avisos, gramatica)` — **nunca lança exceção**; a interface só
mostra as mensagens. O símbolo inicial é o campo da tela ou, se vazio, o lado esquerdo da 1ª regra.

**`montar_gramatica(producoes, S)`** — remove duplicatas (mantendo a ordem) e **calcula `N` e `T` a partir das
produções**. Por isso, depois de remover símbolos, `N` e `T` encolhem sozinhos (o terminal `d` some quando `D` é eliminado).

**`dir_para_texto` / `linhas_gramatica` / `notacao_formal`** — impressão. `dir_para_texto` só junta os símbolos sem
espaço quando isso pode ser **lido de volta** sem ambiguidade (ex.: `A 0` precisa de espaço, senão `A0` seria um
não-terminal). Há um teste "ida e volta" para isso.

### 4.2 `glc/simplificacao.py`

Todas as funções **recebem uma `Gramatica` e devolvem uma nova** (não alteram a original).

**`eliminar_estereis(g)`** — implementa `Nf`:
```python
while True:
    novos = [p.esq for p in g.P if p.esq not in ferteis and todos os símbolos de p.dir são terminais ou estão em ferteis]
    if not novos: break          # ponto fixo: nada mudou
    ferteis.update(novos); iteracoes.append(...)
```
Note o detalhe: cada iteração usa o conjunto da iteração **anterior** (calculamos `novos` e só depois adicionamos), para a saída
`Nf1, Nf2…` ficar igual ao cálculo feito à mão. `linguagem_vazia = g.S not in ferteis`.

**`eliminar_inalcancaveis(g)`** — implementa `Vi` do mesmo jeito (a busca parte de `S`; terminais também entram em `Vi`, por
isso a saída mostra `{S, a, A}`). Devolve também `removidos_N` e `removidos_T`.

**`eliminar_epsilon(g)`** — duas partes:
1. calcula `Ne` (ponto fixo; `all(...)` sobre `dir = ()` dá `True`, então `A → ε` entra logo na 1ª iteração);
2. para cada produção, `posicoes` = índices dos símbolos anuláveis, e um laço `for mascara in range(1 << len(posicoes))`
   percorre **todos os subconjuntos** (cada bit da máscara = "apagar este símbolo?"). A variação vazia é descartada.
   A ordem das variações (`bDCe | bCe | bDe | be`) segue a ordem da máscara de bits.

**`eliminar_simples(g)`** — primeiro calcula `fecho[A]` por busca em largura nas unitárias; depois, para cada
`A` e cada `B` no fecho, copia as produções **não-unitárias** de `B` para `A`. Lança `ValueError` se a gramática ainda
tiver ε (pré-requisito do algoritmo).

**`_passos_inuteis(g, rotulo)`** — roda estéreis + inalcançáveis e monta os dois `Passo` explicativos. Devolve também
`mudou`, usado para decidir se a "limpeza" aparece.

**`simplificar_tudo(g)`** — o pipeline. Ordem: inúteis → ε (+limpeza) → simples (+limpeza). Devolve
`ResSimplificacao(gramatica, gera_epsilon, linguagem_vazia, passos)`.

### 4.3 `glc/fnc.py`

**`esta_em_fnc(g)`** — confere cada produção: `(1 terminal)` ou `(2 não-terminais)`.

**`converter_fnc(g)`** — recusa gramática com ε/unitárias (`ValueError`). Dentro dela:
- `novo_nome("X")` / `novo_nome("Y")` geram `X1, X2…` / `Y1, Y2…` **pulando nomes que já existem** (se o usuário já tem
  um `X1`, não há colisão — há teste para isso);
- **TERM**: se `len(p.dir) >= 2` e há terminal, cada terminal vira `mapa[terminal]` (o mesmo terminal reaproveita o
  mesmo `Xi`) e, no fim, adiciona `Xi → a`;
- **BIN**: para `A → B1 B2 … Bk` (k ≥ 3), um laço cria `A → B1 Y1`, `Y1 → B2 Y2`, … e a última `Yk-2 → Bk-1 Bk`.

### 4.4 `glc/cyk.py` — o coração do trabalho

**`executar_cyk(g, tokens, gera_epsilon)`**:

1. `n == 0`: não há tabela; aceita se `gera_epsilon` (a flag guardada na simplificação).
2. Cria as células `cel[(l, i)]` para todo `1 ≤ l ≤ n`, `1 ≤ i ≤ n-l+1`.
3. **`l = 1`**: para cada `i`, para cada regra `A → a` com `a == tokens[i-1]`: `A` entra na célula.
4. **`l ≥ 2`** — os três laços do algoritmo:
   ```python
   for l in range(2, n + 1):
       for i in range(1, n - l + 2):
           for k in range(1, l):
               esq, dir_ = cel[(k, i)], cel[(l - k, i + k)]
               for p in regras_binarias:          # A → B C
                   B, C = p.dir
                   if B in esq.conjunto and C in dir_.conjunto:
                       c.adicionar(p.esq, Origem(B=B, C=C, k=k))
   ```
   `cel[(k, i)]` é `T[i,k]` e `cel[(l-k, i+k)]` é `T[i+k, l-k]` — **exatamente** a recorrência da seção 2.8.
5. Cada célula calculada vira um `PassoCYK` com **todos os cortes `k`** e o que casou — é isso que a tela mostra no passo a passo.
6. `aceita = g.S in cel[(n, 1)].conjunto`.
7. `num_arvores`: programação dinâmica `contar(A, i, l)` que soma, para cada origem de `A`, o produto das contagens dos dois filhos.

**`Celula.adicionar(A, origem)`** guarda `A` no conjunto **e** de onde veio (a lista `origens[A]`) — é o que permite
reconstruir a árvore depois sem refazer a análise.

### 4.5 `glc/arvore.py`

- **`construir_arvore(res)`**: recursivo. `construir(A, i, l)` pega `origens[A][0]`; se for terminal, devolve `A → a`;
  senão cria `A` com dois filhos `construir(B, i, k)` e `construir(C, i+k, l-k)`. Só usa a **primeira** derivação.
- **`derivacao_mais_a_esquerda(arvore)`**: mantém a "fronteira" (lista de nós) e, a cada passo, expande o **primeiro**
  nó que não é terminal, trocando-o pelos filhos. Registra a regra usada. É a derivação mais à esquerda.
- **`posicionar(arvore)`**: folhas recebem `x = 0, 1, 2…`; cada nó interno fica no **meio** dos filhos; `nivel` = profundidade.

### 4.6 `gui/`

- **`Janela`** (`janela.py`): monta a tela; cada botão chama o anterior (`reconhecer → converter_fnc → simplificar → analisar`),
  então nunca há resultado desatualizado. **Não tem regra de gramática.**
- **`Escritor`** (`escritor.py`): "caneta" de um `tk.Text`: `titulo()`, `paragrafo()`, `mono()`, `caixa_gramatica()`, `passo()`. Usa *tags* do Tkinter para estilo.
- **`PainelCYK`**: a tabela é uma grade de `Label`. `mostrar(res)` cria a grade; `_atualizar()` decide a cor de cada célula
  conforme `self.passo` (quantas células já foram calculadas): cinza = pendente, **amarelo** = a célula atual, **azul/verde** = os
  operandos `T[i,k]` e `T[i+k,l-k]` do passo atual. `ir_para(n)` é chamado pelos botões ◀ ▶ ⏭ ⏮. A resposta só é revelada quando
  `passo == len(passos)`.
- **`PainelArvore`**: desenha com `Canvas` (linhas, ovais e textos) usando as posições de `posicionar()`.

---

## 5. Decisões de projeto e limitações

| Decisão | Motivo |
|---|---|
| **Python + Tkinter, só biblioteca padrão** | Nada para instalar; roda em qualquer laboratório. |
| **Lógica separada da interface** | Testável sem tela; mais fácil de explicar. |
| **Sentença vazia por flag** (`gera_epsilon`) em vez de novo `S'` | Mais simples de explicar; o resultado é o mesmo. |
| **Reaplicar a limpeza de inúteis** após ε e simples | Essas transformações podem criar símbolos inúteis (ver 2.6). |
| **Modo "com espaços" decidido pela gramática toda** | Evita que `id` vire `i` + `d` quando outras linhas têm espaços. |
| **Cada passo guarda texto + gramática resultante** | A tela mostra o "porquê", não só o resultado final. |

**Limitações:**
- Terminais **maiúsculos** não são suportados (maiúscula = não-terminal).
- A árvore mostrada é da gramática **em FNC** (com `X1`, `Y1…`), não da original; e só uma árvore é desenhada.
- O "número de árvores" é contado **na FNC**: remover produções unitárias/ε pode juntar derivações equivalentes, então ele
  pode ser menor que na gramática original.
- O CYK testa **uma** sentença por vez (não gera sentenças).
- A etapa BIN não reaproveita sufixos iguais (pode criar `Y2` e `Y3` idênticos): a gramática fica um pouco maior, mas a linguagem é a mesma.
- `eliminar_epsilon` gera `2^k` variações por regra (k = nº de símbolos anuláveis na regra) — bom para gramáticas didáticas.

---

## 6. Testes

```bash
python -m unittest -v          # lógica (e interface, se houver tela)
xvfb-run -a python -m unittest tests.test_gui -v     # Linux sem tela
```

| Arquivo | O que verifica |
|---|---|
| `test_gramatica.py` | parser, modos de leitura, erros ("DD → dDD"), impressão e "ida e volta" |
| `test_simplificacao.py` | **exemplos clássicos** de cada transformação, o caso de linguagem vazia e o caso com ε e unitárias |
| `test_fnc.py` | TERM, BIN, nomes sem colisão, pré-condições |
| `test_cyk.py` | aceita/rejeita, ε, ambiguidade (2 árvores), recursão à esquerda, derivação mais à esquerda |
| `test_cyk.py` › `TestEquivalenciaComForcaBruta` | **9 gramáticas × todas as cadeias até 3–7 símbolos**: o resultado do CYK (depois de todas as transformações) tem de ser igual ao de uma geração por **força bruta** na gramática **original**. É a prova prática de que as transformações preservam a linguagem. |
| `test_gui.py` | janela, passo a passo, veredito, erro de GLC, ε, todos os exemplos |

---

## 7. Glossário

| Termo | Significado |
|---|---|
| **GLC** | Gramática Livre de Contexto (Tipo 2): `A → α` com um não-terminal à esquerda. |
| **Símbolo estéril** | Não gera nenhuma sentença de terminais. |
| **Símbolo inalcançável** | Nunca aparece numa forma sentencial derivada de `S`. |
| **ε-livre** | Sem produções `A → ε`. |
| **Produção simples/unitária** | `A → B`, com `B` não-terminal. |
| **FNC** | Forma Normal de Chomsky: só `A → BC` ou `A → a`. |
| **Forma sentencial** | Cadeia de terminais e não-terminais obtida durante uma derivação. |
| **Derivação mais à esquerda** | Sempre expande o não-terminal mais à esquerda. |
| **Ambígua** | Alguma sentença tem 2 ou mais árvores de derivação. |
| **Ponto fixo** | Repetir até um conjunto parar de crescer (`Nf`, `Vi`, `Ne`). |
| **T[i,l]** | Não-terminais que derivam a subcadeia de comprimento `l` começando em `i`. |
| **Corte `k`** | Posição onde a subcadeia é dividida em duas ao calcular `T[i,l]`. |
