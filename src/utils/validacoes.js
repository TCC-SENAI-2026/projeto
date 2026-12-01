// Validações de formato usadas nos formulários, antes de enviar ao backend.
//
// São as mesmas regras de backend/resources/validacoes.py. O frontend valida
// para avisar o usuário na hora; o backend valida de novo porque nunca deve
// confiar só no navegador. Nenhuma das regras usa API externa.

function somenteDigitos(valor) {
    return String(valor ?? '').replace(/\D/g, '');
}

// '11111111111' passa na conta dos dígitos, mas não é um documento válido.
function todosIguais(digitos) {
    return new Set(digitos).size === 1;
}

// Confere os dois dígitos verificadores do CPF (regra oficial da Receita).
// Aceita o valor com ou sem máscara: '123.456.789-09' ou '12345678909'.
export function validarCpf(valor) {
    const cpf = somenteDigitos(valor);
    if (cpf.length !== 11 || todosIguais(cpf)) return false;
    for (const posicao of [9, 10]) {
        let soma = 0;
        for (let i = 0; i < posicao; i++) soma += Number(cpf[i]) * (posicao + 1 - i);
        const digito = (soma * 10) % 11 % 10;
        if (digito !== Number(cpf[posicao])) return false;
    }
    return true;
}

// Confere os dois dígitos verificadores do CNPJ, com os pesos oficiais.
export function validarCnpj(valor) {
    const cnpj = somenteDigitos(valor);
    if (cnpj.length !== 14 || todosIguais(cnpj)) return false;
    const pesos = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    for (const posicao of [12, 13]) {
        const pesosUsados = pesos.slice(13 - posicao); // 1º dígito: 12 pesos; 2º: 13
        let soma = 0;
        for (let i = 0; i < posicao; i++) soma += Number(cnpj[i]) * pesosUsados[i];
        const resto = soma % 11;
        const digito = resto < 2 ? 0 : 11 - resto;
        if (digito !== Number(cnpj[posicao])) return false;
    }
    return true;
}

// Cliente pode ser pessoa física (CPF, 11 dígitos) ou empresa (CNPJ, 14 dígitos).
export function validarCpfCnpj(valor) {
    const quantidade = somenteDigitos(valor).length;
    if (quantidade === 11) return validarCpf(valor);
    if (quantidade === 14) return validarCnpj(valor);
    return false;
}

// Formato "usuario@dominio.extensao", sem espaços, até 254 caracteres (limite do banco).
export function validarEmail(valor) {
    const email = String(valor ?? '').trim();
    return email.length > 0 && email.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

// Aceita 'AAAA-MM-DD' (formato do <input type="date">) e recusa datas
// impossíveis, como 2026-02-31. A data é montada em UTC para não sofrer
// influência do fuso horário do computador.
export function validarData(valor) {
    const texto = String(valor ?? '').trim();
    const partes = /^(\d{4})-(\d{2})-(\d{2})$/.exec(texto);
    if (!partes) return false;
    const [, ano, mes, dia] = partes.map(Number);
    const data = new Date(Date.UTC(ano, mes - 1, dia));
    return data.getUTCFullYear() === ano && data.getUTCMonth() === mes - 1 && data.getUTCDate() === dia;
}
