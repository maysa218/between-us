
import uuid
import sqlite3

from flask import Flask, render_template, request, session, redirect, url_for
from database import criar_tabelas, conectar


# ==========================================
# 1. CONFIGURAÇÃO DA APLICAÇÃO
# ==========================================

app = Flask(__name__)

app.secret_key = "entre-nos-chave-desenvolvimento"


# ==========================================
# 2. PÁGINA INICIAL
# ==========================================

@app.route("/")
def inicio():
    return render_template("index.html")


# ==========================================
# 3. ESCOLHA DE PERFIL
# ==========================================

@app.route("/perfil")
def perfil():
    return render_template("perfil.html")


# ==========================================
# 4. SISTEMA DE CONEXÃO
# ==========================================

@app.route("/iniciar", methods=["POST"])
def iniciar():

    perfil_escolhido = request.form.get("perfil")

    if perfil_escolhido not in ["estudante", "ouvinte"]:
        return "Perfil inválido!", 400

    identificador = str(uuid.uuid4())

    session.clear()
    session["identificador"] = identificador
    session["perfil"] = perfil_escolhido

    conexao = conectar()

    try:
        # Inicia uma transação para evitar pareamentos duplicados
        conexao.execute("BEGIN IMMEDIATE")

        # Procura alguém com o perfil complementar
        perfil_procurado = (
            "ouvinte" if perfil_escolhido == "estudante"
            else "estudante"
        )

        participante = conexao.execute("""
            SELECT participante_id
            FROM fila_espera
            WHERE perfil = ?
            ORDER BY id ASC
            LIMIT 1
        """, (perfil_procurado,)).fetchone()

        if participante:

            outro_id = participante["participante_id"]

            # Organiza os identificadores por perfil
            if perfil_escolhido == "estudante":
                estudante_id = identificador
                ouvinte_id = outro_id
            else:
                estudante_id = outro_id
                ouvinte_id = identificador

            # Cria a conversa
            cursor = conexao.execute("""
                INSERT INTO conversas
                (estudante_id, ouvinte_id, ativa)
                VALUES (?, ?, 1)
            """, (estudante_id, ouvinte_id))

            conversa_id = cursor.lastrowid

            # Retira o participante da fila
            conexao.execute("""
                DELETE FROM fila_espera
                WHERE participante_id = ?
            """, (outro_id,))

            session["conversa_id"] = conversa_id
            session["status_conversa"] = "conectado"

        else:

            # Não encontrou ninguém: entra na fila
            conexao.execute("""
                INSERT INTO fila_espera
                (participante_id, perfil)
                VALUES (?, ?)
            """, (identificador, perfil_escolhido))

            session["status_conversa"] = "aguardando"

        conexao.commit()

    except sqlite3.Error:
        conexao.rollback()
        return "Não foi possível iniciar a conexão. Tente novamente.", 500

    finally:
        conexao.close()

    return redirect(url_for("conversa"))


# ==========================================
# 5. PÁGINA DO ENCONTRO DE ESCUTA
# ==========================================

@app.route("/conversa")
def conversa():

    identificador = session.get("identificador")

    if not identificador:
        return redirect(url_for("perfil"))

    conexao = conectar()

    # Verifica se o participante já foi conectado
    resultado = conexao.execute("""
        SELECT id
        FROM conversas
        WHERE ativa = 1
        AND (estudante_id = ? OR ouvinte_id = ?)
        ORDER BY id DESC
        LIMIT 1
    """, (identificador, identificador)).fetchone()

    if resultado:

        session["conversa_id"] = resultado["id"]
        session["status_conversa"] = "conectado"

    else:

        # Verifica se ainda está aguardando
        na_fila = conexao.execute("""
            SELECT participante_id
            FROM fila_espera
            WHERE participante_id = ?
        """, (identificador,)).fetchone()

        if na_fila:
            session["status_conversa"] = "aguardando"
        else:
            conexao.close()
            session.clear()
            return redirect(url_for("perfil"))

    conexao.close()

    return render_template(
        "conversa.html",
        identificador=identificador,
        perfil=session.get("perfil"),
        status_conversa=session.get("status_conversa")
    )


# ==========================================
# 6. EXECUÇÃO DO SERVIDOR
# ==========================================

if __name__ == "__main__":
    criar_tabelas()
    app.run(debug=True)
