"""Regras de tratamento das bases TOA/ETA e consolidação da Base_Final.

Usado tanto pelo index.py (linha de comando) quanto pela página
"Atualizar Base" do Streamlit, para que os dois façam exatamente a
mesma coisa.
"""

import io
import os

import pandas as pd

# ==========================================
# CONFIGURACOES
# ==========================================

# Pasta com as planilhas de cada origem (todas as .xlsx dela são lidas)
PASTAS_ORIGEM = {
    "TOA": "TOA",
    "ETA": "ETA",
}

ARQUIVO_REFERENCIA = "tbDEPARA.xlsx"
ARQUIVO_FINAL = "Base_Final.xlsx"

ABA_ORIGEM = "Page 1"
ABA_REFERENCIA = "tbDEPARA"

# Colunas de cada origem -> nome padronizado na Base_Final
COLUNAS_ORIGEM = {
    "TOA": {
        "Recurso": "Recurso",
        "Tipo": "Tipo",
        "Status da Atividade": "Status",
        "Data": "Data Concluída",
    },
    "ETA": {
        "Recurso": "Recurso",
        "Tipo de Atividade": "Tipo",
        "Status": "Status",
        "Data Agendada para Execução": "Data Concluída",
    },
}

ORDEM_COLUNAS = [
    "Recurso",
    "Tipo",
    "Status",
    "Data Concluída",
    "Origem",
    "Dia Semana",
    "Tipo_Padronizado",
]

COLUNAS_DEPARA = ["COORD", "Supervisor", "CLASSIFICACAO"]

DIAS_SEMANA = {
    0: "seg",
    1: "ter",
    2: "qua",
    3: "qui",
    4: "sex",
    5: "sáb",
    6: "dom",
}

TECNICOS_IGNORAR = [
    "FABRICIO BARBOSA DE OLIVEIRA ANDRADE",
    "LUIZ BARRETO NOBRE NETO",
    "ROBERTO SOARES DE BRITO",
]


# ==========================================
# MAPEAMENTO DOS TIPOS
# ==========================================

MAPEAMENTO_TIPOS = {
    # --------------------------------------
    # INSTALACAO
    # --------------------------------------
    "Instalação Internet X Light": "Instalação",
    "Instalação Roteador": "Instalação",
    "Instalação SIP": "Instalação",
    "INS SDWAN": "Instalação",
    "Instalação Dados": "Instalação",
    "Instalação Dados Roteador": "Instalação",
    "Instalação DDR": "Instalação",
    "Instalação Internet X": "Instalação",
    # --------------------------------------
    # INTERNO
    # --------------------------------------
    "Almoxarifado": "Interno",
    "Checklist": "Interno",
    "Exame Periódico": "Interno",
    "Manutenção de Veículo": "Interno",
    "Planta Interna": "Interno",
    "Refeição": "Interno",
    "Reunião": "Interno",
    "Treinamento": "Interno",
    "Refeição120": "Interno",
    "Refeição60": "Interno",
    "Refeição90": "Interno",
    "Reunião Interna": "Interno",
    # --------------------------------------
    # MELHORIA
    # --------------------------------------
    "Backbone": "Melhoria",
    "INS Melhoria": "Melhoria",
    "Migração de Acesso": "Melhoria",
    "Migração de rede": "Melhoria",
    "Migração Transmissão": "Melhoria",
    "Instalação DGO": "Melhoria",
    "Instalação DGO (Serviço Duplado)": "Melhoria",
    # --------------------------------------
    # OUTRAS
    # --------------------------------------
    "Ampliação Equipamento": "Outras",
    "Apoio Técnico": "Outras",
    "Ativação Porta Switch": "Outras",
    "Ativação Porta Switch Router": "Outras",
    "Atividade Móvel": "Outras",
    "Facilidade GPON": "Outras",
    "Infra ARD": "Outras",
    "Infra ARD CORP": "Outras",
    "Instalação ARD Novo": "Outras",
    "Migração SW": "Outras",
    "Porta Switch/Router": "Outras",
    "Pré-Ins": "Outras",
    "REQ Atividade": "Outras",
    "Serviço Dados": "Outras",
    "SWT Comissionamento": "Outras",
    "Teste de Rede": "Outras",
    "Viabilidade Técnica": "Outras",
    "Alteração Reinstalação de Linha": "Outras",
    "Antecipação Automatizada": "Outras",
    "Atividade Duplada - Vistoria": "Outras",
    "Atividade Escritório": "Outras",
    # --------------------------------------
    # REFEICAO
    # --------------------------------------
    "Refeição L": "Refeição",
    # --------------------------------------
    # REPARO
    # --------------------------------------
    "Manutenção Corretiva": "Reparo",
    "Manutenção Preventiva": "Reparo",
    "Preventiva CORP": "Reparo",
    "Reparo Dados": "Reparo",
    "Reparo DDR": "Reparo",
    "Reparo Rede": "Reparo",
    "Reparo Roteador": "Reparo",
    "Reparo OSP": "Reparo",
    "REPARO DE CIRCUITO - ROTEADOR/AMBIENTE CLIENTE - ERB": "Reparo",
    "REPARO REDE - ERB / B2B AVANÇADO (SWT)": "Reparo",
    "REPARO REDE - ERB / B2B avançado (SWT) (SERVIÇO DUPLADO)": "Reparo",
    "REPARO REDE ERB - READEQUAÇÃO DE POSTE (SERVIÇO DUPLADO)": "Reparo",
    "REPARO REDE ERB - REPARO EM DGO (SERVIÇO DUPLADO)": "Reparo",
    # --------------------------------------
    # VISTORIA
    # --------------------------------------
    "Testes": "Vistoria",
    "Testes de Portas": "Vistoria",
    "Vistoria": "Vistoria",
    "Vistoria BBN": "Vistoria",
    "Vistoria CORP": "Vistoria",
    "Vistoria VIVO": "Vistoria",
    "VISTORIA/GOLDEN JUMPER/INTEGRAÇÃO CLIENTE": "Vistoria",
    # --------------------------------------
    # ATIVACAO
    # --------------------------------------
    "ATIVAÇÃO CIRCUITO GPON": "Ativação",
    "ATIVAÇÃO CIRCUITO GPON (SERVIÇO DUPLADO)": "Ativação",
    "ATIVAÇÃO DE CIRCUITO - ROTEADOR/AMBIENTE CLIENTE - ERB": "Ativação",
    "Teste RFC (CAMADA 2 e 3)": "Ativação",
    # --------------------------------------
    # CAPACITACAO
    # --------------------------------------
    "INSTALAÇÃO SWA - CAPACITAÇÃO DE SITE": "Capacitação",
    "INSTALAÇÃO SWA - CAPACITAÇÃO DE SITE (SERVIÇO DUPLADO)": "Capacitação",
    # --------------------------------------
    # CONSTRUCAO
    # --------------------------------------
    "Construção de rede para B2B/Site até 300m": "Construção",
    "Construção de rede para B2B/Site até 300m (Serviço Duplado)": "Construção",
    "INS Rede Lançamento": "Construção",
    # --------------------------------------
    # DESLOCAMENTO
    # --------------------------------------
    "DESLOCAMENTO ACIMA DE 100 KM": "Deslocamento",
    # --------------------------------------
    # DESCONEXAO
    # --------------------------------------
    "RETIRADA SWT / ROUTER": "Desconexão",
    "Desconexão de Serviços": "Desconexão",
    "Desconexão Fibra": "Desconexão",
    "Desinstalação Equipamento": "Desconexão",
    "Retirada Dados": "Desconexão",
    "Retirada Dados Roteador": "Desconexão",
    "Retirada DDR": "Desconexão",
    "Retirada Roteador": "Desconexão",
}

MAPEAMENTO_NORMALIZADO = {
    str(tipo).strip().casefold(): valor for tipo, valor in MAPEAMENTO_TIPOS.items()
}


class ErroBase(ValueError):
    """Erro de validação com mensagem pronta para mostrar ao usuário."""


# ==========================================
# FUNCOES AUXILIARES
# ==========================================


def padronizar_tipo(valor):

    if pd.isna(valor):
        return ""

    valor_limpo = str(valor).strip()

    if valor_limpo == "":
        return ""

    resultado = MAPEAMENTO_NORMALIZADO.get(valor_limpo.casefold())

    if resultado is not None:
        return resultado

    return "NÃO MAPEADO"


def normalizar_recurso(serie):

    return serie.fillna("").astype(str).str.strip().str.upper()


def converter_data(serie):

    return pd.to_datetime(serie, errors="coerce", dayfirst=True)


def _nome_aba(arquivo, aba_preferida):

    # Usa a aba esperada; se não existir, usa a primeira aba do arquivo.
    abas = pd.ExcelFile(arquivo, engine="openpyxl").sheet_names

    if hasattr(arquivo, "seek"):
        arquivo.seek(0)

    return aba_preferida if aba_preferida in abas else abas[0]


# ==========================================
# LEITURA E TRATAMENTO DAS BASES TOA / ETA
# ==========================================


def ler_base_origem(arquivo):
    """Lê o arquivo exportado (caminho ou arquivo enviado pelo Streamlit)."""

    aba = _nome_aba(arquivo, ABA_ORIGEM)

    # O export do TOA/ETA guarda o workbook.xml na raiz do .xlsx e o pandas
    # não o reconhece como Excel sozinho; por isso o engine é explícito.
    df = pd.read_excel(arquivo, sheet_name=aba, engine="openpyxl")

    df.columns = df.columns.astype(str).str.strip()

    return df


def colunas_faltando(df, origem):

    return [coluna for coluna in COLUNAS_ORIGEM[origem] if coluna not in df.columns]


def detectar_origem(df):
    """Retorna a origem cujas colunas estão todas presentes, ou None."""

    for origem in COLUNAS_ORIGEM:
        if not colunas_faltando(df, origem):
            return origem

    return None


def tratar_base(df, origem):
    """Seleciona, renomeia e padroniza as colunas de uma base TOA ou ETA."""

    if origem not in COLUNAS_ORIGEM:
        raise ErroBase(f"Origem inválida: {origem}. Use TOA ou ETA.")

    faltando = colunas_faltando(df, origem)

    if faltando:
        mensagem = (
            f"A base não tem as colunas esperadas para {origem}: "
            f"{', '.join(faltando)}."
        )

        origem_detectada = detectar_origem(df)

        if origem_detectada and origem_detectada != origem:
            mensagem += f" Ela parece ser uma base {origem_detectada}."

        raise ErroBase(mensagem)

    mapa = COLUNAS_ORIGEM[origem]

    base = df[list(mapa)].rename(columns=mapa).copy()

    base["Data Concluída"] = converter_data(base["Data Concluída"])

    base["Dia Semana"] = base["Data Concluída"].dt.dayofweek.map(DIAS_SEMANA)

    base["Origem"] = origem

    base["Tipo_Padronizado"] = base["Tipo"].apply(padronizar_tipo)

    return base[ORDEM_COLUNAS]


def listar_planilhas(pasta):
    """Caminhos das planilhas .xlsx da pasta, em ordem alfabética."""

    return [
        os.path.join(pasta, nome)
        for nome in sorted(os.listdir(pasta))
        # "~$" são os temporários que o Excel cria com a planilha aberta
        if nome.lower().endswith(".xlsx") and not nome.startswith("~$")
    ]


def ler_pasta_origem(pasta, origem):
    """Lê, trata e junta todas as planilhas de uma pasta.

    Linhas idênticas (em todas as colunas) que aparecem em mais de uma
    planilha entram uma vez só. Repetições dentro da mesma planilha são
    mantidas.

    Se alguma planilha tiver problema, nenhuma é aproveitada: a consolidação
    substitui os dias por inteiro, e um dia lido pela metade apagaria dados.

    Retorna (base, registros_por_arquivo, repetidos). A base é None se a
    pasta não tiver planilhas.
    """

    bases = []
    registros_por_arquivo = {}
    problemas = []

    for arquivo in listar_planilhas(pasta):

        try:
            bruta = ler_base_origem(arquivo)
            base = tratar_base(bruta, origem)
        except Exception as erro:
            problemas.append(f"- {arquivo}: {erro}")
            continue

        # Identifica a linha pela planilha original inteira, porque as poucas
        # colunas da Base_Final se repetem em atividades diferentes.
        base["_linha"] = pd.util.hash_pandas_object(
            bruta.sort_index(axis=1).astype(str), index=False
        )

        base["_ocorrencia"] = base.groupby("_linha").cumcount()

        bases.append(base)
        registros_por_arquivo[arquivo] = len(base)

    if problemas:
        raise ErroBase("Planilhas com problema:\n" + "\n".join(problemas))

    if not bases:
        return None, {}, 0

    juntas = pd.concat(bases, ignore_index=True)

    repetidas = juntas.duplicated(subset=["_linha", "_ocorrencia"])

    base_unica = juntas.loc[~repetidas, ORDEM_COLUNAS].reset_index(drop=True)

    return base_unica, registros_por_arquivo, int(repetidas.sum())


# ==========================================
# BASE DE REFERENCIA (tbDEPARA)
# ==========================================


def carregar_depara(arquivo=ARQUIVO_REFERENCIA):

    aba = _nome_aba(arquivo, ABA_REFERENCIA)

    referencia = pd.read_excel(arquivo, sheet_name=aba)

    referencia.columns = referencia.columns.astype(str).str.strip()

    faltando = [c for c in ["Nome"] + COLUNAS_DEPARA if c not in referencia.columns]

    if faltando:
        raise ErroBase(
            f"A tbDEPARA não tem as colunas esperadas: {', '.join(faltando)}."
        )

    # Na tbDEPARA: Nome = Recurso das bases TOA e ETA
    referencia = referencia[["Nome"] + COLUNAS_DEPARA].rename(
        columns={"Nome": "Recurso"}
    )

    referencia["Recurso"] = normalizar_recurso(referencia["Recurso"])

    referencia = referencia[referencia["Recurso"] != ""]

    return referencia.drop_duplicates(subset=["Recurso"], keep="last")


# ==========================================
# BASE FINAL EXISTENTE
# ==========================================


def carregar_base_final(arquivo=ARQUIVO_FINAL):

    base_antiga = pd.read_excel(arquivo)

    base_antiga.columns = base_antiga.columns.astype(str).str.strip()

    # As informações do DEPARA são preenchidas novamente na consolidação.
    base_antiga = base_antiga.drop(columns=COLUNAS_DEPARA, errors="ignore")

    if "Tipo_Padronizado" not in base_antiga.columns:
        base_antiga["Tipo_Padronizado"] = base_antiga["Tipo"].apply(padronizar_tipo)

    if "Data Concluída" in base_antiga.columns:
        base_antiga["Data Concluída"] = converter_data(base_antiga["Data Concluída"])

        base_antiga["Dia Semana"] = base_antiga["Data Concluída"].dt.dayofweek.map(
            DIAS_SEMANA
        )

    return base_antiga


def registros_no_periodo(base_antiga, base_nova):
    """Máscara dos registros da base antiga com a mesma origem e data de
    algum registro da base nova (são os que serão substituídos)."""

    datas_antigas = base_antiga["Data Concluída"].dt.normalize()

    mascara = pd.Series(False, index=base_antiga.index)

    for origem, grupo in base_nova.groupby("Origem"):

        datas_novas = grupo["Data Concluída"].dt.normalize().dropna().unique()

        mascara |= (base_antiga["Origem"] == origem) & datas_antigas.isin(datas_novas)

    return mascara


# ==========================================
# CONSOLIDACAO
# ==========================================


def consolidar(base_antiga, base_nova, base_referencia, substituir_periodo=True):
    """Junta a base antiga com a nova, aplica exclusões e o DEPARA.

    Com substituir_periodo=True, os registros antigos da mesma origem nas
    datas presentes na base nova são removidos antes de juntar. Assim,
    enviar a mesma base duas vezes não duplica os dados.

    Retorna (base_final, resumo).
    """

    registros_substituidos = 0

    if base_antiga is not None:

        if substituir_periodo:

            mascara = registros_no_periodo(base_antiga, base_nova)

            registros_substituidos = int(mascara.sum())

            base_antiga = base_antiga[~mascara]

        base_final = pd.concat([base_antiga, base_nova], ignore_index=True)

    else:

        base_final = base_nova.copy()

    # Recurso tratado antes das exclusões
    base_final["Recurso"] = normalizar_recurso(base_final["Recurso"])

    quantidade_antes_exclusao = len(base_final)

    base_final = base_final[~base_final["Recurso"].isin(TECNICOS_IGNORAR)]

    registros_ignorados = quantidade_antes_exclusao - len(base_final)

    base_final = base_final.reset_index(drop=True)

    # DEPARA
    base_final = base_final.merge(base_referencia, on="Recurso", how="left")

    colunas_finais = COLUNAS_DEPARA + ["Tipo_Padronizado"]

    outras_colunas = [c for c in base_final.columns if c not in colunas_finais]

    base_final = base_final[outras_colunas + colunas_finais]

    base_final["Data Concluída"] = converter_data(base_final["Data Concluída"])

    recursos_nao_encontrados = (
        base_final.loc[
            base_final["COORD"].isna() & (base_final["Recurso"] != ""), "Recurso"
        ]
        .drop_duplicates()
        .tolist()
    )

    tipos_nao_mapeados = sorted(
        base_nova.loc[base_nova["Tipo_Padronizado"] == "NÃO MAPEADO", "Tipo"]
        .dropna()
        .astype(str)
        .str.strip()
        .drop_duplicates()
        .tolist()
    )

    resumo = {
        "novos_por_origem": base_nova["Origem"].value_counts().to_dict(),
        "total_novos": len(base_nova),
        "registros_substituidos": registros_substituidos,
        "registros_ignorados": registros_ignorados,
        "total_final": len(base_final),
        "recursos_nao_encontrados": recursos_nao_encontrados,
        "tipos_nao_mapeados": tipos_nao_mapeados,
    }

    return base_final, resumo


# ==========================================
# SALVANDO
# ==========================================


def salvar_base_final(base_final, destino=ARQUIVO_FINAL):
    """Salva em um caminho ou em um buffer (BytesIO)."""

    with pd.ExcelWriter(
        destino,
        engine="openpyxl",
        date_format="DD/MM/YYYY",
        datetime_format="DD/MM/YYYY",
    ) as writer:

        base_final.to_excel(writer, index=False, sheet_name="Base")

        planilha = writer.sheets["Base"]

        coluna_data = base_final.columns.get_loc("Data Concluída") + 1

        for linha in range(2, len(base_final) + 2):
            planilha.cell(row=linha, column=coluna_data).number_format = "DD/MM/YYYY"


def base_final_em_bytes(base_final):

    buffer = io.BytesIO()

    salvar_base_final(base_final, buffer)

    return buffer.getvalue()
