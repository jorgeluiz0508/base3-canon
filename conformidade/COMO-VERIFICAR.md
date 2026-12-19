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

### Passo a passo

**1. Leia a especificação inteira.** Ela tem 14 seções curtas. As seções que mais importam para a implementação são a §3 (números), §4 (texto), §5 (objetos) e §9 (Merkle).

**2. Escolha uma linguagem que não seja TypeScript nem Python**, se puder. Uma terceira linguagem é o que mais agrega: prova que a especificação não depende de peculiaridade de runtime.

**3. Implemente estas sete funções:**

| Função | Seção da spec | O que faz |
|---|---|---|
| `canonicalizar(valor)` | §2–§6 | Serializa um valor segundo o contrato |
| `sha256_hex(texto)` | §8.3 | SHA-256 do texto em UTF-8, saída hex minúscula |
| `hash_do_evento(...)` | §8 | Monta o envelope e devolve o hash |
| `hash_da_folha(...)` | §9.1 | Folha de Merkle |
| `hash_do_no(...)` | §9.3 | Nó interno |
| `raiz_merkle(folhas)` | §9.2–§9.6 | Constrói a árvore |

**4. Cuide destes cinco pontos** — são os que fazem implementações divergirem:

- **§4.1:** normalize para NFC **antes** de serializar. Em Python, `unicodedata.normalize("NFC", s)`. Em Java, `Normalizer.normalize(s, Normalizer.Form.NFC)`. Em Go, você precisa de `golang.org/x/text/unicode/norm`.
- **§4.3:** caracteres fora do plano básico entram **nativos**, não escapados. Não use um escape de JSON padrão que converta emoji em `\uXXXX`.
- **§5.1:** ordene chaves por **unidade de código UTF-16**. Em Python, `s.encode("utf-16-be")` dá a ordenação certa; comparar `str` direto ordena por code point e **diverge** para caracteres fora do BMP.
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
| V05a e V05b com hashes diferentes | Sem normalização NFC, ou normalização depois do escape | §4.1 |
| V06 com hash diferente | Emoji escapado como `\ud83d\ude00` em vez de nativo | §4.3 |
| V09 com hash diferente | Chaves sem ordenação, ou ordenadas por localidade | §5.1 |
| V08b com `"a":null` na saída | Campo ausente preenchido como nulo | §5.3 |
| V11 igual à folha crua | Raiz de uma folha sem a duplicação do §9.5 | §9.5 |
| V12 divergente | Merkle promovendo em vez de duplicar | §9.4 |
| V03 arredondado | Inteiro grande passado por ponto flutuante | §3.2 |
| V07 perdendo o zero | Identificador tratado como número | §4 |

---

## O que registrar no seu laudo

Se você for o verificador designado, o seu laudo deve conter:

1. **A linguagem** que usou e a **versão** do runtime.
2. **A declaração** de que escreveu a implementação a partir apenas da especificação, sem ler as de referência antes de terminar.
3. **A tabela dos 15 vetores**, com o hash que você produziu e a marca de concordância.
4. **As divergências encontradas**, se houver, com o vetor e a cláusula aplicada.
5. **A data e a versão** da especificação usada.

Esse laudo, somado ao relatório do ensaio e à ata de congelamento, é o que satisfaz a condição de independência do M0.

---

## Dúvida sobre a especificação

Achou um caso que a especificação não decide? **Não ajuste a sua implementação para "dar certo".** Registre o caso, o valor que você produziu e a cláusula que você procurou e não encontrou. Uma omissão da especificação é um achado do ensaio, e é o tipo de achado que só um verificador independente produz.

---

**Fim.** Este é o procedimento da condição 5 do Roteiro do Ensaio: o verificador de terceiro precisa ter contra o que conferir. É o que este repositório entrega.
