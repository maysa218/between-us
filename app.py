
import uuid
import sqlite3

from flask import Flask, render_template, request, session, redirect, url_for

from database import criar_tabelas, conectar
from moderacao import analisar_mensagem, ORIENTACAO_APOIO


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
# 3. PÁGINA SOBRE O PROJETO
# ==========================================

@app.route("/sobre")
def sobre():
    return render_template("sobre.html")


# ==========================================
# 4. PÁGINA COMO FUNCIONA
# ==========================================

@app.route("/como-funciona")
def como_funciona():
    return render_template("como_funciona.html")


# ==========================================
# 5. ESCOLHA DE PERFIL
# ==========================================

@app.route("/perfil")
def perfil():
    return render_template("perfil.html")


# ==========================================
# 6. INICIAR PAREAMENTO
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
        conexao.execute("BEGIN IMMEDIATE")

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

            if perfil_escolhido == "estudante":
                estudante_id = identificador
                ouvinte_id = outro_id
            else:
                estudante_id = outro_id
                ouvinte_id = identificador

            cursor = conexao.execute("""
                INSERT INTO conversas
                (estudante_id, ouvinte_id, ativa)
                VALUES (?, ?, 1)
            """, (estudante_id, ouvinte_id))

            conversa_id = cursor.lastrowid

            conexao.execute("""
                DELETE FROM fila_espera
                WHERE participante_id = ?
            """, (outro_id,))

            session["conversa_id"] = conversa_id
            session["status_conversa"] = "conectado"

        else:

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
# 7. ENVIAR MENSAGEM
# ==========================================

@app.route("/enviar", methods=["POST"])
def enviar():

    identificador = session.get("identificador")
    conversa_id = session.get("conversa_id")

    if not identificador or not conversa_id:
        return redirect(url_for("perfil"))

    conteudo = request.form.get("mensagem", "").strip()

    # Analisa a mensagem antes de salvar
    resultado = analisar_mensagem(conteudo)

    # Se houver sinalização de possível sofrimento,
    # apresenta uma orientação de apoio.
    if resultado["alerta_crise"]:
        session["alerta_apoio"] = True

    # Bloqueia mensagens não permitidas
    if not resultado["permitida"]:
        session["erro_mensagem"] = resultado["mensagem"]
        return redirect(url_for("conversa"))

    conexao = conectar()

    try:

        # Confere se a conversa existe, está ativa
        # e se o participante faz parte dela.
        participante = conexao.execute("""
            SELECT id
            FROM conversas
            WHERE id = ?
            AND ativa = 1
            AND (estudante_id = ? OR ouvinte_id = ?)
        """, (conversa_id, identificador, identificador)).fetchone()

        if not participante:
            session["erro_mensagem"] = (
                "Não foi possível enviar. "
                "Esta conversa não está mais disponível."
            )
            return redirect(url_for("conversa"))

        # Salva a mensagem aprovada
        conexao.execute("""
            INSERT INTO mensagens
            (conversa_id, remetente_id, conteudo)
            VALUES (?, ?, ?)
        """, (conversa_id, identificador, conteudo))

        conexao.commit()

    except sqlite3.Error:
        conexao.rollback()
        session["erro_mensagem"] = (
            "Ocorreu um erro ao enviar sua mensagem."
        )

    finally:
        conexao.close()

    return redirect(url_for("conversa"))


# ==========================================
# 8. PÁGINA DO ENCONTRO DE ESCUTA
# ==========================================

@app.route("/conversa")
def conversa():

    identificador = session.get("identificador")

    if not identificador:
        return redirect(url_for("perfil"))

    conexao = conectar()

    try:

        resultado = conexao.execute("""
            SELECT id
            FROM conversas
            WHERE ativa = 1
            AND (estudante_id = ? OR ouvinte_id = ?)
            ORDER BY id DESC
            LIMIT 1
        """, (identificador, identificador)).fetchone()

        mensagens = []

        if resultado:

            conversa_id = resultado["id"]

            session["conversa_id"] = conversa_id
            session["status_conversa"] = "conectado"

            # Busca as mensagens da conversa
            mensagens = conexao.execute("""
                SELECT remetente_id, conteudo
                FROM mensagens
                WHERE conversa_id = ?
                ORDER BY id ASC
            """, (conversa_id,)).fetchall()

        else:

            na_fila = conexao.execute("""
                SELECT participante_id
                FROM fila_espera
                WHERE participante_id = ?
            """, (identificador,)).fetchone()

            if na_fila:
                session["status_conversa"] = "aguardando"
            else:
                session.clear()
                return redirect(url_for("perfil"))

    finally:
        conexao.close()

    erro_mensagem = session.pop("erro_mensagem", None)
    alerta_apoio = session.pop("alerta_apoio", False)

    return render_template(
        "conversa.html",
        identificador=identificador,
        perfil=session.get("perfil"),
        status_conversa=session.get("status_conversa"),
        mensagens=mensagens,
        erro_mensagem=erro_mensagem,
        alerta_apoio=alerta_apoio,
        orientacao_apoio=ORIENTACAO_APOIO
    )


# ==========================================
# 9. EXECUÇÃO DO SERVIDOR
# ==========================================

if __name__ == "__main__":
    criar_tabelas()
    app.run(debug=True)
