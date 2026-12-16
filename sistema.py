#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SISTEMA — gamificação dos estudos rumo a Red Teamer (inspirado em Solo Leveling).

Uso:
    python sistema.py                       -> abre o menu
    python sistema.py aula "PEH seção 4"    -> registro rápido de atividade

Requer Python 3.9+ (só biblioteca padrão). Dados em sistema.db, na pasta do script.
"""
import json
import os
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).with_name("sistema.db")

# ================================ CONFIGURAÇÃO ================================
ATRIBUTOS = {
    "FOR": "Força (exploração e CTFs)",
    "AGI": "Agilidade (máquinas e labs)",
    "INT": "Inteligência (teoria e código)",
    "PER": "Percepção (recon, web e writeups)",
    "VIT": "Vitalidade (constância)",
}

# chave: (nome, XP base, categoria da missão, atributo)
ATIVIDADES = {
    "aula":        ("Aula ou seção de curso (~30 min)",         20, "teoria",   "INT"),
    "leitura":     ("Leitura técnica / documentação (~30 min)", 20, "teoria",   "INT"),
    "thm":         ("Sala TryHackMe / módulo HTB Academy",      40, "pratica",  "AGI"),
    "portswigger": ("Lab do PortSwigger Academy",               35, "pratica",  "PER"),
    "maq_facil":   ("Máquina fácil (HTB/PG/VulnHub)",           60, "pratica",  "AGI"),
    "maq_media":   ("Máquina média",                           120, "pratica",  "AGI"),
    "maq_dificil": ("Máquina difícil",                         250, "pratica",  "FOR"),
    "script":      ("Script ou ferramenta própria",             70, "pratica",  "INT"),
    "ctf":         ("Participar de um CTF",                    200, "pratica",  "FOR"),
    "bounty":      ("Report de bug bounty enviado",            150, "pratica",  "PER"),
    "anotacao":    ("Anotações organizadas (~15 min)",          15, "registro", "VIT"),
    "writeup":     ("Writeup publicado",                        50, "registro", "PER"),
}

MISSAO_DIARIA = {"teoria": 1, "pratica": 1, "registro": 1}
NOMES_CATEGORIA = {
    "teoria": "Estudo teórico",
    "pratica": "Prática (lab, sala ou máquina)",
    "registro": "Anotação ou writeup",
}
BONUS_MISSAO_XP = 100
BONUS_MISSAO_PONTOS = 1

BOSSES = {  # chave: (nome, XP)
    "ejpt": ("eJPT", 1500),
    "oscp": ("OSCP+", 5000),
    "crtp": ("CRTP", 3000),
    "crto": ("CRTO", 4000),
}
RANKS = [  # (rank, nível mínimo, boss exigido)
    ("E", 1, None), ("D", 10, None), ("C", 20, "ejpt"),
    ("B", 30, "oscp"), ("A", 45, "crtp"), ("S", 60, "crto"),
]

CONQUISTAS = {
    "despertar":    ("Despertado",           "Registrar a primeira atividade"),
    "seq7":         ("Persistente",          "7 dias seguidos de missão cumprida"),
    "seq30":        ("Incansável",           "30 dias seguidos de missão cumprida"),
    "seq100":       ("Lenda da Disciplina",  "100 dias seguidos de missão cumprida"),
    "maq10":        ("Caçador de Shells",    "10 máquinas resolvidas"),
    "maq50":        ("Predador de Root",     "50 máquinas resolvidas"),
    "writeup10":    ("Cronista",             "10 writeups publicados"),
    "sobrevivente": ("Sobrevivente",         "Sair da Zona de Penalidade"),
    "boss_ejpt":    ("Caçador Certificado",  "Derrotar o boss eJPT"),
    "boss_oscp":    ("Caçador de Elite",     "Derrotar o boss OSCP+"),
    "boss_crtp":    ("Senhor do Domínio",    "Derrotar o boss CRTP"),
    "boss_crto":    ("Operador das Sombras", "Derrotar o boss CRTO"),
}

PONTOS_POR_NIVEL = 3
BONUS_SEQUENCIA_POR_DIA = 0.05  # +5% de XP por dia de sequência...
BONUS_SEQUENCIA_MAX_DIAS = 10   # ...até +50%
DIVIDA_POR_FALHA = 150          # XP base a farmar para sair da Zona de Penalidade
DIVIDA_MAXIMA = 600
MAX_DIAS_PENALIZADOS = 7        # dias além disso zeram a sequência, mas não tiram mais XP
POCOES_MAXIMAS = 2              # ganha 1 a cada 7 dias de sequência


def xp_para_proximo(nivel):
    return 50 * nivel + 50


def perda_por_falha(nivel):
    return 50 + 10 * nivel


# ================================= VISUAL =================================
os.system("")  # ativa cores ANSI no Windows
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

CORES = {"fim": "\033[0m", "neg": "\033[1m", "ciano": "\033[96m", "verde": "\033[92m",
         "amarelo": "\033[93m", "vermelho": "\033[91m", "cinza": "\033[90m", "roxo": "\033[95m"}


def c(texto, *estilos):
    return "".join(CORES[e] for e in estilos) + str(texto) + CORES["fim"]


def sistema(msg, estilo="ciano"):
    print(c("[SISTEMA] ", "neg", estilo) + msg)


def caixa(titulo, linhas, estilo="ciano"):
    print(c("╔" + "═" * 60, estilo))
    print(c("║ ", estilo) + c(titulo, "neg", estilo))
    print(c("╟" + "─" * 60, estilo))
    for linha in linhas:
        print(c("║ ", estilo) + linha)
    print(c("╚" + "═" * 60, estilo))


def barra(atual, total, largura=24):
    cheio = int(largura * atual / total) if total else 0
    return c("█" * cheio, "ciano") + c("░" * (largura - cheio), "cinza")


# ================================= BANCO =================================
SCHEMA = """
CREATE TABLE IF NOT EXISTS jogador (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    nome TEXT NOT NULL,
    xp_total INTEGER NOT NULL DEFAULT 0,
    nivel_max INTEGER NOT NULL DEFAULT 1,
    pontos_livres INTEGER NOT NULL DEFAULT 0,
    sequencia INTEGER NOT NULL DEFAULT 0,
    melhor_sequencia INTEGER NOT NULL DEFAULT 0,
    pocoes INTEGER NOT NULL DEFAULT 0,
    divida INTEGER NOT NULL DEFAULT 0,
    ultimo_dia_avaliado TEXT NOT NULL,
    criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS atributos (stat TEXT PRIMARY KEY, valor INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS registros (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quando TEXT NOT NULL, dia TEXT NOT NULL, chave TEXT NOT NULL,
    descricao TEXT, xp INTEGER NOT NULL, categoria TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dias (
    dia TEXT PRIMARY KEY,
    missao_completa INTEGER NOT NULL DEFAULT 0,
    descanso INTEGER NOT NULL DEFAULT 0,
    penalidade INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS conquistas (chave TEXT PRIMARY KEY, quando TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bosses (chave TEXT PRIMARY KEY, quando TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_registros_dia ON registros(dia);
"""


def hoje():
    return date.today().isoformat()


def agora():
    return datetime.now().isoformat(timespec="seconds")


def conectar():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def jogador(con):
    return con.execute("SELECT * FROM jogador WHERE id = 1").fetchone()


def info_dia(con, dia):
    return con.execute("SELECT * FROM dias WHERE dia = ?", (dia,)).fetchone()


def marcar_dia(con, dia, **campos):
    con.execute("INSERT OR IGNORE INTO dias (dia) VALUES (?)", (dia,))
    for campo, valor in campos.items():
        con.execute(f"UPDATE dias SET {campo} = ? WHERE dia = ?", (valor, dia))


def contar(con, where, params=()):
    return con.execute(f"SELECT COUNT(*) FROM registros WHERE {where}", params).fetchone()[0]


# ============================ NÍVEL E RANK ============================
def nivel_por_xp(xp_total):
    nivel, resto = 1, xp_total
    while resto >= xp_para_proximo(nivel):
        resto -= xp_para_proximo(nivel)
        nivel += 1
    return nivel, resto


def bosses_derrotados(con):
    return {r["chave"] for r in con.execute("SELECT chave FROM bosses")}


def rank_atual(con):
    nivel, _ = nivel_por_xp(jogador(con)["xp_total"])
    derrotados = bosses_derrotados(con)
    rank = "E"
    for nome, nivel_min, boss in RANKS:
        if nivel < nivel_min or (boss and boss not in derrotados):
            break
        rank = nome
    return rank


def requisito_proximo_rank(con):
    nomes = [r[0] for r in RANKS]
    i = nomes.index(rank_atual(con))
    if i + 1 >= len(RANKS):
        return "rank máximo alcançado"
    nome, nivel_min, boss = RANKS[i + 1]
    req = f"Rank {nome}: nível {nivel_min}"
    return req + (f" + derrotar o boss {BOSSES[boss][0]}" if boss else "")


def anunciar_rank(con, rank_antes):
    novo = rank_atual(con)
    if novo != rank_antes:
        caixa("REAVALIAÇÃO DE RANK", [f"Rank {rank_antes} → " + c(f"Rank {novo}", "neg", "amarelo")], "amarelo")


def ganhar_xp(con, base, com_modificadores=True):
    j = jogador(con)
    mult = 1.0
    if com_modificadores:
        mult += min(j["sequencia"], BONUS_SEQUENCIA_MAX_DIAS) * BONUS_SEQUENCIA_POR_DIA
        if j["divida"] > 0:
            mult *= 0.5  # Exaustão
    xp = max(1, round(base * mult))
    nivel_antes, _ = nivel_por_xp(j["xp_total"])
    total = j["xp_total"] + xp
    nivel_depois, _ = nivel_por_xp(total)
    con.execute("UPDATE jogador SET xp_total = ? WHERE id = 1", (total,))
    if nivel_depois > j["nivel_max"]:
        pontos = PONTOS_POR_NIVEL * (nivel_depois - j["nivel_max"])
        con.execute("UPDATE jogador SET nivel_max = ?, pontos_livres = pontos_livres + ? WHERE id = 1",
                    (nivel_depois, pontos))
        sistema(c(f"LEVEL UP! Nível {nivel_depois}.", "neg", "amarelo") + f" +{pontos} pontos de atributo.", "amarelo")
    elif nivel_depois > nivel_antes:
        sistema(f"Nível {nivel_depois} recuperado.", "amarelo")
    return xp


# ============================ CONQUISTAS ============================
def desbloquear(con, chave):
    if con.execute("SELECT 1 FROM conquistas WHERE chave = ?", (chave,)).fetchone():
        return
    con.execute("INSERT INTO conquistas VALUES (?, ?)", (chave, agora()))
    titulo, desc = CONQUISTAS[chave]
    sistema(c(f"Título obtido: «{titulo}»", "neg", "roxo") + f" — {desc}", "roxo")


def verificar_conquistas(con):
    j = jogador(con)
    if contar(con, "1 = 1") >= 1:
        desbloquear(con, "despertar")
    for n in (7, 30, 100):
        if j["melhor_sequencia"] >= n:
            desbloquear(con, f"seq{n}")
    maquinas = contar(con, "chave IN ('maq_facil', 'maq_media', 'maq_dificil')")
    if maquinas >= 10:
        desbloquear(con, "maq10")
    if maquinas >= 50:
        desbloquear(con, "maq50")
    if contar(con, "chave = 'writeup'") >= 10:
        desbloquear(con, "writeup10")
    for b in bosses_derrotados(con):
        desbloquear(con, f"boss_{b}")


# ========================== MISSÃO E PENALIDADE ==========================
def progresso_do_dia(con, dia):
    linhas = con.execute("SELECT categoria, COUNT(*) AS n FROM registros WHERE dia = ? GROUP BY categoria", (dia,))
    return {l["categoria"]: l["n"] for l in linhas}


def missao_cumprida(progresso):
    return all(progresso.get(cat, 0) >= qtd for cat, qtd in MISSAO_DIARIA.items())


def concluir_missao_diaria(con, dia):
    marcar_dia(con, dia, missao_completa=1)
    j = jogador(con)
    seq = j["sequencia"] + 1
    con.execute("UPDATE jogador SET sequencia = ?, melhor_sequencia = MAX(melhor_sequencia, ?), "
                "pontos_livres = pontos_livres + ? WHERE id = 1", (seq, seq, BONUS_MISSAO_PONTOS))
    xp = ganhar_xp(con, BONUS_MISSAO_XP)
    caixa("MISSÃO DIÁRIA CONCLUÍDA", [
        f"Recompensa: +{xp} XP · +{BONUS_MISSAO_PONTOS} ponto de atributo",
        f"Sequência atual: {seq} dia(s)",
    ], "verde")
    if seq % 7 == 0 and j["pocoes"] < POCOES_MAXIMAS:
        con.execute("UPDATE jogador SET pocoes = pocoes + 1 WHERE id = 1")
        sistema("Item obtido: Poção de Descanso (protege um dia de penalidade).", "roxo")


def aplicar_penalidade(con, dia, parcial):
    j = jogador(con)
    nivel, _ = nivel_por_xp(j["xp_total"])
    fator = 2 if parcial else 1
    perda = min(j["xp_total"], perda_por_falha(nivel) // fator)
    divida = min(DIVIDA_MAXIMA, j["divida"] + DIVIDA_POR_FALHA // fator)
    total = j["xp_total"] - perda
    con.execute("UPDATE jogador SET xp_total = ?, sequencia = 0, divida = ? WHERE id = 1", (total, divida))
    marcar_dia(con, dia, penalidade=perda)
    motivo = "Missão diária incompleta" if parcial else "Nenhum check-in"
    linhas = [
        f"{motivo} em {dia}.",
        c(f"-{perda} XP", "vermelho") + " · sequência zerada",
        f"Missão de Penalidade: acumule {divida} XP base em atividades.",
        "Até lá você fica EXAUSTO: todo XP ganho cai pela metade.",
    ]
    nivel_novo, _ = nivel_por_xp(total)
    if nivel_novo < nivel:
        linhas.append(c(f"Você caiu para o nível {nivel_novo}.", "vermelho"))
    caixa("⚠ ZONA DE PENALIDADE", linhas, "vermelho")


def avaliar_dias_pendentes(con):
    j = jogador(con)
    ultimo = date.fromisoformat(j["ultimo_dia_avaliado"])
    ontem = date.today() - timedelta(days=1)
    if ultimo >= ontem:
        return
    rank_antes = rank_atual(con)
    dia, falhas = ultimo + timedelta(days=1), 0
    while dia <= ontem:
        d = dia.isoformat()
        info = info_dia(con, d)
        if not (info and (info["missao_completa"] or info["descanso"])):
            teve_atividade = con.execute("SELECT 1 FROM registros WHERE dia = ? LIMIT 1", (d,)).fetchone()
            if falhas < MAX_DIAS_PENALIZADOS:
                aplicar_penalidade(con, d, parcial=bool(teve_atividade))
            else:
                con.execute("UPDATE jogador SET sequencia = 0 WHERE id = 1")
                marcar_dia(con, d)
            falhas += 1
        dia += timedelta(days=1)
    con.execute("UPDATE jogador SET ultimo_dia_avaliado = ? WHERE id = 1", (ontem.isoformat(),))
    if falhas > MAX_DIAS_PENALIZADOS:
        sistema(f"{falhas} dias sem cumprir a missão. Só {MAX_DIAS_PENALIZADOS} foram cobrados em XP.", "vermelho")
    anunciar_rank(con, rank_antes)
    con.commit()


# ================================ AÇÕES ================================
def registrar_atividade(con, chave, descricao=""):
    nome, base, categoria, stat = ATIVIDADES[chave]
    dia = hoje()
    rank_antes = rank_atual(con)
    ja_cumprida = missao_cumprida(progresso_do_dia(con, dia))
    divida_antes = jogador(con)["divida"]

    xp = ganhar_xp(con, base)
    con.execute("INSERT INTO registros (quando, dia, chave, descricao, xp, categoria) VALUES (?, ?, ?, ?, ?, ?)",
                (agora(), dia, chave, descricao, xp, categoria))
    con.execute("UPDATE atributos SET valor = valor + 1 WHERE stat = ?", (stat,))
    extra = c(" (Exaustão: XP pela metade)", "vermelho") if divida_antes > 0 else ""
    sistema(f"+{xp} XP · {nome} · {stat} +1{extra}", "verde")

    if divida_antes > 0:
        restante = max(0, divida_antes - base)
        con.execute("UPDATE jogador SET divida = ? WHERE id = 1", (restante,))
        if restante == 0:
            sistema(c("Missão de Penalidade concluída. Você saiu da Zona de Penalidade.", "neg", "verde"), "verde")
            desbloquear(con, "sobrevivente")
        else:
            sistema(f"Missão de Penalidade: faltam {restante} XP base.", "vermelho")

    if not ja_cumprida and missao_cumprida(progresso_do_dia(con, dia)):
        concluir_missao_diaria(con, dia)

    verificar_conquistas(con)
    anunciar_rank(con, rank_antes)
    con.commit()


def titulo_atual(con):
    r = con.execute("SELECT chave FROM conquistas ORDER BY quando DESC LIMIT 1").fetchone()
    return CONQUISTAS[r["chave"]][0] if r else "—"


def mostrar_status(con):
    j = jogador(con)
    nivel, xp_nivel = nivel_por_xp(j["xp_total"])
    prox = xp_para_proximo(nivel)
    bonus = min(j["sequencia"], BONUS_SEQUENCIA_MAX_DIAS) * BONUS_SEQUENCIA_POR_DIA
    attrs = {r["stat"]: r["valor"] for r in con.execute("SELECT * FROM atributos")}
    linhas = [
        f"Nome: {c(j['nome'], 'neg')}    Título: {c(titulo_atual(con), 'roxo')}",
        f"Nível: {c(nivel, 'neg')}    Rank: {c(rank_atual(con), 'neg', 'amarelo')}",
        c(f"Próximo: {requisito_proximo_rank(con)}", "cinza"),
        f"XP: {barra(xp_nivel, prox)} {xp_nivel}/{prox}  (total {j['xp_total']})",
        f"Sequência: {j['sequencia']} dia(s) (bônus +{bonus:.0%})    Melhor: {j['melhor_sequencia']}",
        f"Poções de descanso: {j['pocoes']}    Pontos livres: {j['pontos_livres']}",
        "",
        "   ".join(f"{s} {c(attrs.get(s, 0), 'neg')}" for s in ATRIBUTOS),
    ]
    if j["divida"] > 0:
        linhas.append(c(f"[EXAUSTÃO] Missão de Penalidade: faltam {j['divida']} XP base", "vermelho"))
    caixa("STATUS", linhas)


def mostrar_missao(con):
    dia = hoje()
    prog = progresso_do_dia(con, dia)
    info = info_dia(con, dia)
    linhas = []
    for cat, qtd in MISSAO_DIARIA.items():
        feito = min(prog.get(cat, 0), qtd)
        marca = c("[✓]", "verde") if feito >= qtd else c("[ ]", "cinza")
        linhas.append(f"{marca} {NOMES_CATEGORIA[cat]} ({feito}/{qtd})")
    linhas += ["", f"Recompensa: +{BONUS_MISSAO_XP} XP · +{BONUS_MISSAO_PONTOS} ponto de atributo"]
    if info and info["missao_completa"]:
        linhas.append(c("Missão cumprida hoje.", "verde"))
    elif info and info["descanso"]:
        linhas.append(c("Poção de Descanso ativa: hoje você está protegido.", "roxo"))
    else:
        meia_noite = datetime.combine(date.today() + timedelta(days=1), datetime.min.time())
        h, m = divmod(int((meia_noite - datetime.now()).total_seconds()) // 60, 60)
        linhas.append(c(f"Falhar resultará em penalidade. Tempo restante: {h}h{m:02d}", "vermelho"))
    caixa(f"MISSÃO DIÁRIA — Preparação para se tornar Red Teamer ({dia})", linhas)


def menu_registrar(con):
    chaves = list(ATIVIDADES)
    for i, k in enumerate(chaves, 1):
        nome, xp, cat, stat = ATIVIDADES[k]
        print(f"  {i:>2}) {nome:<42} {xp:>4} XP  [{cat}] {stat}")
    escolha = input("Atividade (número, Enter cancela): ").strip()
    if not escolha.isdigit() or not 1 <= int(escolha) <= len(chaves):
        return
    descricao = input("Descrição (opcional, ex.: 'HTB Lame'): ").strip()
    registrar_atividade(con, chaves[int(escolha) - 1], descricao)


def menu_distribuir(con):
    j = jogador(con)
    if j["pontos_livres"] == 0:
        sistema("Você não tem pontos livres.")
        return
    for s, desc in ATRIBUTOS.items():
        print(f"  {s}: {desc}")
    stat = input("Atributo: ").strip().upper()
    qtd = input(f"Quantos pontos? (1-{j['pontos_livres']}): ").strip()
    if stat not in ATRIBUTOS or not qtd.isdigit() or not 1 <= int(qtd) <= j["pontos_livres"]:
        return
    con.execute("UPDATE atributos SET valor = valor + ? WHERE stat = ?", (int(qtd), stat))
    con.execute("UPDATE jogador SET pontos_livres = pontos_livres - ? WHERE id = 1", (int(qtd),))
    con.commit()
    sistema(f"{stat} +{qtd}.", "verde")


def usar_pocao(con):
    j = jogador(con)
    info = info_dia(con, hoje())
    if j["pocoes"] == 0:
        sistema("Sem Poções de Descanso. Ganhe uma a cada 7 dias de sequência.", "vermelho")
    elif info and (info["missao_completa"] or info["descanso"]):
        sistema("Hoje já está protegido.")
    elif input("Usar uma poção para proteger hoje? (s/n) ").strip().lower() == "s":
        marcar_dia(con, hoje(), descanso=1)
        con.execute("UPDATE jogador SET pocoes = pocoes - 1 WHERE id = 1")
        con.commit()
        sistema("Poção usada. Hoje não haverá penalidade e a sequência fica congelada.", "roxo")


def menu_boss(con):
    derrotados = bosses_derrotados(con)
    chaves = list(BOSSES)
    for i, k in enumerate(chaves, 1):
        nome, xp = BOSSES[k]
        estado = c("DERROTADO", "verde") if k in derrotados else c("vivo", "vermelho")
        print(f"  {i}) {nome:<6} {xp:>5} XP  {estado}")
    escolha = input("Qual boss você derrotou? (número, Enter cancela): ").strip()
    if not escolha.isdigit() or not 1 <= int(escolha) <= len(chaves):
        return
    chave = chaves[int(escolha) - 1]
    if chave in derrotados:
        sistema("Esse boss já foi derrotado.")
        return
    nome, base = BOSSES[chave]
    if input(f"Confirma que passou na prova {nome}? (s/n) ").strip().lower() != "s":
        return
    rank_antes = rank_atual(con)
    con.execute("INSERT INTO bosses VALUES (?, ?)", (chave, agora()))
    xp = ganhar_xp(con, base, com_modificadores=False)
    con.execute("INSERT INTO registros (quando, dia, chave, descricao, xp, categoria) VALUES (?, ?, ?, ?, ?, ?)",
                (agora(), hoje(), f"boss_{chave}", nome, xp, "boss"))
    caixa("BOSS DERROTADO", [f"{nome} caiu. +{xp} XP"], "amarelo")
    verificar_conquistas(con)
    anunciar_rank(con, rank_antes)
    con.commit()


def mostrar_historico(con, dias=7):
    criado = jogador(con)["criado_em"]
    linhas = []
    for i in range(dias - 1, -1, -1):
        d = (date.today() - timedelta(days=i)).isoformat()
        info = info_dia(con, d)
        xp = con.execute("SELECT COALESCE(SUM(xp), 0) FROM registros WHERE dia = ?", (d,)).fetchone()[0]
        if info and info["missao_completa"]:
            estado = c("✓ missão cumprida", "verde")
        elif info and info["descanso"]:
            estado = c("☾ descanso", "roxo")
        elif d == hoje():
            estado = c("… em andamento", "amarelo")
        elif d < criado:
            estado = c("— antes do despertar", "cinza")
        else:
            estado = c(f"✗ penalidade -{info['penalidade'] if info else 0} XP", "vermelho")
        linhas.append(f"{d}  +{xp:>4} XP  {estado}")
    caixa(f"HISTÓRICO — últimos {dias} dias", linhas)


def mostrar_conquistas(con):
    obtidas = {r["chave"] for r in con.execute("SELECT chave FROM conquistas")}
    linhas = [(c("★ ", "roxo") + c(t, "neg") if k in obtidas else c(f"☆ {t}", "cinza")) + c(f" — {d}", "cinza")
              for k, (t, d) in CONQUISTAS.items()]
    caixa(f"TÍTULOS ({len(obtidas)}/{len(CONQUISTAS)})", linhas, "roxo")


def exportar_json(con):
    tabelas = ("jogador", "atributos", "registros", "dias", "conquistas", "bosses")
    dados = {t: [dict(r) for r in con.execute(f"SELECT * FROM {t}")] for t in tabelas}
    caminho = DB_PATH.with_name(f"sistema_backup_{date.today():%Y%m%d}.json")
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    sistema(f"Backup salvo em {caminho}", "verde")


def criar_jogador(con):
    caixa("O SISTEMA FOI ATIVADO", [
        "Você foi escolhido como Jogador.",
        "Cumpra a Missão Diária todos os dias ou sofra as consequências.",
    ])
    nome = input("Nome do Caçador: ").strip() or "Caçador"
    ontem = (date.today() - timedelta(days=1)).isoformat()
    con.execute("INSERT INTO jogador (id, nome, ultimo_dia_avaliado, criado_em) VALUES (1, ?, ?, ?)",
                (nome, ontem, hoje()))
    con.executemany("INSERT INTO atributos VALUES (?, 10)", [(s,) for s in ATRIBUTOS])
    con.commit()


MENU = """
 1) Registrar atividade     2) Missão diária       3) Status
 4) Distribuir pontos       5) Poção de descanso   6) Enfrentar boss
 7) Histórico (7 dias)      8) Títulos             9) Exportar JSON
 0) Sair"""


def main():
    con = conectar()
    if not jogador(con):
        criar_jogador(con)
    avaliar_dias_pendentes(con)

    if len(sys.argv) > 1:  # modo rápido: python sistema.py maq_facil "HTB Lame"
        chave = sys.argv[1].lower()
        if chave not in ATIVIDADES:
            print("Atividades válidas:", ", ".join(ATIVIDADES))
            return
        registrar_atividade(con, chave, " ".join(sys.argv[2:]))
        mostrar_missao(con)
        return

    mostrar_status(con)
    mostrar_missao(con)
    acoes = {"1": menu_registrar, "2": mostrar_missao, "3": mostrar_status, "4": menu_distribuir,
             "5": usar_pocao, "6": menu_boss, "7": mostrar_historico, "8": mostrar_conquistas,
             "9": exportar_json}
    while True:
        print(c(MENU, "cinza"))
        opcao = input(c("> ", "ciano")).strip()
        if opcao == "0":
            sistema("Até amanhã, Caçador. A Missão Diária estará esperando.")
            break
        if opcao in acoes:
            avaliar_dias_pendentes(con)  # caso o programa tenha ficado aberto virando o dia
            acoes[opcao](con)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
