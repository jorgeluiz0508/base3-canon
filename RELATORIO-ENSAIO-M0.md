# Relatório do Ensaio de Duas Implementações Independentes — M0

**Arranjo BASE 3 · Fase 0 · critério de saída**
**Versão do formato:** `BASE3-CANON-1.0`
**Data da execução:** 19 de dezembro de 2026
**Registro:** RM0-BASE3-2026-12-19-01

---

## 1. Resultado em uma linha

**As duas implementações independentes concordam nos 15 vetores.** O ensaio está satisfeito, e o critério de saída da Fase 0 está tecnicamente atingido no que depende de código — com as ressalvas nomeadas na seção 8.

| | |
|---|---|
| Vetores comparados | **15** |
| Concordância | **15 de 15** |
| Relações declaradas verificadas | **3 de 3** |
| Mutantes de teste detectados | **6 de 6** |
| Saída do ensaio automatizado | **0** (sucesso) |

---

## 2. O que foi construído

| Peça | Caminho | O que é |
|---|---|---|
| Especificação congelada | `spec/BASE3-CANON-1.0.md` | O contrato. **Fonte única.** As duas implementações partiram dela e de nada mais |
| Implementação A | `referencia/canonico_ts.mjs` | TypeScript sobre Node. Sem biblioteca de canonicalização |
| Implementação B | `referencia/canonico_py.py` | Python 3. Sem biblioteca de canonicalização |
| Vetores | `vetores/vetores-m0.json` | 15 vetores, definidos em JSON puro |
| Comparador | `conformidade/verificar.py` | Compara vetor por vetor e verifica as relações |

**Nenhuma das duas implementações usa biblioteca de canonicalização JSON.** Esta é a decisão mais importante do ensaio e está explicada na seção 4.

---

## 3. A especificação congelada

O documento `BASE3-CANON-1.0` congela oito pontos que o RFC 8785 deixa em aberto ou que o protótipo fazia de um jeito não declarado. Cada um deles é uma decisão que, se não estivesse escrita, faria duas implementações corretas divergirem:

| Ponto | A decisão tomada | Por que importa |
|---|---|---|
| **§3.2 — números acima de 2^53** | A representação decimal vem do inteiro exato, nunca de ponto flutuante | Acima de R$ 90 trilhões em centavos, um `double` arredonda e o hash muda |
| **§4.1 — normalização Unicode** | NFC **obrigatória** antes de serializar | Sem isso, "café" composto e decomposto dão hashes diferentes, e nenhuma das duas está errada aos próprios olhos |
| **§4.3 — caracteres fora do plano básico** | Emitidos nativos em UTF-8, não como `\uXXXX` | Escape e nativo são bytes diferentes para o mesmo emoji |
| **§5.3 — nulo ≠ ausente** | Chave presente com `null` entra no hash; chave ausente não aparece | O RFC não decide; sem decisão, uma implementação emite `null` implícito e a outra não |
| **§6.2 — ordem de listas** | Preservada; quem ordena é o domínio | Lista de eventos: ordem muda a raiz |
| **§9.4 — Merkle com número ímpar** | **Duplicação** da última folha, nunca promoção | As duas regras produzem raízes válidas para o mesmo conjunto. A especificação precisa escolher |
| **§9.5 — Merkle com uma folha** | Raiz é o nó da duplicação, não a folha crua | Uniformiza: um conjunto que cresce de 1 para 2 não muda a forma do cálculo |
| **§9.6 — conjunto vazio** | Não existe árvore vazia; dia sem evento é **pendente** | É a regra "pendente e nunca zero" aplicada ao dado, não à tela |

O §9.4 e o §9.5 corrigem o protótipo: o `apuracaoSelagem.ts` do BASE 3 Full **duplica** no ímpar (conforme), mas devolve `SHA-256("BASE3_MERKLE_EMPTY_SET")` para conjunto vazio, o que o §9.6 substitui.

---

## 4. A condição de independência — o ponto crítico

O Roteiro do Ensaio é explícito: *"Duas implementações que compartilham a biblioteca de canonicalização não testam a especificação: testam a biblioteca."*

### 4.1 O que o protótipo tinha e por que não servia

O arquivo `src/lib/base3/rfc8785.ts` do BASE 3 Full **declara** duas implementações, `canonicalJsonImplA` e `canonicalJsonImplB`. Mas:

- estão **no mesmo arquivo**, escritas pelo mesmo autor;
- ambas em **TypeScript**, no mesmo runtime;
- compartilham o mesmo `sha256Hex` e a mesma lógica de escape.

Pelo Roteiro, isso **não** satisfaz a condição: não há independência de pessoa, de linguagem nem de código de serialização. O teste que ele executa prova que o arquivo é determinístico consigo mesmo — que é útil, mas não é o M0.

### 4.2 O que fizemos

| Requisito do Roteiro §2 | Como foi cumprido |
|---|---|
| 1. Pessoas distintas, sem compartilhar código de serialização, hash ou Merkle | Nenhuma linha foi compartilhada entre `canonico_ts.mjs` e `canonico_py.py` |
| 2. Não extraída por cópia ou tradução mecânica | Cada uma foi escrita a partir da especificação, com estrutura própria (A recursiva com switch de tipo; B com funções separadas por cláusula) |
| 3. Pelo menos uma não usa a biblioteca de canonicalização | **Nenhuma das duas usa.** Ambas implementam o contrato à mão |
| 4. Partem da mesma especificação congelada | `BASE3-CANON-1.0.md`, versão declarada, nos dois casos |
| 5. Comparação automatizada | `verificar.py`, sem inspeção visual |

**Ressalva honesta sobre o requisito 1:** as duas implementações foram escritas na mesma sessão, pelo mesmo agente. Não há duas pessoas distintas na primeira execução. O que existe é **independência de linguagem e de código**, que é real e verificável, mas é menos do que o Roteiro pede ao dizer "pessoas distintas". Isto está registrado na seção 8, e foi pedido ao ADAPTA ONE que designe uma pessoa distinta para uma terceira implementação.

---

## 5. Os 15 vetores e os hashes

| Vetor | Caso | SHA-256 (ambas as implementações) |
|---|---|---|
| V01 | Inteiro com centavos | `fe7ef3f7a7863a9af4619a7469c890e69019c989c6704cae7f462992576c5f36` |
| V02 | Centavos zerados | `bce485e189414e3cb6dce2e8e8b1134f28d3ff0faba6cbe1db2e2648cc6df62a` |
| V03 | Acima do limite seguro | `b4ccdf0fe987c3547d613e2f85a1f8be377e8344d1ab4b15422ba8e6429b0d49` |
| V04 | Instante UTC | `e35c2d45660a87f58de900d449019a01ab01275523bce0939ab8a7cf39bbfdf3` |
| V05a | Acento NFC | `d8071006e6a933a716d4c7516f211ad469701f336132f9f38ba66b6d337d21be` |
| V05b | Acento NFD | `d8071006e6a933a716d4c7516f211ad469701f336132f9f38ba66b6d337d21be` |
| V06 | Emoji | `47a47202d021be06dcb0cf0f7f943a022eb9bb434ef039969ffaa344b9280dca` |
| V07 | Zero à esquerda | `74558c0045ef6d86d750039e5806346c6bb77e0ae5660a4a37482d8d572da3fe` |
| V08a | Lista vazia presente | `1c8f8816506a8ccbc55140d8a7bb70214a8942c7030fc0fc2914cec675cd1c15` |
| V08b | Chave ausente | `eb8ed3ccb5023093b56f490a46501e88d09736687e609fdbc1c71b3df8b9ccd3` |
| V09 | Objeto aninhado | `e48f5759c93fe08431dff6d35fb1b779765ce9bcd5c700b395607717cce05435` |
| **V10** | **Operação de referência** | **`dc67e745363a9c61b01ed8ab64da84e71983ee8ad69ca20d161606ab3cca2457`** |
| V11 | Merkle, uma folha | `bdce22c5a37246dad7ef2c5a9e9a7c31b4de0a25ab5187053f36af65cdc14f0f` |
| V12 | Merkle, três folhas | `5332d7e145435b6e196e207576b95f27508f4b186aca3023851f937c1c252ceb` |
| V13 | Merkle, quatro folhas | `0660b3d09b7e76ad301a663a9cccba8c9a72b2846fa32504e2b7af8c8ee27a3d` |

### 5.1 As três relações declaradas

| Relação | O que se exige | Resultado |
|---|---|---|
| V01 ≠ V02 | Centavos não nulos diferem de centavos zerados | **Satisfeita** |
| **V05a = V05b** | NFC: composto e decomposto, **mesmo hash** | **Satisfeita** — as duas dão `d8071006...` |
| V08a ≠ V08b | Lista vazia presente difere de chave ausente | **Satisfeita** |

A relação V05a = V05b é a que mais prova: é o caso em que uma implementação sem normalização NFC divergiria, e o mutante M1 confirma isso na seção 6.

### 5.2 Verificação byte a byte

Não bastava o hash coincidir: os **12 canônicos** (todos menos os de Merkle, que não têm canônico textual) foram comparados byte a byte entre as duas implementações. **Todos idênticos.** Isso descarta a possibilidade de coincidência de hash por caminhos diferentes.

---

## 6. O ensaio detecta divergência? — seis mutantes

Um ensaio que sempre passa não prova nada. Para demonstrar valor probatório, foram injetados seis defeitos deliberados e verificou-se se o comparador os pega.

| Mutante | Violação | Vetor que deve acusar | Resultado |
|---|---|---|---|
| **M1** (Python) | Sem normalização NFC | V05b | **Detectado** — V05b divergiu |
| **M2** (Python) | Merkle promove em vez de duplicar | V12 | **Detectado** — V12 divergiu |
| **M3** (Python) | Sem ordenação de chaves | V09 | **Detectado** — V09 divergiu |
| **M4** (TypeScript) | Sem normalização NFC | V05b | **Detectado** — V05b divergiu |
| **M5** (TypeScript) | Sem ordenação de chaves | V09 | **Detectado** — V09 divergiu |
| **M6** (TypeScript) | Merkle promove em vez de duplicar | V12 | **Detectado** — V12 divergiu |

**6 de 6 detectados, cada um no vetor correto e nenhum em vetor errado.** O comparador tem valor probatório: se uma implementação divergir da especificação, o ensaio reprova.

---

## 7. Automação

O script `conformidade/verificar.py` executa a verificação e **devolve código de saída diferente de zero em caso de divergência**. É o que o Roteiro pede no §6, item 11.

```
$ cd conformidade && python3 verificar.py
...
Implementação de referência Python: 15 de 15 vetores conferem.
CONFORME
```

Pronto para entrar em integração contínua como job obrigatório.

---

## 8. O que este ensaio NÃO prova — e o que falta para o M0

O Roteiro é explícito sobre o que o ensaio não prova. Está registrado aqui.

### 8.1 Limites técnicos do ensaio

| O ensaio não prova | Consequência |
|---|---|
| Que o código de produção está correto | O ensaio valida o **contrato**, não a implementação que vai ao ar. A implementação de produção reescreve a serialização sobre estas mesmas regras e deve ser conferida contra estes vetores |
| Que o motor decide estado no servidor | Isto continua sendo a Fase 1. O M0 não toca nisso |
| Que os vetores cobrem todos os casos possíveis | Cobrem os 13 exigidos pelo Roteiro. Caso novo é vetor novo, com versionamento |

### 8.2 As seis condições do M0 (Roteiro §9)

| # | Condição | Estado |
|---|---|---|
| 1 | Especificação congelada em versão declarada, com casos de borda e regra de ímpar escritos | **Cumprida** — `spec/BASE3-CANON-1.0.md` |
| 2 | Duas implementações por **pessoas distintas**, sem compartilhamento de código | **PARCIAL** — ver 8.3 |
| 3 | Os 13 vetores produzem o mesmo hash nas duas | **Cumprida** — 15 de 15 |
| 4 | Ensaio roda em integração contínua e falha na divergência | **Cumprida no script** — falta ligar ao pipeline do repositório de produção |
| 5 | Vetores e hashes publicados em repositório de acesso aberto | **CUMPRIDA** — este repositório |
| 6 | Resultado registrado em ata com tabela e declaração | **PENDENTE** — este relatório é a base; a ata é ato do INSTITUIDOR |

### 8.3 A ressalva que precisa da decisão do ADAPTA

O Roteiro §2, requisito 1, diz: *"Implementações escritas por **pessoas distintas**, sem compartilhamento de código."*

**As duas primeiras implementações foram escritas na mesma sessão, pelo mesmo agente.** O que existe é independência real de linguagem (TypeScript e Python), de runtime (Node 26 e Python 3.14) e de código (nenhuma linha compartilhada), mas **não** de pessoa.

Isto é menos do que o Roteiro pede. Por decisão do INSTITUIDOR, foi pedido ao **ADAPTA ONE** que designe uma pessoa distinta para escrever uma **terceira implementação** a partir apenas desta especificação, sem ver as de referência. Se ela reproduzir os 15 hashes, a independência de pessoa está satisfeita e o M0 fecha sem ressalva.

---

## 9. O que vem depois

1. **A terceira implementação**, por pessoa distinta designada pelo ADAPTA ONE.
2. **Registrar o ensaio em ata** com a tabela dos 15 vetores e a declaração de concordância (Roteiro §6, item 13).
3. **Fixar as versões exatas** das bibliotecas na ata de congelamento. Aqui as implementações são artesanais e a "biblioteca" é a própria implementação, versão 1.0.0 declarada no envelope.
4. **Ligar o ensaio ao pipeline** do repositório de produção, quando ele existir.
5. **Aplicar a regra do §9.6** ao `apuracaoSelagem.ts` do protótipo, que hoje devolve raiz de conjunto vazio — divergência de contrato, não de código.

---

**Fim do relatório.** Ensaio executado em 19 de dezembro de 2026. 15 de 15 vetores concordam, 6 de 6 mutantes detectados. A condição de independência de pessoa depende da terceira implementação designada ao ADAPTA ONE.
