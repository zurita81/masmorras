"""Progresso salvo: gemas, skins, armas e melhorias permanentes.

No PC grava um arquivo na pasta do usuário; no navegador/celular usa o localStorage.
"""
import json
import os
import sys

_PADRAO = dict(gemas=0, skins=["cavaleiro:0", "mago:0", "druida:0", "arqueiro:0", "metamorfo:0"],
               skin_ativa={}, armas=[], arma_ativa={}, melhorias={}, recorde=0, jogou=False)
dados = json.loads(json.dumps(_PADRAO))
_ARQ = os.environ.get("CRIPTA_SAVE") or os.path.join(os.path.expanduser("~"), ".cripta_dos_esquecidos.json")
_WEB = sys.platform == "emscripten"


def carregar():
    try:
        if _WEB:
            import platform
            txt = platform.window.localStorage.getItem("cripta_save")
            txt = str(txt) if txt else None
        else:
            txt = open(_ARQ, encoding="utf-8").read() if os.path.exists(_ARQ) else None
        if txt:
            dados.update(json.loads(txt))
    except Exception:
        pass


def gravar():
    try:
        txt = json.dumps(dados)
        if _WEB:
            import platform
            platform.window.localStorage.setItem("cripta_save", txt)
        else:
            with open(_ARQ, "w", encoding="utf-8") as f:
                f.write(txt)
    except Exception:
        pass


def tem_skin(slug, i):
    return i == 0 or f"{slug}:{i}" in dados["skins"]


def tem_arma(id_):
    return id_ == "base" or id_ in dados["armas"]


carregar()
