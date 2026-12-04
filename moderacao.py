
import re
import unicodedata


# ==========================================
# 1. NORMALIZAÇÃO DO TEXTO
# ==========================================

def normalizar_texto(texto):
    texto = texto.lower().strip()

    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(
        caractere for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )

    return texto


# ==========================================
# 2. FILTRO DE LINGUAGEM OFENSIVA
# ==========================================

TERMOS_OFENSIVOS = [
    "idiota",
    "imbecil",
    "retardado",
    "burro",
    "desgracado",
    "inutil",
    "otario"
]


def verificar_ofensa(texto):
    texto_normalizado = normalizar_texto(texto)

    palavras = re.findall(r"\b\w+\b", texto_normalizado)

    for palavra in palavras:
        if palavra in TERMOS_OFENSIVOS:
            return True

    return False


# ==========================================
# 3. IDENTIFICAÇÃO DE POSSÍVEL SITUAÇÃO DE CRISE
# ==========================================

TERMOS_DE_ATENCAO = [
    "quero desaparecer",
    "nao aguento mais",
    "nao vejo saida",
    "estou sem esperanca",
    "quero desistir de tudo",
    "penso em acabar com tudo",
    "nao quero mais viver",
    "preciso de ajuda urgente"
]


def verificar_situacao_de_crise(texto):
    texto_normalizado = normalizar_texto(texto)

    for termo in TERMOS_DE_ATENCAO:
        if termo in texto_normalizado:
            return True

    return False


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
    "de saúde. O CVV oferece apoio emocional gratuito "
    "pelo telefone 188 e pelo site www.cvv.org.br. "
    "Se houver perigo imediato, procure um serviço "
    "de emergência."
)
