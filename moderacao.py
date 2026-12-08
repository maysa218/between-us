import re
import unicodedata


# ==========================================
# 1. NORMALIZAÇÃO DO TEXTO
# ==========================================

def normalizar_texto(texto):
    """Minúsculas, sem acentos e com espaços simples."""
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(
        caractere for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )
    return re.sub(r"\s+", " ", texto).strip()


# Trocas comuns para driblar filtros: idi0ta, 1d1ota, m3rda, p0rra...
TROCAS_LEET = str.maketrans("013457@$", "oieastas")


def preparar_para_ofensa(texto):
    """Normaliza e desfaz disfarces simples antes de procurar ofensas."""
    t = normalizar_texto(texto).translate(TROCAS_LEET)

    # "i d i o t a" ou "i.d.i.o.t.a" -> "idiota"
    t = re.sub(
        r"\b(?:[a-z][\s.\-_*]){2,}[a-z]\b",
        lambda m: re.sub(r"[\s.\-_*]", "", m.group()),
        t
    )

    # "idiotaaaa" -> "idiota" (3 ou mais letras iguais seguidas)
    t = re.sub(r"(.)\1{2,}", r"\1", t)

    return t


# ==========================================
# 2. FILTRO DE LINGUAGEM OFENSIVA
# ==========================================
# Listas feitas para a equipe AMPLIAR. Os termos ficam sem acento,
# porque o texto é normalizado antes da comparação. O "s?" final
# cobre o plural e [oa] cobre masculino e feminino.

PADRAO_INSULTOS = re.compile(
    r"\b("
    r"idiota|imbecil|retardad[oa]|burr[oa]|desgracad[oa]|otari[oa]|"
    r"inutil|inuteis|vagabund[oa]|babaca|escroto|nojent[oa]|"
    r"arrombad[oa]|merda|porra|caralho|puta|fdp"
    r")s?\b"
)

# Discurso de ódio: sempre bloqueado, mesmo que a pessoa fale de si.
PADRAO_ODIO = re.compile(
    r"\b(viado|sapatao|traveco|mongoloide|crioulo)s?\b"
)

# Quem diz "me sinto inútil" está desabafando, não ofendendo ninguém.
AUTO_REFERENCIA = re.compile(
    r"\b(me sinto|me sentindo|me senti|me sentia|me acho|me considero|"
    r"eu sou|sou)\b"
)

# Onde uma frase "muda de assunto": o que vem antes disso não vale
# como contexto para o termo seguinte.
SEPARADOR_DE_CLAUSULA = re.compile(
    r"[.,;:!?]|\b(mas|porem|voce|vc|tu|ele|ela)\b"
)


def _insulto_dirigido_a_outro(t):
    for achado in PADRAO_INSULTOS.finditer(t):
        antes = t[max(0, achado.start() - 40):achado.start()]
        trecho = SEPARADOR_DE_CLAUSULA.split(antes)[-1]

        if AUTO_REFERENCIA.search(trecho):
            continue  # a pessoa fala de si mesma

        return True

    return False


def verificar_ofensa(texto):
    t = preparar_para_ofensa(texto)

    if PADRAO_ODIO.search(t):
        return True

    return _insulto_dirigido_a_outro(t)


# ==========================================
# 3. IDENTIFICAÇÃO DE POSSÍVEL SITUAÇÃO DE CRISE
# ==========================================
# Errar para o lado do alerta é melhor do que deixar de alertar.
# Expressões como "vou me matar de estudar" podem disparar o aviso,
# e isso é aceitável aqui.

PADROES_CRISE = [re.compile(p) for p in [
    r"\bsuicid",                                    # suicídio, suicidar, suicida
    r"\b(quero|queria|vou|penso em|pensando em|vontade de|preciso) me matar\b",
    r"\b(quero|queria|vontade de|penso em|pensando em) morrer\b",
    r"\b(quero|queria|penso em|pensando em) (sumir|desaparecer)\b",
    r"\bnao aguento mais\b",
    r"\bnao quero mais (viver|estar aqui|existir)\b",
    r"\bnao vejo (mais )?saida\b",
    r"\bnao vejo (mais )?sentido (em viver|na vida|em nada)\b",
    r"\b(tirar|acabar com) (a )?(minha )?(propria )?vida\b",
    r"\bacabar com tudo\b",
    r"\bdesistir de tudo\b",
    r"\bsem esperanca\b",
    r"\bajuda urgente\b",
    r"\b(me cortar|me corto|me machucar|me ferir|automutila)",
    r"\bmelhor sem mim\b",
    r"\bninguem sentiria (a )?minha falta\b",
    r"\btomar todos os (remedios|comprimidos)\b",
    r"\boverdose\b",
    r"\bpular (da ponte|do predio|da janela)\b",
]]


def verificar_situacao_de_crise(texto):
    t = normalizar_texto(texto)

    return any(padrao.search(t) for padrao in PADROES_CRISE)


# ==========================================
# 4. ANÁLISE COMPLETA DA MENSAGEM
# ==========================================

def analisar_mensagem(texto):

    if not texto or not texto.strip():
        return {
            "permitida": False,
            "ofensiva": False,
            "alerta_crise": False,
            "mensagem": "A mensagem não pode estar vazia."
        }

    ofensiva = verificar_ofensa(texto)
    alerta_crise = verificar_situacao_de_crise(texto)

    if ofensiva:
        return {
            "permitida": False,
            "ofensiva": True,
            "alerta_crise": alerta_crise,
            "mensagem": (
                "Sua mensagem contém linguagem ofensiva. "
                "Reformule-a com respeito."
            )
        }

    return {
        "permitida": True,
        "ofensiva": False,
        "alerta_crise": alerta_crise,
        "mensagem": (
            "Mensagem identificada com possível conteúdo "
            "de sofrimento emocional. "
            "Ofereça acolhimento e orientação de apoio."
            if alerta_crise else "Mensagem aprovada."
        )
    }


# ==========================================
# 5. ORIENTAÇÃO DE APOIO
# ==========================================

ORIENTACAO_APOIO = (
    "Você não precisa enfrentar esse momento sozinho. "
    "Procure um adulto de confiança ou um profissional "
    "de saúde. O CVV atende gratuitamente, 24 horas por dia, "
    "pelo telefone 188 e por chat em cvv.org.br. "
    "Se houver perigo imediato, ligue para o SAMU (192) "
    "ou procure um serviço de emergência."
)