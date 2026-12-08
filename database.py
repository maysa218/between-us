import os
import sqlite3
import time

# Caminho absoluto: o banco fica sempre ao lado deste arquivo,
# não importa de onde o servidor foi iniciado.
BANCO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entre_nos.db")

# Tempo máximo sem "sinal de vida" antes de descartar os dados.
TEMPO_FILA = 30             # segundos (a página de espera atualiza a cada 3 s)
TEMPO_CONVERSA = 30 * 60    # segundos (30 minutos sem ninguém na sala)
INTERVALO_LIMPEZA = 10      # segundos entre uma varredura e outra

_ultima_limpeza = 0.0


# ==========================================
# 1. CONEXÃO
# ==========================================

def conectar():
    conexao = sqlite3.connect(BANCO, timeout=10)
    conexao.row_factory = sqlite3.Row
    return conexao


# ==========================================
# 2. CRIAÇÃO DAS TABELAS
# ==========================================
# Os dados são temporários por definição. Por isso as tabelas são
# apagadas e recriadas toda vez que o servidor inicia. Isso também
# elimina qualquer resto de conversa de uma execução anterior e
# dispensa apagar o arquivo .db à mão quando o esquema muda.

def criar_tabelas():
    conexao = conectar()

    try:
        # Sobrescreve com zeros o que for apagado
        conexao.execute("PRAGMA secure_delete = ON")

        conexao.execute("DROP TABLE IF EXISTS mensagens")
        conexao.execute("DROP TABLE IF EXISTS conversas")
        conexao.execute("DROP TABLE IF EXISTS fila_espera")

        # visto_em: último sinal de vida (segundos desde 1970)
        conexao.execute("""
            CREATE TABLE conversas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                estudante_id TEXT NOT NULL,
                ouvinte_id TEXT NOT NULL,
                ativa INTEGER DEFAULT 1,
                visto_em REAL NOT NULL
            )
        """)

        conexao.execute("""
            CREATE TABLE mensagens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversa_id INTEGER NOT NULL,
                remetente_id TEXT NOT NULL,
                conteudo TEXT NOT NULL,
                FOREIGN KEY (conversa_id) REFERENCES conversas(id)
            )
        """)

        conexao.execute("""
            CREATE TABLE fila_espera (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                participante_id TEXT NOT NULL UNIQUE,
                perfil TEXT NOT NULL,
                visto_em REAL NOT NULL
            )
        """)

        conexao.commit()

        # Compacta o arquivo e remove vestígios das tabelas antigas
        conexao.execute("VACUUM")
    finally:
        conexao.close()


# ==========================================
# 3. BUSCA DA CONVERSA ATIVA
# ==========================================
# Função única usada por todas as rotas, para que a tela, o
# polling e o envio sempre olhem para a mesma conversa.

def buscar_conversa_ativa(conexao, identificador):
    return conexao.execute("""
        SELECT id
        FROM conversas
        WHERE ativa = 1
        AND (estudante_id = ? OR ouvinte_id = ?)
        ORDER BY id DESC
        LIMIT 1
    """, (identificador, identificador)).fetchone()


# ==========================================
# 4. DESCARTE DE UM PARTICIPANTE
# ==========================================
# Apaga mensagens, conversas e fila ligadas a um identificador.
# Usada ao encerrar e também quando a pessoa escolhe um novo perfil.

def descartar_participante(identificador):
    if not identificador:
        return

    conexao = conectar()

    try:
        conexao.execute("PRAGMA secure_delete = ON")

        conexao.execute("""
            DELETE FROM mensagens WHERE conversa_id IN (
                SELECT id FROM conversas
                WHERE estudante_id = ? OR ouvinte_id = ?
            )
        """, (identificador, identificador))

        conexao.execute("""
            DELETE FROM conversas
            WHERE estudante_id = ? OR ouvinte_id = ?
        """, (identificador, identificador))

        conexao.execute(
            "DELETE FROM fila_espera WHERE participante_id = ?",
            (identificador,))

        conexao.commit()
    finally:
        conexao.close()


# ==========================================
# 5. LIMPEZA DE SESSÕES ABANDONADAS
# ==========================================
# Quem fecha a aba sem clicar em "Encerrar conversa" para de dar
# sinal de vida. Esta rotina apaga o que ficou para trás:
#   - entradas da fila sem sinal há mais de TEMPO_FILA segundos;
#   - conversas (e mensagens) sem atividade há mais de TEMPO_CONVERSA.
# Roda no máximo a cada INTERVALO_LIMPEZA segundos, a menos que
# seja forçada.

def limpar_inativos(forcar=False):
    global _ultima_limpeza

    agora = time.time()

    if not forcar and agora - _ultima_limpeza < INTERVALO_LIMPEZA:
        return

    _ultima_limpeza = agora

    conexao = conectar()

    try:
        conexao.execute("PRAGMA secure_delete = ON")

        conexao.execute(
            "DELETE FROM fila_espera WHERE visto_em < ?",
            (agora - TEMPO_FILA,))

        conexao.execute("""
            DELETE FROM mensagens WHERE conversa_id IN (
                SELECT id FROM conversas WHERE visto_em < ?
            )
        """, (agora - TEMPO_CONVERSA,))

        conexao.execute(
            "DELETE FROM conversas WHERE visto_em < ?",
            (agora - TEMPO_CONVERSA,))

        conexao.commit()
    finally:
        conexao.close()