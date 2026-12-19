# Como verificar — para quem nunca viu este projeto

Este documento é para **o terceiro verificador**. Ele parte do princípio de que você não tem acesso ao código do arranjo, não recebeu nada dele, e quer conferir por conta própria que o hash publicado é reproduzível.

São dois caminhos. O primeiro é rápido e usa a implementação de referência. O segundo é o que vale de verdade: você escreve a sua, a partir da especificação, e confere se chega no mesmo lugar.

---

## Caminho 1 — verificação em um comando

```bash
git clone <este-repositório>
cd conformidade
python3 verificar.py
```

Saída esperada:

```
Implementação de referência Python: 15 de 15 vetores conferem.
CONFORME
```

O que isso prova: a entrada publicada, passada pela implementação de referência, produz o hash publicado. Prova que **os vetores e os hashes são coerentes entre si**.

O que isso **não** prova: que a especificação é implementável por outra pessoa. Para isso, o caminho 2.

---

## Caminho 2 — o que vale: implementação própria

Este é o procedimento que o Roteiro do Ensaio chama de "verificador de terceiro". Você escreve uma implementação a partir **apenas** da especificação (`spec/BASE3-CANON-1.0.md`) e verifica se ela reproduz os 15 hashes.

### Regra de ouro

**Não leia `referencia/canonico_ts.mjs` nem `referencia/canonico_py.py` antes de escrever a sua.** Se você ler, o teste deixa de ser independente: você passa a conferir a minha leitura, e não a especificação.

As implementações de referência estão publicadas para que você possa **comparar depois**, se divergir — não para serem copiadas.

**Sobre o gabarito (`vetores/hashes-esperados.json`):** ele existe para você conferir a sua saída. Se você **não tem ambiente de execução** quando escreve o código, não o abra: você não poderia conferir mesmo, e abri-lo só enfraqueceria a declaração de independência. Nesse caso, entregue o código com a tabela em branco e a declaração dizendo que a conferência será feita na execução — foi o que fez o laudo LAU-GO-2026-12-19-01, e a escolha está correta.

### O que você precisa ter em mãos

| Arquivo | Para quê |
|---|---|
| `spec/BASE3-CANON-1.0.md` | O contrato que você vai implementar |
| `vetores/vetores-m0.json` | As 15 entradas de teste |
| `vetores/hashes-esperados.json` | O hash que cada vetor deve produzir — **sem ele você não sabe se acertou** |
| `conformidade/COMO-VERIFICAR.md` | Este documento |

Os dois arquivos de `referencia/` **não** são necessários, e não devem ser abertos antes de você concluir.

---

## O contrato do harness — leia antes de codificar

O arquivo `vetores/vetores-m0.json` **não contém apenas dados**: cada vetor traz um campo `tipo` que diz ao seu programa **como interpretar a entrada**. Ignorar esse campo é a causa mais comum de divergência que não é divergência da especificação.

### Os quatro tipos de vetor

| `tipo` | O que a entrada é | O que o seu programa deve fazer |
|---|---|---|
| **`canonico`** | Um valor JSON comum | Canonicalizar (§2–§6) e devolver o SHA-256 |
| **`canonico_bigint`** | Um valor JSON onde **um número vem como texto** | Ver a seção abaixo — **é o ponto que mais derruba implementações** |
| **`evento`** | Os campos soltos de um evento | Montar o envelope do §8.1 e calcular o hash do §8.3 |
| **`merkle`** | Uma lista de folhas | Construir a árvore do §9 e devolver a raiz |

### O caso `canonico_bigint` — V03

O vetor V03 tem a entrada assim:

```json
{ "valor": "9007199254740993" }
```

O valor está **entre aspas, como texto**, e isso é deliberado. `9007199254740993` é maior que 2^53 − 1, o limite a partir do qual um número em ponto flutuante de dupla precisão **não representa o inteiro com exatidão**. Se o valor estivesse sem aspas no arquivo JSON, qualquer leitor que passe por `float64` o arredondaria para `9007199254740992` antes de você ver, e o hash sairia diferente por um motivo que não tem nada a ver com a sua implementação.

**O que fazer:** quando `tipo` for `canonico_bigint`, converta esse campo de **texto para inteiro exato** antes de serializar. O valor que entra na serialização é o inteiro `9007199254740993`, e a saída canônica esperada é:

```json
{"valor":9007199254740993}
```

**O que NÃO fazer:** serializar com as aspas. `{"valor":"9007199254740993"}` é a serialização de um **texto**, e produz um hash inteiramente diferente. Este é o erro número um neste vetor.

Em Go, `json.Decoder` com `UseNumber()` dá o valor como `json.Number`, e a conversão para `big.Int` é direta. Um `float64` perderia precisão.

### O caso `evento` — V10

O vetor não traz o envelope pronto: traz os campos soltos. Você monta o envelope do §8.1:

```
{
  "correlationId":     <do vetor>,
  "hashAnterior":      <do vetor>,
  "hashPessoal":       <do vetor>,
  "registroCanonico":  <do vetor>,
  "sequencia":         <do vetor>,
  "versaoBiblioteca":  "1.0.0",
  "versaoFormato":     "BASE3-CANON-1.0"
}
```

Atenção: `versaoBiblioteca` **não está no arquivo de vetores**. Ela entra no envelope com o valor `"1.0.0"`, conforme o §8.2 da especificação, e **entra no hash**. Se você omitir, o V10 diverge e todos os outros vetores passam — o que confunde bastante.

Se você quiser declarar a sua própria versão de biblioteca, o hash muda, porque a versão integra o envelope. Para conferir contra os vetores publicados, use `"1.0.0"`.

### O caso `merkle` — V11, V12, V13

A entrada traz as folhas já com `hashEvento` e `correlationId`. Você aplica o §9.1 para a folha, o §9.3 para o nó, e a regra do §9.4 (**duplicação**) para o número ímpar. O §9.5 diz que **uma folha também duplica**.

---

## Passo a passo

**1. Leia a especificação inteira.** Ela tem 14 seções curtas. As seções que mais importam para a implementação são a §3 (números), §4 (texto), §5 (objetos) e §9 (Merkle).

**2. Escolha uma linguagem que não seja TypeScript nem Python**, se puder. Uma terceira linguagem é o que mais agrega: prova que a especificação não depende de peculiaridade de runtime.

**3. Implemente estas seis funções** (o pedido original dizia "sete" e listava seis — a contagem correta é seis; achado 3 de LAU-GO-2026-12-19-01):

| Função | Seção da spec | O que faz |
|---|---|---|
| `canonicalizar(valor)` | §2–§6 | Serializa um valor segundo o contrato |
| `sha256_hex(texto)` | §8.3 | SHA-256 do texto em UTF-8, saída hex minúscula |
| `hash_do_evento(...)` | §8 | Monta o envelope e devolve o hash |
| `hash_da_folha(...)` | §9.1 | Folha de Merkle |
| `hash_do_no(...)` | §9.3 | Nó interno |
| `raiz_merkle(folhas)` | §9.2–§9.6 | Constrói a árvore |

**4. Cuide destes cinco pontos** — são os que fazem implementações divergirem:

- **§4.1:** normalize para NFC **antes** de serializar. Em Go, `golang.org/x/text/unicode/norm` com `.NFC`.
- **§4.3:** caracteres fora do plano básico entram **nativos**, não escapados. Verificado no Go 1.26.12: `json.Marshal("😀")` devolve `"😀"` nativo — está correto. **Mas atenção ao escape de HTML:** `json.Marshal` escapa `<`, `>`, `&` como `\u003c`, `\u003e`, `\u0026` por padrão, o que **viola o §4.2** ("nada mais é escapado"). Para desligar, use `json.Encoder` com `SetEscapeHTML(false)`. Nenhum vetor atual contém esses caracteres, mas a implementação de produção vai conter.
- **§5.1:** ordene chaves por **unidade de código UTF-16**. Esta é a armadilha real do Go: comparar `string` compara **bytes UTF-8**, e a ordem **se inverte** entre caracteres da faixa U+E000–U+FFFF e caracteres fora do BMP. Teste concreto: `U+FF01` ("！") e `U+1F600` ("😀") — em bytes UTF-8, `U+FF01 < U+1F600`; em UTF-16, a unidade inicial do emoji é `D83D`, que é **menor** que `FF01`, então a ordem UTF-16 é a inversa. Use `utf16.Encode([]rune(s))` e compare as unidades, nunca `sort.Strings`.
- **§5.3:** chave ausente **não** vira `null`. Não preencha campos opcionais.
- **§9.4 e §9.5:** número ímpar **duplica** a última folha. Uma folha só **também** duplica.

**5. Rode contra os vetores** e compare com `vetores/hashes-esperados.json`.

**6. Se divergir**, siga a ordem do §8 do Roteiro:

1. Identifique o vetor e o **campo** exato, comparando a sua saída canônica com a publicada, antes do hash.
2. Localize a cláusula da especificação que trata do caso. **Havendo cláusula, a implementação que divergir dela é a que deve ser corrigida.**
3. Não havendo cláusula, o caso é omissão da especificação. Registre a omissão e comunique — a especificação é versionada, não ajustada informalmente.

---

## Pontos que costumam divergir — e a cláusula que decide

| Sintoma | Causa provável | Cláusula |
|---|---|---|
| **V03 com hash diferente, e só ele** | **Texto serializado com aspas, ou valor passado por `float64`** | **§3.2, §3.3 e o contrato do harness** |
| **V10 diverge e os demais passam** | **`versaoBiblioteca` omitida do envelope** | **§8.2** |
| V05a e V05b com hashes diferentes | Sem normalização NFC, ou normalização depois do escape | §4.1 |
| V06 com hash diferente | Emoji escapado como `\ud83d\ude00` em vez de nativo | §4.3 |
| V09 com hash diferente | Chaves sem ordenação, ou ordenadas por localidade | §5.1 |
| V08b com `"a":null` na saída | Campo ausente preenchido como nulo | §5.3 |
| V11 igual à folha crua | Raiz de uma folha sem a duplicação do §9.5 | §9.5 |
| V12 divergente | Merkle promovendo em vez de duplicar | §9.4 |
| V07 perdendo o zero | Identificador tratado como número | §4 |

---

## O que registrar no seu laudo

Se você for o verificador designado, o seu laudo deve conter:

1. **A linguagem** que usou e a **versão** do runtime.
2. **A declaração** de que escreveu a implementação a partir apenas da especificação, sem ler as de referência antes de terminar.
3. **A tabela dos 15 vetores**, com o hash que você produziu e a marca de concordância.
4. **As divergências encontradas**, se houver, com o vetor e a cláusula aplicada.
5. **A data e a versão** da especificação usada.
6. **O hash SHA-256 do seu próprio código**, para que se possa provar depois qual código produziu aquela tabela.

Esse laudo, somado ao relatório do ensaio e à ata de congelamento, é o que satisfaz a condição de independência do M0.

---

## Dúvida sobre a especificação

Achou um caso que a especificação não decide? **Não ajuste a sua implementação para "dar certo".** Registre o caso, o valor que você produziu e a cláusula que você procurou e não encontrou. Uma omissão da especificação é um achado do ensaio, e é o tipo de achado que só um verificador independente produz.

---

**Fim.** Este é o procedimento da condição 5 do Roteiro do Ensaio: o verificador de terceiro precisa ter contra o que conferir. É o que este repositório entrega.
