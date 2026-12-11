import os
import shutil
import threading
from datetime import datetime

import streamlit as st

from processamento import (
    ARQUIVO_FINAL,
    ARQUIVO_REFERENCIA,
    ErroBase,
    base_final_em_bytes,
    carregar_base_final,
    carregar_depara,
    consolidar,
    detectar_origem,
    ler_base_origem,
    registros_no_periodo,
    salvar_base_final,
    tratar_base,
)

PASTA_BACKUP = "backups"
MAX_BACKUPS = 10
ARQUIVO_TEMPORARIO = "Base_Final.salvando.xlsx"


st.set_page_config(page_title="Atualizar Base", page_icon="🔄", layout="wide")

st.title("🔄 Atualizar Base")

st.caption(
    "Envie a base exportada do TOA ou do ETA. Ela passa pelo mesmo tratamento "
    "do index.py e é adicionada à Base_Final.xlsx usada pelo dashboard."
)


# =========================================================
# AUXILIARES
# =========================================================


@st.cache_resource
def trava_gravacao():

    # Uma única trava para todas as sessões: evita que duas pessoas
    # gravem a Base_Final ao mesmo tempo e uma apague o envio da outra.
    return threading.Lock()


def versao_arquivo(caminho):

    try:
        return os.path.getmtime(caminho)
    except OSError:
        return None


@st.cache_data(show_spinner="Lendo a Base_Final atual...")
def base_final_atual(versao):

    if versao is None:
        return None

    return carregar_base_final(ARQUIVO_FINAL)


def fazer_backup():

    if not os.path.exists(ARQUIVO_FINAL):
        return None

    os.makedirs(PASTA_BACKUP, exist_ok=True)

    carimbo = datetime.now().strftime("%Y%m%d_%H%M%S")

    destino = os.path.join(PASTA_BACKUP, f"Base_Final_{carimbo}.xlsx")

    shutil.copy2(ARQUIVO_FINAL, destino)

    backups = sorted(
        nome
        for nome in os.listdir(PASTA_BACKUP)
        if nome.startswith("Base_Final_") and nome.endswith(".xlsx")
    )

    for antigo in backups[:-MAX_BACKUPS]:
        os.remove(os.path.join(PASTA_BACKUP, antigo))

    return destino


def gravar_base_final(base_final):

    # Grava em um arquivo temporário e só depois troca pelo definitivo,
    # para o dashboard nunca ler uma planilha pela metade.
    try:
        salvar_base_final(base_final, ARQUIVO_TEMPORARIO)
        os.replace(ARQUIVO_TEMPORARIO, ARQUIVO_FINAL)
    finally:
        if os.path.exists(ARQUIVO_TEMPORARIO):
            os.remove(ARQUIVO_TEMPORARIO)


def formatar_data(valor):

    return valor.strftime("%d/%m/%Y")


# =========================================================
# 1. ORIGEM E ARQUIVO
# =========================================================

coluna_origem, coluna_arquivo = st.columns([1, 3])

with coluna_origem:
    origem = st.radio("De onde é a base?", ["TOA", "ETA"], horizontal=True)

with coluna_arquivo:
    arquivo = st.file_uploader(f"Base {origem} (.xlsx)", type=["xlsx"])

if arquivo is None:
    st.info("Selecione a origem e envie o arquivo exportado para começar.")
    st.stop()

try:
    base_bruta = ler_base_origem(arquivo)
except Exception as erro:
    st.error(f"Não foi possível ler o arquivo: {erro}")
    st.stop()

origem_detectada = detectar_origem(base_bruta)

if origem_detectada and origem_detectada != origem:
    st.warning(
        f"Você marcou **{origem}**, mas as colunas do arquivo são de uma base "
        f"**{origem_detectada}**. Confira a origem selecionada."
    )

try:
    base_nova = tratar_base(base_bruta, origem)
except ErroBase as erro:
    st.error(str(erro))
    st.stop()


# =========================================================
# 2. CONFERENCIA DA BASE ENVIADA
# =========================================================

st.subheader("Conferência da base enviada")

datas_validas = base_nova["Data Concluída"].dropna()
datas_invalidas = int(base_nova["Data Concluída"].isna().sum())

m1, m2, m3 = st.columns(3)

m1.metric("Registros", f"{len(base_nova):,}".replace(",", "."))
m2.metric("Técnicos", base_nova["Recurso"].nunique())

if datas_validas.empty:
    m3.metric("Período", "-")
else:
    m3.metric(
        "Período",
        f"{formatar_data(datas_validas.min())} a {formatar_data(datas_validas.max())}",
    )

if datas_invalidas:
    st.warning(
        f"{datas_invalidas} registro(s) estão sem data ou com data inválida. "
        "Eles serão adicionados, mas não aparecem nos filtros de período."
    )

with st.expander("Ver primeiras linhas tratadas"):
    st.dataframe(base_nova.head(50), width="stretch", hide_index=True)


# =========================================================
# 3. tbDEPARA
# =========================================================

if os.path.exists(ARQUIVO_REFERENCIA):

    fonte_depara = ARQUIVO_REFERENCIA

    st.caption(f"tbDEPARA: usando o arquivo `{ARQUIVO_REFERENCIA}` do servidor.")

else:

    fonte_depara = st.file_uploader(
        "tbDEPARA.xlsx não encontrada no servidor. Envie a tbDEPARA:",
        type=["xlsx"],
    )

    if fonte_depara is None:
        st.stop()


# =========================================================
# 4. OPCOES E PROCESSAMENTO
# =========================================================

substituir = st.checkbox(
    f"Substituir os registros {origem} já existentes nas mesmas datas (recomendado)",
    value=True,
    help=(
        "Remove da Base_Final os registros desta origem nas datas que aparecem "
        "no arquivo enviado antes de adicionar os novos. Assim, enviar a mesma "
        "base duas vezes (ou uma versão corrigida) não duplica os dados."
    ),
)

try:
    base_antiga_previa = base_final_atual(versao_arquivo(ARQUIVO_FINAL))
except Exception as erro:
    st.error(f"Erro ao ler a {ARQUIVO_FINAL} atual: {erro}")
    st.stop()

if base_antiga_previa is None:

    st.info(f"{ARQUIVO_FINAL} ainda não existe. Ela será criada com esta base.")

else:

    ja_existentes = int(registros_no_periodo(base_antiga_previa, base_nova).sum())

    if ja_existentes and substituir:
        st.info(
            f"A Base_Final já tem **{ja_existentes}** registro(s) {origem} nessas "
            "datas. Eles serão substituídos pelos do arquivo enviado."
        )
    elif ja_existentes:
        st.warning(
            f"A Base_Final já tem **{ja_existentes}** registro(s) {origem} nessas "
            "datas. Sem a substituição, eles ficarão **duplicados**."
        )

if st.button("Processar e salvar", type="primary"):

    with st.spinner("Processando... isso pode levar alguns segundos."):

        with trava_gravacao():

            try:
                # Lê de novo dentro da trava: outra pessoa pode ter salvo
                # a Base_Final enquanto esta tela estava aberta.
                base_antiga = base_final_atual(versao_arquivo(ARQUIVO_FINAL))

                base_final, resumo = consolidar(
                    base_antiga,
                    base_nova,
                    carregar_depara(fonte_depara),
                    substituir_periodo=substituir,
                )
            except ErroBase as erro:
                st.error(str(erro))
                st.stop()
            except Exception as erro:
                st.error(f"Erro ao processar: {erro}")
                st.stop()

            salvo = False

            try:
                backup = fazer_backup()
                gravar_base_final(base_final)
                salvo = True
            except PermissionError:
                st.error(
                    f"Não foi possível salvar: a {ARQUIVO_FINAL} está aberta em "
                    "outro programa (ex.: Excel). Feche o arquivo e processe de "
                    "novo, ou baixe a base abaixo."
                )
            except Exception as erro:
                st.error(f"Erro ao salvar a {ARQUIVO_FINAL}: {erro}")

        if salvo:
            with open(ARQUIVO_FINAL, "rb") as f:
                conteudo = f.read()
        else:
            conteudo = base_final_em_bytes(base_final)

    st.session_state["resultado_atualizacao"] = {
        "arquivo": arquivo.name,
        "origem": origem,
        "salvo": salvo,
        "backup": backup if salvo else None,
        "resumo": resumo,
        "conteudo": conteudo,
    }


# =========================================================
# 5. RESULTADO
# =========================================================

resultado = st.session_state.get("resultado_atualizacao")

if resultado and resultado["arquivo"] == arquivo.name:

    resumo = resultado["resumo"]

    st.divider()

    if resultado["salvo"]:
        st.success(
            f"Base {resultado['origem']} adicionada! O dashboard já mostra os "
            "dados novos (atualize a página dele)."
        )
        if resultado["backup"]:
            st.caption(f"Backup da versão anterior: `{resultado['backup']}`")

    r1, r2, r3, r4 = st.columns(4)

    r1.metric("Registros adicionados", resumo["total_novos"])
    r2.metric("Antigos substituídos", resumo["registros_substituidos"])
    r3.metric("Removidos (técnicos ignorados)", resumo["registros_ignorados"])
    r4.metric("Total na Base_Final", f"{resumo['total_final']:,}".replace(",", "."))

    nao_encontrados = resumo["recursos_nao_encontrados"]
    nao_mapeados = resumo["tipos_nao_mapeados"]

    c1, c2 = st.columns(2)

    with c1:
        if nao_encontrados:
            st.warning(
                f"{len(nao_encontrados)} recurso(s) não existem na tbDEPARA "
                "(ficarão sem COORD, Supervisor e Classificação)."
            )
            st.dataframe(
                {"Recurso": nao_encontrados},
                width="stretch",
                hide_index=True,
            )
        else:
            st.success("Todos os recursos foram encontrados na tbDEPARA.")

    with c2:
        if nao_mapeados:
            st.warning(
                f"{len(nao_mapeados)} tipo(s) novos não mapeados. Eles precisam "
                "ser adicionados ao MAPEAMENTO_TIPOS em processamento.py."
            )
            st.dataframe(
                {"Tipo": nao_mapeados},
                width="stretch",
                hide_index=True,
            )
        else:
            st.success("Todos os novos tipos foram mapeados.")

    st.download_button(
        "⬇️ Baixar Base_Final.xlsx",
        data=resultado["conteudo"],
        file_name=ARQUIVO_FINAL,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        on_click="ignore",
    )
