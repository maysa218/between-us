
from flask import Flask, render_template

# Inicialização da aplicação
app = Flask(__name__)


# Página inicial
@app.route("/")
def inicio():
    return render_template("index.html")


# Execução do servidor
if __name__ == "__main__":
    app.run(debug=True)
