function SelectOpcoes({ label, groups = [], options = [], value, onChange, manterValorSalvo = false }) {
    return (
        <div className="form-field">
            <label>{label}</label>
            <select value={value} onChange={onChange}>
                <option value="">Selecione</option>
                {manterValorSalvo && value && !options.includes(value) && (
                    <option value={value} disabled>{value.replace(/\s*\([^)]*\)/g, "").trim()}</option>
                )}
                {options.map(opcao => (
                    <option key={opcao} value={opcao}>{opcao}</option>
                ))}
                {groups.map(g => (
                    <optgroup key={g.group} label={g.group}>
                        {g.options.map(o => (
                            <option key={o} value={o}>{o}</option>
                        ))}
                    </optgroup>
                ))}
            </select>
        </div>
    );
}

export default SelectOpcoes;
