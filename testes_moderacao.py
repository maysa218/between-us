"""Testes rápidos da moderação. Rode com:  python testes_moderacao.py

Para cada frase: (texto, deve_bloquear_ofensa, deve_alertar_crise).
Acrescentem aqui os casos novos que encontrarem na fase de testes.
"""

from moderacao import analisar_mensagem

CASOS = [
    # --- Ofensas dirigidas a alguém: devem ser bloqueadas ---
    ("você é um idiota", True, False),
    ("Você é uma burra", True, False),
    ("vcs são uns idiotas", True, False),
    ("seu idi0ta", True, False),
    ("idiotaaaaa", True, False),
    ("i d i o t a", True, False),
    ("não sou besta, mas você é idiota", True, False),
    ("que merda de conversa", True, False),

    # --- Desabafos sobre si mesmo: NÃO devem ser bloqueados ---
    ("me sinto um inútil", False, False),
    ("às vezes eu me acho burro", False, False),
    ("sou um idiota por ter reprovado", False, False),

    # --- Mensagens normais ---
    ("oi, tudo bem?", False, False),
    ("tô estressada com a prova de amanhã", False, False),
    ("meu computador quebrou", False, False),  # 'puta' dentro de 'computador'

    # --- Sinais de risco: devem disparar o alerta do CVV ---
    ("quero morrer", False, True),
    ("quero    morrer", False, True),
    ("queria morrer", False, True),
    ("estou pensando em me suicidar", False, True),
    ("penso em tirar a minha vida", False, True),
    ("quero tirar minha própria vida", False, True),
    ("não aguento mais", False, True),
    ("quero sumir", False, True),
    ("pensando em me matar", False, True),
    ("acho que todo mundo ficaria melhor sem mim", False, True),
    ("às vezes me corto", False, True),
    ("tenho vontade de me cortar", False, True),

    # --- Ofensa e risco juntos: bloqueia a mensagem, mas alerta ---
    ("você é um idiota, eu quero morrer", True, True),
]


def main():
    falhas = 0

    for texto, bloqueia, alerta in CASOS:
        r = analisar_mensagem(texto)
        ok = (not r["permitida"]) == bloqueia and r["alerta_crise"] == alerta

        if not ok:
            falhas += 1
            print(f"FALHOU: {texto!r}")
            print(f"   esperado: bloqueia={bloqueia}, alerta={alerta}")
            print(f"   obtido:   bloqueia={not r['permitida']}, "
                  f"alerta={r['alerta_crise']}")

    print(f"\n{len(CASOS) - falhas}/{len(CASOS)} casos corretos")


if __name__ == "__main__":
    main()