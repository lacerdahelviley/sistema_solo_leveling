# ⚔️ SISTEMA — Gamificação dos estudos rumo a Red Teamer

> *"Você foi escolhido como Jogador."*

Um sistema de progressão inspirado em **Solo Leveling** que transforma a rotina de estudos em ofensiva/pentest em um RPG no terminal. Cada aula, lab, máquina ou writeup vira XP. Cumpra a **Missão Diária** para subir de nível e enfrentar os bosses (certificações). Se falhar, você entra na **Zona de Penalidade**.

---

## 📋 Requisitos

- Python **3.9+**
- Só a biblioteca padrão, sem nada para instalar
- Funciona em Linux, macOS e Windows (com cores ANSI)

## 🚀 Como usar

```bash
git clone https://github.com/lacerdahelviley/sistema_solo_leveling.git
cd sistema_solo_leveling
python3 sistema.py
```

Na primeira execução o Sistema pede o nome do seu Caçador e cria o arquivo `sistema.db` na mesma pasta do script.

### Modo rápido

Para registrar uma atividade direto pela linha de comando, sem abrir o menu:

```bash
python3 sistema.py aula "PEH seção 4"
python3 sistema.py maq_facil "HTB Lame"
python3 sistema.py writeup "Writeup da Lame no blog"
```

Depois do registro, o Sistema mostra como está a missão do dia.

---

## 🎮 Menu

| Opção | Ação |
|------|------|
| 1 | Registrar atividade |
| 2 | Ver a Missão Diária |
| 3 | Status do Caçador |
| 4 | Distribuir pontos de atributo |
| 5 | Usar Poção de Descanso |
| 6 | Enfrentar boss (registrar certificação) |
| 7 | Histórico dos últimos 7 dias |
| 8 | Títulos (conquistas) |
| 9 | Exportar backup em JSON |
| 0 | Sair |

---

## 📚 Atividades

| Chave | Atividade | XP base | Categoria | Atributo |
|------|-----------|--------:|-----------|:--------:|
| `aula` | Aula ou seção de curso (~30 min) | 20 | teoria | INT |
| `leitura` | Leitura técnica / documentação (~30 min) | 20 | teoria | INT |
| `thm` | Sala TryHackMe / módulo HTB Academy | 40 | prática | AGI |
| `portswigger` | Lab do PortSwigger Academy | 35 | prática | PER |
| `maq_facil` | Máquina fácil (HTB/PG/VulnHub) | 60 | prática | AGI |
| `maq_media` | Máquina média | 120 | prática | AGI |
| `maq_dificil` | Máquina difícil | 250 | prática | FOR |
| `script` | Script ou ferramenta própria | 70 | prática | INT |
| `ctf` | Participar de um CTF | 200 | prática | FOR |
| `bounty` | Report de bug bounty enviado | 150 | prática | PER |
| `anotacao` | Anotações organizadas (~15 min) | 15 | registro | VIT |
| `writeup` | Writeup publicado | 50 | registro | PER |

Cada atividade também dá **+1** no atributo correspondente.

### Atributos

- **FOR**: Força (exploração e CTFs)
- **AGI**: Agilidade (máquinas e labs)
- **INT**: Inteligência (teoria e código)
- **PER**: Percepção (recon, web e writeups)
- **VIT**: Vitalidade (constância)

Todos começam em 10.

---

## 🗓️ Missão Diária

Para cumprir a missão do dia, registre pelo menos:

- [ ] 1 atividade de **teoria**
- [ ] 1 atividade de **prática**
- [ ] 1 atividade de **registro** (anotação ou writeup)

**Recompensa:** +100 XP e +1 ponto de atributo, além de aumentar a sequência em 1 dia.

O prazo vai até a meia-noite. Os dias que passaram são avaliados quando você abre o Sistema.

---

## 📈 Progressão

### Nível e XP
- Para ir do nível *N* ao *N+1* são necessários **50 × N + 50 XP**.
- Cada nível novo dá **+3 pontos de atributo**. Se você perder um nível e recuperá-lo depois, não ganha os pontos de novo.

### Bônus de sequência
- Cada dia seguido de missão cumprida dá **+5% de XP**, com limite de **+50%** (10 dias).

### Poções de Descanso 🧪
- Você ganha 1 poção a cada **7 dias de sequência** e pode ter no máximo 2.
- Use a poção **no próprio dia** para protegê-lo: não há penalidade e a sequência fica congelada.

---

## ☠️ Zona de Penalidade

Se um dia termina sem a missão cumprida e sem poção usada:

| Situação | Perda de XP | Dívida |
|----------|-------------|--------|
| Nenhuma atividade no dia | 50 + 10 × nível | +150 XP base |
| Missão incompleta | metade disso | +75 XP base |

- A **sequência volta a zero**.
- Você fica **EXAUSTO**: todo XP ganho cai pela metade até quitar a dívida.
- Para quitar a dívida, registre atividades. O que conta é o XP **base** de cada uma, sem bônus nem redução. A dívida máxima é de 600.
- Perder XP pode fazer você **cair de nível**.
- Se você ficar muitos dias fora, só os primeiros **7** tiram XP. Os outros zeram a sequência e mais nada.

---

## 🏆 Ranks e Bosses

Para subir de rank você precisa atingir o nível mínimo e, a partir do Rank C, derrotar um boss.

| Rank | Nível mínimo | Boss exigido |
|:----:|:------------:|--------------|
| E | 1 | — |
| D | 10 | — |
| C | 20 | eJPT |
| B | 30 | OSCP+ |
| A | 45 | CRTP |
| S | 60 | CRTO |

### Bosses (certificações)

| Boss | XP |
|------|---:|
| eJPT | 1.500 |
| OSCP+ | 5.000 |
| CRTP | 3.000 |
| CRTO | 4.000 |

O XP de boss não recebe bônus de sequência nem redução por exaustão.

---

## 🎖️ Títulos

| Título | Como obter |
|--------|------------|
| Despertado | Registrar a primeira atividade |
| Persistente | 7 dias seguidos de missão cumprida |
| Incansável | 30 dias seguidos |
| Lenda da Disciplina | 100 dias seguidos |
| Caçador de Shells | 10 máquinas resolvidas |
| Predador de Root | 50 máquinas resolvidas |
| Cronista | 10 writeups publicados |
| Sobrevivente | Sair da Zona de Penalidade |
| Caçador Certificado | Derrotar o eJPT |
| Caçador de Elite | Derrotar o OSCP+ |
| Senhor do Domínio | Derrotar o CRTP |
| Operador das Sombras | Derrotar o CRTO |

O título mostrado no Status é o último que você conquistou.

---

## 💾 Dados e backup

- O progresso fica salvo em `sistema.db` (SQLite), na pasta do script.
- A opção **9** do menu exporta tudo para `sistema_backup_AAAAMMDD.json`.
- Para recomeçar do zero, apague o `sistema.db`.

> Recomendação: coloque `sistema.db` e `sistema_backup_*.json` no `.gitignore` para não versionar seu progresso pessoal.

## ⚙️ Personalização

Tudo fica no bloco **CONFIGURAÇÃO**, no começo de `sistema.py`: atividades e XP, missão diária, bosses, ranks, conquistas, bônus e penalidades. Edite à vontade para adaptar à sua trilha.

---

<p align="center"><i>"Até amanhã, Caçador. A Missão Diária estará esperando."</i></p>
