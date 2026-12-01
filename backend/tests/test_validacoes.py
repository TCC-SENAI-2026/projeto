"""Testes das regras de formato de resources/validacoes.py (sem banco nem Flask)."""
from datetime import date
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from resources.validacoes import (
    converter_data, data_valida, validar_cnpj, validar_cpf, validar_cpf_cnpj, validar_email,
)


class TestValidacoes(unittest.TestCase):
    def test_cpf_valido_com_e_sem_mascara(self):
        self.assertTrue(validar_cpf('529.982.247-25'))
        self.assertTrue(validar_cpf('52998224725'))

    def test_cpf_invalido(self):
        self.assertFalse(validar_cpf('529.982.247-24'))   # dígito verificador errado
        self.assertFalse(validar_cpf('111.111.111-11'))   # todos os dígitos iguais
        self.assertFalse(validar_cpf('123'))              # tamanho errado
        self.assertFalse(validar_cpf(None))

    def test_cnpj(self):
        self.assertTrue(validar_cnpj('11.222.333/0001-81'))
        self.assertFalse(validar_cnpj('11.222.333/0001-80'))
        self.assertFalse(validar_cnpj('00.000.000/0000-00'))

    def test_cpf_cnpj_escolhe_pela_quantidade_de_digitos(self):
        self.assertTrue(validar_cpf_cnpj('529.982.247-25'))
        self.assertTrue(validar_cpf_cnpj('11222333000181'))
        self.assertFalse(validar_cpf_cnpj('1234567890'))

    def test_email(self):
        self.assertTrue(validar_email('contato@empresa.com'))
        self.assertTrue(validar_email('  contato@empresa.com.br  '))
        for invalido in ('contato', 'contato@', 'contato@empresa', 'a b@empresa.com', '', None,
                         'a' * 250 + '@x.com'):
            self.assertFalse(validar_email(invalido), invalido)

    def test_datas(self):
        self.assertEqual(converter_data('2026-12-01'), date(2026, 12, 1))
        self.assertTrue(data_valida('2024-02-29'))        # ano bissexto
        for invalida in ('2026-02-31', '2026-13-01', '01/12/2026', '2026-1-1', '', None,
                         '2026-12-01T00:00'):
            self.assertFalse(data_valida(invalida), invalida)


if __name__ == '__main__':
    unittest.main()
