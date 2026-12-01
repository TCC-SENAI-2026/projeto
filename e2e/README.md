# Teste end-to-end (Selenium)

Abre o Google Chrome e percorre o sistema como um usuário real, gravando no MySQL local:

1. Login com o usuário de teste (RE `9999`).
2. **Pedidos > Criar novo pedido**: cliente, e-mail e datas.
3. Produto **Camiseta Teste E2E**, tecido **Tecido Teste E2E / Branco E2E**, local "Frente — Centro" e quantidades (3 M + 2 G).
4. Revisa a ficha técnica e **finaliza** o pedido.
5. **Pedidos > Lista de pedidos**: busca o pedido e muda o status para **Em produção**.
6. **Logout**, e confere que `/pedidos` não abre mais sem login.

## Como rodar

Pré-requisitos: Google Chrome instalado, MySQL com o schema e as migrações de `backend/database/` aplicados.

```bash
# uma vez: instalar o Selenium na venv do backend
backend/.venv/bin/pip install -r e2e/requirements.txt

# terminal 1: subir o sistema
npm run start

# terminal 2: preparar os dados de teste e rodar (o Chrome abre sozinho)
backend/.venv/bin/python e2e/rodar_e2e.py
```

No Windows, troque `backend/.venv/bin/python` por `backend\.venv\Scripts\python.exe`.

Variáveis opcionais: `E2E_OCULTO=1` roda sem abrir janela; `E2E_URL`, `E2E_RE` e `E2E_SENHA` mudam o endereço e a conta.

## Dados de teste

`backend/scripts/criar_usuarios_teste.py --e2e` cria (ou repõe) o colaborador `9999` (senha padrão `TesteE2E@2026`, só para desenvolvimento), um produto e um tecido próprios com 100 unidades. O estoque real não é usado. Cada execução cria um cliente e um pedido novos ("Cliente E2E <número>", com e-mail único, porque o sistema identifica o cliente pelo e-mail). O pedido fica no banco como em produção.

Este teste **não** roda junto com `python -m unittest discover` do backend, porque depende do sistema no ar e do Chrome.
