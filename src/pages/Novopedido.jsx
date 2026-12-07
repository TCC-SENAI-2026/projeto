import { useAvisos } from '../hooks/useAvisos';
import { mascaraTelefone } from '../utils/formatacao';
import { validarData, validarEmail } from '../utils/validacoes';
import { useEffect, useState } from "react";
import { guardarRascunhoPedido, lerRascunhoPedido } from "../utils/dados_temporarios";
import { useLocation, useNavigate } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import { api } from "../services/api";
import "../styles/padrao.css";
import "../styles/formulario.css";
import "../styles/Novopedido.css";

function validarTelefone(valor) {
    const nums = valor.replace(/\D/g, '');
    return nums.length >= 10 && nums.length <= 11;
}

function NovoPedido() {
    const { avisar } = useAvisos();
    const navigate = useNavigate();
    const location = useLocation();
    const clienteInicial = location.state?.cliente;
    const [clientes, setClientes] = useState([]);
    const [estadoClientes, setEstadoClientes] = useState('carregando');

    const [form, setForm] = useState(() => {
        const rascunho = lerRascunhoPedido('identificacaoPedido', {});
        const cliente = clienteInicial && rascunho.origemCliente !== location.key
            ? {
                clienteId: clienteInicial.id ?? null,
                nomeCliente: clienteInicial.nomeCliente,
                contato: mascaraTelefone(String(clienteInicial.contato || '')),
                email: clienteInicial.email,
                logoCliente: clienteInicial.logo || null,
                origemCliente: location.key,
            }
            : {};

        return {
            nomeCliente: '', contato: '', email: '', dataPedido: '', prazoEntrega: '',
            obsGeral: '', logoCliente: null, clienteId: null, ...rascunho, ...cliente,
        };
    });

    useEffect(() => {
        guardarRascunhoPedido('identificacaoPedido', form);
    }, [form]);

    useEffect(() => {
        const controller = new AbortController();
        api.get('/listar-clientes', { lista: true, signal: controller.signal })
            .then(lista => {
                setClientes(lista.filter(cliente => cliente[12])
                    .sort((a, b) => a[0].localeCompare(b[0], 'pt-BR')));
                setEstadoClientes('pronto');
            })
            .catch(erro => {
                if (erro.name !== 'AbortError') setEstadoClientes('erro');
            });
        return () => controller.abort();
    }, []);

    const [erroTelefone, setErroTelefone] = useState('');
    const clienteSelecionadoNaLista = clientes.some(cliente => cliente[13] === form.clienteId);

    function selecionarCliente(e) {
        const cliente = clientes.find(item => String(item[13]) === e.target.value);
        setForm(prev => ({
            ...prev,
            clienteId: cliente?.[13] ?? null,
            nomeCliente: cliente?.[0] || '',
            contato: mascaraTelefone(String(cliente?.[3] || '')),
            email: cliente?.[4] || '',
            logoCliente: cliente?.[11] || null,
        }));
        setErroTelefone('');
    }

    function handleChange(e) {
        const { name, value } = e.target;

        if (name === 'contato') {
            const mascarado = mascaraTelefone(value);
            setForm(prev => ({ ...prev, contato: mascarado }));
            setErroTelefone('');
            return;
        }

        setForm(prev => ({
            ...prev,
            ...((name === 'nomeCliente' || name === 'email') && prev.clienteId
                ? { clienteId: null, logoCliente: null }
                : {}),
            [name]: value,
        }));
    }

    async function handleSubmit(e) {
        e.preventDefault();

        if (!form.nomeCliente.trim()) {
            await avisar('Digite o nome do cliente.');
            return;
        }
        if (form.contato && !validarTelefone(form.contato)) {
            setErroTelefone('Telefone inválido. Use o formato (11) 99999-9999.');
            return;
        }
        // Mesmas regras do backend (backend/resources/validacoes.py).
        if (form.email && !validarEmail(form.email)) {
            await avisar('E-mail do cliente inválido.');
            return;
        }
        if (!validarData(form.dataPedido)) {
            await avisar('Data do pedido inválida.');
            return;
        }
        if (form.prazoEntrega && !validarData(form.prazoEntrega)) {
            await avisar('Prazo de entrega inválido.');
            return;
        }
        if (form.prazoEntrega && form.dataPedido && form.prazoEntrega < form.dataPedido) {
            await avisar('O prazo de entrega não pode ser anterior à data do pedido.');
            return;
        }

        localStorage.setItem('dadosFicha', JSON.stringify({
            clienteId:      form.clienteId,
            cliente:        form.nomeCliente.trim(),
            dataPedido:     form.dataPedido,
            contato:        form.contato,
            email:          form.email,
            entrega:        form.prazoEntrega,
            observacao:     form.obsGeral,
            logoCliente:    form.logoCliente,
            dataCriacao:    new Date().toLocaleDateString('pt-BR'),
        }));

        navigate('/pedidos/novo/produtos');
    }

    return (
        <>
            <Sidebar />

            <div className="container">
                <div className="form-page-card">
                    <form onSubmit={handleSubmit} autoComplete="off">

                        {/* HEADER */}
                        <div className="form-header">
                            <span className="form-badge">
                                <span className="material-icons">note_add</span>
                                Novo Pedido
                            </span>
                            <h1 className="form-title">Criar Pedido</h1>
                            <p className="form-subtitle">
                                Preencha os dados do cliente e as informações do pedido.
                            </p>
                        </div>

                        {/* STEPPER */}
                        <div className="pedido-stepper">
                            <div className="pedido-step active">
                                <div className="step-circle">1</div>
                                <span>Identificação</span>
                            </div>
                            <div className="pedido-step-line" />
                            <div className="pedido-step">
                                <div className="step-circle">2</div>
                                <span>Produtos</span>
                            </div>
                            <div className="pedido-step-line" />
                            <div className="pedido-step">
                                <div className="step-circle">3</div>
                                <span>Finalização</span>
                            </div>
                        </div>

                        {/* DADOS DO CLIENTE */}
                        <section className="form-section">
                            <h2>Dados do Cliente</h2>
                            <p className="section-help">Informe os dados do cliente para este pedido.</p>

                            <div className="form-grid">

                                <div className="form-field full">
                                    <label htmlFor="clienteCadastrado">Cliente cadastrado</label>
                                    <select id="clienteCadastrado" value={form.clienteId ?? ""}
                                        onChange={selecionarCliente}>
                                        <option value="">Selecione um cliente ou preencha manualmente</option>
                                        {form.clienteId && !clienteSelecionadoNaLista && (
                                            <option value={form.clienteId}>{form.nomeCliente}</option>
                                        )}
                                        {clientes.map(cliente => (
                                            <option key={cliente[13]} value={cliente[13]}>{cliente[0]}</option>
                                        ))}
                                    </select>
                                    {estadoClientes === 'carregando' && <small>Carregando clientes…</small>}
                                    {estadoClientes === 'erro' && <small>Não foi possível carregar os clientes. Você pode preencher os dados manualmente.</small>}
                                    {estadoClientes === 'pronto' && !clientes.length && <small>Nenhum cliente ativo cadastrado.</small>}
                                    {form.logoCliente && (
                                        <img src={`/api/static/uploads/${encodeURIComponent(form.logoCliente)}`}
                                            alt={`Logo de ${form.nomeCliente}`} width={64} height={48}
                                            style={{ objectFit: 'contain' }} />
                                    )}
                                </div>

                                <div className="form-field full">
                                    <label htmlFor="nomeCliente">Nome do Cliente</label>
                                    <input
                                        id="nomeCliente"
                                        name="nomeCliente"
                                        type="text"
                                        placeholder="Digite o nome do cliente"
                                        value={form.nomeCliente}
                                        onChange={handleChange}
                                        required
                                    />
                                </div>

                                <div className="form-field">
                                    <label htmlFor="contato">Telefone</label>
                                    <input
                                        id="contato"
                                        name="contato"
                                        placeholder="(11) 99999-9999"
                                        value={form.contato}
                                        onChange={handleChange}
                                        inputMode="numeric"
                                    />
                                    {erroTelefone && (
                                        <span style={{ color: '#991b1b', fontSize: 12, marginTop: 4, display: 'block' }}>
                                            {erroTelefone}
                                        </span>
                                    )}
                                </div>

                                <div className="form-field">
                                    <label htmlFor="email">E-mail</label>
                                    <input
                                        id="email"
                                        name="email"
                                        type="email"
                                        placeholder="contato@empresa.com"
                                        value={form.email}
                                        onChange={handleChange}
                                    />
                                </div>

                            </div>
                        </section>

                        {/* LOGÍSTICA */}
                        <section className="form-section">
                            <h2>Detalhes Logísticos</h2>
                            <p className="section-help">Datas de início e entrega do pedido.</p>

                            <div className="form-grid">

                                <div className="form-field">
                                    <label htmlFor="dataPedido">Data do Pedido</label>
                                    <input
                                        id="dataPedido"
                                        name="dataPedido"
                                        type="date"
                                        value={form.dataPedido}
                                        onChange={handleChange}
                                        required
                                    />
                                </div>

                                <div className="form-field">
                                    <label htmlFor="prazoEntrega">Prazo de Entrega</label>
                                    <input
                                        id="prazoEntrega"
                                        name="prazoEntrega"
                                        type="date"
                                        value={form.prazoEntrega}
                                        onChange={handleChange}
                                        required
                                    />
                                </div>

                            </div>
                        </section>

                        {/* OBSERVAÇÕES */}
                        <section className="form-section">
                            <h2>Observações</h2>
                            <p className="section-help">Detalhes adicionais de personalização e do pedido.</p>

                            <div className="form-grid">

                                <div className="form-field full">
                                    <label htmlFor="obsGeral">Observações</label>
                                    <textarea
                                        id="obsGeral"
                                        name="obsGeral"
                                        placeholder="Detalhes adicionais do pedido..."
                                        value={form.obsGeral}
                                        onChange={handleChange}
                                    />
                                </div>

                            </div>
                        </section>

                        <div className="form-actions">
                            <button type="button" className="btn-page-sec" onClick={() => navigate('/pedidos')}>
                                Cancelar
                            </button>
                            <button type="submit" className="btn btn-add">
                                Continuar
                                <span className="material-icons" style={{ fontSize: 18, marginLeft: 6 }}>arrow_forward</span>
                            </button>
                        </div>

                    </form>
                </div>
            </div>
        </>
    );
}

export default NovoPedido;
