"""Leva a tradução para uma versão nova das entradas do repositório original.

    python3 translation/pt/junta.py ANTIGA NOVA

ANTIGA é uma pasta entries/ com "pt"; NOVA é a entries/ nova, que recebe o "pt" de todo verbete
cujo texto e fatos em inglês continuam iguais. Os outros vão para desatualizadas.jsonl, com o inglês
de antes e a tradução antiga, para serem traduzidos de novo.
"""
import json
import sys
from pathlib import Path

DESATUALIZADAS = Path(__file__).resolve().parent / "desatualizadas.jsonl"


def le(arquivo):
    return [json.loads(linha) for linha in arquivo.open(encoding="utf-8")]


def ingles(d):
    return d["text"]["en"], d.get("facts", {}).get("en")


def chave(d):
    return d.get("id") or d["kanji"]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    antiga, nova = map(Path, sys.argv[1:])
    velhas = []
    for grupo in ("terms/*.jsonl", "kanji.jsonl"):
        traduzidas = {chave(d): d for a in antiga.glob(grupo) for d in le(a) if "pt" in d["text"]}
        levadas = 0
        for arquivo in nova.glob(grupo):
            linhas, mudou = [], False
            for linha in arquivo.open(encoding="utf-8"):
                d = json.loads(linha)
                t = traduzidas.get(chave(d))
                if t and "pt" not in d["text"] and ingles(t) == ingles(d):
                    d["text"]["pt"] = t["text"]["pt"]
                    if "facts" in d:
                        d["facts"]["pt"] = t["facts"]["pt"]
                    del traduzidas[chave(d)]
                    linha, mudou, levadas = json.dumps(d, ensure_ascii=False) + "\n", True, levadas + 1
                linhas.append(linha)
            if mudou:
                arquivo.write_text("".join(linhas), encoding="utf-8")
        velhas += [{k: d[k] for k in ("id", "kanji", "text", "facts") if k in d} for d in traduzidas.values()]
        print(grupo, levadas, "levadas,", len(traduzidas), "desatualizadas")
    for d in velhas:
        for campo in ("text", "facts"):
            if campo in d:
                d[campo] = {k: v for k, v in d[campo].items() if k != "ja"}
    DESATUALIZADAS.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in velhas), encoding="utf-8")


if __name__ == "__main__":
    main()
