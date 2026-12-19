# BASE3-CANON — Contrato de Serialização Canônica do Arranjo BASE 3

Repositório público do **contrato canônico de dados** do Arranjo BASE 3.

O objetivo é simples e específico: permitir que **qualquer terceiro**, sem acesso ao código do arranjo e sem receber nada dele, **reproduza os hashes** que o arranjo produz. É a condição para que uma prova emitida pelo arranjo possa ser verificada por quem não participou da sua construção.

- **Padrão ratificado:** JSON Canonicalization Scheme — **RFC 8785**
- **Versão do formato:** `BASE3-CANON-1.0`
- **Data do congelamento:** 19 de dezembro de 2026
- **Estado:** congelado

---

## Por que este repositório existe

Um arranjo de pagamentos que se propõe a produzir prova de apuração só tem valor probatório se um terceiro conseguir **conferir** a prova. Conferir, aqui, significa recalcular o hash de um evento a partir do registro de negócio e chegar exatamente no mesmo valor.

Isso não se demonstra com documentação em prosa. Se demonstra com:

1. **a especificação escrita**, com os casos de borda decididos, e não deixados ao implementador;
2. **vetores de teste publicados**, com a entrada e o hash esperado;
3. **implementações independentes** que concordam nesses vetores;
4. **o procedimento** de verificação, reproduzível por quem nunca viu o projeto.

É o que está aqui.

---

## O que está neste repositório

```
.
├── spec/
│   └── BASE3-CANON-1.0.md       o contrato congelado — comece por aqui
├── vetores/
│   ├── vetores-m0.json          15 vetores com entrada e relação esperada
│   └── hashes-esperados.json    o hash SHA-256 que cada vetor deve produzir
├── referencia/
│   ├── canonico_ts.mjs          implementação de referência em TypeScript
│   └── canonico_py.py           implementação de referência em Python
├── conformidade/
│   ├── verificar.py             recalcula e compara contra os hashes publicados
│   └── COMO-VERIFICAR.md        procedimento passo a passo
├── RELATORIO-ENSAIO-M0.md       o relatório do ensaio de duas implementações
└── LICENSE
```

---

## As oito decisões que este contrato congela

O RFC 8785 é um padrão público e resolve a maior parte do problema. Mas há oito pontos em que ele **não decide**, e uma especificação que os deixe em aberto fará duas implementações corretas divergirem. Este contrato decide os oito:

| Ponto | Decisão | Consequência de não decidir |
|---|---|---|
| **§3.2** | Inteiro acima de 2^53 vem do inteiro exato, nunca de ponto flutuante | Acima do limite, um `double` arredonda e o hash muda silenciosamente |
| **§4.1** | Normalização **NFC obrigatória** antes de serializar | "café" composto e decomposto dão hashes diferentes, e nenhuma implementação está errada aos próprios olhos |
| **§4.3** | Caracteres fora do plano básico são emitidos **nativos em UTF-8**, não como `\uXXXX` | Escape e nativo são bytes diferentes para o mesmo caractere |
| **§5.3** | **Nulo ≠ ausente**: chave presente com `null` entra no hash; chave ausente não aparece | Uma implementação emite `null` implícito e a outra não |
| **§6.2** | Ordem de lista é **preservada**; quem ordena é a camada de domínio | A mesma lista em ordem diferente produz raiz diferente |
| **§9.4** | Merkle com número ímpar: **duplica** a última folha, **nunca promove** | As duas regras produzem raízes válidas. Sem escolha declarada, duas implementações corretas divergem |
| **§9.5** | Merkle com uma folha: raiz é o **nó da duplicação**, não a folha crua | Um conjunto que cresce de 1 para 2 muda a forma do cálculo |
| **§9.6** | **Não existe árvore vazia**: dia sem evento é pendente, nunca raiz de conjunto vazio | Vazio vira zero, e zero é uma afirmação falsa sobre um dia não apurado |

A decisão do §9.4 é a mais importante para quem for implementar: **duas bibliotecas de Merkle resolvem o nó ímpar de formas diferentes e ambas estão certas para os seus próprios conjuntos.** Sem uma cláusula escrita, o ensaio reprova por ambiguidade da especificação, e não por defeito da implementação.

---

## Como verificar em um comando

```bash
cd conformidade
python3 verificar.py
```

Saída esperada:

```
Implementação de referência Python: 15 de 15 vetores conferem.
```

O verificador recalcula cada hash a partir da entrada publicada e compara com o hash esperado publicado. Ele **não confia** no hash esperado: compara os dois.

Para conferir com uma implementação própria, sem usar as de referência, siga `conformidade/COMO-VERIFICAR.md`.

---

## Os 15 vetores

| Vetor | Caso | O que se exige |
|---|---|---|
| V01 | Inteiro com centavos | Hash idêntico nas duas implementações |
| V02 | Centavos zerados | **Distinto** de V01 |
| V03 | Acima do limite seguro | Hash exato, **sem arredondamento** |
| V04 | Instante UTC com fração | Sem conversão de fuso |
| V05a | Acento em forma composta (NFC) | — |
| V05b | Acento em forma decomposta (NFD) | **Mesmo hash que V05a** |
| V06 | Emoji (fora do plano básico) | Sem escape `\uXXXX` |
| V07 | Identificador com zero à esquerda | Zeros preservados |
| V08a | Lista vazia presente | — |
| V08b | Chave ausente | **Distinto** de V08a |
| V09 | Objeto aninhado | Ordem interna determinística |
| **V10** | **Operação de referência** | O vetor de referência do sistema |
| V11 | Merkle, uma folha | Duplicação aplicada |
| V12 | Merkle, três folhas | Duplicação da última, não promoção |
| V13 | Merkle, quatro folhas | Par |

O V10 é a operação de referência e contém, em uma única entrada, todos os casos de borda: valor com centavos, data UTC com fração, data de referência sem hora em campo distinto, identificador com zero à esquerda, acento composto, emoji, objeto aninhado preenchido, objeto aninhado vazio explícito, hash anterior obrigatório e as duas versões no envelope.

---

## Strings de referência

```
V10  dc67e745363a9c61b01ed8ab64da84e71983ee8ad69ca20d161606ab3cca2457
V05a d8071006e6a933a716d4c7516f211ad469701f336132f9f38ba66b6d337d21be
V05b d8071006e6a933a716d4c7516f211ad469701f336132f9f38ba66b6d337d21be
```

V05a e V05b têm o **mesmo hash** — é a prova de que a normalização NFC está aplicada.

---

## O processo de congelamento

Este contrato foi congelado por um ensaio de duas implementações independentes, escrito a partir **apenas** desta especificação:

- **Implementação A:** TypeScript sobre Node, sem biblioteca de canonicalização;
- **Implementação B:** Python 3, sem biblioteca de canonicalização.

Nenhuma das duas compartilha código de serialização, de hash ou de montagem de árvore de Merkle com a outra.

**Resultado:** 15 de 15 vetores concordam; os 12 canônicos textuais são idênticos **byte a byte**.

Para demonstrar que o ensaio tem valor probatório — e não passa por acidente — foram injetados **seis defeitos deliberados** (sem NFC, sem ordenação de chaves, Merkle promovendo em vez de duplicar), três em cada linguagem. **Os seis foram detectados, cada um no vetor correto.**

O relatório completo está em [RELATORIO-ENSAIO-M0.md](RELATORIO-ENSAIO-M0.md).

---

## Versionamento

Mudança no padrão, na biblioteca de referência ou na versão fixada é **mudança de versão do formato**, e não correção.

- A versão do formato integra o envelope de todo evento e **entra no hash**, para que um evento não possa ser reinterpretado sob outra versão.
- Estado gravado sob versão anterior permanece verificável sob aquela versão.
- Mudança que altere o hash de qualquer entrada existente exige janela de convivência entre versões, com prazo registrado em ata.

**Vedação:** é vedado adotar formato de canonicalização definido internamente, ou derivado por alteração local do padrão ratificado. Qualquer requisito que o padrão não atenda é proposta de revisão, com registro, nunca ajuste informal na implementação.

---

## O que este contrato não cobre

- **Qual biblioteca** cada linguagem usa em produção. Isso é fixado por versão exata em ata de congelamento, e não é objeto deste repositório.
- **A assinatura** do atestador. Ela é calculada sobre o `hashEvento`, e o algoritmo é de outra fase.
- **O formato de apresentação.** Certidão e tela usam outro contrato.

---

## Licença

Ver [LICENSE](LICENSE). A especificação e os vetores são publicados para uso livre, inclusive por verificadores independentes e por terceiros que queiram conferir uma prova do arranjo.
