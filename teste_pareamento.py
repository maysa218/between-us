
import os
import tempfile
import database

# Cria um banco temporário para o teste
arquivo = tempfile.NamedTemporaryFile(
    suffix=".db",
    delete=False
)

caminho = arquivo.name
arquivo.close()

# Direciona o teste para o banco temporário
database.BANCO = caminho

from app import app

try:
    database.criar_tabelas()

    app.config["TESTING"] = True

    # Simula dois navegadores diferentes
    estudante = app.test_client()
    ouvinte = app.test_client()

    # Primeiro entra o estudante
    estudante.post(
        "/iniciar",
        data={"perfil": "estudante"}
    )

    # Depois entra o ouvinte
    ouvinte.post(
        "/iniciar",
        data={"perfil": "ouvinte"}
    )

    # Verifica o acesso à conversa
    resposta_estudante = estudante.get("/conversa")
    resposta_ouvinte = ouvinte.get("/conversa")

    # Consulta as conversas criadas
    conexao = database.conectar()

    conversas = conexao.execute(
        "SELECT * FROM conversas WHERE ativa = 1"
    ).fetchall()

    conexao.close()

    print("\n===== RESULTADO DO TESTE =====")
    print(
        "Estudante acessou o chat:",
        resposta_estudante.status_code == 200
    )
    print(
        "Ouvinte acessou o chat:",
        resposta_ouvinte.status_code == 200
    )
    print("Conversas criadas:", len(conversas))

finally:
    # Apaga o banco temporário
    if os.path.exists(caminho):
        os.remove(caminho)
