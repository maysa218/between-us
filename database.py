
import sqlite3

# Nome do banco de dados
BANCO = "entre_nos.db"


# Conectar ao banco de dados
def conectar():
    conexao = sqlite3.connect(BANCO)
    conexao.row_factory = sqlite3.Row
    return conexao


# Criar as tabelas
def criar_tabelas():

    conexao = conectar()
    cursor = conexao.cursor()

    # Tabela de conversas
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            estudante_id TEXT NOT NULL,
            ouvinte_id TEXT NOT NULL,
            ativa INTEGER DEFAULT 1
        )
    """)

    # Tabela de mensagens
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mensagens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversa_id INTEGER NOT NULL,
            remetente_id TEXT NOT NULL,
            conteudo TEXT NOT NULL,
            FOREIGN KEY (conversa_id) REFERENCES conversas(id)
        )
    """)

    # Tabela de participantes aguardando conexão
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fila_espera (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            participante_id TEXT NOT NULL UNIQUE,
            perfil TEXT NOT NULL,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    

    conexao.commit()
    conexao.close()
