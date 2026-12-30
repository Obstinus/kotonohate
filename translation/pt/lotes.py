"""Lotes da tradução para o português: preparar, conferir e gravar.

    python3 translation/pt/lotes.py prepara PASTA NOTA   cria PASTA/in/NNN.txt com as palavras de nota NOTA ou mais sem tradução
    python3 translation/pt/lotes.py enfileira ZIP LIMITE  grava em fila.txt o que falta entre as LIMITE palavras mais
                                                          frequentes de um dicionário de frequência do Yomitan
    python3 translation/pt/lotes.py prepara-fila PASTA LIMITE   cria os lotes a partir de fila.txt, até a posição LIMITE
    python3 translation/pt/lotes.py prepara-tipo PASTA TIPO  cria os lotes com todo verbete de um tipo ("kind" ou "pos"), como work ou suru
    python3 translation/pt/lotes.py prepara-desatualizadas PASTA  cria os lotes com o que junta.py deixou em desatualizadas.jsonl
    python3 translation/pt/lotes.py prepara-kanji PASTA      cria os lotes dos kanji com nível no 漢検, do mais fácil ao mais difícil
    python3 PASTA/lotes.py confere NNN ...               confere PASTA/pt/NNN.txt
    python3 translation/pt/lotes.py grava PASTA          grava em entries/ todo lote completo e sem erro

A fila sai de entries/ (o que ainda não tem "pt"), então dá para retomar a qualquer momento.
Os lotes são traduzidos seguindo GUIA.md, que "prepara" copia para a pasta junto com este arquivo.
"""
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve()
POR_LOTE = 108
FILA = HERE.parent / "fila.txt"
KANJI = HERE.parents[2] / "entries" / "kanji.jsonl"
NIVEIS = ["10級", "9級", "8級", "7級", "6級", "5級", "4級", "3級", "準2級", "2級", "準1級", "準1級・1級", "1級"]
FURIGANA = re.compile(r"\{[^}]*\}")


def arquivos():
    return sorted((HERE.parents[2] / "entries" / "terms").glob("*.jsonl"))


def faltam():
    for arquivo in arquivos():
        for linha in arquivo.open(encoding="utf-8"):
            d = json.loads(linha)
            if "pt" not in d["text"]:
                yield d


def hiragana(texto):
    return "".join(chr(ord(c) - 96) if "ァ" <= c <= "ヶ" else c for c in texto)


def enfileira(dicionario, limite):
    """A posição de um verbete é a melhor entre a da sua leitura e as das suas grafias."""
    posicoes = {}
    with zipfile.ZipFile(dicionario) as z:
        for nome in z.namelist():
            if not nome.startswith("term_meta_bank"):
                continue
            for palavra, modo, dado in json.loads(z.read(nome)):
                if modo != "freq":
                    continue
                leitura, valor = palavra, dado
                if isinstance(dado, dict) and "frequency" in dado:
                    leitura, valor = dado["reading"], dado["frequency"]
                valor = valor["value"] if isinstance(valor, dict) else valor
                chave = palavra, hiragana(leitura)
                posicoes[chave] = min(valor, posicoes.get(chave, valor))
    fila = []
    for d in faltam():
        leitura = hiragana(d.get("reading", d["word"]))
        achadas = [posicoes[g, leitura] for g in [d["word"], *d.get("spellings", [])] if (g, leitura) in posicoes]
        if achadas and min(achadas) <= limite:
            fila.append((min(achadas), d["id"]))
    fila.sort()
    FILA.write_text("".join(f"{posicao}\t{id}\n" for posicao, id in fila), encoding="utf-8")
    print(len(fila), "palavras na fila")


def prepara_fila(pasta, limite):
    ordem = {}
    for linha in FILA.open(encoding="utf-8"):
        posicao, id = linha.rstrip("\n").split("\t")
        if int(posicao) <= limite:
            ordem[id] = len(ordem)
    monta(pasta, sorted((d for d in faltam() if d["id"] in ordem), key=lambda d: ordem[d["id"]]))


def prepara_tipo(pasta, tipo):
    fila = [d for d in faltam() if tipo in (d["kind"], d.get("pos"))]
    monta(pasta, sorted(fila, key=lambda d: (-d.get("common", 0), d["id"])))


def prepara_desatualizadas(pasta):
    ids = {json.loads(linha).get("id") for linha in (HERE.parent / "desatualizadas.jsonl").open(encoding="utf-8")}
    monta(pasta, sorted((d for d in faltam() if d["id"] in ids), key=lambda d: (-d.get("common", 0), d["id"])))


def prepara_kanji(pasta):
    fila = []
    for linha in KANJI.open(encoding="utf-8"):
        d = json.loads(linha)
        if "pt" not in d["text"] and "level" in d:
            fila.append(d)
    monta(pasta, sorted(fila, key=lambda d: (NIVEIS.index(d["level"].removeprefix("漢検")), d["id"])))


def prepara(pasta, nota):
    fila = [d for d in faltam() if d.get("common", 0) >= nota]
    monta(pasta, sorted(fila, key=lambda d: (-d["common"], d["id"])))


def monta(pasta, fila):
    if (pasta / "in").exists():
        sys.exit(f"{pasta}/in já existe; use uma pasta nova")
    (pasta / "in").mkdir(parents=True)
    (pasta / "pt").mkdir()
    for nome in ("GUIA.md", "lotes.py"):
        shutil.copy(HERE.parent / nome, pasta / nome)
    (pasta / "fila.json").write_text(json.dumps([d["id"] for d in fila], ensure_ascii=False), encoding="utf-8")
    for inicio in range(0, len(fila), POR_LOTE):
        with open(pasta / "in" / f"{inicio // POR_LOTE + 1:03}.txt", "w", encoding="utf-8") as saida:
            for n, d in enumerate(fila[inicio:inicio + POR_LOTE], inicio):
                fatos = f" ||F {d['facts']['en']}" if "facts" in d else ""
                nome = d["id"] if "kind" in d else f"{d['char']}|{'・'.join(d['on'] + d['kun'])}"
                saida.write(f"{n}\t{nome}\t{d.get('kind', 'kanji')}\t{d['text']['en']}{fatos}\n")
    print(len(fila), "palavras em", -(-len(fila) // POR_LOTE), "lotes")


def le(pasta, lote):
    """O original e a tradução de um lote, por número, e os erros."""
    entrada, saida, erros = {}, {}, []
    for linha in open(pasta / "in" / f"{lote}.txt", encoding="utf-8"):
        n, _, _, texto = linha.rstrip("\n").split("\t")
        entrada[n] = texto
    arquivo = pasta / "pt" / f"{lote}.txt"
    if not arquivo.exists():
        return entrada, saida, ["sem saída"]
    for linha in arquivo.open(encoding="utf-8"):
        achado = re.match(r"(\d+) (\S.*)$", linha.rstrip("\n"))
        if not achado or achado[1] in saida:
            erros.append(f"linha errada ou repetida: {linha[:60]!r}")
        else:
            saida[achado[1]] = achado[2]
    erros += [f"{n} falta ou sobra" for n in entrada.keys() ^ saida.keys()]
    for n in entrada.keys() & saida.keys():
        en, pt = entrada[n].split(" ||F "), saida[n].split(" ||F ")
        if len(en) != len(pt):
            erros.append(f"{n} fatos")
        for a, b in zip(en, pt):
            if sorted(FURIGANA.findall(a)) != sorted(FURIGANA.findall(b)):
                erros.append(f"{n} furigana")
            if "—" in b:
                erros.append(f"{n} travessão")
    return entrada, saida, erros


def confere(pasta, lotes):
    ruim = False
    for lote in lotes:
        entrada, saida, erros = le(pasta, lote)
        for erro in erros:
            print(lote, "ERRO", erro)
        for n in entrada.keys() & saida.keys():
            if not 0.6 < len(saida[n]) / len(entrada[n]) < 1.7:
                print(lote, n, "AVISO tamanho")
        print(lote, len(saida), "de", len(entrada), "ERROS:", len(erros))
        ruim = ruim or bool(erros)
    sys.exit(ruim)


def grava(pasta):
    ids = json.loads((pasta / "fila.json").read_text(encoding="utf-8"))
    pronto = {}
    for arquivo in sorted((pasta / "pt").glob("[0-9]*.txt")):
        _, saida, erros = le(pasta, arquivo.stem)
        if erros:
            print(arquivo.stem, "incompleto ou com erro, fica para depois")
            continue
        pronto.update({ids[int(n)]: texto for n, texto in saida.items()})
    total = 0
    for arquivo in [*arquivos(), KANJI]:
        linhas, mudou = [], False
        for linha in arquivo.open(encoding="utf-8"):
            if '"pt": ' not in linha:
                d = json.loads(linha)
                if d["id"] in pronto:
                    texto, _, fatos = pronto[d["id"]].partition(" ||F ")
                    d["text"]["pt"] = texto
                    if fatos:
                        d["facts"]["pt"] = fatos
                    linha, mudou, total = json.dumps(d, ensure_ascii=False) + "\n", True, total + 1
            linhas.append(linha)
        if mudou:
            arquivo.write_text("".join(linhas), encoding="utf-8")
    print(total, "gravados")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["prepara", pasta, nota]:
            prepara(Path(pasta), int(nota))
        case ["enfileira", dicionario, limite]:
            enfileira(dicionario, int(limite))
        case ["prepara-fila", pasta, limite]:
            prepara_fila(Path(pasta), int(limite))
        case ["prepara-tipo", pasta, tipo]:
            prepara_tipo(Path(pasta), tipo)
        case ["prepara-desatualizadas", pasta]:
            prepara_desatualizadas(Path(pasta))
        case ["prepara-kanji", pasta]:
            prepara_kanji(Path(pasta))
        case ["confere", *lotes] if lotes:
            confere(HERE.parent, lotes)
        case ["grava", pasta]:
            grava(Path(pasta))
        case _:
            sys.exit(__doc__)
