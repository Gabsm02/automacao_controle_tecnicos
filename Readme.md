# 📊 Automação Controle de Técnicos

Projeto desenvolvido em Python para automatizar a consolidação e análise de atividades técnicas provenientes das bases TOA e ETA.

A aplicação realiza o tratamento dos dados, padroniza as informações, consulta dados complementares em uma base DE/PARA e gera uma base consolidada utilizada por um dashboard interativo desenvolvido com Streamlit e Plotly.

---

## 🎯 Objetivo

Centralizar as informações operacionais dos técnicos em uma única base e disponibilizar uma visão gerencial e interativa da operação.

O projeto permite acompanhar:

- Quantidade total de atividades
- Quantidade de técnicos
- Atividades concluídas
- Taxa de conclusão
- Atividades por técnico
- Atividades por coordenador
- Atividades por supervisor
- Atividades por tipo
- Atividades por status
- Atividades por origem
- Atividades por classificação
- Atividades por dia da semana
- Quantidade diária de atividades por técnico
- Pontuação e valor por técnico (Caderno B2B)
- Presença diária dos técnicos (força de trabalho)

---

## ⚙️ Funcionamento

O projeto possui duas etapas principais:

### 1. Tratamento e consolidação dos dados

O script principal lê as bases:

- Todas as planilhas `.xlsx` da pasta `TOA/`
- Todas as planilhas `.xlsx` da pasta `ETA/`
- `tbDEPARA.xlsx`

As planilhas podem ter qualquer nome. Linhas idênticas em mais de uma planilha entram uma vez só. Se alguma planilha estiver com problema, o script informa qual é e não altera a `Base_Final.xlsx`.

Os dados são tratados e consolidados no arquivo:

`Base_Final.xlsx`

Durante o processamento, o sistema:

1. Lê todas as planilhas das pastas TOA e ETA
2. Seleciona somente as colunas necessárias
3. Padroniza os nomes das colunas
4. Converte as datas
5. Calcula automaticamente o dia da semana
6. Identifica a origem da atividade como TOA ou ETA
7. Mantém o histórico da base consolidada
8. Consulta a base `tbDEPARA`
9. Relaciona `Recurso` com `Nome`
10. Adiciona:
   - COORD
   - Supervisor
   - CLASSIFICACAO
11. Gera/atualiza `Base_Final.xlsx`

As regras de tratamento ficam em `processamento.py` e são as mesmas para o `index.py` e para a página **Atualizar Base** do Streamlit.

Ao adicionar uma base, os registros já existentes **da mesma origem nas mesmas datas** são substituídos pelos novos. Assim, enviar a mesma base duas vezes (ou uma versão corrigida) não duplica os dados.

### Atualizando pelo Streamlit

Qualquer pessoa com acesso ao dashboard pode atualizar a base, sem rodar o `index.py`:

1. Abra a página **Atualizar Base** no menu lateral
2. Escolha a origem (**TOA** ou **ETA**)
3. Envie o arquivo `.xlsx` exportado
4. Confira o resumo (registros, técnicos, período) e clique em **Processar e salvar**

A página mostra os recursos que não estão na `tbDEPARA` e os tipos não mapeados, guarda um backup da versão anterior em `backups/` (últimas 10) e permite baixar a `Base_Final.xlsx` atualizada.

> A gravação só é permanente se o Streamlit rodar em uma máquina com disco fixo (PC ou servidor da equipe). No Streamlit Community Cloud o disco é temporário e a base volta à versão do GitHub quando o app reinicia.

---

## 📊 Dashboard

O dashboard foi desenvolvido utilizando Streamlit e Plotly.

O dashboard lê automaticamente:

`Base_Final.xlsx`

e disponibiliza filtros e gráficos interativos.

### Filtros disponíveis

- Técnico
- Tipo
- Origem
- COORD
- Supervisor
- Status
- Classificação
- Dia da Semana

Também existe uma busca rápida pelo nome do técnico.

---

## 📈 Indicadores

O painel apresenta indicadores como:

- 📋 Total de registros
- 👷 Total de técnicos
- ✅ Atividades concluídas
- ⏳ Outros status
- 📈 Taxa de conclusão

- 🏆 Pontuação
- 💰 Valor
- 🙋 Presença (força de trabalho)

Todos os indicadores são atualizados automaticamente conforme os filtros selecionados.

---

## 🏆 Pontuação e Valor

A pontuação e o valor de cada atividade vêm da aba `Planilha1` do arquivo `Caderno B2B_tempo.xlsx`, relacionando a coluna `Tipo` da `Base_Final.xlsx` (sem diferenciar maiúsculas e acentos).

- Somente atividades com status `Concluída` pontuam
- Tipos marcados como `NA` no caderno não geram pontuação nem valor
- A média por dia (`Pontuação/Dia` e `Valor/Dia`) considera as datas da força de trabalho e os dias com status `ATIVO`

---

## 🗓️ Presença Diária

A presença vem de todos os arquivos `PRODUÇÃO B2B-*.xlsx` da pasta do projeto. Para incluir um novo mês, basta colocar a planilha na pasta (por exemplo, `PRODUÇÃO B2B-JANEIRO.xlsx`).

O nome da aba pode variar: o painel usa toda aba que tenha as colunas `RESUMO CARGO` e `Nome` e uma coluna por data.

O painel mostra a quantidade de técnicos por status em cada dia (ATIVO, FOLGA, FÉRIAS, ATESTADO, SOBRE AVISO, BH) e uma matriz técnico x data com o status do dia e a pontuação obtida.

---

## 👷 Análise dos Técnicos por Coordenador

Ao selecionar um coordenador no filtro `COORD`, o dashboard permite analisar os técnicos pertencentes à coordenação selecionada.

A visualização apresenta a quantidade de atividades de cada técnico por data.

Exemplo:

| Técnico | 01/10/2026 | 02/10/2026 | 03/10/2026 | Total |
|---|---:|---:|---:|---:|
| Técnico A | 8 | 5 | 7 | 20 |
| Técnico B | 6 | 9 | 4 | 19 |
| Técnico C | 3 | 5 | 6 | 14 |

Isso permite acompanhar a distribuição diária das atividades dentro de cada coordenação.

---

## 🗂️ Estrutura esperada

```text
automacao_controle_tecnicos/
│
├── index.py
├── processamento.py
├── dashboard.py
├── pages/
│   └── 1_Atualizar_Base.py
├── requirements.txt
├── README.md
│
├── TOA/
│   └── (planilhas .xlsx do TOA)
├── ETA/
│   └── (planilhas .xlsx do ETA)
├── tbDEPARA.xlsx
├── Base_Final.xlsx
├── Caderno B2B_tempo.xlsx
└── PRODUÇÃO B2B-*.xlsx (uma ou mais por mês)