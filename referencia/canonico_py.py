"""
IMPLEMENTAÇÃO B — Serialização Canônica BASE3-CANON-1.0
Linguagem: Python 3

Escrita a partir de work/fase0/spec/BASE3-CANON-1.0.md, e de nada mais.
Não importa biblioteca de canonicalização JSON: implementa o contrato à mão,
cláusula por cláusula. O único auxiliar externo é o SHA-256, que é primitiva
e não faz parte do que está sendo testado.

Versão da biblioteca de referência (entra no hash): 1.0.0
"""

import hashlib
import json
import unicodedata
from decimal import Decimal

VERSAO_FORMATO = "BASE3-CANON-1.0"
VERSAO_BIBLIOTECA = "1.0.0"
GENESIS_HASH = "0" * 64

# §3.2 — limite seguro do IEEE-754
LIMITE_SEGURO = 9007199254740991


class ErroSerializacao(Exception):
    pass


# ---------------------------------------------------------------- §3 números
def _serializar_numero(v):
    """
    §3 — o domínio é inteiro. Fracionário e não-finito são rejeitados.
    Python distingue int de float nativamente, o que torna o §3.2 direto:
    int é exato em qualquer tamanho, e não passa por ponto flutuante.
    """
    # bool é subclasse de int em Python: tratar antes.
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        # §3.1 — -0 não existe como int em Python; zero é zero.
        # §3.2 — acima do limite, a representação vem do inteiro (exato).
        return str(v)
    if isinstance(v, Decimal):
        if v != v.to_integral_value():
            raise ErroSerializacao("valor fracionário não pertence ao domínio (§3.1)")
        return str(int(v))
    if isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")):
            raise ErroSerializacao("NaN/Infinity não são permitidos (§3.3)")
        if not v.is_integer():
            raise ErroSerializacao("valor fracionário não pertence ao domínio (§3.1)")
        i = int(v)
        if abs(i) > LIMITE_SEGURO:
            raise ErroSerializacao(
                "inteiro acima do limite seguro deve ser textual (§3.2)"
            )
        # -0.0 normaliza para 0 (§3.1)
        return "0" if i == 0 else str(i)
    raise ErroSerializacao("tipo numérico não suportado: %r" % (type(v),))


# ---------------------------------------------------------------- §4 texto
_ESCAPES = {
    '"': '\\"',
    "\\": "\\\\",
    "\b": "\\b",
    "\f": "\\f",
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
}


def _serializar_texto(s):
    """
    §4.2 — escape mínimo. §4.1 — NFC antes de serializar.
    §4.3 — fora do plano básico entra nativo, não como \\uXXXX.
    """
    if not isinstance(s, str):
        raise ErroSerializacao("esperado texto")
    normalizado = unicodedata.normalize("NFC", s)
    out = ['"']
    for ch in normalizado:
        if ch in _ESCAPES:
            out.append(_ESCAPES[ch])
            continue
        cp = ord(ch)
        if cp <= 0x1F:
            out.append("\\u%04x" % cp)
            continue
        out.append(ch)
    out.append('"')
    return "".join(out)


# ---------------------------------------------------------------- §5 objetos
def _chave_utf16(chave):
    """
    §5.1 — ordenação por unidade de código UTF-16.
    Python compara str por code point, que difere de UTF-16 para caracteres
    fora do BMP (par substituto). Para reproduzir UTF-16 exatamente, a chave é
    codificada em UTF-16-BE, cujas unidades de 16 bits são comparáveis em ordem.
    """
    return chave.encode("utf-16-be")


def _serializar_objeto(obj):
    chaves = list(obj.keys())
    # §5.2 — chave duplicada é erro de entrada. Em dict Python isso já não
    # acontece; a rejeição tem de ser feita na LEITURA do JSON, e é o que
    # carregar_json_estrito faz.
    if len(set(chaves)) != len(chaves):
        raise ErroSerializacao("chave duplicada no mesmo objeto (§5.2)")
    chaves.sort(key=_chave_utf16)
    partes = []
    for k in chaves:
        # §5.3 — chave presente entra, inclusive null / [] / {}.
        # Chave ausente simplesmente não está em obj.
        partes.append(_serializar_texto(k) + ":" + _serializar_valor(obj[k]))
    return "{" + ",".join(partes) + "}"


# ---------------------------------------------------------------- §2 valor
def _serializar_valor(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float, Decimal)):
        return _serializar_numero(v)
    if isinstance(v, str):
        return _serializar_texto(v)
    if isinstance(v, (list, tuple)):
        # §6.1 — ordem preservada, sem reordenação.
        return "[" + ",".join(_serializar_valor(x) for x in v) + "]"
    if isinstance(v, dict):
        return _serializar_objeto(v)
    raise ErroSerializacao("tipo não suportado: %r" % (type(v),))


def carregar_json_estrito(texto):
    """
    §5.2 — carrega JSON REJEITANDO chave duplicada no mesmo objeto.

    O load padrão do Python sobrescreve silenciosamente, e a verificação que
    está em _serializar_objeto nunca dispara porque o dict já chegou limpo.
    A rejeição tem de acontecer na leitura, e é o que este carregador faz.
    """
    def sem_duplicata(pares):
        vistos = set()
        for k, _ in pares:
            if k in vistos:
                raise ErroSerializacao(
                    "chave duplicada no mesmo objeto (§5.2): %r" % (k,)
                )
            vistos.add(k)
        return dict(pares)

    return json.loads(texto, object_pairs_hook=sem_duplicata)


def canonicalizar(v):
    """Serialização canônica de um valor (§2 a §6)."""
    return _serializar_valor(v)


# ---------------------------------------------------------------- §8 hash
def sha256_hex(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def envelope_do_evento(correlation_id, hash_anterior, hash_pessoal,
                       registro_canonico, sequencia):
    """§8.1 — envelope do evento."""
    return {
        "correlationId": correlation_id,
        "hashAnterior": hash_anterior,
        "hashPessoal": hash_pessoal,
        "registroCanonico": registro_canonico,
        "sequencia": sequencia,
        "versaoBiblioteca": VERSAO_BIBLIOTECA,
        "versaoFormato": VERSAO_FORMATO,
    }


def hash_do_evento(correlation_id, hash_anterior, hash_pessoal,
                   registro_canonico, sequencia):
    """§8.3 — hashEvento a partir do envelope."""
    env = envelope_do_evento(
        correlation_id, hash_anterior, hash_pessoal, registro_canonico, sequencia
    )
    canonico = canonicalizar(env)
    return canonico, sha256_hex(canonico)


# ---------------------------------------------------------------- §9 merkle
def hash_da_folha(hash_evento, correlation_id):
    """§9.1 — folha de Merkle, nunca sobre dado pessoal."""
    return sha256_hex("MERKLE_LEAF:" + hash_evento + ":" + correlation_id)


def hash_do_no(esquerda, direita):
    """§9.3 — nó interno."""
    return sha256_hex("MERKLE_NODE:" + esquerda + ":" + direita)


def raiz_merkle(folhas):
    """
    §9.2 a §9.6.
    Ordena por sequência crescente (§9.2).
    Número ímpar: DUPLICA a última folha (§9.4), nunca promove.
    """
    if not folhas:
        raise ErroSerializacao("conjunto vazio não produz raiz (§9.6)")
    ordenadas = sorted(folhas, key=lambda f: f["sequencia"])
    nivel = [hash_da_folha(f["hashEvento"], f["correlationId"]) for f in ordenadas]
    # §9.5 — com UMA folha, a raiz é o nó da duplicação dela consigo mesma,
    # e NÃO a folha crua. Sem esta linha o laço abaixo não roda e devolve a
    # folha, que é o erro que a revisão 2 corrige.
    if len(nivel) == 1:
        return hash_do_no(nivel[0], nivel[0])
    while len(nivel) > 1:
        proximo = []
        i = 0
        while i < len(nivel):
            if i + 1 < len(nivel):
                proximo.append(hash_do_no(nivel[i], nivel[i + 1]))
            else:
                # §9.4 — duplicação do último nó ímpar.
                proximo.append(hash_do_no(nivel[i], nivel[i]))
            i += 2
        nivel = proximo
    # §9.5 — com uma folha, a raiz é o nó da duplicação, não a folha crua.
    return nivel[0]
