"""Teste end-to-end (E2E) do fluxo principal de pedidos, com Selenium.

Diferente dos testes unitários e de integração, este teste abre o Google Chrome
de verdade, usa o sistema como um usuário faria e grava no MySQL real:

    1. Faz login com o usuário de teste.
    2. Abre Pedidos > Criar novo pedido e preenche os dados do cliente.
    3. Seleciona o produto de teste, escolhe tecido/cor/local e coloca as quantidades.
    4. Revisa a ficha técnica e finaliza o pedido.
    5. Vai em Pedidos > Lista de pedidos e muda o status para "Em produção".
    6. Faz logout.

Pré-requisitos (ver e2e/README.md):
    - Sistema rodando:            npm run start
    - Usuário e estoque de teste:  backend/.venv/bin/python backend/scripts/criar_usuarios_teste.py --e2e
    - Selenium instalado:          backend/.venv/bin/pip install -r e2e/requirements.txt

Rodar (da raiz do projeto):
    backend/.venv/bin/python -m unittest e2e/test_fluxo_pedido.py -v

Variáveis opcionais: E2E_URL (padrão http://localhost:5173), E2E_RE, E2E_SENHA
e E2E_OCULTO=1 para rodar sem abrir a janela do Chrome (por padrão ela abre).
"""

import os
import sys
import time
import unittest
from datetime import date, timedelta
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

# Reaproveita os dados de teste definidos no script que cria o usuário,
# para que o teste e o script nunca fiquem diferentes.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend' / 'scripts'))
from criar_usuarios_teste import (  # noqa: E402
    E2E_COR, E2E_PRODUTO, E2E_RE, E2E_SENHA_PADRAO, E2E_TECIDO,
)

URL = os.environ.get('E2E_URL', 'http://localhost:5173').rstrip('/')
SENHA = os.environ.get('E2E_SENHA', E2E_SENHA_PADRAO)
ESPERA = 15  # segundos máximos esperando cada elemento aparecer

# Quantidades que o teste vai colocar em cada tamanho (clicando no botão "+").
QUANTIDADES = {'M': 3, 'G': 2}


class TestFluxoPedidoE2E(unittest.TestCase):

    def setUp(self):
        opcoes = webdriver.ChromeOptions()
        # Por padrão o Chrome abre na tela, para acompanhar o teste.
        # E2E_OCULTO=1 roda sem janela (útil em servidor/CI).
        if os.environ.get('E2E_OCULTO') == '1':
            opcoes.add_argument('--headless=new')
        # Janela larga: em telas pequenas o menu lateral fica recolhido.
        opcoes.add_argument('--window-size=1440,1000')
        # O Selenium Manager baixa o chromedriver compatível automaticamente.
        self.navegador = webdriver.Chrome(options=opcoes)
        self.addCleanup(self.navegador.quit)
        self.espera = WebDriverWait(self.navegador, ESPERA)
        # Nome e e-mail únicos por execução, para achar exatamente este pedido na lista.
        # O e-mail precisa mudar também: o sistema identifica o cliente recorrente
        # pelo e-mail, e reaproveitaria o cliente (e o nome) de uma execução anterior.
        marca = int(time.time())
        self.cliente = f'Cliente E2E {marca}'
        self.email_cliente = f'cliente.e2e.{marca}@ethreads.local'

    # ---------- utilitários ----------

    def elemento(self, por, seletor):
        """Espera o elemento aparecer na tela e o devolve."""
        return self.espera.until(EC.visibility_of_element_located((por, seletor)))

    def clicar(self, por, seletor):
        self.espera.until(EC.element_to_be_clickable((por, seletor))).click()

    def clicar_botao(self, texto):
        """Clica no botão visível que contém o texto informado."""
        self.clicar(By.XPATH, f'//button[contains(normalize-space(.), "{texto}")]')

    def preencher(self, por, seletor, valor):
        campo = self.elemento(por, seletor)
        campo.clear()
        campo.send_keys(valor)

    def preencher_data(self, id_campo, valor):
        """Campos de data do Chrome dependem do idioma do sistema ao digitar.

        Para ficar estável, o valor é definido como o React espera: pelo setter
        nativo do input, seguido do evento 'input' que o React escuta.
        """
        campo = self.elemento(By.ID, id_campo)
        self.navegador.execute_script(
            "const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;"
            "setter.call(arguments[0], arguments[1]);"
            "arguments[0].dispatchEvent(new Event('input', { bubbles: true }));",
            campo, valor)

    def esperar_url(self, final):
        self.espera.until(lambda n: n.current_url.split('?')[0].endswith(final))

    def abrir_menu_pedidos(self, opcao):
        """Menu lateral: Pedidos > 'Criar novo pedido' ou 'Lista de pedidos'."""
        self.clicar(By.CSS_SELECTOR, 'summary[title="Pedidos"]')
        self.clicar_botao(opcao)

    # ---------- o teste ----------

    def test_criar_pedido_iniciar_producao_e_sair(self):
        try:
            self._fluxo_completo()
        except Exception:
            # Em caso de falha, salva um print da tela para ver o que aconteceu.
            pasta = Path(__file__).resolve().parent / 'falhas'
            pasta.mkdir(exist_ok=True)
            arquivo = pasta / f'falha_{int(time.time())}.png'
            self.navegador.save_screenshot(str(arquivo))
            print(f'\nPrint da tela no momento da falha: {arquivo}')
            raise

    def _fluxo_completo(self):
        n = self.navegador

        # 1. Login
        n.get(URL + '/')
        self.preencher(By.NAME, 're', E2E_RE)
        self.preencher(By.NAME, 'senha', SENHA)
        self.clicar_botao('Entrar')
        self.esperar_url('/home')

        # 2. Pedidos > Criar novo pedido > dados do cliente e datas
        self.abrir_menu_pedidos('Criar novo pedido')
        self.esperar_url('/pedidos/novo')
        self.preencher(By.ID, 'nomeCliente', self.cliente)
        self.preencher(By.ID, 'email', self.email_cliente)
        hoje = date.today()
        self.preencher_data('dataPedido', hoje.isoformat())
        self.preencher_data('prazoEntrega', (hoje + timedelta(days=7)).isoformat())
        self.clicar_botao('Continuar')
        self.esperar_url('/pedidos/novo/produtos')

        # 3. Produto de teste: tecido/cor, local da arte e quantidades
        card = self.elemento(
            By.XPATH, f'//fieldset[.//h3[starts-with(normalize-space(.), "{E2E_PRODUTO}")]]')
        selects = card.find_elements(By.TAG_NAME, 'select')  # personalização, tecido, local
        self.espera.until(lambda _: selects[1].is_enabled())  # tecidos carregam da API
        Select(selects[1]).select_by_value(card.find_element(
            By.XPATH, f'.//optgroup[@label="{E2E_TECIDO}"]/option[contains(., "{E2E_COR}")]'
        ).get_attribute('value'))
        Select(selects[2]).select_by_visible_text('Frente — Centro')
        card.find_element(By.XPATH, './/button[normalize-space(.)="Selecionar"]').click()

        for tamanho, quantidade in QUANTIDADES.items():
            botao_mais = f'button[aria-label="Aumentar quantidade {tamanho} de {E2E_PRODUTO}"]'
            for _ in range(quantidade):
                self.clicar(By.CSS_SELECTOR, botao_mais)
        # Confere na tela que as quantidades ficaram certas antes de seguir.
        for tamanho, quantidade in QUANTIDADES.items():
            campo = n.find_element(By.XPATH, f'//label[normalize-space(.)="{tamanho}"]/following-sibling::div/input')
            self.assertEqual(campo.get_attribute('value'), str(quantidade))

        # 4. Revisar a ficha técnica e finalizar
        self.clicar_botao('Revisar Ficha Técnica')
        self.esperar_url('/pedidos/novo/ficha')
        self.clicar_botao('Finalizar Pedido')
        # Espera o modal de sucesso OU o de erro; se for erro, mostra o motivo da tela.
        self.espera.until(lambda _: n.find_elements(By.CSS_SELECTOR, '.modal-sucesso h2')
                          or n.find_elements(By.CSS_SELECTOR, '.cliente-observacoes[role="alert"]'))
        erros = n.find_elements(By.CSS_SELECTOR, '.cliente-observacoes[role="alert"]')
        if erros and erros[0].text:
            self.fail(f'O sistema recusou o pedido: {erros[0].text}')
        titulo = self.elemento(By.CSS_SELECTOR, '.modal-sucesso h2').text
        self.assertRegex(titulo, r'Pedido #\d+ enviado!')
        self.clicar_botao('Ir para Pedidos')
        self.esperar_url('/pedidos')

        # 5. Lista de pedidos: acha o pedido pelo cliente e inicia a produção
        self.abrir_menu_pedidos('Lista de pedidos')
        self.preencher(By.CSS_SELECTOR, 'input[placeholder="Pesquisar pedido ou cliente"]', self.cliente)
        card_pedido = f'//div[contains(@class,"pedido-card")][.//p[normalize-space(.)="{self.cliente}"]]'
        self.elemento(By.XPATH, card_pedido)
        self.assertEqual(n.find_element(By.XPATH, card_pedido + '//span[contains(@class,"status")]').text,
                         'Pendente')
        self.clicar(By.XPATH, card_pedido + '//button[@aria-label="Iniciar pedido"]')
        self.espera.until(lambda _: n.find_element(
            By.XPATH, card_pedido + '//span[contains(@class,"status")]').text == 'Em produção')

        # 6. Logout pelo menu do usuário
        self.clicar(By.CSS_SELECTOR, 'summary.user-info')
        self.clicar(By.CSS_SELECTOR, 'button.logout-btn')
        self.espera.until(lambda _: n.current_url.rstrip('/') == URL)
        self.elemento(By.NAME, 're')  # voltou para a tela de login

        # Depois do logout, uma tela interna não pode mais ser aberta pela URL.
        n.get(URL + '/pedidos')
        self.elemento(By.NAME, 're')


if __name__ == '__main__':
    unittest.main()
