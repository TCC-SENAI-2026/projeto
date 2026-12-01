import { useAvisos } from '../hooks/useAvisos';
import { mascaraTelefone, mascaraCpf, mascaraSalario } from '../utils/formatacao';
import { validarCpf, validarData, validarEmail } from '../utils/validacoes';
import FotoCaptura from "../components/FotoCaptura";
import Sidebar from "../components/Sidebar";
import { useNavigate, useParams } from "react-router-dom";
import { useEffect, useState } from "react";
import "../styles/padrao.css";
import "../styles/formulario.css";
import { api } from "../services/api";

const FORM_VAZIO = {
    nome: "", re: "", cpf: "", dataNascimento: "",
    telefone: "", email: "", endereco: "",
    nivelAcesso: "", dataContrato: "", salario: "",
    preferenciaNotificacoes: "email", status: "ativo"
};

function FormUsuario() {
    const { avisar } = useAvisos();

    const navigate = useNavigate();
    const { id } = useParams();          // vem de /formUsuario/:id (só existe na edição)
    const editando = Boolean(id);

    const [form, setForm] = useState(FORM_VAZIO);
    const [foto, setFoto] = useState(null);
    const [temFoto, setTemFoto] = useState(false);
    const [removerFoto, setRemoverFoto] = useState(false);
    const [fotoOcupada, setFotoOcupada] = useState(false);
    const [enviando, setEnviando] = useState(false);
    const [carregando, setCarregando] = useState(editando);
    const [senhaDefinida, setSenhaDefinida] = useState(true);

    // Na edição, busca o colaborador e preenche o formulário
    useEffect(() => {
        if (!editando) return;

        async function carregarColaborador() {
            try {
                const c = await api.get(`/editar-colaborador/${id}`);

                setForm({
                    nome: c.nome_completo || "",
                    re: c.re || "",
                    cpf: mascaraCpf(c.cpf),
                    dataNascimento: c.data_nascimento || "",
                    telefone: mascaraTelefone(c.telefone),
                    email: c.email || "",
                    endereco: c.endereco || "",
                    nivelAcesso: c.nivel_acesso || "",
                    dataContrato: c.data_contratacao || "",
                    salario: mascaraSalario(c.salario),
                    preferenciaNotificacoes: c.preferencia_notificacoes || "email",
                    status: c.ativo ? "ativo" : "inativo"
                });
                setSenhaDefinida(Boolean(c.senha_definida));
                setTemFoto(!!c.tem_foto);
            } catch {
                await avisar("Não foi possível carregar o colaborador.");
                navigate("/equipe");
            } finally {
                setCarregando(false);
            }
        }

        carregarColaborador();
    }, [id, editando, navigate, avisar]);

    function handleChange(e) {
        const { name, value } = e.target;
        const mascaras = { telefone: mascaraTelefone, cpf: mascaraCpf, salario: mascaraSalario };
        setForm({ ...form, [name]: mascaras[name] ? mascaras[name](value) : value });
    }

    async function handleSubmit(e) {
        e.preventDefault();
        if (fotoOcupada || enviando) return;

        // Mesmas regras do backend (backend/resources/validacoes.py), para avisar antes de enviar.
        if (!form.nome.trim()) {
            await avisar("Informe o nome do colaborador.");
            return;
        }
        if (!validarEmail(form.email)) {
            await avisar("E-mail inválido. Use o formato nome@empresa.com.");
            return;
        }
        if (form.cpf && !validarCpf(form.cpf)) {
            await avisar("CPF inválido. Confira os números digitados.");
            return;
        }
        if (form.dataContrato && !validarData(form.dataContrato)) {
            await avisar("Data de contratação inválida.");
            return;
        }

        setEnviando(true);

        const dados = new FormData();
        dados.append("nome_completo", form.nome);
        dados.append("cpf", form.cpf);
        dados.append("data_nascimento", form.dataNascimento);
        dados.append("telefone", form.telefone);
        dados.append("email", form.email);
        dados.append("endereco", form.endereco);
        dados.append("nivel_acesso", form.nivelAcesso);
        dados.append("data_contratacao", form.dataContrato);
        dados.append("salario", form.salario);
        dados.append("preferencia_notificacoes", form.preferenciaNotificacoes);
        dados.append("status", form.status);
        if (foto) dados.append("foto", foto);
        if (removerFoto) dados.append("remover_foto", "true");

        const url = editando
            ? `/editar-colaborador/${id}`
            : `/cadastrar-colaborador`;

        try {
            const resultado = await api.post(url, dados);

            await avisar(
                editando
                    ? "Colaborador atualizado!"
                    : resultado.aviso || "Colaborador cadastrado! O link para definir a senha foi enviado."
            );
            navigate("/equipe");
        } catch (erro) {
            await avisar(erro.message || "Erro ao salvar colaborador.");
        } finally {
            setEnviando(false);
        }
    }

    async function reenviarLink() {
        try {
            await api.post(`/reenviar-link/${id}`);
            await avisar("Link reenviado!");
        } catch (erro) {
            await avisar(erro.message || "Não foi possível reenviar o link.");
        }
    }

    if (carregando) {
        return (
            <>
                <Sidebar />
                <div className="container">
                    <div className="form-page-card">
                        <p className="form-subtitle">Carregando colaborador...</p>
                    </div>
                </div>
            </>
        );
    }

    return (
        <>
            <Sidebar />
            <div className="container">
                <div className="form-page-card">
                    <form onSubmit={handleSubmit} autoComplete="off">

                        <div className="form-header">
                            <span className="form-badge">
                                <span className="material-icons">badge</span>
                                {editando ? "Editar Colaborador" : "Novo Colaborador"}
                            </span>
                            <h1 className="form-title">
                                {editando ? "Edição de Colaborador" : "Cadastro de Colaborador"}
                            </h1>
                            <p className="form-subtitle">
                                Centralize os dados pessoais, profissionais e de acesso do colaborador.
                            </p>
                        </div>

                        <section className="form-section">
                            <h2>Foto do colaborador</h2>
                            <FotoCaptura nome={form.nome} arquivo={foto}
                                fotoAtual={editando && temFoto && !removerFoto ? `/api/colaboradores/${id}/foto` : ''}
                                onChange={arquivo => { setFoto(arquivo); setRemoverFoto(arquivo === null); }}
                                onOcupado={setFotoOcupada} disabled={enviando} />
                        </section>

                        <section className="form-section">
                            <h2>Dados Pessoais</h2>
                            <p className="section-help">Informações de identificação e contato do colaborador.</p>
                            <div className="form-grid">

                                <div className="form-field full">
                                    <label htmlFor="nome">Nome Completo</label>
                                    <input id="nome" name="nome" placeholder="Ex: João Silva" value={form.nome} onChange={handleChange} required />
                                </div>

                                {editando && (
                                    <div className="form-field">
                                        <label htmlFor="re">RE</label>
                                        <input id="re" value={form.re} readOnly />
                                    </div>
                                )}

                                <div className="form-field">
                                    <label htmlFor="cpf">CPF</label>
                                    <input id="cpf" name="cpf" inputMode="numeric" maxLength={14} placeholder="000.000.000-00" value={form.cpf} onChange={handleChange} />
                                </div>

                                <div className="form-field">
                                    <label htmlFor="dataNascimento">Data de Nascimento</label>
                                    <input id="dataNascimento" type="date" name="dataNascimento" value={form.dataNascimento} onChange={handleChange} />
                                </div>

                                <div className="form-field">
                                    <label htmlFor="telefone">Telefone</label>
                                    <input id="telefone" name="telefone" type="tel" inputMode="tel" maxLength={15} placeholder="(11) 99999-9999" value={form.telefone} onChange={handleChange} />
                                </div>

                                <div className="form-field full">
                                    <label htmlFor="email">E-mail</label>
                                    <input id="email" type="email" name="email" placeholder="colaborador@empresa.com" value={form.email} onChange={handleChange} />
                                </div>

                                <div className="form-field full">
                                    <label htmlFor="endereco">Endereço</label>
                                    <input id="endereco" name="endereco" placeholder="Ex: Rua das Flores, 123 — São Paulo" value={form.endereco} onChange={handleChange} />
                                </div>

                            </div>
                        </section>

                        <section className="form-section">
                            <h2>Dados Profissionais</h2>
                            <p className="section-help">Nível de Acesso, vínculo e remuneração do colaborador.</p>
                            <div className="form-grid">

                                <div className="form-field full">
                                    <label htmlFor="nivelAcesso">Nível de Acesso</label>
                                    <select id="nivelAcesso" name="nivelAcesso" value={form.nivelAcesso} onChange={handleChange}>
                                        <option value="">Selecione</option>
                                        <option value="administrativo">Administrativo</option>
                                        <option value="padrao">Padrão</option>
                                    </select>
                                </div>

                                <div className="form-field">
                                    <label htmlFor="dataContrato">Data de Contratação</label>
                                    <input id="dataContrato" type="date" name="dataContrato" value={form.dataContrato} onChange={handleChange} />
                                </div>

                                <div className="form-field">
                                    <label htmlFor="salario">Salário (R$)</label>
                                    <input id="salario" name="salario" inputMode="numeric" placeholder="Ex: 3.500,00" value={form.salario} onChange={handleChange} />
                                </div>

                            </div>
                        </section>

                        <section className="form-section">
                            <h2>Acesso ao Sistema</h2>
                            <p className="section-help">
                                {!editando
                                    ? "O colaborador receberá o RE gerado automaticamente e um link por e-mail para definir a senha em até 24 horas."
                                    : senhaDefinida
                                        ? "O colaborador já definiu a própria senha."
                                        : "O colaborador ainda não definiu a senha. Use \"Reenviar link\" para mandar um novo link."}
                            </p>
                            <div className="form-grid">

                                <div className="form-field">
                                    <p className="form-label-like">Status</p>
                                    <div className="status-toggle">
                                        <input type="radio" id="func_ativo_page" name="status" value="ativo" checked={form.status === "ativo"} onChange={handleChange} />
                                        <label htmlFor="func_ativo_page">Ativo</label>
                                        <input type="radio" id="func_inativo_page" name="status" value="inativo" checked={form.status === "inativo"} onChange={handleChange} />
                                        <label htmlFor="func_inativo_page">Inativo</label>
                                    </div>
                                </div>

                                <div className="form-field">
                                    <label htmlFor="preferenciaNotificacoes">
                                        Preferência de notificação
                                    </label>
                                    <select id="preferenciaNotificacoes" name="preferenciaNotificacoes"
                                            value={form.preferenciaNotificacoes} onChange={handleChange}>
                                        <option value="email">E-mail</option>
                                        <option value="sms">SMS</option>
                                        <option value="ambos">E-mail e SMS</option>
                                    </select>
                                </div>

                            </div>
                        </section>

                        <div className="form-actions">

                            {editando && !senhaDefinida && (
                                <button type="button" className="btn-page-sec" onClick={reenviarLink}>
                                    Reenviar link
                                </button>
                            )}
                            <button type="button" className="btn-page-sec" onClick={() => navigate("/equipe")}>Cancelar</button>
                            <button type="submit" className="btn btn-add" disabled={enviando || fotoOcupada}>
                                {enviando ? "Salvando..." : "Salvar"}
                            </button>
                        </div>

                    </form>
                </div>
            </div>
        </>
    );
}

export default FormUsuario;
