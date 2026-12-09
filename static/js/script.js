// Sala de conversa: atualização automática das mensagens,
// botão Enviar que só ativa com texto e sugestões de frases clicáveis.

const lista = document.getElementById("lista-mensagens");
const campo = document.getElementById("campo-mensagem");
const botaoEnviar = document.getElementById("botao-enviar");

// Como a outra pessoa aparece na conversa: "Ouvinte" ou "Estudante"
const papelDoOutro = lista ? (lista.dataset.papelOutro || "Participante") : "Participante";

let totalAtual = -1;


// ==========================================
// 1. MENSAGENS
// ==========================================

function criarMensagem(mensagem) {
    const item = document.createElement("div");
    item.className = "balao " +
        (mensagem.propria ? "balao-proprio" : "balao-outro");

    const autor = document.createElement("span");
    autor.className = "balao-autor";
    autor.textContent = mensagem.propria ? "Você" : papelDoOutro;

    const texto = document.createElement("p");
    texto.textContent = mensagem.conteudo; // textContent evita injeção de HTML

    item.append(autor, texto);
    return item;
}

function rolarParaOFim() {
    if (lista) lista.scrollTop = lista.scrollHeight;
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
            rolarParaOFim();
            totalAtual = dados.mensagens.length;
        }
    } catch (erro) {
        console.log("Falha ao atualizar o chat:", erro);
    }

    setTimeout(atualizarChat, 2000);
}


// ==========================================
// 2. BOTÃO ENVIAR (só ativa com texto)
// ==========================================

function atualizarBotaoEnviar() {
    if (!campo || !botaoEnviar) return;
    botaoEnviar.disabled = campo.value.trim() === "";
}

if (campo && botaoEnviar) {
    campo.addEventListener("input", atualizarBotaoEnviar);
    atualizarBotaoEnviar();
    campo.focus();
}


// ==========================================
// 3. SUGESTÕES DE FRASES (clicar preenche o campo)
// ==========================================

document.querySelectorAll(".sugestao-frase[data-frase]").forEach((sugestao) => {
    function usarFrase() {
        if (!campo) return;
        campo.value = sugestao.dataset.frase;
        atualizarBotaoEnviar();
        campo.focus();
    }

    sugestao.addEventListener("click", usarFrase);

    sugestao.addEventListener("keydown", (evento) => {
        if (evento.key === "Enter" || evento.key === " ") {
            evento.preventDefault();
            usarFrase();
        }
    });
});


// ==========================================
// 4. INÍCIO
// ==========================================

if (lista) {
    rolarParaOFim();
    atualizarChat();
}
