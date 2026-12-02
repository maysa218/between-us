from database import criar_tabelas
from flask import Flask, render_template, request, session
import uuid

# Inicialização da aplicação
app = Flask(__name__)

# Chave para funcionamento das sessões
app.secret_key = "entre-nos-chave-desenvolvimento"


# Página inicial
@app.route("/")
def inicio():
    return render_template("index.html")


# Página de escolha de perfil
@app.route("/perfil")
def perfil():
    return render_template("perfil.html")


# Iniciar participação
@app.route("/iniciar", methods=["POST"])
def iniciar():

    # Recebe o perfil escolhido
    perfil_escolhido = request.form.get("perfil")

    # Verifica se a opção é válida
    if perfil_escolhido not in ["estudante", "ouvinte"]:
        return "Perfil inválido!", 400

    # Cria um identificador único
    identificador = str(uuid.uuid4())

    # Guarda as informações na sessão temporária
    session.clear()
    session["identificador"] = identificador
    session["perfil"] = perfil_escolhido

    # Exibe uma confirmação temporária
    return f"""
        <h1>Participação iniciada!</h1>
        <p>Perfil escolhido: {perfil_escolhido}</p>
        <p>Seu identificador temporário é:</p>
        <strong>{identificador}</strong>
    """


# Execução do servidor

if __name__ == "__main__":
    criar_tabelas()
    app.run(debug=True)