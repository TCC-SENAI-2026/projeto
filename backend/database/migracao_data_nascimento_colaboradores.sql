-- Aplicar uma vez nos bancos existentes em que a coluna ainda não existe.
ALTER TABLE colaboradores
    ADD COLUMN data_nascimento DATE NULL AFTER ativo;
