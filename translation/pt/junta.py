"""Leva a tradução para uma versão nova das entradas do repositório original.

    python3 translation/pt/junta.py ANTIGA NOVA PASTA

ANTIGA é uma pasta entries/ com "pt"; NOVA é a entries/ nova, que recebe todo o "pt" de ANTIGA.
Onde o inglês mudou de um jeito que pode afetar o português, o verbete também vai para os lotes
de revisão em PASTA/in: número, palavra, tipo, inglês antigo, inglês novo e português atual.
Não vão para a revisão os que só ganharam a palavra inglesa na abertura nem os que só mudaram
nos fatos, se as leituras entre chaves continuam as mesmas. Os que sumiram ficam em PASTA/sumiram.jsonl.

    python3 translation/pt/junta.py grava PASTA      leva para as entradas a revisão pronta em PASTA/pt
"""
import difflib
import json
import re
import sys
from pathlib import Path

ENTRADAS = Path(__file__).resolve().parents[2] / "entries"
POR_LOTE = 120


def le(arquivo):
    return [json.loads(linha) for linha in arquivo.open(encoding="utf-8")]


def junto(d, lingua):
    fatos = d.get("facts", {}).get(lingua)
    return d["text"].get(lingua, "") + (f" ||F {fatos}" if fatos else "")


def leituras(texto):
    return sorted(re.findall(r"\{[^{}]*\}", texto))


def so_letras(texto):
    return re.sub(r"\W+", "", texto).lower()


def precisa_revisar(velha, nova):
    """Se a mudança no inglês pode pedir outra tradução."""
    if leituras(junto(nova, "en")) != leituras(junto(nova, "pt")):
        return True
    a, b = velha["text"]["en"], nova["text"]["en"]
    if a == b or so_letras(b).endswith(so_letras(a)):
        return False
    mudou = [p for p in difflib.SequenceMatcher(None, a.split(), b.split(), autojunk=False).get_opcodes() if p[0] != "equal"]
    return not all(p[2] <= 6 for p in mudou)


def junta(antiga, nova, pasta):
    revisar, sumiram = [], []
    for grupo in ("terms/*.jsonl", "kanji.jsonl"):
        traduzidas = {d["id"]: d for a in antiga.glob(grupo) for d in le(a) if "pt" in d["text"]}
        total = len(traduzidas)
        for arquivo in nova.glob(grupo):
            linhas, mudou = [], False
            for linha in arquivo.open(encoding="utf-8"):
                d = json.loads(linha)
                velha = traduzidas.pop(d["id"], None)
                if velha:
                    d["text"]["pt"] = velha["text"]["pt"]
                    if "facts" in d:
                        d["facts"]["pt"] = velha.get("facts", {}).get("pt") or d["facts"]["en"]
                    if junto(velha, "en") != junto(d, "en") and ("facts" in d and "facts" not in velha or precisa_revisar(velha, d)):
                        revisar.append((velha, d))
                    linha, mudou = json.dumps(d, ensure_ascii=False) + "\n", True
                linhas.append(linha)
            if mudou:
                arquivo.write_text("".join(linhas), encoding="utf-8")
        sumiram += traduzidas.values()
        print(grupo, total - len(traduzidas), "levadas,", len(traduzidas), "sumiram")
    (pasta / "in").mkdir(parents=True)
    (pasta / "pt").mkdir()
    revisar.sort(key=lambda par: (-par[1].get("common", 0), par[1]["id"]))
    (pasta / "fila.json").write_text(json.dumps([d["id"] for _, d in revisar], ensure_ascii=False), encoding="utf-8")
    (pasta / "sumiram.jsonl").write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in sumiram), encoding="utf-8")
    for i in range(0, len(revisar), POR_LOTE):
        with open(pasta / "in" / f"{i // POR_LOTE + 1:03}.txt", "w", encoding="utf-8") as saida:
            for n, (velha, d) in enumerate(revisar[i:i + POR_LOTE], i):
                saida.write("\t".join([str(n), d["id"], d.get("kind", "kanji"), junto(velha, "en"), junto(d, "en"), junto(d, "pt")]) + "\n")
    print(len(revisar), "para revisar em", -(-len(revisar) // POR_LOTE), "lotes")


def grava(pasta):
    ids = json.loads((pasta / "fila.json").read_text(encoding="utf-8"))
    pronto = {}
    for arquivo in sorted((pasta / "pt").glob("[0-9]*.txt")):
        for linha in arquivo.open(encoding="utf-8"):
            n, _, texto = linha.rstrip("\n").partition(" ")
            if texto != "=":
                pronto[ids[int(n)]] = texto
    total = 0
    for arquivo in [*ENTRADAS.glob("terms/*.jsonl"), ENTRADAS / "kanji.jsonl"]:
        linhas, mudou = [], False
        for linha in arquivo.open(encoding="utf-8"):
            if '"pt": ' in linha:
                d = json.loads(linha)
                if d["id"] in pronto and junto(d, "pt") != pronto[d["id"]]:
                    d["text"]["pt"], _, fatos = pronto[d["id"]].partition(" ||F ")
                    if fatos:
                        d["facts"]["pt"] = fatos
                    linha, mudou, total = json.dumps(d, ensure_ascii=False) + "\n", True, total + 1
            linhas.append(linha)
        if mudou:
            arquivo.write_text("".join(linhas), encoding="utf-8")
    print(total, "revisados")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "grava":
        grava(Path(sys.argv[2]))
    elif len(sys.argv) == 4:
        junta(*map(Path, sys.argv[1:]))
    else:
        sys.exit(__doc__)
