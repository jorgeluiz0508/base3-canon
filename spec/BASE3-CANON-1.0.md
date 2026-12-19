# Especificação de Serialização Canônica — Arranjo BASE 3

**Versão do formato:** `BASE3-CANON-1.0`
**Revisão editorial:** `2` — 19 de dezembro de 2026. **Corrige um defeito de dado, não só de redação:** o vetor **V11 estava com o hash da folha crua**, contra o §9.5, que manda duplicar a folha única. O hash de V11 muda de `bdce22c5…` para `c7f3d2ec…`, e as duas implementações de referência foram corrigidas — elas tinham o mesmo defeito, porque o laço não roda com uma folha e a função devolvia a folha sem combinar. Também explicita o §5.2, que exige rejeitar chave duplicada **na leitura do JSON** e não na serialização. A versão do formato continua `BASE3-CANON-1.0`, porque **nenhum vetor muda de entrada** e o valor corrigido é o que o contrato sempre exigiu — o que estava errado era o gabarito.
**Revisão anterior:** `1.0.1` — corrigiu duas omissões de clareza (§3.3 e §11) apontadas em LAU-GO-2026-12-19-01.
**Padrão ratificado:** JSON Canonicalization Scheme — RFC 8785
**Data do congelamento:** 19 de dezembro de 2026
**Fundamento:** Ata de Ratificação ATA-RFC8785-2026-12-19-01, seção 8, obrigações 1 e 2
**Estado:** **CONGELADA** para fins do ensaio M0

---

## 0. O que esta especificação é

Este é o contrato de dados do Arranjo BASE 3 para serialização. Duas implementações independentes são escritas **a partir deste documento**, e nenhuma recebe código da outra. O ensaio do marco M0 verifica se este contrato é implementável de forma reprodutível.

**Este documento não descreve o comportamento de nenhuma implementação existente.** Onde a implementação do protótipo divergir do que está aqui escrito, a implementação é a que está errada — porque ajustar o contrato ao código inverte a finalidade do ensaio.

---

## 1. Escopo

Aplica-se a todo objeto que entre no cálculo de hash no ambiente off-chain do arranjo:

- o envelope de evento do registro encadeado interno;
- o registro canônico de negócio dentro do evento;
- a folha e os nós da árvore de Merkle da apuração diária;
- o estado de carteira por membro por dia.

Não se aplica a payload de API em trânsito, a documento de apresentação, nem a conteúdo de tela.

---

## 2. Tipo de dado: representação por valor

A serialização trabalha sobre um **modelo de valor**, não sobre a sintaxe de origem. Um valor é de exatamente um dos tipos abaixo.

| Tipo | Representação canônica | Observação |
|---|---|---|
| **Nulo** | `null` | Único literal aceito para ausência explícita |
| **Booleano** | `true` / `false` | Minúsculas |
| **Inteiro** | Dígitos decimais, sem sinal de mais, sem zeros à esquerda, sem expoente | Ver §3 |
| **Texto** | Cadeia entre aspas, escape mínimo | Ver §4 |
| **Lista** | Elementos entre `[` `]`, separados por `,` | Ordem **preservada** — ver §6 |
| **Objeto** | Pares entre `{` `}`, chaves ordenadas, pares separados por `,` | Ver §5 |

**Não existem tipos numéricos fracionários no domínio.** Este é o ponto mais importante do contrato e a razão da regra: **todo valor monetário é inteiro em unidade mínima** (centavos). Um valor de R$ 1.234,56 é o inteiro `123456`. Ver §3.2.

---

## 3. Números

### 3.1 Regra

Todo número no domínio do arranjo é **inteiro**. A serialização de um inteiro é a sua representação decimal:

- sem sinal de mais (`+5` → `5`);
- sem zeros à esquerda (`007` → `7`);
- sem separador de milhar;
- sem parte fracionária;
- sem expoente (`1e3` → `1000`);
- sem sufixo (`100.0` → `100`);
- o zero é `0`; o zero negativo (`-0`) é normalizado para `0`.

### 3.2 Valores monetários

Valor monetário é **sempre** inteiro em unidade mínima. O campo de valor nunca é fracionário.

> **V03 — Limite seguro.** Inteiros até `9007199254740991` (2^53 − 1) são representáveis com exatidão em ponto flutuante IEEE-754 de dupla precisão. Acima disso, a representação decimal canônica **deve** ser produzida a partir do inteiro textual, e não de um `number` de ponto flutuante. Este é o caso de borda V03, e a implementação que usar ponto flutuante acima do limite **falha** o vetor.

Em termos práticos: R$ 90.071.992.547.409,91 são `9007199254740991` centavos, o limite. Acima disso, o valor deve trafegar como texto ou ser rejeitado na entrada do domínio.

### 3.3 Rejeição

A implementação **deve** rejeitar, com erro, e não serializar:

- `NaN`, `Infinity`, `-Infinity`;
- qualquer valor fracionário.

**Sobre inteiro grande.** A implementação **não** rejeita inteiro acima do limite seguro: ela o serializa com exatidão, desde que receba o valor como inteiro exato (§3.2). O que ela rejeita é a **entrada em ponto flutuante** que já perdeu precisão antes de chegar — porque nesse caso o valor recebido não é o valor pretendido. A distinção entre os dois casos é o objeto da nota abaixo.

> **Nota de revisão 1.0.1 — a tensão do §3.2, resolvida.** A redação original desta cláusula mandava rejeitar "inteiro fora do intervalo representável" e, ao mesmo tempo, o §3.2 mandava serializar com exatidão o inteiro acima do limite. As duas regras, lidas isoladamente, apontam para lados opostos no vetor V03, e um implementador poderia concluir que deve **rejeitar** V03 — quando o contrato exige que ele **serialize**. A regra correta, agora explícita: **o domínio aceita inteiro de qualquer magnitude; o que ele não aceita é valor que chegou por tipo com perda de precisão.** Em termos práticos, a implementação rejeita `float64` acima do limite e aceita `big.Int`, `json.Number` inteiro, ou inteiro de precisão arbitrária da linguagem.
>
> Achado registrado por LAU-GO-2026-12-19-01, seção 10, achado 2. É omissão de clareza, e não de regra: o contrato do harness já resolvia a questão operacionalmente. Corrigida sem alteração de hash, porque nenhum vetor muda de valor.

---

## 4. Texto

### 4.1 Normalização Unicode — **obrigatória**

Toda cadeia é normalizada em **NFC** (Unicode Normalization Form C, forma composta) **antes** da serialização.

> **V05.** A cadeia `"café"` em forma decomposta (`c` `a` `f` `e` + U+0301) e em forma composta (`c` `a` `f` `é` U+00E9) produzem **o mesmo hash**, porque ambas são normalizadas para NFC antes de serializar.
>
> Este é o caso que mais diverge entre implementações escritas sem esta cláusula. Sem a normalização, as duas produzem hashes diferentes para a mesma palavra — e nenhuma das duas está "errada" aos próprios olhos.

### 4.2 Escape

Escape **mínimo**, exatamente o do RFC 8785:

| Caractere | Escape |
|---|---|
| Aspas `"` (U+0022) | `\"` |
| Barra invertida `\` (U+005C) | `\\` |
| Retrocesso (U+0008) | `\b` |
| Avanço de página (U+000C) | `\f` |
| Nova linha (U+000A) | `\n` |
| Retorno de carro (U+000D) | `\r` |
| Tabulação (U+0009) | `\t` |
| Demais controles U+0000–U+001F | `\u00XX`, com XX em minúsculas |

**Nada mais é escapado.** Em particular: barra `/` **não** é escapada, acentos **não** são escapados, e caracteres fora do plano básico **não** são escapados em `\uXXXX` — eles são emitidos como UTF-8 nativo.

### 4.3 Caracteres fora do plano básico

> **V06.** Um emoji como 😀 (U+1F600) é emitido como o par substituto UTF-16 que o representa, codificado em UTF-8. **Não** é emitido como `\ud83d\ude00`.

A distinção importa: `"\ud83d\ude00"` (com escape) e `"😀"` (nativo) são bytes diferentes e produzem hashes diferentes, embora representem o mesmo caractere.

---

## 5. Objetos

### 5.1 Ordenação de chaves

As chaves de um objeto são ordenadas por **unidades de código UTF-16**, em ordem crescente, comparação lexicográfica simples.

> **V07.** A chave `"0123456789"` (com zero à esquerda) ordena antes de `"1"`, porque `'0'` (U+0030) < `'1'` (U+0031) na primeira posição. Nenhuma normalização de chave é aplicada: `"01"` e `"1"` são chaves distintas e permanecem distintas.

A ordenação é **por unidade de código**, não por localidade. `Intl.Collator` e `localeCompare` produzem ordem diferente e **não** são conformes.

### 5.2 Duplicidade de chave

Chave repetida no mesmo objeto é **erro de entrada**. A implementação deve rejeitar, não escolher a primeira nem a última.

**Onde a rejeição acontece.** Este é o ponto onde implementações corretas deixam de ser conformes sem perceber: a duplicidade só pode ser detectada **na leitura do JSON**, e não na serialização. Quem decodifica para mapa de chaves — que é o caminho natural em toda linguagem — **perde a duplicata antes de qualquer verificação**, porque o decodificador padrão sobrescreve a chave repetida. Uma guarda escrita na função de serialização nunca dispara.

A implementação conforme lê o JSON em **nível de token**, ou com um gancho de pares, e **recusa** o objeto no momento em que encontra a segunda ocorrência da mesma chave. Vale para objeto aninhado, não só para a raiz.

> **Nota de revisão 2 — o §5.2 exige tratamento na leitura.** Registra-se o achado declarado em `Fonte_canonico_go_BASE3_v1.0.docx`, limitação conhecida: aquela implementação decodifica para mapa e **não** rejeita duplicidade, porque o decodificador padrão de Go sobrescreve. O mesmo valia para as implementações de referência em TypeScript e Python deste repositório, e foi corrigido nas duas.
>
> **Nenhum dos quinze vetores tem chave duplicada**, e por isso o ensaio não é afetado — mas um vetor que a tivesse revelaria a divergência, e é por isso que a regra precisa estar escrita. Se se quiser tornar a conformidade verificável, o caminho é acrescentar um **V14** com chave duplicada, cuja saída exigida é **recusa**, e não hash. Isso é vetor novo, em versão nova do formato, e não correção desta.

### 5.3 Chaves com valor ausente — **nulo não é ausente**

Esta é a regra que o RFC 8785 não resolve e que este contrato **decide**:

> **V08.** Um objeto com a chave `"lista"` presente e valor `[]` (lista vazia) é **diferente** de um objeto **sem** a chave `"lista"`. A presença da chave entra no hash; a ausência não.

Regras:

| Situação | Serialização |
|---|---|
| Chave presente, valor `null` | `"chave":null` — **entra no hash** |
| Chave presente, valor `[]` | `"chave":[]` — **entra no hash** |
| Chave presente, valor `{}` | `"chave":{}` — **entra no hash** |
| Chave ausente | A chave **não aparece**; não há `:null` implícito |

**Não existe "equivalência entre ausente e nulo" neste contrato.** Quem precisa de campo opcional com ausência explícita usa `null`, e o campo aparece. A distinção é decidida, não deixada ao implementador.

---

## 6. Listas

### 6.1 Ordem

A ordem dos elementos de uma lista **é preservada** e entra no hash. A serialização **não reordena** listas.

### 6.2 Listas que precisam de ordem determinística

Onde a ordem não é semanticamente significativa — por exemplo, a lista de eventos de um dia na apuração —, é a **camada de domínio** que ordena antes de entregar o valor à serialização. A ordem obrigatória é declarada no §9.

### 6.3 Lista vazia

> **V08.** A lista vazia é `[]`, e é distinta de ausente (§5.3).

---

## 7. Datas e horas

### 7.1 Instante em UTC

Data e hora são serializadas como **texto**, no formato estendido ISO 8601 com sufixo `Z` explícito e **exatamente três casas** de fração de segundo:

```
YYYY-MM-DDTHH:MM:SS.sssZ
```

> **V04.** `2026-12-19T13:45:30.000Z`. Fração truncada, nunca arredondada. Sempre `Z`, nunca `+00:00` nem deslocamento local. **Nenhuma conversão de fuso é aplicada na leitura**: o valor chega já em UTC e é emitido como chegou.

### 7.2 Data de referência (sem hora)

A data de apuração é campo **distinto** e é serializada como texto no formato:

```
YYYY-MM-DD
```

Não é o mesmo campo que o instante. Um evento tem os dois, e eles são independentes: `dataReferencia` é o dia a que o evento pertence; `timestampUtc` é o instante da gravação.

---

## 8. Envelope do evento

### 8.1 Estrutura

O casamento usado no cálculo de hash é:

```
{
  "correlationId":        <texto>,
  "hashAnterior":         <texto — 64 hex>,
  "hashPessoal":          <texto — 64 hex>,
  "registroCanonico":     <objeto>,
  "sequencia":            <inteiro>,
  "versaoBiblioteca":     <texto>,
  "versaoFormato":        <texto>
}
```

### 8.2 Regras

- `versaoFormato` **entra no hash** e vale `"BASE3-CANON-1.0"` nesta versão. Mudar a versão muda o hash de toda entrada, e é por isso que a versão integra o envelope: um evento não pode ser reinterpretado sob outra versão.
- `versaoBiblioteca` entra no hash. É a versão **exata** da biblioteca de referência da implementação, fixada por número completo.
- `hashAnterior` é obrigatório e vale 64 zeros no primeiro evento da cadeia de um membro:

```
0000000000000000000000000000000000000000000000000000000000000000
```

- `hashPessoal` é referência pseudonimizada, calculada no servidor. **Nunca dado pessoal direto.**

### 8.3 Hash

O hash do evento é:

```
hashEvento = SHA-256( UTF-8( CanonicalJSON( envelope ) ) )
```

Saída em hexadecimal minúsculo, 64 caracteres.

---

## 9. Árvore de Merkle

### 9.1 Folha

A folha é calculada sobre o `hashEvento` do evento, e **não** sobre dado pessoal:

```
folhaHash = SHA-256( UTF-8( "MERKLE_LEAF:" + hashEvento + ":" + correlationId ) )
```

### 9.2 Ordenação antes da árvore

Os eventos de um membro em um dia são ordenados por `sequencia` **crescente** antes da construção da árvore. A ordenação é do domínio e entra no resultado: duas ordens diferentes, dois conjuntos diferentes, duas raízes.

### 9.3 Nó interno

```
noHash = SHA-256( UTF-8( "MERKLE_NODE:" + esquerda + ":" + direita ) )
```

### 9.4 Número ímpar de folhas — **regra declarada**

Esta é a cláusula que o Roteiro exige por escrito, e aqui está:

> **V12 — Regra travada: DUPLICAÇÃO da última folha.**
>
> Quando um nível tem número ímpar de nós, o **último nó é duplicado** e combina consigo mesmo:
>
> ```
> noHash = SHA-256( "MERKLE_NODE:" + ultimo + ":" + ultimo )
> ```
>
> **Não se adota promoção** (passar o nó ímpar para o nível seguinte sem combinar). As duas regras produzem raízes válidas para o mesmo conjunto, e uma especificação que não declare qual delas vale fará duas implementações corretas divergirem.

Com três folhas `f1`, `f2`, `f3`:

```
n1 = NO(f1, f2)
n2 = NO(f3, f3)      ← duplicação
raiz = NO(n1, n2)
```

### 9.5 Uma folha

> **V11.** Com uma única folha, a raiz é o `noHash` da duplicação dela consigo mesma:
>
> ```
> raiz = SHA-256( "MERKLE_NODE:" + f1 + ":" + f1 )
> ```
>
> **Não** é a folha crua. A regra de duplicação do §9.4 vale também para o caso de uma folha, e a razão é uniformidade: um conjunto que cresce de um para dois eventos não pode mudar a forma do cálculo no primeiro passo.

### 9.6 Conjunto vazio

Não existe árvore vazia. Um dia sem eventos **não é selado** e aparece como **pendente**, nunca como raiz de conjunto vazio. A raiz de conjunto vazio (`SHA-256("BASE3_MERKLE_EMPTY_SET")`) do protótipo **não é conforme** este contrato, e é substituída por este item.

---

## 10. Operação de referência — V10

A operação de referência é o vetor V10, e contém todos os casos de borda em uma única entrada.

```json
{
  "correlationId": "CCB-2026-0471",
  "hashAnterior": "0000000000000000000000000000000000000000000000000000000000000000",
  "hashPessoal": "3f2a1b8c9d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8",
  "registroCanonico": {
    "chaveIdempotencia": "ass:CCB-2026-0471:as_7f3a91",
    "contratoNumero": "CCB-2026-0471",
    "dataReferencia": "2026-12-19",
    "estadoAnterior": "AGUARDANDO_ASSINATURA",
    "estadoPosterior": "ASSINADA",
    "eventoNome": "ASSINATURA_VALIDADA",
    "membroAtestador": "Supermercado Aurora Ltda",
    "membroId": "0123456789",
    "objetoAninhado": {
      "campo": "valor",
      "nivel": 2
    },
    "objetoAninhadoVazio": {},
    "origem": "APP_CONSUMIDOR",
    "quantidadeParcelas": 4,
    "textoComAcento": "café",
    "textoComEmoji": "😀",
    "timestampUtc": "2026-12-19T13:45:30.000Z",
    "totalComprometidoCentavos": 69316,
    "valorCentavos": 62000,
    "version": "1.0"
  },
  "sequencia": 1,
  "versaoBiblioteca": "1.0.0",
  "versaoFormato": "BASE3-CANON-1.0"
}
```

Requisitos satisfeitos por esta entrada: valor com centavos não nulos (62000), data UTC com fração, data de referência sem hora em campo distinto, identificador de membro como texto com zero à esquerda (`0123456789`), texto com acento composto (`café`), caractere fora do plano básico (`😀`), objeto aninhado preenchido, objeto aninhado vazio explícito, hash anterior obrigatório, e versão de formato e de biblioteca no envelope.

---

## 11. Os quinze vetores, correspondentes a treze casos

| Vetor | Caso | Entrada (resumo) | O que se exige |
|---|---|---|---|
| **V01** | Inteiro com centavos | `{"valor": 123456}` | Hash idêntico nas duas implementações |
| **V02** | Inteiro com zero final | `{"valor": 120000}` | Hash **distinto** de V01 e idêntico entre as duas |
| **V03** | Acima do limite seguro | `{"valor": 9007199254740993}` como inteiro textual | Hash idêntico, **sem arredondamento** |
| **V04** | Instante UTC | `{"ts": "2026-12-19T13:45:30.000Z"}` | Hash idêntico, sem conversão de fuso |
| **V05** | Acento composto × decomposto | `{"t": "café"}` (NFC) e `{"t": "café"}` (NFD) | **Mesmo hash** — normalização NFC |
| **V06** | Emoji | `{"e": "😀"}` | Hash idêntico, sem escape `\uXXXX` |
| **V07** | Identificador com zero à esquerda | `{"id": "0123456789"}` | Zeros preservados |
| **V08** | Lista vazia × chave ausente | `{"a": [], "b": 1}` e `{"b": 1}` | **Hashes distintos** |
| **V09** | Objeto aninhado | `{"x": {"b": 1, "a": 2}}` | Ordem interna também determinística |
| **V10** | Operação de referência | §10 | Hash de referência do sistema |
| **V11** | Merkle com uma folha | Uma folha | Duplicação aplicada — **não a folha crua** |
| **V12** | Merkle com três folhas | Três folhas | Duplicação da última, **não promoção** |
| **V13** | Merkle com quatro folhas | Quatro folhas | Hash idêntico nas duas |

**Treze casos, quinze vetores.** Os casos V05 e V08 aparecem como dois vetores cada — V05a e V05b, V08a e V08b — porque o que se verifica neles é uma **relação entre duas entradas** (mesmo hash no primeiro, hashes distintos no segundo), e não o hash de uma entrada isolada. A contagem de treze casos do Roteiro e a de quinze vetores deste ensaio descrevem a mesma coisa, e a nomenclatura é o que difere. Não é divergência de contrato.

> **Nota de revisão 1.0.1 — a contagem.** Registra-se o achado de LAU-GO-2026-12-19-01, seção 10, achado 1. A redação original desta seção dizia "os treze vetores" e listava treze linhas em que V05 e V08 já apareciam como pares, o que dava quinze entradas. Sugere-se que a condição 3 do Roteiro passe a dizer "quinze vetores correspondentes a treze casos", para que a contagem não precise ser reconciliada por quem lê.

---

## 12. Seed determinístico para Merkle

Para que os vetores de Merkle sejam reprodutíveis, as folhas dos vetores V11–V13 usam valores fixos declarados:

```
f1 = hashEvento = "1111111111111111111111111111111111111111111111111111111111111111", correlationId = "CCB-2026-0001"
f2 = hashEvento = "2222222222222222222222222222222222222222222222222222222222222222", correlationId = "CCB-2026-0002"
f3 = hashEvento = "3333333333333333333333333333333333333333333333333333333333333333", correlationId = "CCB-2026-0003"
f4 = hashEvento = "4444444444444444444444444444444444444444444444444444444444444444", correlationId = "CCB-2026-0004"
```

V11 usa `f1`. V12 usa `f1, f2, f3`. V13 usa `f1, f2, f3, f4`.

---

## 13. O que esta especificação não decide

- **Qual biblioteca** de canonicalização cada linguagem usa. Isso vai na ata de congelamento, por versão exata.
- **A assinatura** do atestador. Ela é sobre o `hashEvento`, e o algoritmo é da Fase 5, não da serialização.
- **O formato de apresentação.** Certidão e tela usam outro contrato.

---

## 14. Divergência entre implementações

Se duas implementações divergirem, aplica-se o §8 do Roteiro do Ensaio: identifica-se a cláusula deste documento que decide o caso. **Havendo cláusula, corrige-se a implementação; não havendo, este documento é omisso e deve ser versionado antes de nova execução.** Ajustar este documento para descrever o comportamento de uma implementação é vedado.

---

**Fim da especificação. Versão BASE3-CANON-1.0, revisão editorial 2, congelada em 19 de dezembro de 2026.**
