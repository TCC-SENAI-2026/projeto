"""Usuários de teste do ambiente local.

Dois comandos convivem neste arquivo:

1. `criar_administrador_inicial()` — mantém o comando antigo, que provisiona o
   administrador inicial de forma interativa (ver bootstrap_user.py).

2. `criar_usuario_e2e()` — cria (ou deixa pronto) o colaborador usado pelo
   teste end-to-end em `tests/e2e/`. Não é interativo, para que o teste
   automatizado possa rodá-lo sozinho.

   Uso, a partir da raiz do projeto:
       backend/.venv/bin/python backend/scripts/criar_usuarios_teste.py --e2e

ATENÇÃO: conta exclusiva de desenvolvimento/teste. Nunca rode em produção.
A senha padrão abaixo é pública de propósito (está no repositório); para usar
outra, defina a variável de ambiente E2E_SENHA antes de rodar o script e o teste.
"""

import os
import sys
from pathlib import Path

# Permite executar `python backend/scripts/criar_usuarios_teste.py` da raiz do projeto.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    from .bootstrap_user import main
except ImportError:
    from bootstrap_user import main


# Dados fixos do usuário de teste. O RE e o e-mail juntos identificam a conta:
# o script só mexe numa conta que tenha EXATAMENTE este RE e este e-mail.
E2E_RE = os.environ.get('E2E_RE', '9999')
E2E_NOME = 'Usuário Teste E2E'
E2E_EMAIL = 'teste.e2e@ethreads.local'
E2E_SENHA_PADRAO = 'TesteE2E@2026'

# Estoque próprio do teste, para o pedido automático não consumir o estoque real.
# Um pedido exige um produto do estoque E um tecido com cor (ver Selecionarprodutos.jsx).
E2E_PRODUTO = 'Camiseta Teste E2E'
E2E_TECIDO = 'Tecido Teste E2E'
E2E_COR = 'Branco E2E'
E2E_SALDO = 100  # reposto a cada execução, já que cada pedido de teste dá baixa


def criar_administrador_inicial():
    return main('administrador')


def criar_usuario_e2e():
    """Cria o colaborador de teste ativo e com senha definida. Pode ser rodado várias vezes.

    - Se a conta não existe: cria com nível 'colaborador', ativa e já ativada
      (pula o e-mail de ativação, que não faz sentido num teste automatizado).
    - Se a conta de teste já existe: redefine a senha e reativa, garantindo
      que o teste sempre consiga entrar.
    - Se o RE estiver em uso por OUTRA pessoa (e-mail diferente): não altera nada.
    """
    from flask import Flask
    from mysql.connector import Error as MySQLError
    from werkzeug.security import generate_password_hash

    from config import load_config
    from database.connection import db_cursor, init_db

    senha = os.environ.get('E2E_SENHA', E2E_SENHA_PADRAO)
    if not 8 <= len(senha) <= 1024:
        print('E2E_SENHA deve ter entre 8 e 1024 caracteres.', file=sys.stderr)
        return 1

    app = Flask(__name__)
    app.config.update(load_config())
    init_db(app)
    try:
        with app.app_context(), db_cursor(commit=True) as cursor:
            cursor.execute('SELECT id, email FROM colaboradores WHERE re = %s FOR UPDATE', (E2E_RE,))
            existente = cursor.fetchone()
            senha_hash = generate_password_hash(senha)

            if existente is None:
                cursor.execute(
                    '''INSERT INTO colaboradores
                       (re, nome, email, nivel_acesso, senha_hash, ativo, conta_ativada)
                       VALUES (%s, %s, %s, 'colaborador', %s, 1, 1)''',
                    (E2E_RE, E2E_NOME, E2E_EMAIL, senha_hash),
                )
                print(f'Usuário de teste criado. RE: {E2E_RE}')
            elif existente['email'] == E2E_EMAIL:
                cursor.execute(
                    'UPDATE colaboradores SET senha_hash = %s, ativo = 1, conta_ativada = 1 WHERE id = %s',
                    (senha_hash, existente['id']),
                )
                print(f'Usuário de teste já existia; senha redefinida e conta reativada. RE: {E2E_RE}')
            else:
                print(f'O RE {E2E_RE} pertence a outra conta; nada foi alterado. '
                      'Defina outro RE em E2E_RE.', file=sys.stderr)
                return 1

            preparar_estoque_e2e(cursor)
    except MySQLError:
        print('Falha no banco. Verifique o backend/.env e se o MySQL está rodando.', file=sys.stderr)
        return 1
    return 0


def preparar_estoque_e2e(cursor):
    """Garante o produto e o tecido (com uma cor) usados pelo teste, com saldo cheio.

    Só toca nos itens com os nomes de teste acima; o estoque real não é alterado.
    """
    # Produto: tipo 'produto', sem variações — é o que aparece na etapa "Produtos".
    cursor.execute("SELECT id FROM estoque WHERE nome_item = %s AND tipo_item = 'produto' LIMIT 1",
                   (E2E_PRODUTO,))
    produto = cursor.fetchone()
    if produto is None:
        cursor.execute(
            '''INSERT INTO estoque (tipo_item, tem_variacoes, nome_item, unidade_medida,
                                    quantidade_atual, estoque_minimo, observacoes, ativo)
               VALUES ('produto', 0, %s, 'un', %s, 0, 'Item criado para o teste E2E.', 1)''',
            (E2E_PRODUTO, E2E_SALDO))
    else:
        cursor.execute('UPDATE estoque SET quantidade_atual = %s, ativo = 1 WHERE id = %s',
                       (E2E_SALDO, produto['id']))

    # Tecido: tipo 'material' com variações; o saldo fica na cor (material_cores).
    cursor.execute("SELECT id FROM estoque WHERE nome_item = %s AND tipo_item = 'material' LIMIT 1",
                   (E2E_TECIDO,))
    tecido = cursor.fetchone()
    if tecido is None:
        cursor.execute(
            '''INSERT INTO estoque (tipo_item, tem_variacoes, nome_item, unidade_medida,
                                    quantidade_atual, estoque_minimo, observacoes, ativo)
               VALUES ('material', 1, %s, 'm', %s, 0, 'Item criado para o teste E2E.', 1)''',
            (E2E_TECIDO, E2E_SALDO))
        tecido_id = cursor.lastrowid
    else:
        tecido_id = tecido['id']
        cursor.execute('UPDATE estoque SET quantidade_atual = %s, ativo = 1 WHERE id = %s',
                       (E2E_SALDO, tecido_id))

    cursor.execute('SELECT id FROM material_cores WHERE material_id = %s AND nome_cor = %s LIMIT 1',
                   (tecido_id, E2E_COR))
    cor = cursor.fetchone()
    if cor is None:
        cursor.execute(
            'INSERT INTO material_cores (material_id, nome_cor, quantidade_atual, estoque_minimo) '
            'VALUES (%s, %s, %s, 0)', (tecido_id, E2E_COR, E2E_SALDO))
    else:
        cursor.execute('UPDATE material_cores SET quantidade_atual = %s WHERE id = %s',
                       (E2E_SALDO, cor['id']))
    print(f'Estoque de teste pronto: "{E2E_PRODUTO}" e "{E2E_TECIDO} / {E2E_COR}" com {E2E_SALDO} unidades.')


if __name__ == '__main__':
    if '--e2e' in sys.argv:
        raise SystemExit(criar_usuario_e2e())
    raise SystemExit(criar_administrador_inicial())
