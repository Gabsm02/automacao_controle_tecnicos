import os

import pandas as pd

from processamento import (
    ARQUIVO_FINAL,
    ARQUIVO_REFERENCIA,
    PASTAS_ORIGEM,
    TECNICOS_IGNORAR,
    ErroBase,
    carregar_base_final,
    carregar_depara,
    consolidar,
    ler_pasta_origem,
    salvar_base_final,
)

# As regras de tratamento ficam em processamento.py e são as mesmas usadas
# pela página "Atualizar Base" do Streamlit.


# ==========================================
# 1. LENDO E TRATANDO AS PASTAS TOA E ETA
# ==========================================

bases_novas = []

for origem, pasta in PASTAS_ORIGEM.items():

    os.makedirs(pasta, exist_ok=True)

    try:
        base, registros_por_arquivo, repetidos = ler_pasta_origem(pasta, origem)
    except ErroBase as erro:
        raise SystemExit(f"{erro}\n\nA {ARQUIVO_FINAL} não foi alterada.")

    if base is None:
        print(f"Nenhuma planilha .xlsx na pasta {pasta}. Pulando {origem}.")
        continue

    print(f"{origem}: {len(registros_por_arquivo)} planilha(s)")
    for arquivo, quantidade in registros_por_arquivo.items():
        print(f"- {arquivo}: {quantidade} registros")
    if repetidos:
        print(f"  Linhas repetidas entre planilhas, ignoradas: {repetidos}")
    print()

    bases_novas.append(base)

if not bases_novas:
    raise SystemExit(
        "Nenhuma planilha encontrada. Coloque as bases .xlsx nas pastas: "
        f"{', '.join(PASTAS_ORIGEM.values())}."
    )

base_nova = pd.concat(bases_novas, ignore_index=True)


# ==========================================
# 2. BASE FINAL EXISTENTE
# ==========================================

if os.path.exists(ARQUIVO_FINAL):
    print("Base_Final encontrada.")
    base_antiga = carregar_base_final(ARQUIVO_FINAL)
else:
    print("Base_Final ainda não existe.")
    print("Criando uma nova Base_Final...")
    base_antiga = None


# ==========================================
# 3. CONSOLIDANDO E SALVANDO
# ==========================================

base_final, resumo = consolidar(
    base_antiga, base_nova, carregar_depara(ARQUIVO_REFERENCIA)
)

salvar_base_final(base_final, ARQUIVO_FINAL)


# ==========================================
# 4. RESULTADO
# ==========================================

print()
print("=" * 60)
print("BASE ATUALIZADA COM SUCESSO!")
print("=" * 60)

print()
print("REGISTROS ADICIONADOS")
print("-" * 60)
for origem in ("TOA", "ETA"):
    print(f"{origem}: {resumo['novos_por_origem'].get(origem, 0)}")
print(f"Total novos: {resumo['total_novos']}")
print(
    "Registros antigos substituídos (mesma origem e data): "
    f"{resumo['registros_substituidos']}"
)

print()
print("TECNICOS IGNORADOS")
print("-" * 60)
for tecnico in TECNICOS_IGNORAR:
    print(f"- {tecnico}")
print()
print(f"Registros removidos dos técnicos ignorados: {resumo['registros_ignorados']}")

print()
print("BASE FINAL")
print("-" * 60)
print(f"Total de registros: {resumo['total_final']}")

print()
print("DEPARA")
print("-" * 60)
print(f"Recursos não encontrados: {len(resumo['recursos_nao_encontrados'])}")
if resumo["recursos_nao_encontrados"]:
    print()
    print("Recursos que não existem na tbDEPARA:")
    for recurso in resumo["recursos_nao_encontrados"]:
        print(f"- {recurso}")

print()
print("TIPO PADRONIZADO")
print("-" * 60)
print(f"Tipos novos não mapeados: {len(resumo['tipos_nao_mapeados'])}")
if resumo["tipos_nao_mapeados"]:
    print()
    print("Tipos que precisam ser adicionados ao mapeamento:")
    for tipo in resumo["tipos_nao_mapeados"]:
        print(f"- {tipo}")
else:
    print("Todos os novos tipos foram mapeados com sucesso!")

print()
print("=" * 60)
print(f"Arquivo salvo: {ARQUIVO_FINAL}")
print("Formato das datas: DD/MM/AAAA")
print("=" * 60)
