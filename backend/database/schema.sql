-- E-Threads | Modelo consolidado atual: 11 tabelas.
-- Serve para os dois casos: cria o banco do zero OU atualiza um banco existente.
-- Em banco existente, tabelas ja criadas sao puladas (CREATE TABLE IF NOT EXISTS)
-- e o bloco de atualizacao no final acrescenta apenas as colunas que faltam.
-- Preserva bancos existentes: nao executa DROP DATABASE, DROP TABLE nem apaga dados.
-- Execute o arquivo inteiro no MySQL Workbench (raio, sem selecionar trecho).
-- Requer MySQL Server >= 8.0.16 (CHECKs).
-- Inclui variacoes de tecidos, imagens, perfil e solicitacoes de clientes.
-- Inclui clientes.cadastro_manual para separar cadastro manual e cliente de pedido.
-- Inativacao/reativacao de clientes e estoque usam ativo e solicitacoes;
-- justificativa e reativar ficam em dados_propostos, sem novas colunas.
-- Ativacao/redefinicao de senha reutilizam tokens.
-- Avisos vistos e seus prazos ficam no navegador, separados por usuario;
-- sair da sessao preserva esse historico. PDF consulta dados existentes.
-- As migracoes separadas (migracao_*.sql) ja estao incluidas aqui; nao e preciso roda-las.
-- Nao cria usuarios/senhas nem produtos de exemplo.
-- Tecido/cor novos usam material_id e material_cor_id; catalogo fica opcional.
-- Se DB_NAME no backend for diferente, ajustar o nome nas duas linhas abaixo.

CREATE DATABASE IF NOT EXISTS ethreads_db
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ethreads_db;
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS colaboradores (
    id                       INT UNSIGNED NOT NULL AUTO_INCREMENT,
    re                       VARCHAR(20) COLLATE utf8mb4_bin NOT NULL,
    nome                     VARCHAR(150) NOT NULL,
    foto_mime                VARCHAR(50) NULL,
    foto_dados               MEDIUMBLOB NULL,
    cpf                      VARCHAR(14) NULL,
    email                    VARCHAR(254) NOT NULL,
    telefone                 VARCHAR(20) NULL,
    endereco                 VARCHAR(255) NULL,
    nivel_acesso             ENUM('administrador', 'colaborador') NOT NULL DEFAULT 'colaborador',
    senha_hash               VARCHAR(255) NULL,
    conta_ativada            BOOLEAN NOT NULL DEFAULT 0,
    ativo                    BOOLEAN NOT NULL DEFAULT 1,
    data_nascimento          DATE NULL,
    data_contrato            DATE NULL,
    salario                  DECIMAL(10,2) NULL,
    preferencia_notificacoes VARCHAR(20) NOT NULL DEFAULT 'email',
    created_at               TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    CONSTRAINT uq_colaboradores_re UNIQUE (re),
    CONSTRAINT uq_colaboradores_cpf UNIQUE (cpf),
    CONSTRAINT uq_colaboradores_email UNIQUE (email),
    KEY idx_colaboradores_nome (nome),
    KEY idx_colaboradores_perfil_ativo (nivel_acesso, ativo)
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- RE e textual e preserva zeros iniciais. Os scripts usam os 4 digitos
-- aprovados; VARCHAR(20) permanece conforme a modelagem de referencia.
-- conta_ativada (ativacao concluida) e independente de ativo (acesso permitido).
CREATE TABLE IF NOT EXISTS tokens (
    id             INT UNSIGNED NOT NULL AUTO_INCREMENT,
    colaborador_id INT UNSIGNED NOT NULL,
    tipo           ENUM('ativacao', 'redefinicao') NOT NULL,
    token_hash     VARCHAR(255) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    expira_em      DATETIME NOT NULL,
    usado_em       DATETIME NULL,
    created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_tokens_colaborador_tipo (colaborador_id, tipo),
    KEY idx_tokens_hash (token_hash),
    KEY idx_tokens_expira_em (expira_em),
    CONSTRAINT fk_tokens_colaborador FOREIGN KEY (colaborador_id)
        REFERENCES colaboradores (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- A secao 2.2 nao aprova colaborador_id em clientes; a relacao "cadastra"
-- ilustrada no diagrama nao acrescenta uma coluna a esta tabela.
-- Cadastro manual usa cadastro_manual=1 (padrao). Criacao por pedido usa 0.
-- A listagem inclui cadastros manuais ou clientes com 5 pedidos concluidos
-- pelo mesmo email (ignorando caixa e espacos nas pontas).
-- Esta regra e aplicada na consulta do backend, sem trigger ou contador no banco.
-- ativo controla inativacao e reativacao, independentemente da origem do cadastro.
CREATE TABLE IF NOT EXISTS clientes (
    id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
    nome       VARCHAR(150) NOT NULL,
    responsavel VARCHAR(150) NULL,
    cpf_cnpj   VARCHAR(18) NULL,
    email      VARCHAR(254) NULL,
    telefone   VARCHAR(20) NULL,
    endereco   VARCHAR(255) NULL,
    logo_url   VARCHAR(2048) NULL,
    ativo      BOOLEAN NOT NULL DEFAULT 1,
    cadastro_manual BOOLEAN NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_clientes_nome (nome),
    KEY idx_clientes_ativo (ativo)
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS catalogo_itens (
    id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
    tipo       ENUM('produto', 'personalizacao', 'tecido', 'cor', 'local') NOT NULL,
    nome       VARCHAR(150) NOT NULL,
    ativo      BOOLEAN NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    CONSTRAINT uq_catalogo_itens_tipo_nome UNIQUE (tipo, nome),
    KEY idx_catalogo_itens_nome (nome),
    KEY idx_catalogo_itens_tipo_ativo (tipo, ativo)
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS pedidos (
    id             INT UNSIGNED NOT NULL AUTO_INCREMENT,
    numero_pedido  INT NULL,
    cliente_id     INT UNSIGNED NOT NULL,
    colaborador_id INT UNSIGNED NOT NULL,
    data_pedido    DATE NOT NULL,
    prazo_entrega  DATE NULL,
    prioridade     ENUM('baixa', 'media', 'alta') NOT NULL,
    obs_geral      TEXT NULL,
    status         ENUM('pendente', 'em_producao', 'concluido', 'cancelado') NOT NULL DEFAULT 'pendente',
    data_conclusao DATETIME NULL,
    excluido_em    DATETIME NULL,
    created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    CONSTRAINT uq_pedidos_numero UNIQUE (numero_pedido),
    KEY idx_pedidos_cliente (cliente_id),
    KEY idx_pedidos_colaborador (colaborador_id),
    KEY idx_pedidos_status_excluido (status, excluido_em),
    KEY idx_pedidos_data_pedido (data_pedido),
    KEY idx_pedidos_data_conclusao (data_conclusao),
    KEY idx_pedidos_created_at (created_at),
    CONSTRAINT fk_pedidos_cliente FOREIGN KEY (cliente_id)
        REFERENCES clientes (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_pedidos_colaborador FOREIGN KEY (colaborador_id)
        REFERENCES colaboradores (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- A aplicacao preenche data_conclusao ao concluir e mantem excluido_em
-- independente do status de negocio. Exclusao aprovada e logica.
CREATE TABLE IF NOT EXISTS estoque (
    id               INT UNSIGNED NOT NULL AUTO_INCREMENT,
    tipo_item        ENUM('produto', 'material') NOT NULL,
    tem_variacoes    BOOLEAN NOT NULL DEFAULT FALSE,
    nome_item        VARCHAR(150) NOT NULL,
    categoria        VARCHAR(100) NULL,
    catalogo_item_id INT UNSIGNED NULL,
    imagem_mime VARCHAR(50) NULL,
    imagem_dados MEDIUMBLOB NULL,
    unidade_medida   VARCHAR(30) NULL,
    fornecedor       VARCHAR(150) NULL,
    quantidade_atual DECIMAL(10,2) NOT NULL DEFAULT 0,
    estoque_minimo   DECIMAL(10,2) NOT NULL DEFAULT 0,
    valor_unitario   DECIMAL(10,2) NULL,
    observacoes      TEXT NULL,
    ativo            BOOLEAN NOT NULL DEFAULT 1,
    created_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_estoque_catalogo_item (catalogo_item_id),
    CONSTRAINT fk_estoque_catalogo_item
    FOREIGN KEY (catalogo_item_id)
    REFERENCES catalogo_itens(id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT chk_estoque_quantidade_nao_negativa CHECK (quantidade_atual >= 0),
    KEY idx_estoque_nome (nome_item),
    KEY idx_estoque_tipo_ativo (tipo_item, ativo),
    KEY idx_estoque_ativo_quantidade (ativo, quantidade_atual)
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS material_cores (
    id               INT UNSIGNED NOT NULL AUTO_INCREMENT,
    material_id      INT UNSIGNED NOT NULL,
    nome_cor         VARCHAR(100) NOT NULL,
    codigo_hex       VARCHAR(7) NULL,
    quantidade_atual DECIMAL(10,2) NOT NULL DEFAULT 0,
    estoque_minimo   DECIMAL(10,2) NOT NULL DEFAULT 0,
    valor_unitario   DECIMAL(10,2) NULL,
    created_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                     ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_material_cores_material (material_id),
    CONSTRAINT fk_material_cores_material FOREIGN KEY (material_id)
        REFERENCES estoque (id) ON DELETE CASCADE ON UPDATE RESTRICT,
    CONSTRAINT chk_material_cores_quantidade CHECK (quantidade_atual >= 0),
    CONSTRAINT chk_material_cores_minimo CHECK (estoque_minimo >= 0),
    CONSTRAINT chk_material_cores_valor CHECK (valor_unitario >= 0)
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS pedido_itens (
    id                INT UNSIGNED NOT NULL AUTO_INCREMENT,
    estoque_id        INT UNSIGNED NULL,
    material_id       INT UNSIGNED NULL,
    material_cor_id   INT UNSIGNED NULL,
    pedido_id         INT UNSIGNED NOT NULL,
    tipo_produto_id   INT UNSIGNED NULL, -- legado; novos itens usam estoque_id
    personalizacao_id INT UNSIGNED NULL,
    tecido_id         INT UNSIGNED NULL,
    cor_id            INT UNSIGNED NULL,
    local_arte_id     INT UNSIGNED NOT NULL,
    observacao        TEXT NULL,
    imagem_url        VARCHAR(2048) NULL,   -- legado; mantido para dados existentes
    imagem_mime       VARCHAR(50) NULL,
    imagem_dados      MEDIUMBLOB NULL,
    PRIMARY KEY (id),
    KEY idx_pedido_itens_pedido (pedido_id),
    KEY idx_pedido_itens_produto (tipo_produto_id),
    KEY idx_pedido_itens_personalizacao (personalizacao_id),
    KEY idx_pedido_itens_tecido (tecido_id),
    KEY idx_pedido_itens_cor (cor_id),
    KEY idx_pedido_itens_estoque (estoque_id),
    KEY idx_pedido_itens_material (material_id),
    KEY idx_pedido_itens_material_cor (material_cor_id),
    KEY idx_pedido_itens_local (local_arte_id),
    CONSTRAINT fk_pedido_itens_material FOREIGN KEY (material_id)
        REFERENCES estoque (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_pedido_itens_material_cor FOREIGN KEY (material_cor_id)
        REFERENCES material_cores (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_pedido_itens_pedido FOREIGN KEY (pedido_id)
        REFERENCES pedidos (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_pedido_itens_produto FOREIGN KEY (tipo_produto_id)
        REFERENCES catalogo_itens (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_pedido_itens_personalizacao FOREIGN KEY (personalizacao_id)
        REFERENCES catalogo_itens (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_pedido_itens_tecido FOREIGN KEY (tecido_id)
        REFERENCES catalogo_itens (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_pedido_itens_cor FOREIGN KEY (cor_id)
        REFERENCES catalogo_itens (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_pedido_itens_local FOREIGN KEY (local_arte_id)
        REFERENCES catalogo_itens (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
        CONSTRAINT fk_pedido_itens_estoque
    FOREIGN KEY (estoque_id)
    REFERENCES estoque(id)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- As FKs garantem a existencia do catalogo. A aplicacao valida seu tipo:
-- produto, personalizacao, tecido, cor ou local, conforme cada coluna.
CREATE TABLE IF NOT EXISTS pedido_item_tamanhos (
    id             INT UNSIGNED NOT NULL AUTO_INCREMENT,
    pedido_item_id INT UNSIGNED NOT NULL,
    tamanho        VARCHAR(10) NOT NULL,
    quantidade     INT NOT NULL,
    PRIMARY KEY (id),
    KEY idx_pedido_item_tamanhos_item (pedido_item_id),
    CONSTRAINT fk_pedido_item_tamanhos_item FOREIGN KEY (pedido_item_id)
        REFERENCES pedido_itens (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- O status disponivel/baixo/indisponivel e calculado pela consulta;
-- inativacao usa ativo=0. Toda mudanca de saldo registra uma movimentacao.
-- Confirmar a ficha tecnica grava o pedido, desconta o saldo e registra a saida
-- na mesma transacao. Saldo insuficiente desfaz a operacao inteira.
-- Iniciar ou concluir um pedido ja baixado nao desconta novamente.
-- Edicao ajusta a diferenca; exclusao devolve somente o que teve baixa.
CREATE TABLE IF NOT EXISTS estoque_movimentacoes (
    id             INT UNSIGNED NOT NULL AUTO_INCREMENT,
    estoque_id     INT UNSIGNED NOT NULL,
    tipo           ENUM('entrada', 'saida') NOT NULL,
    quantidade     DECIMAL(10,2) NOT NULL,
    motivo         TEXT NULL,
    colaborador_id INT UNSIGNED NOT NULL,
    data           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_estoque_movimentacoes_estoque_data (estoque_id, data),
    KEY idx_estoque_movimentacoes_colaborador (colaborador_id),
    KEY idx_estoque_movimentacoes_data (data),
    CONSTRAINT fk_estoque_movimentacoes_estoque FOREIGN KEY (estoque_id)
        REFERENCES estoque (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_estoque_movimentacoes_colaborador FOREIGN KEY (colaborador_id)
        REFERENCES colaboradores (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS solicitacoes (
    id                          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    tipo                        ENUM('edicao', 'exclusao', 'perfil') NOT NULL,
    pedido_id                   INT UNSIGNED NULL,
    estoque_id                  INT UNSIGNED NULL,
    cliente_id                  INT UNSIGNED NULL,
    colaborador_alvo_id          INT UNSIGNED NULL,
    colaborador_solicitante_id   INT UNSIGNED NOT NULL,
    dados_propostos             JSON NULL,
    status                      ENUM('pendente', 'aprovada', 'recusada') NOT NULL DEFAULT 'pendente',
    administrador_id            INT UNSIGNED NULL,
    data_solicitacao            DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    data_decisao                DATETIME NULL,
    PRIMARY KEY (id),
    CONSTRAINT chk_solicitacoes_alvo_exclusivo CHECK (
        ((pedido_id IS NOT NULL) + (estoque_id IS NOT NULL) + (colaborador_alvo_id IS NOT NULL) + (cliente_id IS NOT NULL)) = 1
    ),
    KEY idx_solicitacoes_cliente_status (cliente_id, status),
    CONSTRAINT fk_solicitacoes_cliente FOREIGN KEY (cliente_id) REFERENCES clientes (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    KEY idx_solicitacoes_pedido_status (pedido_id, status),
    KEY idx_solicitacoes_estoque_status (estoque_id, status),
    KEY idx_solicitacoes_colaborador_alvo_status (colaborador_alvo_id, status),
    KEY idx_solicitacoes_solicitante (colaborador_solicitante_id),
    KEY idx_solicitacoes_administrador (administrador_id),
    KEY idx_solicitacoes_status_data (status, data_solicitacao),
    CONSTRAINT fk_solicitacoes_pedido FOREIGN KEY (pedido_id)
        REFERENCES pedidos (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_solicitacoes_estoque FOREIGN KEY (estoque_id)
        REFERENCES estoque (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_solicitacoes_colaborador_alvo FOREIGN KEY (colaborador_alvo_id)
        REFERENCES colaboradores (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_solicitacoes_solicitante FOREIGN KEY (colaborador_solicitante_id)
        REFERENCES colaboradores (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_solicitacoes_administrador FOREIGN KEY (administrador_id)
        REFERENCES colaboradores (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- =====================================================================
-- Atualizacao de bancos criados antes das migracoes de novembro/2026
-- =====================================================================
-- Em banco novo, as tabelas acima ja nascem completas e este bloco nao faz nada.
-- Em banco existente, as tabelas acima sao puladas (IF NOT EXISTS) e este
-- bloco acrescenta somente o que falta. Substitui a aplicacao manual de:
--   migracao_responsavel_documento_clientes.sql, migracao_cadastro_manual_clientes.sql
--   e migracao_solicitacoes_clientes.sql.
-- Nenhum dado existente e apagado ou alterado. Pode ser rodado varias vezes.
-- Sintoma de banco desatualizado: "Banco de dados indisponivel" ao criar
-- pedido ou cliente, com "Unknown column 'cadastro_manual'" no log do Flask.

DROP PROCEDURE IF EXISTS ethreads_atualizar_banco;

DELIMITER $$

CREATE PROCEDURE ethreads_atualizar_banco()
BEGIN
    -- Em qualquer erro, o MySQL interrompe e mostra a mensagem; os passos já
    -- concluídos continuam válidos e o script pode ser rodado de novo.

    -- 1) clientes.responsavel
    IF NOT EXISTS (SELECT 1 FROM information_schema.COLUMNS
                   WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'clientes'
                     AND COLUMN_NAME = 'responsavel') THEN
        ALTER TABLE clientes ADD COLUMN responsavel VARCHAR(150) NULL AFTER nome;
    END IF;

    -- 2) clientes.cpf_cnpj
    IF NOT EXISTS (SELECT 1 FROM information_schema.COLUMNS
                   WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'clientes'
                     AND COLUMN_NAME = 'cpf_cnpj') THEN
        ALTER TABLE clientes ADD COLUMN cpf_cnpj VARCHAR(18) NULL AFTER responsavel;
    END IF;

    -- 3) clientes.cadastro_manual
    --    Clientes que já existem ficam como cadastro manual (1), mantendo a
    --    mesma visibilidade que tinham antes na tela de Clientes.
    IF NOT EXISTS (SELECT 1 FROM information_schema.COLUMNS
                   WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'clientes'
                     AND COLUMN_NAME = 'cadastro_manual') THEN
        ALTER TABLE clientes ADD COLUMN cadastro_manual BOOLEAN NOT NULL DEFAULT 1 AFTER ativo;
    END IF;

    -- 4) solicitacoes.cliente_id (pedidos de inativação/reativação de cliente)
    IF NOT EXISTS (SELECT 1 FROM information_schema.COLUMNS
                   WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'solicitacoes'
                     AND COLUMN_NAME = 'cliente_id') THEN
        ALTER TABLE solicitacoes ADD COLUMN cliente_id INT UNSIGNED NULL;
    END IF;

    -- 5) índice de solicitações por cliente e status
    IF NOT EXISTS (SELECT 1 FROM information_schema.STATISTICS
                   WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'solicitacoes'
                     AND INDEX_NAME = 'idx_solicitacoes_cliente_status') THEN
        ALTER TABLE solicitacoes ADD KEY idx_solicitacoes_cliente_status (cliente_id, status);
    END IF;

    -- 6) chave estrangeira solicitacoes.cliente_id -> clientes.id
    IF NOT EXISTS (SELECT 1 FROM information_schema.TABLE_CONSTRAINTS
                   WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'solicitacoes'
                     AND CONSTRAINT_NAME = 'fk_solicitacoes_cliente') THEN
        ALTER TABLE solicitacoes ADD CONSTRAINT fk_solicitacoes_cliente FOREIGN KEY (cliente_id)
            REFERENCES clientes (id) ON DELETE RESTRICT ON UPDATE RESTRICT;
    END IF;

    -- 7) regra "cada solicitação aponta para exatamente um alvo", agora
    --    incluindo cliente_id. Só recria se a versão atual ainda não o considera.
    IF NOT EXISTS (SELECT 1 FROM information_schema.CHECK_CONSTRAINTS
                   WHERE CONSTRAINT_SCHEMA = DATABASE()
                     AND CONSTRAINT_NAME = 'chk_solicitacoes_alvo_exclusivo'
                     AND CHECK_CLAUSE LIKE '%cliente_id%') THEN
        IF EXISTS (SELECT 1 FROM information_schema.CHECK_CONSTRAINTS
                   WHERE CONSTRAINT_SCHEMA = DATABASE()
                     AND CONSTRAINT_NAME = 'chk_solicitacoes_alvo_exclusivo') THEN
            ALTER TABLE solicitacoes DROP CHECK chk_solicitacoes_alvo_exclusivo;
        END IF;
        ALTER TABLE solicitacoes ADD CONSTRAINT chk_solicitacoes_alvo_exclusivo CHECK (
            ((pedido_id IS NOT NULL) + (estoque_id IS NOT NULL) +
             (colaborador_alvo_id IS NOT NULL) + (cliente_id IS NOT NULL)) = 1
        );
    END IF;
END$$

DELIMITER ;

CALL ethreads_atualizar_banco();
DROP PROCEDURE ethreads_atualizar_banco;

-- Conferência final: todas as linhas devem mostrar OK.
SELECT 'clientes.responsavel' AS item,
       IF(COUNT(*) = 1, 'OK', 'FALTANDO') AS situacao
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'clientes' AND COLUMN_NAME = 'responsavel'
UNION ALL
SELECT 'clientes.cpf_cnpj', IF(COUNT(*) = 1, 'OK', 'FALTANDO')
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'clientes' AND COLUMN_NAME = 'cpf_cnpj'
UNION ALL
SELECT 'clientes.cadastro_manual', IF(COUNT(*) = 1, 'OK', 'FALTANDO')
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'clientes' AND COLUMN_NAME = 'cadastro_manual'
UNION ALL
SELECT 'solicitacoes.cliente_id', IF(COUNT(*) = 1, 'OK', 'FALTANDO')
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'solicitacoes' AND COLUMN_NAME = 'cliente_id'
UNION ALL
SELECT 'fk_solicitacoes_cliente', IF(COUNT(*) = 1, 'OK', 'FALTANDO')
  FROM information_schema.TABLE_CONSTRAINTS
 WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'solicitacoes' AND CONSTRAINT_NAME = 'fk_solicitacoes_cliente'
UNION ALL
SELECT 'chk_solicitacoes_alvo_exclusivo (com cliente_id)', IF(COUNT(*) = 1, 'OK', 'FALTANDO')
  FROM information_schema.CHECK_CONSTRAINTS
 WHERE CONSTRAINT_SCHEMA = DATABASE() AND CONSTRAINT_NAME = 'chk_solicitacoes_alvo_exclusivo'
   AND CHECK_CLAUSE LIKE '%cliente_id%';

-- Verificacao manual apos a criacao (esperado: 11 tabelas):
SHOW TABLES;
SHOW CREATE TABLE estoque;
SHOW CREATE TABLE material_cores;
SHOW CREATE TABLE pedido_itens;

-- Depois, criar o administrador pelo terminal do projeto:
-- .\.venv\Scripts\python.exe backend/scripts/create_admin.py
-- O script pede os dados e a senha de forma interativa; nao ha senha no SQL.
