// Busca mensagens novas a cada 2 segundos, sem recarregar a página.
const lista = document.getElementById("lista-mensagens");
let totalAtual = -1;

function criarMensagem(mensagem) {
    const item = document.createElement("div");
    item.className = "mensagem-item " +
        (mensagem.propria ? "mensagem-propria" : "mensagem-outro");

    const autor = document.createElement("span");
    autor.className = "mensagem-autor";
    autor.textContent = mensagem.propria ? "Você" : "Participante";

    const texto = document.createElement("p");
    texto.textContent = mensagem.conteudo; // textContent evita injeção de HTML

    item.append(autor, texto);
    return item;
}

async function atualizarChat() {
    try {
        const resposta = await fetch("/mensagens", { cache: "no-store" });
        if (!resposta.ok) return;
        const dados = await resposta.json();

        if (!dados.ativa) {
            alert("A conversa foi encerrada e o histórico foi apagado.");
            window.location.href = "/perfil";
            return;
        }

        if (dados.mensagens.length > 0 && dados.mensagens.length !== totalAtual) {
            lista.replaceChildren(...dados.mensagens.map(criarMensagem));
            lista.lastElementChild.scrollIntoView({ block: "nearest" });
            totalAtual = dados.mensagens.length;
        }
    } catch (erro) {
        console.log("Falha ao atualizar o chat:", erro);
    }

    setTimeout(atualizarChat, 2000);
}

if (lista) atualizarChat();