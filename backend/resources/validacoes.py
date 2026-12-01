"""Validações de formato reaproveitadas pelos módulos do backend.

Nenhuma delas depende de API externa: tudo é conferido aqui mesmo, no Python.

- CPF/CNPJ: confere os dígitos verificadores pela regra oficial da Receita
  Federal. Isso garante que o número é matematicamente válido, mas NÃO consulta
  se o documento realmente existe (isso exigiria uma API paga da Receita).
- E-mail: confere o formato "usuario@dominio.extensao" e o limite de 254
  caracteres do banco. Não verifica se a caixa de e-mail existe.
- Datas: aceitam somente o formato AAAA-MM-DD, que é o que o <input type="date">
  do navegador envia. Datas impossíveis (ex.: 31/02) são recusadas.

O frontend tem as mesmas regras em src/utils/validacoes.js, para avisar o
usuário antes do envio. O backend repete a validação porque nunca deve confiar
apenas no navegador: qualquer pessoa pode chamar a API diretamente.
"""

import re
from datetime import date, datetime

# Mesmo padrão já usado em perfil.py: algo antes do @, domínio e extensão,
# sem espaços. É simples de propósito — regex "perfeita" de e-mail não existe.
PADRAO_EMAIL = re.compile(r'[^\s@]+@[^\s@]+\.[^\s@]+')
TAMANHO_MAXIMO_EMAIL = 254


def somente_digitos(valor):
    """Remove pontos, traços, barras e espaços: '123.456.789-09' -> '12345678909'."""
    return re.sub(r'\D', '', str(valor or ''))


def _todos_iguais(digitos):
    """'11111111111' passa na conta dos dígitos, mas não é um documento válido."""
    return len(set(digitos)) == 1


def validar_cpf(valor):
    """Retorna True se o CPF (com ou sem máscara) tiver dígitos verificadores corretos.

    Regra: cada dígito verificador é calculado multiplicando os dígitos
    anteriores por pesos decrescentes, somando e tirando o resto da divisão por 11.
    """
    cpf = somente_digitos(valor)
    if len(cpf) != 11 or _todos_iguais(cpf):
        return False
    for posicao in (9, 10):  # posição do 1º e do 2º dígito verificador
        soma = sum(int(cpf[i]) * (posicao + 1 - i) for i in range(posicao))
        digito = (soma * 10) % 11 % 10
        if digito != int(cpf[posicao]):
            return False
    return True


def validar_cnpj(valor):
    """Retorna True se o CNPJ (com ou sem máscara) tiver dígitos verificadores corretos.

    Mesma ideia do CPF, mas com os pesos oficiais do CNPJ (5,4,3,2,9,8,7,6,5,4,3,2).
    """
    cnpj = somente_digitos(valor)
    if len(cnpj) != 14 or _todos_iguais(cnpj):
        return False
    pesos = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    for posicao in (12, 13):
        pesos_usados = pesos[13 - posicao:]  # 1º dígito usa 12 pesos; 2º usa 13
        soma = sum(int(cnpj[i]) * pesos_usados[i] for i in range(posicao))
        resto = soma % 11
        digito = 0 if resto < 2 else 11 - resto
        if digito != int(cnpj[posicao]):
            return False
    return True


def validar_cpf_cnpj(valor):
    """Clientes podem ser pessoa física (11 dígitos) ou empresa (14 dígitos)."""
    quantidade = len(somente_digitos(valor))
    if quantidade == 11:
        return validar_cpf(valor)
    if quantidade == 14:
        return validar_cnpj(valor)
    return False


def validar_email(valor):
    """Retorna True se o texto tiver formato de e-mail e couber na coluna do banco."""
    if not isinstance(valor, str):
        return False
    valor = valor.strip()
    return 0 < len(valor) <= TAMANHO_MAXIMO_EMAIL and PADRAO_EMAIL.fullmatch(valor) is not None


def converter_data(valor):
    """Converte 'AAAA-MM-DD' em date. Levanta ValueError se o texto ou a data forem inválidos.

    Exemplo: converter_data('2026-02-31') -> ValueError, pois fevereiro não tem dia 31.
    """
    if isinstance(valor, date):
        return valor
    if not isinstance(valor, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', valor.strip()):
        raise ValueError('Data em formato inválido. Use AAAA-MM-DD.')
    return datetime.strptime(valor.strip(), '%Y-%m-%d').date()


def data_valida(valor):
    """Versão booleana de converter_data, para quando só importa saber se é válida."""
    try:
        converter_data(valor)
        return True
    except ValueError:
        return False
