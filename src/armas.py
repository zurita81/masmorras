"""Ataques e poderes especiais de cada personagem."""
import math
import random

from classes import CLASSES
from projeteis import Proj


def _norm(x, y):
    n = math.hypot(x, y)
    return (x / n, y / n) if n else (0.0, 1.0)


def atacar(m, j):
    c = CLASSES[j.personagem]
    alvo = m.inimigo_mais_perto(j.peito[0], j.peito[1], c["alcance"] + 16 if c["arco"] else c["alcance"])
    if alvo:
        cx, cy = alvo.caixa().center
        mx, my = _norm(cx - j.peito[0], cy - j.peito[1])
    else:
        mx, my = j.mira
    j.mirar(mx, my)
    j.recarga = c["recarga"]
    j.atq_anim = 8
    golpe = c["golpe"]
    px, py = j.peito
    if golpe in ("espada", "garra", "mordida"):
        ang = math.atan2(my, mx)
        raio = c["alcance"]
        acertou = False
        for e in m.inimigos:
            if not e.vivo or e.estado == "surgindo":
                continue
            b = e.caixa()
            dx, dy = b.centerx - px, b.centery - py
            d = math.hypot(dx, dy)
            if d > raio + b.w / 2:
                continue
            da = (math.atan2(dy, dx) - ang + math.pi) % math.tau - math.pi
            if abs(da) <= c["arco"] / 2 or d < 10:
                e.levar_dano(m, c["dano"], (dx, dy), 3.2)
                acertou = True
        cor = {"espada": (240, 240, 255), "garra": (255, 230, 200), "mordida": (255, 255, 255)}[golpe]
        m.efeitos.arco(px + mx * 6, py + my * 6, ang, raio * 0.8, c["arco"], cor)
        m.audio.tocar("uivo" if golpe == "mordida" and not acertou and random.random() < 0.15 else "espada")
        if acertou:
            m.tremor = max(m.tremor, 2)
        return
    v = {"magia": 3.2, "espinho": 2.6, "flecha": 4.2}[golpe]
    vida = int(c["alcance"] / v) + 1
    p = Proj(px + mx * 8, py + my * 8, mx * v, my * v, c["dano"], True, golpe, raio=3, vida=vida,
             tele=0.12 if golpe == "espinho" else 0.0, recuo=2.0)
    m.proj.append(p)
    m.audio.tocar("flecha" if golpe == "flecha" else "magia")
    m.efeitos.faiscas(px + mx * 8, py + my * 8, p._cor(), 3, 0.8, 8)


def especial(m, j):
    """Retorna True se o poder foi usado."""
    c = CLASSES[j.personagem]
    tipo = c["especial"]
    if tipo == "lobo":
        if j.personagem == "metamorfo" and j.esp_cd <= 0:
            j.definir_personagem("lobo")
            j.tempo_lobo = 480
            m.audio.tocar("uivo")
            m.efeitos.faiscas(j.peito[0], j.peito[1], (180, 190, 210), 16, 2.0, 24)
            m.efeitos.anel(j.peito[0], j.peito[1] + 6, 4, 30, (200, 210, 235), 16)
            return True
        if j.personagem == "lobo":
            voltar_metamorfo(m, j)
            return True
        return False
    if j.esp_cd > 0:
        return False
    j.esp_cd = j.esp_cd_max = c["esp_recarga"]
    px, py = j.peito
    if tipo == "escudo":
        j.escudo = 150
        m.audio.tocar("magia")
        m.efeitos.anel(px, py, 6, 24, (150, 200, 255), 20)
    elif tipo == "nova":
        n = 16
        for k in range(n):
            a = math.tau * k / n
            m.proj.append(Proj(px, py, math.cos(a) * 2.8, math.sin(a) * 2.8, 2, True, "magia",
                               raio=3, vida=55, perfura=True))
        m.audio.tocar("magia")
        m.efeitos.anel(px, py, 4, 40, (120, 200, 255), 18, 3)
        m.tremor = max(m.tremor, 3)
    elif tipo == "cura":
        j.vida = min(j.vida_max, j.vida + 2)
        m.efeitos.texto(px, py - 18, "+1", (120, 255, 140))
        m.audio.tocar("magia")
        m.efeitos.anel(px, py, 4, 70, (100, 220, 100), 26, 2)
        m.efeitos.faiscas(px, py, (120, 230, 110), 14, 1.6, 26)
        for e in m.inimigos:
            if e.vivo and math.hypot(e.x - j.rect.centerx, e.y - j.rect.bottom) < 80:
                e.preso = 150
    elif tipo == "chuva":
        alvo = m.inimigo_mais_perto(px, py, 200)
        if alvo:
            cx, cy = alvo.x, alvo.y
        else:
            cx, cy = px + j.mira[0] * 60, py + j.mira[1] * 60
        for _ in range(9):
            a, r = random.random() * math.tau, random.random() * 46
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8
            tempo = random.randint(24, 52)
            m.efeitos.queda(x, y, tempo)
            m.efeitos.aviso(x, y, 11, tempo, lambda x=x, y=y: _impacto(m, x, y), (230, 190, 90))
        m.audio.tocar("flecha")
    return True


def _impacto(m, x, y):
    m.efeitos.faiscas(x, y, (255, 240, 200), 5, 1.2, 12)
    for e in m.inimigos:
        if e.vivo and e.estado != "surgindo":
            b = e.caixa()
            if math.hypot(b.centerx - x, b.centery - y) < 14 + b.w / 2:
                e.levar_dano(m, 3, (b.centerx - x, b.centery - y), 2.0)


def voltar_metamorfo(m, j):
    j.definir_personagem("metamorfo")
    j.tempo_lobo = 0
    j.esp_cd = j.esp_cd_max = CLASSES["metamorfo"]["esp_recarga"]
    m.audio.tocar("magia")
    m.efeitos.faiscas(j.peito[0], j.peito[1], (160, 120, 220), 14, 1.8, 22)
