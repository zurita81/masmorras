"""Ataques e poderes especiais de cada personagem."""
import math
import random

from classes import CLASSES
from projeteis import Proj


def _norm(x, y):
    n = math.hypot(x, y)
    return (x / n, y / n) if n else (0.0, 1.0)


def _heal(m, j, chance):
    if chance and random.random() < chance and j.vida < j.vida_max:
        j.vida = min(j.vida_max, j.vida + 1)
        m.efeitos.texto(j.peito[0], j.peito[1] - 20, "+½", (120, 255, 140))


def atacar(m, j):
    c = CLASSES[j.personagem]
    s = m.sessao
    mod = s.mods()
    dano = round(c["dano"] * mod.get("dano", 1.0) * s.dano_mult, 1)
    if s.crit and random.random() < s.crit:
        dano *= 2
        m.efeitos.texto(j.peito[0], j.peito[1] - 26, "CRÍTICO!", (255, 225, 90))
    alcance = c["alcance"] * mod.get("alcance", 1.0)
    arco = c["arco"] * mod.get("arco", 1.0)
    alvo = m.inimigo_mais_perto(j.peito[0], j.peito[1], alcance + 16 if arco else alcance)
    if alvo:
        cx, cy = alvo.caixa().center
        mx, my = _norm(cx - j.peito[0], cy - j.peito[1])
    else:
        mx, my = j.mira
    j.mirar(mx, my)
    j.recarga = max(4, int(c["recarga"] * mod.get("recarga", 1.0) * s.ataque_mult))
    j.atq_anim = 8
    golpe = c["golpe"]
    px, py = j.peito
    vamp = mod.get("vamp", 0)
    gelo = mod.get("gelo", 0)
    fx = {k: mod[k] for k in ("fogo", "veneno", "sangue") if mod.get(k)}
    m.audio.tocar("atq_" + j.personagem)
    # cada arma soa diferente: camada do efeito (gelo, fogo, veneno, sangue, trovão) e, nas pesadas, um baque
    for _k, _som in (("gelo", "efx_gelo"), ("fogo", "efx_fogo"), ("veneno", "efx_veneno"), ("sangue", "efx_sangue")):
        if mod.get(_k):
            m.audio.tocar(_som)
            break
    else:
        if s.arma in ("trovao", "tormenta"):
            m.audio.tocar("efx_raio")
    if mod.get("dano", 1.0) >= 1.5 or mod.get("recarga", 1.0) >= 1.5:
        m.audio.tocar("pesada")
    if golpe in ("espada", "garra", "mordida"):
        ang = math.atan2(my, mx)
        acertou = False
        for e in m.inimigos:
            if not e.vivo or e.estado == "surgindo":
                continue
            b = e.caixa()
            dx, dy = b.centerx - px, b.centery - py
            d = math.hypot(dx, dy)
            if d > alcance + b.w / 2:
                continue
            da = (math.atan2(dy, dx) - ang + math.pi) % math.tau - math.pi
            if abs(da) <= arco / 2 or d < 10:
                e.levar_dano(m, dano, (dx, dy), 3.2)
                if gelo:
                    e.preso = max(e.preso, gelo)
                if fx:
                    e.aplicar(fx)
                _heal(m, j, vamp)
                acertou = True
        cor = {"espada": (240, 240, 255), "garra": (255, 230, 200), "mordida": (255, 255, 255)}[golpe]
        m.efeitos.arco(px + mx * 6, py + my * 6, ang, alcance * 0.8, arco, cor)
        if acertou:
            m.tremor = max(m.tremor, 2)
            m.parada = max(m.parada, 2)
        return
    v = {"magia": 3.2, "espinho": 2.6, "flecha": 4.2}[golpe]
    vida = int(c["alcance"] * mod.get("alcance", 1.0) / v) + 1
    n = int(mod.get("tiros", 1))
    base = math.atan2(my, mx)
    for k in range(n):
        a = base + (k - (n - 1) / 2) * (0.22 if n > 2 else 0.14)
        p = Proj(px + math.cos(a) * 8, py + math.sin(a) * 8, math.cos(a) * v, math.sin(a) * v, dano, True,
                 golpe, raio=3, vida=vida, perfura=bool(mod.get("perfura")),
                 tele=0.12 if golpe == "espinho" else 0.0, recuo=2.0)
        p.gelo, p.vamp, p.fx = gelo, vamp, fx
        m.proj.append(p)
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
    j.esp_cd = j.esp_cd_max = int(c["esp_recarga"] * m.sessao.esp_mult)
    px, py = j.peito
    if tipo == "escudo":
        j.escudo = 150
        m.audio.tocar("esp_escudo")
        m.efeitos.anel(px, py, 6, 24, (150, 200, 255), 20)
    elif tipo == "nova":
        n = 16
        for k in range(n):
            a = math.tau * k / n
            m.proj.append(Proj(px, py, math.cos(a) * 2.8, math.sin(a) * 2.8, 2, True, "magia",
                               raio=3, vida=55, perfura=True))
        m.audio.tocar("esp_nova")
        m.efeitos.anel(px, py, 4, 40, (120, 200, 255), 18, 3)
        m.tremor = max(m.tremor, 3)
    elif tipo == "cura":
        j.vida = min(j.vida_max, j.vida + 2)
        m.efeitos.texto(px, py - 18, "+1", (120, 255, 140))
        m.audio.tocar("esp_cura")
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
        m.audio.tocar("esp_chuva")
    return True


def _impacto(m, x, y):
    m.efeitos.faiscas(x, y, (255, 240, 200), 5, 1.2, 12)
    for e in m.inimigos:
        if e.vivo and e.estado != "surgindo":
            b = e.caixa()
            if math.hypot(b.centerx - x, b.centery - y) < 14 + b.w / 2:
                e.levar_dano(m, round(3 * m.sessao.dano_mult, 1), (b.centerx - x, b.centery - y), 2.0)


def voltar_metamorfo(m, j):
    j.definir_personagem("metamorfo")
    j.tempo_lobo = 0
    j.esp_cd = j.esp_cd_max = int(CLASSES["metamorfo"]["esp_recarga"] * m.sessao.esp_mult)
    m.audio.tocar("magia")
    m.efeitos.faiscas(j.peito[0], j.peito[1], (160, 120, 220), 14, 1.8, 22)
