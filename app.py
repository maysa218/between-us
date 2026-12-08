import os
import secrets
import sqlite3
import time
import uuid

from flask import (
    Flask, jsonify, redirect, render_template, request, session, url_for
)

from database import (
    TEMPO_FILA,
    buscar_conversa_ativa,
    conectar,
    criar_tabelas,
    descartar_participante,
    limpar_inativos,
)
from moderacao import analisar_mensagem, ORIENTACAO_APOIO


# ==========================================
# 1. CONFIGURAÇÃO DA APLICAÇÃO
# ==========================================

LIMITE_MENSAGEM = 1000

app = Flask(__name__)

# A chave vem do ambiente (SECRET_KEY). Se não existir, é gerada
# aleatoriamente a cada execução, e nenhuma chave fica no código.
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    # Lax impede que outro site faça o navegador enviar POSTs com o cookie
    SESSION_COOKIE_SAMESITE="Lax",
)


@app.before_request
def limpeza_periodica():
    # Apaga sessões abandonadas (a rotina limita a própria frequência)
    limpar_inativos()


# ==========================================
# 2. PÁGINAS FIXAS
# ==========================================

@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/sobre")
def sobre():
    return render_template("sobre.html")


@app.route("/como-funciona")
def como_funciona():
    return render_template("como_funciona.html")


@app.route("/perfil")
def perfil():
    return render_template("perfil.html")


# ==========================================
# 3. INICIAR PAREAMENTO
# ==========================================

@app.route("/iniciar", methods=["POST"])
def iniciar():

    perfil_escolhido = request.form.get("perfil")

    if perfil_escolhido not in ["estudante", "ouvinte"]:
        return "Perfil inválido!", 400

    # Quem escolhe um perfil de novo deixa o identificador antigo para
    # trás. Sem esta limpeza ele ficaria na fila como "participante
    # fantasma" e seria pareado com alguém que nunca vai responder.
    descartar_participante(session.get("identificador"))
    limpar_inativos(forcar=True)

    identificador = str(uuid.uuid4())

    session.clear()
    session["identificador"] = identificador
    session["perfil"] = perfil_escolhido

    agora = time.time()

    perfil_procurado = (
        "ouvinte" if perfil_escolhido == "estudante"
        else "estudante"
    )

    conexao = conectar()

    try:
        conexao.execute("BEGIN IMMEDIATE")

        # Só pareia com quem deu sinal de vida recentemente
        participante = conexao.execute("""
            SELECT participante_id
            FROM fila_espera
            WHERE perfil = ?
            AND visto_em >= ?
            ORDER BY id ASC
            LIMIT 1
        """, (perfil_procurado, agora - TEMPO_FILA)).fetchone()

        if participante:

            outro_id = participante["participante_id"]

            if perfil_escolhido == "estudante":
                estudante_id = identificador
                ouvinte_id = outro_id
            else:
                estudante_id = outro_id
                ouvinte_id = identificador

            conexao.execute("""
                INSERT INTO conversas
                (estudante_id, ouvinte_id, ativa, visto_em)
                VALUES (?, ?, 1, ?)
            """, (estudante_id, ouvinte_id, agora))

            conexao.execute("""
                DELETE FROM fila_espera
                WHERE participante_id = ?
            """, (outro_id,))

            session["status_conversa"] = "conectado"

        else:

            conexao.execute("""
                INSERT INTO fila_espera
                (participante_id, perfil, visto_em)
                VALUES (?, ?, ?)
            """, (identificador, perfil_escolhido, agora))

            session["status_conversa"] = "aguardando"

        conexao.commit()

    except sqlite3.Error:
        conexao.rollback()
        return "Não foi possível iniciar a conexão. Tente novamente.", 500

    finally:
        conexao.close()

    return redirect(url_for("conversa"))


# ==========================================
# 4. PÁGINA DO ENCONTRO DE ESCUTA
# ==========================================

@app.route("/conversa")
def conversa():

    identificador = session.get("identificador")

    if not identificador:
        return redirect(url_for("perfil"))

    agora = time.time()
    conexao = conectar()

    try:

        resultado = buscar_conversa_ativa(conexao, identificador)

        mensagens = []

        if resultado:

            conversa_id = resultado["id"]

            # Sinal de vida da conversa
            conexao.execute(
                "UPDATE conversas SET visto_em = ? WHERE id = ?",
                (agora, conversa_id))
            conexao.commit()

            session["status_conversa"] = "conectado"

            mensagens = conexao.execute("""
                SELECT remetente_id, conteudo
                FROM mensagens
                WHERE conversa_id = ?
                ORDER BY id ASC
            """, (conversa_id,)).fetchall()

        else:

            # Sinal de vida na fila. Se ninguém foi atualizado,
            # a pessoa não está mais na fila.
            atualizadas = conexao.execute("""
                UPDATE fila_espera
                SET visto_em = ?
                WHERE participante_id = ?
            """, (agora, identificador)).rowcount
            conexao.commit()

            if atualizadas:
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
# 5. ENVIAR MENSAGEM
# ==========================================

@app.route("/enviar", methods=["POST"])
def enviar():

    identificador = session.get("identificador")

    if not identificador:
        return redirect(url_for("perfil"))

    conteudo = request.form.get("mensagem", "").strip()

    # Analisa a mensagem antes de salvar
    resultado = analisar_mensagem(conteudo)

    # Sinal de possível sofrimento: mostra a orientação de apoio
    # (mesmo que a mensagem seja barrada por outro motivo)
    if resultado["alerta_crise"]:
        session["alerta_apoio"] = True

    # Bloqueia mensagens não permitidas
    if not resultado["permitida"]:
        session["erro_mensagem"] = resultado["mensagem"]
        return redirect(url_for("conversa"))

    # O limite também vale no servidor, não só no HTML
    if len(conteudo) > LIMITE_MENSAGEM:
        session["erro_mensagem"] = (
            f"A mensagem é muito longa. "
            f"O máximo é de {LIMITE_MENSAGEM} caracteres."
        )
        return redirect(url_for("conversa"))

    conexao = conectar()

    try:

        # A conversa é sempre procurada no banco, pelo identificador.
        # Assim só quem participa de uma conversa ativa consegue enviar.
        conversa_ativa = buscar_conversa_ativa(conexao, identificador)

        if not conversa_ativa:
            session["erro_mensagem"] = (
                "Não foi possível enviar. "
                "Esta conversa não está mais disponível."
            )
            return redirect(url_for("conversa"))

        conversa_id = conversa_ativa["id"]

        conexao.execute("""
            INSERT INTO mensagens
            (conversa_id, remetente_id, conteudo)
            VALUES (?, ?, ?)
        """, (conversa_id, identificador, conteudo))

        conexao.execute(
            "UPDATE conversas SET visto_em = ? WHERE id = ?",
            (time.time(), conversa_id))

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
# 6. ATUALIZAÇÃO AUTOMÁTICA (usada pelo script.js)
# ==========================================

@app.route("/mensagens")
def listar_mensagens():

    identificador = session.get("identificador")

    if not identificador:
        return jsonify(ativa=False, mensagens=[])

    conexao = conectar()

    try:
        conversa_ativa = buscar_conversa_ativa(conexao, identificador)

        if not conversa_ativa:
            return jsonify(ativa=False, mensagens=[])

        conversa_id = conversa_ativa["id"]

        # Sinal de vida da conversa
        conexao.execute(
            "UPDATE conversas SET visto_em = ? WHERE id = ?",
            (time.time(), conversa_id))
        conexao.commit()

        linhas = conexao.execute("""
            SELECT remetente_id, conteudo
            FROM mensagens
            WHERE conversa_id = ?
            ORDER BY id
        """, (conversa_id,)).fetchall()
    finally:
        conexao.close()

    return jsonify(
        ativa=True,
        mensagens=[
            {
                "propria": m["remetente_id"] == identificador,
                "conteudo": m["conteudo"],
            }
            for m in linhas
        ],
    )


# ==========================================
# 7. ENCERRAR CONVERSA
# ==========================================

@app.route("/encerrar", methods=["POST"])
def encerrar():

    # Apaga mensagens, conversa e fila deste participante.
    # Como a conversa some, a outra pessoa também perde o histórico.
    descartar_participante(session.get("identificador"))

    session.clear()
    return redirect(url_for("inicio"))


# ==========================================
# 8. EXECUÇÃO DO SERVIDOR
# ==========================================

if __name__ == "__main__":
    criar_tabelas()

    # Para ativar o modo debug só no desenvolvimento:
    #   Windows (PowerShell):  $env:FLASK_DEBUG="1"; python app.py
    #   Linux/macOS:           FLASK_DEBUG=1 python app.py
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")