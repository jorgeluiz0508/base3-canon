"""
Verificador de conformidade — BASE3-CANON-1.0

Uso:
    python3 verificar.py

O que ele faz:
    1. Lê os vetores publicados (../vetores/vetores-m0.json)
    2. Recalcula o hash de cada vetor com a implementação de referência
    3. Compara com o hash esperado publicado (../vetores/hashes-esperados.json)
    4. Verifica as relações declaradas (V05a == V05b, V08a != V08b, V01 != V02)

O verificador NÃO confia no hash esperado: ele recalcula e compara.
Código de saída 0 = conforme; 1 = divergência.

Este arquivo importa apenas a implementação de referência em Python, que está
em ../referencia/canonico_py.py. Para conferir com implementação PRÓPRIA, sem
usar a de referência, siga COMO-VERIFICAR.md.
"""

import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "referencia"))

from canonico_py import (  # noqa: E402
    carregar_json_estrito,
    canonicalizar,
    hash_do_evento,
    raiz_merkle,
    sha256_hex,
)


def materializar(entrada, tipo):
    if tipo == "canonico_bigint":
        out = {}
        for k, v in entrada.items():
            if isinstance(v, str) and v.lstrip("-").isdigit():
                out[k] = int(v)
            else:
                out[k] = v
        return out
    return entrada


def calcular(vetor):
    """Recalcula o hash de um vetor a partir da entrada publicada."""
    tipo = vetor["tipo"]
    if tipo in ("canonico", "canonico_bigint"):
        entrada = materializar(vetor["entrada"], tipo)
        canonico = canonicalizar(entrada)
        return canonico, sha256_hex(canonico)
    if tipo == "evento":
        e = vetor["entrada"]
        return hash_do_evento(
            e["correlationId"],
            e["hashAnterior"],
            e["hashPessoal"],
            e["registroCanonico"],
            e["sequencia"],
        )
    if tipo == "merkle":
        return None, raiz_merkle(vetor["folhas"])
    raise ValueError("tipo de vetor desconhecido: %s" % tipo)


def main():
    with open(os.path.join(AQUI, "..", "vetores", "vetores-m0.json"), encoding="utf-8") as f:
        doc = carregar_json_estrito(f.read())  # §5.2: rejeita chave duplicada
    with open(
        os.path.join(AQUI, "..", "vetores", "hashes-esperados.json"), encoding="utf-8"
    ) as f:
        esperados = json.load(f)["hashEsperado"]

    recalculados = {}
    falhas = []

    print("=" * 68)
    print("Verificação de conformidade — %s" % doc["versaoFormato"])
    print("=" * 68)

    for v in doc["vetores"]:
        vid = v["id"]
        try:
            _, h = calcular(v)
        except Exception as e:  # noqa: BLE001
            falhas.append((vid, "erro ao recalcular: %s" % e))
            print("ERRO %-6s %s" % (vid, e))
            continue
        recalculados[vid] = h
        esperado = esperados.get(vid)
        if esperado is None:
            falhas.append((vid, "sem hash esperado publicado"))
            print("SEM  %-6s hash esperado ausente" % vid)
            continue
        ok = h == esperado
        if not ok:
            falhas.append((vid, "hash divergente"))
        print(
            "%s %-6s %s"
            % ("OK  " if ok else "DIV ", vid, h[:40] + ("..." if len(h) > 40 else ""))
        )

    print("-" * 68)

    # Relações declaradas
    relacoes_ok = True
    for rel in doc.get("relacoes", []):
        ha = recalculados.get(rel["a"])
        hb = recalculados.get(rel["b"])
        if ha is None or hb is None:
            continue
        satisfeita = (ha == hb) if rel["tipo"] == "iguais" else (ha != hb)
        if not satisfeita:
            relacoes_ok = False
            falhas.append((rel["a"] + "/" + rel["b"], "relação violada: " + rel["motivo"]))
        print(
            "%s relação %-9s %s %s %s"
            % ("OK  " if satisfeita else "FALHA", rel["tipo"], rel["a"],
               "==" if rel["tipo"] == "iguais" else "!=", rel["b"])
        )

    total = len(doc["vetores"])
    conformes = total - len([f for f in falhas if "/" not in f[0]])

    print("-" * 68)
    if not falhas:
        print("Implementação de referência Python: %d de %d vetores conferem." % (total, total))
        print("CONFORME")
        print("=" * 68)
        return 0
    print("%d de %d vetores conferem. DIVERGÊNCIAS:" % (total - len(falhas), total))
    for vid, motivo in falhas:
        print("  - %s: %s" % (vid, motivo))
    print("=" * 68)
    return 1


if __name__ == "__main__":
    sys.exit(main())
