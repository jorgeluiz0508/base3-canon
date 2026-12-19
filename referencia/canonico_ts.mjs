/**
 * IMPLEMENTAÇÃO A — Serialização Canônica BASE3-CANON-1.0
 * Linguagem: TypeScript sobre Node (ESM)
 *
 * Escrita a partir de work/fase0/spec/BASE3-CANON-1.0.md, e de nada mais.
 * Não importa biblioteca de canonicalização: implementa o contrato à mão,
 * cláusula por cláusula, para que a divergência com a implementação B seja
 * divergência de LEITURA da especificação, e não de biblioteca.
 *
 * Versão da biblioteca de referência (entra no hash): 1.0.0
 */

import { createHash } from 'node:crypto'

export const VERSAO_FORMATO = 'BASE3-CANON-1.0'
export const VERSAO_BIBLIOTECA = '1.0.0'
export const GENESIS_HASH = '0'.repeat(64)


/** §3.3 — rejeição. */
class ErroSerializacao extends Error {}

/** §3.2 — limite seguro do IEEE-754. */
const LIMITE_SEGURO = 9007199254740991n

/**
 * §3 — Números.
 * O domínio é inteiro; fracionário e não-finito são rejeitados.
 */
function serializarNumero(v) {
  if (typeof v === 'bigint') {
    // §3.2 / V03: acima do limite, a representação vem do inteiro, não do double.
    return v.toString(10)
  }
  if (!Number.isFinite(v)) {
    throw new ErroSerializacao('NaN/Infinity não são permitidos (§3.3)')
  }
  if (!Number.isInteger(v)) {
    throw new ErroSerializacao('valor fracionário não pertence ao domínio (§3.1)')
  }
  // -0 normaliza para 0 (§3.1)
  if (Object.is(v, -0)) return '0'
  // Dentro do intervalo seguro, a representação decimal é exata.
  const abs = BigInt(v < 0 ? -v : v)
  if (abs > LIMITE_SEGURO) {
    throw new ErroSerializacao(
      'inteiro acima do limite seguro deve ser bigint/textual (§3.2)',
    )
  }
  return v.toString(10)
}

/** §4.2 — escape mínimo, e nada além. */
function serializarTexto(s) {
  // §4.1 — normalização NFC obrigatória antes de serializar.
  const normalizado = s.normalize('NFC')
  let out = '"'
  for (const ch of normalizado) {
    const cp = ch.codePointAt(0)
    switch (ch) {
      case '"':
        out += '\\"'
        continue
      case '\\':
        out += '\\\\'
        continue
      case '\b':
        out += '\\b'
        continue
      case '\f':
        out += '\\f'
        continue
      case '\n':
        out += '\\n'
        continue
      case '\r':
        out += '\\r'
        continue
      case '\t':
        out += '\\t'
        continue
      default:
        break
    }
    if (cp <= 0x1f) {
      // Controles restantes: \u00XX com hex minúsculo (§4.2).
      out += '\\u' + cp.toString(16).padStart(4, '0')
      continue
    }
    // §4.3 — fora do plano básico entra nativo, sem escape \uXXXX.
    out += ch
  }
  return out + '"'
}

/**
 * §5.1 — ordenação por unidade de código UTF-16.
 * Em JS, a comparação de strings já é por unidade de código UTF-16.
 * NÃO se usa localeCompare nem Intl.Collator (§5.1).
 */
function compararChavesUTF16(a, b) {
  if (a === b) return 0
  // Compara explicitamente por code unit, para não depender da implementação.
  const n = Math.min(a.length, b.length)
  for (let i = 0; i < n; i++) {
    const ca = a.charCodeAt(i)
    const cb = b.charCodeAt(i)
    if (ca !== cb) return ca < cb ? -1 : 1
  }
  return a.length < b.length ? -1 : 1
}

function serializarValor(v) {
  if (v === null) return 'null'
  const t = typeof v
  if (t === 'boolean') return v ? 'true' : 'false'
  if (t === 'number' || t === 'bigint') return serializarNumero(v)
  if (t === 'string') return serializarTexto(v)
  if (Array.isArray(v)) {
    // §6.1 — ordem preservada, sem reordenação.
    return '[' + v.map(serializarValor).join(',') + ']'
  }
  if (t === 'object') {
    const obj = v
    const chaves = Object.keys(obj)
    // §5.2 — a rejeição de chave duplicada acontece na LEITURA do JSON, e não
    // aqui: JSON.parse já sobrescreveu a duplicata antes desta função rodar.
    chaves.sort(compararChavesUTF16)
    const partes = []
    for (const k of chaves) {
      // §5.3 — chave presente entra no hash, inclusive com null/[]/{}.
      // Chave AUSENTE simplesmente não está em Object.keys.
      partes.push(serializarTexto(k) + ':' + serializarValor(obj[k]))
    }
    return '{' + partes.join(',') + '}'
  }
  throw new ErroSerializacao('tipo não suportado: ' + t)
}

/**
 * §5.2 — carrega JSON REJEITANDO chave duplicada no mesmo objeto.
 *
 * JSON.parse sobrescreve silenciosamente, e a duplicata desaparece antes de
 * qualquer verificação na serialização. Por isso a rejeição acontece AQUI:
 * o texto é varrido caractere por caractere, com estado explícito de contexto
 * (objeto ou lista) e de posição (esperando chave ou valor), sem heurística.
 */
export function carregarJsonEstrito(texto) {
  const contexto = [] // 'obj' ou 'arr'
  const chavesVistas = [] // um Set por objeto aberto
  let i = 0

  const estaEmObjeto = () => contexto.length > 0 && contexto[contexto.length - 1] === 'obj'
  // Depois de '{' ou de ',' em objeto, espera-se chave.
  // Depois de ',' em lista, ou de ':', espera-se valor.
  let esperaChave = false

  while (i < texto.length) {
    const c = texto[i]

    if (c === ' ' || c === '\n' || c === '\r' || c === '\t') {
      i++
      continue
    }

    if (c === '{') {
      contexto.push('obj')
      chavesVistas.push(new Set())
      esperaChave = true
      i++
      continue
    }

    if (c === '[') {
      contexto.push('arr')
      chavesVistas.push(null)
      esperaChave = false
      i++
      continue
    }

    if (c === '}') {
      contexto.pop()
      chavesVistas.pop()
      esperaChave = false
      i++
      continue
    }

    if (c === ']') {
      contexto.pop()
      chavesVistas.pop()
      esperaChave = false
      i++
      continue
    }

    if (c === ':') {
      esperaChave = false
      i++
      continue
    }

    if (c === ',') {
      // Em objeto, depois da vírgula vem CHAVE. Em lista, vem VALOR.
      esperaChave = estaEmObjeto()
      i++
      continue
    }

    if (c === '"') {
      // Lê a cadeia inteira respeitando escapes.
      let j = i + 1
      let bruta = ''
      while (j < texto.length) {
        const d = texto[j]
        if (d === '\\') {
          bruta += d + texto[j + 1]
          j += 2
          continue
        }
        if (d === '"') break
        bruta += d
        j++
      }
      if (esperaChave && estaEmObjeto()) {
        const chave = JSON.parse('"' + bruta + '"')
        const visto = chavesVistas[chavesVistas.length - 1]
        if (visto.has(chave)) {
          throw new ErroSerializacao(
            'chave duplicada no mesmo objeto (§5.2): ' + JSON.stringify(chave),
          )
        }
        visto.add(chave)
        esperaChave = false
      }
      i = j + 1
      continue
    }

    // Números, true, false, null: valor simples.
    if (c === '-' || (c >= '0' && c <= '9') || c === 't' || c === 'f' || c === 'n') {
      esperaChave = false
      i++
      continue
    }

    i++
  }

  return JSON.parse(texto)
}

/** Serialização canônica de um valor (§2 a §6). */
export function canonicalizar(v) {
  return serializarValor(v)
}

/** §8.3 — hash do evento. */
export function sha256Hex(texto) {
  return createHash('sha256').update(texto, 'utf8').digest('hex')
}

/** Hash de uma string canônica, em hex minúsculo. */
export function hashDeCanonico(canonico) {
  return sha256Hex(canonico)
}

/** §8.1 — envelope do evento. */
export function envelopeDoEvento(p) {
  return {
    correlationId: p.correlationId,
    hashAnterior: p.hashAnterior,
    hashPessoal: p.hashPessoal,
    registroCanonico: p.registroCanonico,
    sequencia: p.sequencia,
    versaoBiblioteca: VERSAO_BIBLIOTECA,
    versaoFormato: VERSAO_FORMATO,
  }
}

/** §8.3 — hashEvento a partir do envelope. */
export function hashDoEvento(p) {
  const canonico = canonicalizar(envelopeDoEvento(p))
  return { canonico, hash: hashDeCanonico(canonico) }
}

/** §9.1 — folha de Merkle. Nunca sobre dado pessoal. */
export function hashDaFolha(hashEvento, correlationId) {
  return sha256Hex('MERKLE_LEAF:' + hashEvento + ':' + correlationId)
}

/** §9.3 — nó interno. */
export function hashDoNo(esquerda, direita) {
  return sha256Hex('MERKLE_NODE:' + esquerda + ':' + direita)
}

/**
 * §9.2 a §9.6 — árvore de Merkle.
 * Ordena por sequência crescente antes de construir (§9.2).
 * Número ímpar: DUPLICA a última folha (§9.4), nunca promove.
 */
export function raizMerkle(folhas) {
  if (folhas.length === 0) {
    // §9.6 — não existe árvore vazia. Dia sem evento não é selado.
    throw new ErroSerializacao('conjunto vazio não produz raiz (§9.6)')
  }
  const ordenadas = [...folhas].sort((a, b) => a.sequencia - b.sequencia)
  let nivel = ordenadas.map((f) => hashDaFolha(f.hashEvento, f.correlationId))
  // §9.5 — com UMA folha, a raiz é o nó da duplicação dela consigo mesma,
  // e NÃO a folha crua. Sem esta linha o laço abaixo não roda e devolve a
  // folha, que é o erro que a revisão 2 corrige.
  if (nivel.length === 1) {
    return hashDoNo(nivel[0], nivel[0])
  }
  while (nivel.length > 1) {
    const proximo = []
    for (let i = 0; i < nivel.length; i += 2) {
      if (i + 1 < nivel.length) {
        proximo.push(hashDoNo(nivel[i], nivel[i + 1]))
      } else {
        // §9.4 — duplicação do último nó ímpar.
        proximo.push(hashDoNo(nivel[i], nivel[i]))
      }
    }
    nivel = proximo
  }
  // §9.5 — com uma folha, a raiz é o nó da duplicação, não a folha crua.
  return nivel[0]
}

export { ErroSerializacao, LIMITE_SEGURO }
