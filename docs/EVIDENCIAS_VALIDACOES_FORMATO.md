# Validações de formato — CPF/CNPJ, e-mail e datas

Implementação autorizada em 01/12/2026, para completar o item "Bloqueio de Entradas Inválidas" (Validação de Formulários e Segurança Básica).

## O que foi implementado

Nenhuma API externa é usada. As regras ficam em dois arquivos espelhados:

- `backend/resources/validacoes.py` — usado pelo Flask (validação definitiva).
- `src/utils/validacoes.js` — usado pelos formulários React (aviso imediato ao usuário).

| Regra | Como é conferida |
|---|---|
| CPF | Dígitos verificadores pela regra oficial da Receita; recusa números com todos os dígitos iguais. Aceita com ou sem máscara. |
| CNPJ | Dígitos verificadores com os pesos oficiais. Clientes aceitam CPF (11 dígitos) ou CNPJ (14 dígitos). |
| E-mail | Formato `usuario@dominio.extensao`, sem espaços, até 254 caracteres (limite da coluna). |
| Datas | Somente `AAAA-MM-DD` (formato do `<input type="date">`); recusa datas impossíveis como 31/02. No pedido, o prazo de entrega não pode ser anterior à data do pedido. |

Limitação conhecida: o CPF/CNPJ é validado matematicamente, mas não é consultado na Receita Federal; o e-mail tem o formato validado, mas não se confirma que a caixa existe.

## Onde as regras são aplicadas

| Backend | Frontend | Campos |
|---|---|---|
| `clientes.py` (`validar_dados`) | `FormCliente.jsx` | CPF/CNPJ e e-mail (opcionais, mas válidos se preenchidos) |
| `colaboradores.py` (`validar_dados`) | `FormUsuario.jsx` | E-mail (obrigatório), CPF e data de contratação (se preenchidos) |
| `pedidos.py` (`criar_pedido`, `atualizar_pedido`) | `Novopedido.jsx`, `EditarPedidoModal.jsx` | E-mail do cliente, data do pedido e prazo de entrega |

Entradas inválidas recebem HTTP 400 com mensagem clara. Antes, uma data inválida no pedido chegava ao MySQL e voltava como 503 "Banco de dados indisponível".

## Verificação executada

- `backend/tests/test_validacoes.py`: 6 testes novos, passaram.
- `tests/validacoes.test.mjs`: 4 testes novos, passaram.
- Suíte Python completa (`python -m unittest discover -s tests` em `backend/`): 193 testes, todos passaram. O teste `test_cadastro_sem_status_cria_cliente_ativo` usava CNPJ/CPF fictícios inválidos e foi atualizado para documentos válidos.
- Suíte JavaScript completa: 84 testes, 77 passaram; as 7 falhas já existiam antes desta alteração (mesmo resultado com as mudanças removidas).
- ESLint nos arquivos alterados: 1 erro pré-existente em `FormCliente.jsx` (`setState` dentro de `useEffect`), fora das linhas alteradas.

## Atenção

Registros já gravados com CPF/CNPJ ou e-mail inválidos continuam no banco, mas precisarão ser corrigidos na próxima edição, pois o salvamento passa a recusá-los. Não foi testado contra MySQL real; os testes usam o banco simulado da suíte.
