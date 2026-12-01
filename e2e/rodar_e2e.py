"""Roda o teste end-to-end com um único comando.

Da raiz do projeto, com o sistema já rodando (npm run start) em outro terminal:

    macOS/Linux:  backend/.venv/bin/python e2e/rodar_e2e.py
    Windows:      backend\\.venv\\Scripts\\python.exe e2e\\rodar_e2e.py

O que ele faz, em ordem:
    1. Confere se o sistema está no ar em E2E_URL (padrão http://localhost:5173).
    2. Prepara o usuário e o estoque de teste (criar_usuarios_teste.py --e2e).
    3. Abre o Chrome e executa e2e/test_fluxo_pedido.py.
"""

import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
URL = os.environ.get('E2E_URL', 'http://localhost:5173').rstrip('/')


def sistema_no_ar():
    """O /api/csrf passa pelo Vite e chega ao Flask: confirma os dois de uma vez."""
    try:
        with urllib.request.urlopen(URL + '/api/csrf', timeout=5) as resposta:
            return resposta.status == 200
    except (urllib.error.URLError, OSError):
        return False


def main():
    if not sistema_no_ar():
        print(f'O sistema não respondeu em {URL}. Rode "npm run start" em outro terminal e tente de novo.',
              file=sys.stderr)
        return 1

    print('[1/2] Preparando usuário e estoque de teste...')
    preparo = subprocess.run([sys.executable, str(RAIZ / 'backend' / 'scripts' / 'criar_usuarios_teste.py'), '--e2e'],
                             cwd=RAIZ)
    if preparo.returncode != 0:
        return preparo.returncode

    print('[2/2] Abrindo o Chrome e executando o fluxo de pedido...')
    teste = subprocess.run([sys.executable, '-m', 'unittest', '-v', 'e2e/test_fluxo_pedido.py'], cwd=RAIZ)
    return teste.returncode


if __name__ == '__main__':
    raise SystemExit(main())
