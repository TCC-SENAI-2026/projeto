import json
import os
import re
import uuid

from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename

from auth.decorators import login_required
from database.connection import db_cursor
from resources.validacoes import validar_cpf_cnpj, validar_email

# Segurança (mesmo padrão do login.py):
#  - @login_required em cada rota: exige sessão válida, conta ativa e perfil conhecido,
#    lidos do banco a cada requisição (auth/decorators.py).
#  - Todo POST/PUT/PATCH/DELETE exige o cabeçalho X-CSRF-Token (auth/csrf.py, global).

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
EXTENSOES_LOGO = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}

clientes_bp = Blueprint('clientes', __name__)

# O endereço do formulário é gravado em uma coluna e separado de volta na leitura.
PADRAO_ENDERECO = re.compile(
    r'^(?P<rua>.+?), (?P<numero>[^,]+?) - (?P<municipio>.+?)/(?P<estado>[A-Z]{2})'
    r'(?: - CEP (?P<cep>[\d-]+))?$'
)
CAMPOS_ENDERECO = ('rua', 'numero', 'municipio', 'estado', 'cep')
PADRAO_CEP = re.compile(r'[0-9]{5}-?[0-9]{3}')
PADRAO_NUMERO = re.compile(r'(?:[0-9]{1,7}[a-z]?|s/n)', re.IGNORECASE)
UFS = frozenset('AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split())


def texto(nome):
    """Campo de formulário sem espaços nas pontas; vazio vira None."""
    valor = (request.form.get(nome) or '').strip()
    return valor or None


def montar_endereco(rua, numero, municipio, estado, cep):
    partes = [rua or '', numero or '', municipio or '', (estado or '').upper(), cep or '']
    return json.dumps(partes, ensure_ascii=False, separators=(',', ':')) if any(partes) else None


def separar_endereco(endereco):
    """Lê o endereço estruturado e os formatos de cadastros anteriores."""
    campos = dict.fromkeys(CAMPOS_ENDERECO, '')
    if not endereco:
        return campos
    endereco = endereco.strip()
    if endereco.startswith('['):
        try:
            partes = json.loads(endereco)
        except ValueError:
            partes = None
        if isinstance(partes, list) and len(partes) == len(campos) and all(isinstance(parte, str) for parte in partes):
            return dict(zip(CAMPOS_ENDERECO, partes))

    achado = PADRAO_ENDERECO.match(endereco)
    if achado:
        return {chave: valor or '' for chave, valor in achado.groupdict().items()}

    # Cadastros antigos também podem ter campos separados apenas por vírgulas.
    partes = [parte.strip() for parte in endereco.split(',') if parte.strip()]
    if partes and PADRAO_NUMERO.fullmatch(partes[-1]) and len(partes) > 1:
        campos['numero'] = partes.pop()
    if partes and PADRAO_CEP.fullmatch(partes[-1]):
        cep = partes.pop().replace('-', '')
        campos['cep'] = f'{cep[:5]}-{cep[5:]}'
    if partes and partes[-1].upper() in UFS:
        campos['estado'] = partes.pop().upper()
        if len(partes) > 1 and not PADRAO_NUMERO.fullmatch(partes[-1]):
            campos['municipio'] = partes.pop()
    if not campos['numero'] and len(partes) > 1 and PADRAO_NUMERO.fullmatch(partes[-1]):
        campos['numero'] = partes.pop()
    campos['rua'] = ', '.join(partes)
    return campos


def linha_para_front(cliente):
    """O front lê cada cliente como lista, nesta ordem (Clientes.jsx / FormCliente.jsx):
    0 nome, 1 responsável, 2 cpf/cnpj, 3 telefone, 4 e-mail, 5 cep, 6 rua, 7 número,
    8 município, 9 estado, 10 observações, 11 logo, 12 ativo, 13 id."""
    ender = separar_endereco(cliente['endereco'])
    valor_ativo = cliente['ativo']
    ativo = (
        valor_ativo is True
        or valor_ativo == 1
        or str(valor_ativo).strip().lower() in {'1', 'true', 'ativo', 'sim'}
    )
    return [
        cliente['nome'], cliente['responsavel'] or '', cliente['cpf_cnpj'] or '',
        cliente['telefone'] or '', cliente['email'] or '',
        ender['cep'], ender['rua'], ender['numero'], ender['municipio'], ender['estado'],
        '', cliente['logo_url'] or '', ativo, cliente['id'],
    ]


def ler_formulario():
    return {
        'nome':     (request.form.get('nome_empresa') or '').strip(),
        'responsavel': texto('responsavel'),
        'cpf_cnpj': texto('cpf_cnpj'),
        'telefone': texto('telefone'),
        'email':    (texto('email') or '').lower() or None,
        'endereco': montar_endereco(texto('rua'), texto('numero'), texto('municipio'),
                                    texto('estado'), texto('cep')),
        'ativo':    1,
    }


def validar_dados(dados):
    if not dados['nome']:
        return 'Informe o nome da empresa.'
    limites = (('nome', 150, 'O nome'), ('responsavel', 150, 'O responsável'),
               ('cpf_cnpj', 18, 'O CPF/CNPJ'), ('email', 254, 'O e-mail'),
               ('telefone', 20, 'O telefone'), ('endereco', 255, 'O endereço'))
    for campo, maximo, rotulo in limites:
        if dados[campo] and len(dados[campo]) > maximo:
            return f'{rotulo} pode ter no máximo {maximo} caracteres.'
    # CPF/CNPJ e e-mail são opcionais no cliente, mas, se preenchidos,
    # precisam ser válidos (regras em resources/validacoes.py).
    if dados['cpf_cnpj'] and not validar_cpf_cnpj(dados['cpf_cnpj']):
        return 'CPF/CNPJ inválido. Confira os números digitados.'
    if dados['email'] and not validar_email(dados['email']):
        return 'E-mail inválido. Use o formato nome@empresa.com.'
    return None


def salvar_logo():
    """Salva o arquivo enviado e devolve o nome gravado, None se não houve arquivo.
    Levanta ValueError com a mensagem para o usuário se o arquivo for inválido."""
    arquivo = request.files.get('foto_logo')
    if not arquivo or not arquivo.filename:
        return None
    nome_seguro = secure_filename(arquivo.filename)
    extensao = os.path.splitext(nome_seguro)[1].lower()
    if extensao not in EXTENSOES_LOGO:
        raise ValueError('Envie a logo em PNG, JPG, GIF ou WEBP.')
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    nome_final = f'{uuid.uuid4().hex[:8]}_{nome_seguro}'
    arquivo.save(os.path.join(UPLOAD_FOLDER, nome_final))
    return nome_final


@clientes_bp.route('/cadastrar-cliente', methods=['GET', 'POST'])
@login_required
def cadastrar_cliente():
    if request.method != 'POST':
        return jsonify({'status': 'ok'})

    dados = ler_formulario()
    erro = validar_dados(dados)
    if erro:
        return jsonify({'status': 'erro', 'msg': erro}), 400

    try:
        logo = salvar_logo()
    except ValueError as erro_arquivo:
        return jsonify({'status': 'erro', 'msg': str(erro_arquivo)}), 400

    with db_cursor(commit=True) as cursor:
        # Aproveita o cliente ainda oculto, preservando seus pedidos anteriores.
        if dados['email']:
            cursor.execute(
                'SELECT id FROM clientes WHERE LOWER(TRIM(email)) = %s '
                'AND cadastro_manual = 0 AND ativo = 1 ORDER BY id LIMIT 1 FOR UPDATE',
                (dados['email'],)
            )
            existente = cursor.fetchone()
            if existente:
                cursor.execute('''
                    UPDATE clientes SET nome=%s, responsavel=%s, cpf_cnpj=%s, email=%s, telefone=%s, endereco=%s,
                        logo_url=COALESCE(%s, logo_url), cadastro_manual=1 WHERE id=%s
                ''', (dados['nome'], dados['responsavel'], dados['cpf_cnpj'],
                      dados['email'], dados['telefone'], dados['endereco'],
                      logo, existente['id']))
                return jsonify({'status': 'ok'})
        cursor.execute("""
            INSERT INTO clientes (nome, responsavel, cpf_cnpj, email, telefone, endereco, logo_url, ativo)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
        """, (dados['nome'], dados['responsavel'], dados['cpf_cnpj'],
              dados['email'], dados['telefone'], dados['endereco'], logo, dados['ativo']))

    return jsonify({'status': 'ok'})


@clientes_bp.route('/listar-clientes', methods=['GET'])
@login_required
def listar_clientes():
    with db_cursor() as cursor:
        cursor.execute("""
            SELECT id, nome, responsavel, cpf_cnpj, email, telefone, endereco, logo_url, ativo
            FROM clientes c
            WHERE c.cadastro_manual = 1 OR (
                NULLIF(TRIM(c.email), '') IS NOT NULL AND
                (SELECT COUNT(*) FROM pedidos p
                 JOIN clientes origem ON origem.id = p.cliente_id
                 WHERE p.status = 'concluido'
                   AND LOWER(TRIM(origem.email)) = LOWER(TRIM(c.email))) >= 5
            )
            ORDER BY nome;
        """)
        clientes = cursor.fetchall()
    return jsonify([linha_para_front(cliente) for cliente in clientes])


@clientes_bp.route('/editar-cliente/<int:id_cliente>', methods=['GET', 'POST'])
@login_required
def editar_cliente(id_cliente):
    if request.method == 'POST':
        dados = ler_formulario()
        erro = validar_dados(dados)
        if erro:
            return jsonify({'status': 'erro', 'msg': erro}), 400

        with db_cursor() as cursor:
            cursor.execute('SELECT ativo FROM clientes WHERE id = %s', (id_cliente,))
            atual = cursor.fetchone()
        if not atual:
            return jsonify(success=False, msg='Cliente inexistente.'), 404
        status_enviado = request.form.get('status')
        if status_enviado is not None and status_enviado != ('ativo' if atual['ativo'] else 'inativo'):
            return jsonify(success=False, msg='Mudanças de status exigem solicitação e aprovação administrativa.'), 403

        try:
            logo = salvar_logo()
        except ValueError as erro_arquivo:
            return jsonify({'status': 'erro', 'msg': str(erro_arquivo)}), 400

        # Sem arquivo novo, mantém a logo que já está no banco (o front manda 'foto_atual',
        # mas o valor do banco é a fonte confiável).
        with db_cursor(commit=True) as cursor:
            cursor.execute("""
                UPDATE clientes
                SET nome = %s, responsavel = %s, cpf_cnpj = %s, email = %s, telefone = %s, endereco = %s,
                    logo_url = COALESCE(%s, logo_url)
                WHERE id = %s;
            """, (dados['nome'], dados['responsavel'], dados['cpf_cnpj'],
                  dados['email'], dados['telefone'], dados['endereco'],
                  logo, id_cliente))

        return jsonify({'status': 'ok'})

    with db_cursor() as cursor:
        cursor.execute("""
            SELECT id, nome, responsavel, cpf_cnpj, email, telefone, endereco, logo_url, ativo
            FROM clientes WHERE id = %s;
        """, (id_cliente,))
        cliente = cursor.fetchone()

    if not cliente:
        return jsonify({'status': 'erro', 'msg': 'Cliente não encontrado.'}), 404

    return jsonify(linha_para_front(cliente))


@clientes_bp.route('/excluir-cliente/<int:id_cliente>', methods=['POST'])
@login_required
def excluir_cliente(id_cliente):
    from solicitacoes import solicitar_inativacao
    return solicitar_inativacao('cliente', id_cliente, request.get_json(silent=True))
