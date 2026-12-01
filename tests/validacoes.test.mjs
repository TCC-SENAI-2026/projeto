import assert from 'node:assert/strict';
import { test } from 'node:test';
import { validarCpf, validarCnpj, validarCpfCnpj, validarEmail, validarData } from '../src/utils/validacoes.js';

test('CPF confere dígitos verificadores, com ou sem máscara', () => {
    assert.equal(validarCpf('529.982.247-25'), true);
    assert.equal(validarCpf('52998224725'), true);
    assert.equal(validarCpf('529.982.247-24'), false);
    assert.equal(validarCpf('111.111.111-11'), false);
    assert.equal(validarCpf('123'), false);
});

test('CNPJ e CPF/CNPJ', () => {
    assert.equal(validarCnpj('11.222.333/0001-81'), true);
    assert.equal(validarCnpj('11.222.333/0001-80'), false);
    assert.equal(validarCpfCnpj('11222333000181'), true);
    assert.equal(validarCpfCnpj('529.982.247-25'), true);
    assert.equal(validarCpfCnpj('1234567890'), false);
});

test('e-mail exige usuario@dominio.extensao', () => {
    assert.equal(validarEmail('contato@empresa.com'), true);
    for (const invalido of ['contato', 'contato@', 'contato@empresa', 'a b@empresa.com', '', null]) {
        assert.equal(validarEmail(invalido), false, String(invalido));
    }
});

test('datas aceitam AAAA-MM-DD e recusam dias impossíveis', () => {
    assert.equal(validarData('2026-12-01'), true);
    assert.equal(validarData('2024-02-29'), true);
    for (const invalida of ['2026-02-31', '2026-13-01', '01/12/2026', '', undefined]) {
        assert.equal(validarData(invalida), false, String(invalida));
    }
});
