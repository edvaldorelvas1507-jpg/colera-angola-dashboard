import io
import os
import time
from datetime import datetime

import altair as alt
import matplotlib
import pandas as pd
import streamlit as st
from fpdf import FPDF

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

st.set_page_config(page_title="Cólera em Angola 2025", page_icon="🩺", layout="wide")

# ---------- Modo de partilha (opcional) ----------
# Se a app for aberta com APP_SENHA, pede palavra-passe; com APP_VISITA=1 esconde os dados linha a linha.
SENHA = os.environ.get("APP_SENHA")
VISITA = os.environ.get("APP_VISITA") == "1"
if SENHA and not st.session_state.get("autenticado"):
    st.title("🔒 Cólera em Angola, 2025")
    tentativa = st.text_input("Palavra-passe", type="password")
    if tentativa:
        if tentativa == SENHA:
            st.session_state["autenticado"] = True
            st.rerun()
        st.error("Palavra-passe errada.")
    st.stop()

# ---------- Configuração ----------
RUTA_REAL = "dados/Colera_Angola_2025_limpa.xlsx"        # dados reais: ficam só no computador (não vão para o GitHub)
RUTA_DEMO = "demo_data/Colera_demo_sintetico.xlsx"      # dados sintéticos, públicos
DEMO = not os.path.exists(RUTA_REAL)
RUTA_EXCEL = RUTA_DEMO if DEMO else RUTA_REAL
HOJA = "Casos"
ORDEN_IDADE = ["0-4", "5-14", "15-24", "25-49", "50+"]
COLUNAS_TEXTO = ["Sexo", "Provincia", "Municipio", "Hospitalizado", "Desfecho",
                 "Desidratacao", "Fonte_Agua", "Defecacao", "Resultado_TDR"]


# ---------- Leitura do Excel ----------
# O ficheiro só se volta a ler quando a sua data de modificação muda.
# Essa data faz parte da "chave" da cache: se o Excel é guardado, a chave muda.
@st.cache_data(show_spinner="A ler o Excel...")
def cargar_excel(ruta, modificado):
    df = pd.read_excel(ruta, sheet_name=HOJA)
    for c in ["Data_Inicio_Sintomas", "Data_Notificacao"]:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    df = df.dropna(subset=["Data_Notificacao"]).reset_index(drop=True)
    for c in COLUNAS_TEXTO:
        df[c] = df[c].fillna("S/I").astype(str).str.strip()
    df["Idade"] = pd.to_numeric(df["Idade"], errors="coerce")
    # Colunas derivadas: assim uma linha nova no Excel não precisa de as preencher
    df["Obito"] = df["Desfecho"].str.contains("Óbito").astype(int)
    faixa = pd.cut(df["Idade"], bins=[-1, 4, 14, 24, 49, 200], labels=ORDEN_IDADE)
    df["Faixa_Etaria"] = faixa.astype(object).fillna("S/I")
    semana_iso = df["Data_Notificacao"].dt.isocalendar().week
    df["Semana_Epi"] = df["Semana_Epi"].fillna(semana_iso).astype(int)
    df["Mes"] = df["Data_Notificacao"].dt.strftime("%Y-%m")
    return df


# ---------- Atualização automática ----------
# Este "fragmento" corre sozinho de 5 em 5 segundos e só olha para a data do ficheiro.
# Se mudou, volta a executar a app inteira (st.rerun) e o Excel é relido.
@st.fragment(run_every=5)
def vigiar_excel():
    try:
        atual = os.path.getmtime(RUTA_EXCEL)
    except OSError:
        return
    if atual != st.session_state.get("mtime_visto"):
        st.rerun()


# ---------- Barra lateral: opções ----------
st.sidebar.title("🩺 Filtros")
auto = st.sidebar.toggle("Atualizar automaticamente quando o Excel mudar", value=True)
col_a, col_b = st.sidebar.columns(2)
recarregar = col_a.button("🔄 Recarregar", use_container_width=True)


def repor_filtros():
    for k in ["f_prov", "f_mun", "f_sexo", "f_idade", "f_desf", "f_hosp", "f_periodo", "f_fechas"]:
        st.session_state.pop(k, None)


col_b.button("↩️ Repor", on_click=repor_filtros, use_container_width=True)
if recarregar:
    st.cache_data.clear()
    st.rerun()

# ---------- Carregar dados ----------
try:
    modificado = os.path.getmtime(RUTA_EXCEL)
    df = cargar_excel(RUTA_EXCEL, modificado)
except Exception as erro:
    st.warning(f"Não consegui ler o Excel agora (talvez esteja a ser guardado). "
               f"A tentar de novo... ({erro})")
    time.sleep(3)
    st.rerun()
# Só depois de ler com sucesso guardamos a data "vista" e ligamos a vigilância
st.session_state["mtime_visto"] = modificado
if auto:
    vigiar_excel()

# ---------- Filtros ----------
def limpar_municipio():
    st.session_state.pop("f_mun", None)


provincias = st.sidebar.multiselect("Província", sorted(df["Provincia"].unique()),
                                    key="f_prov", placeholder="Todas", on_change=limpar_municipio)
base = df[df["Provincia"].isin(provincias)] if provincias else df
municipios = st.sidebar.multiselect("Município", sorted(base["Municipio"].unique()),
                                    key="f_mun", placeholder="Todos")
sexos = st.sidebar.multiselect("Sexo", sorted(df["Sexo"].unique()), key="f_sexo", placeholder="Todos")
idades = st.sidebar.multiselect("Faixa etária", ORDEN_IDADE, key="f_idade", placeholder="Todas")
desfechos = st.sidebar.multiselect("Desfecho", sorted(df["Desfecho"].unique()), key="f_desf", placeholder="Todos")
hospital = st.sidebar.selectbox("Hospitalizado", ["Todos", "Sim", "Não"], key="f_hosp")
periodo = st.sidebar.radio("Período (data de notificação)",
                           ["Todo o período", "Últimos 30 dias", "Últimas 12 semanas", "Personalizado"],
                           key="f_periodo")

ultima_data = df["Data_Notificacao"].max()
primeira_data = df["Data_Notificacao"].min()
f = df
if provincias:
    f = f[f["Provincia"].isin(provincias)]
if municipios:
    f = f[f["Municipio"].isin(municipios)]
if sexos:
    f = f[f["Sexo"].isin(sexos)]
if idades:
    f = f[f["Faixa_Etaria"].isin(idades)]
if desfechos:
    f = f[f["Desfecho"].isin(desfechos)]
if hospital != "Todos":
    f = f[f["Hospitalizado"] == hospital]
if periodo == "Últimos 30 dias":
    f = f[f["Data_Notificacao"] >= ultima_data - pd.Timedelta(days=29)]
elif periodo == "Últimas 12 semanas":
    f = f[f["Data_Notificacao"] >= ultima_data - pd.Timedelta(weeks=12)]
elif periodo == "Personalizado":
    intervalo = st.sidebar.date_input("Intervalo", value=(ultima_data - pd.Timedelta(days=30), ultima_data),
                                      min_value=primeira_data, max_value=ultima_data, key="f_fechas")
    if len(intervalo) == 2:
        f = f[f["Data_Notificacao"].between(pd.Timestamp(intervalo[0]), pd.Timestamp(intervalo[1]))]

descr = []
if provincias:
    descr.append("Província: " + ", ".join(provincias))
if municipios:
    descr.append("Município: " + ", ".join(municipios))
if sexos:
    descr.append("Sexo: " + ", ".join(sexos))
if idades:
    descr.append("Faixa etária: " + ", ".join(idades))
if desfechos:
    descr.append("Desfecho: " + ", ".join(desfechos))
if hospital != "Todos":
    descr.append("Hospitalizado: " + hospital)
if periodo != "Todo o período":
    descr.append("Período: " + periodo)

st.sidebar.caption(f"{len(f):,} de {len(df):,} casos com estes filtros".replace(",", " "))

# ---------- Cabeçalho ----------
st.title("🩺 Cólera em Angola, 2025")
if DEMO:
    st.warning("**Dados sintéticos de demonstração.** Gerados aleatoriamente com a estrutura de um registo real de "
               "notificação de cólera; os números não correspondem a casos reais.")
st.caption(
    f"Fonte: {os.path.basename(RUTA_EXCEL)} · Excel guardado às "
    f"{datetime.fromtimestamp(modificado):%H:%M:%S} · app atualizada às {datetime.now():%H:%M:%S}"
    + (" · a vigiar alterações" if auto else " · atualização automática desligada")
)

if f.empty:
    st.warning("Nenhum caso com estes filtros. Carrega em «Repor» na barra lateral.")
    st.stop()

# ---------- Indicadores ----------
casos = len(f)
obitos = int(f["Obito"].sum())
fim_f = f["Data_Notificacao"].max()
ultimos7 = int((f["Data_Notificacao"] >= fim_f - pd.Timedelta(days=6)).sum())
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Casos", f"{casos:,}".replace(",", " "))
k2.metric("Óbitos", f"{obitos:,}".replace(",", " "))
k3.metric("Letalidade", f"{obitos / casos * 100:.2f} %")
k4.metric("Hospitalizados", f"{(f['Hospitalizado'] == 'Sim').mean() * 100:.1f} %")
k5.metric("Idade mediana", f"{f['Idade'].median():.0f} anos")
k6.metric("Casos nos últimos 7 dias", f"{ultimos7:,}".replace(",", " "), help=f"7 dias até {fim_f:%d/%m/%Y}")


# ---------- Funções de gráfico ----------
def agrupar(dados, coluna):
    g = dados.groupby(coluna).agg(Casos=("Obito", "size"), Obitos=("Obito", "sum")).reset_index()
    g["Letalidade"] = (g["Obitos"] / g["Casos"] * 100).round(2)
    return g


def barras(dados, categoria, valor, ordem=None, horizontal=False, cor=None):
    if horizontal:
        graf = alt.Chart(dados).mark_bar().encode(
            y=alt.Y(f"{categoria}:N", sort=ordem or "-x", title=None),
            x=alt.X(f"{valor}:Q"),
            tooltip=[categoria, valor],
        )
    else:
        graf = alt.Chart(dados).mark_bar().encode(
            x=alt.X(f"{categoria}:N", sort=ordem or "-y", title=None),
            y=alt.Y(f"{valor}:Q"),
            tooltip=[categoria, valor] + ([cor] if cor else []),
        )
        if cor:
            graf = graf.encode(color=alt.Color(f"{cor}:N"), xOffset=f"{cor}:N")
    return graf.properties(height=380)


# ---------- Separadores ----------
nomes_abas = ["🧭 Painel", "📈 Curva epidémica", "🗺️ Geografia", "👥 Perfil", "💧 Fatores de risco",
              "🏥 Desfechos", "📊 Estatísticas", "📑 Informe"] + ([] if VISITA else ["📋 Dados"])
abas = st.tabs(nomes_abas)
t0, t1, t2, t3, t4, t5, t6, t7 = abas[:8]

with t0:
    st.caption("Visão geral numa só página. Os filtros estão na barra lateral à esquerda.")
    with st.container(border=True):
        st.markdown("**Curva epidémica: casos por semana epidemiológica**")
        sem_p = f.groupby("Semana_Epi").size().reset_index(name="Casos")
        st.altair_chart(
            alt.Chart(sem_p).mark_bar().encode(
                x=alt.X("Semana_Epi:O", title="Semana epidemiológica"), y=alt.Y("Casos:Q"),
                tooltip=["Semana_Epi", "Casos"]).properties(height=260),
            width="stretch")

    p1, p2 = st.columns(2)
    with p1:
        with st.container(border=True):
            st.markdown("**Casos por província (10 primeiras)**")
            g = agrupar(f, "Provincia").sort_values("Casos", ascending=False).head(10)
            st.altair_chart(barras(g, "Provincia", "Casos", horizontal=True).properties(height=300),
                            width="stretch")
    with p2:
        with st.container(border=True):
            st.markdown("**Desfecho dos casos**")
            g = agrupar(f, "Desfecho")
            st.altair_chart(
                alt.Chart(g).mark_arc(innerRadius=60).encode(
                    theta=alt.Theta("Casos:Q"),
                    color=alt.Color("Desfecho:N", scale=alt.Scale(
                        domain=["Alta", "Internado", "Óbito comunitário", "Óbito hospitalar"],
                        range=["#8fa8c0", "#4c78a8", "#f2a0a0", "#d62728"])),
                    tooltip=["Desfecho", "Casos"]).properties(height=300),
                width="stretch")

    p3, p4 = st.columns(2)
    with p3:
        with st.container(border=True):
            st.markdown("**Casos por faixa etária e sexo**")
            g = f.groupby(["Faixa_Etaria", "Sexo"]).size().reset_index(name="Casos")
            st.altair_chart(
                barras(g, "Faixa_Etaria", "Casos", ordem=ORDEN_IDADE + ["S/I"], cor="Sexo").properties(height=300),
                width="stretch")
    with p4:
        with st.container(border=True):
            st.markdown("**Letalidade por faixa etária (%)**")
            g = agrupar(f, "Faixa_Etaria")
            letal_geral = obitos / casos * 100
            barras_l = alt.Chart(g).mark_bar().encode(
                x=alt.X("Faixa_Etaria:N", sort=ORDEN_IDADE + ["S/I"], title=None),
                y=alt.Y("Letalidade:Q", title="Letalidade (%)"),
                color=alt.condition(f"datum.Letalidade > {letal_geral}", alt.value("#d62728"), alt.value("#8fb8e8")),
                tooltip=["Faixa_Etaria", "Casos", "Obitos", "Letalidade"])
            linha_l = alt.Chart(pd.DataFrame({"y": [letal_geral]})).mark_rule(
                strokeDash=[5, 4], color="gray").encode(y="y:Q")
            st.altair_chart((barras_l + linha_l).properties(height=300), width="stretch")
            st.caption(f"Linha tracejada: letalidade geral ({letal_geral:.2f} %). Vermelho: acima da geral.")

    p5, p6 = st.columns(2)
    with p5:
        with st.container(border=True):
            st.markdown("**Fonte de água (sem contar «S/I»)**")
            agua = f[f["Fonte_Agua"] != "S/I"]
            if agua.empty:
                st.info("Sem casos com informação de água.")
            else:
                g = agrupar(agua, "Fonte_Agua")
                st.altair_chart(barras(g, "Fonte_Agua", "Casos", horizontal=True).properties(height=300),
                                width="stretch")
    with p6:
        with st.container(border=True):
            st.markdown("**Idade por província (10 com mais casos)**")
            ip = f.groupby("Provincia").agg(Casos=("Idade", "size"), Media=("Idade", "mean"),
                                            Desvio=("Idade", "std"), Mediana=("Idade", "median"))
            ip = ip.sort_values("Casos", ascending=False).head(10).round(1).reset_index()
            ip.columns = ["Província", "Casos", "Média", "Desvio", "Mediana"]
            st.dataframe(ip, hide_index=True, width="stretch", height=300)

    with st.container(border=True):
        st.markdown("**Pontos principais**")
        casos_sem = f.groupby("Semana_Epi").size()
        n_prov = f["Provincia"].value_counts()
        st.markdown(f"- A curva epidémica atinge o pico na semana **{casos_sem.idxmax()}**, "
                    f"com **{casos_sem.max()}** casos.")
        st.markdown(f"- A província com mais casos é **{n_prov.index[0]}**, "
                    f"com **{n_prov.iloc[0] / casos * 100:.1f} %** do total.")
        fx = agrupar(f[f["Faixa_Etaria"] != "S/I"], "Faixa_Etaria")
        fx = fx[fx["Casos"] >= 30]
        if not fx.empty:
            pior = fx.sort_values("Letalidade", ascending=False).iloc[0]
            st.markdown(f"- A faixa etária **{pior['Faixa_Etaria']}** tem a maior letalidade "
                        f"(**{pior['Letalidade']:.1f} %**), contra **{obitos / casos * 100:.1f} %** no conjunto "
                        f"(só faixas com pelo menos 30 casos).")

with t1:
    st.subheader("Curva epidémica")
    c1, c2, c3 = st.columns(3)
    unidade = c1.radio("Unidade de tempo", ["Semana epidemiológica", "Dia", "Mês"], horizontal=True, key="ev_unidade")
    colorir = c2.selectbox("Colorir por", ["Nada", "Desfecho", "Sexo", "Faixa etária", "Província"], key="ev_cor")
    tipo_graf = c3.radio("Gráfico", ["Barras (curva epidémica)", "Linha"], horizontal=True, key="ev_tipo")
    coluna = {"Semana epidemiológica": "Semana_Epi", "Mês": "Mes", "Dia": "Data_Notificacao"}[unidade]
    campo_cor = {"Desfecho": "Desfecho", "Sexo": "Sexo", "Faixa etária": "Faixa_Etaria",
                 "Província": "Provincia"}.get(colorir)
    dados_ev = f
    if campo_cor == "Provincia":
        top8 = f["Provincia"].value_counts().head(8).index
        dados_ev = f.assign(Provincia=f["Provincia"].where(f["Provincia"].isin(top8), "Outras"))
    chaves = [coluna] + ([campo_cor] if campo_cor else [])
    serie = dados_ev.groupby(chaves).size().reset_index(name="Casos")
    tipo = "T" if coluna == "Data_Notificacao" else "O"
    eixo_x = alt.X(f"{coluna}:{tipo}", title=unidade)
    dicas = chaves + ["Casos"]
    if tipo_graf.startswith("Barras"):
        graf = alt.Chart(serie).mark_bar().encode(x=eixo_x, y=alt.Y("Casos:Q"), tooltip=dicas)
    else:
        graf = alt.Chart(serie).mark_line(point=True).encode(x=eixo_x, y=alt.Y("Casos:Q"), tooltip=dicas)
    if campo_cor:
        graf = graf.encode(color=alt.Color(f"{campo_cor}:N"))
    st.altair_chart(graf.properties(height=420), width="stretch")
    pico = f.groupby("Semana_Epi").size()
    st.caption(f"Pico: semana epidemiológica {pico.idxmax()} com {pico.max()} casos.")

with t2:
    c1, c2, c3 = st.columns(3)
    nivel = c1.radio("Nível", ["Província", "Município"], horizontal=True)
    medida = c2.selectbox("Medida", ["Casos", "Óbitos", "Letalidade (%)"])
    topo = c3.slider("Quantos mostrar", 5, 30, 15)
    coluna = "Provincia" if nivel == "Província" else "Municipio"
    g = agrupar(f, coluna)
    nome = {"Casos": "Casos", "Óbitos": "Obitos", "Letalidade (%)": "Letalidade"}[medida]
    if nome == "Letalidade":
        minimo = st.slider("Mínimo de casos (para a letalidade ser fiável)", 1, 200, 30)
        g = g[g["Casos"] >= minimo]
    g = g.sort_values(nome, ascending=False).head(topo)
    st.altair_chart(barras(g, coluna, nome, horizontal=True), width="stretch")

with t3:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Casos por faixa etária e sexo")
        g = f.groupby(["Faixa_Etaria", "Sexo"]).size().reset_index(name="Casos")
        st.altair_chart(barras(g, "Faixa_Etaria", "Casos", ordem=ORDEN_IDADE + ["S/I"], cor="Sexo"),
                        width="stretch")
    with c2:
        st.subheader("Letalidade por faixa etária (%)")
        g = agrupar(f, "Faixa_Etaria")
        st.altair_chart(barras(g, "Faixa_Etaria", "Letalidade", ordem=ORDEN_IDADE + ["S/I"]),
                        width="stretch")

with t4:
    opcoes = {"Fonte de água": "Fonte_Agua", "Local de defecação": "Defecacao",
              "Nível de desidratação": "Desidratacao", "Teste rápido (TDR)": "Resultado_TDR"}
    c1, c2 = st.columns([2, 1])
    escolha = c1.selectbox("Fator", list(opcoes))
    sem_si = c2.checkbox("Excluir «S/I» (sem informação)", value=True)
    coluna = opcoes[escolha]
    dados = f[f[coluna] != "S/I"] if sem_si else f
    g = agrupar(dados, coluna).sort_values("Casos", ascending=False)
    esq, dir_ = st.columns(2)
    with esq:
        st.altair_chart(barras(g, coluna, "Casos", horizontal=True), width="stretch")
    with dir_:
        st.dataframe(g.rename(columns={"Obitos": "Óbitos", "Letalidade": "Letalidade (%)"}),
                     hide_index=True, width="stretch")

with t5:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Desfecho dos casos")
        st.altair_chart(barras(agrupar(f, "Desfecho"), "Desfecho", "Casos", horizontal=True), width="stretch")
    with c2:
        st.subheader("Hospitalizados")
        st.altair_chart(barras(agrupar(f, "Hospitalizado"), "Hospitalizado", "Casos", horizontal=True),
                        width="stretch")


def texto_resumo(dados, zona):
    n = len(dados)
    mortes = int(dados["Obito"].sum())
    linhas = [
        f"RESUMO: {zona}",
        f"Período: {dados['Data_Notificacao'].min():%d/%m/%Y} a {dados['Data_Notificacao'].max():%d/%m/%Y}",
        f"Casos: {n} | Óbitos: {mortes} | Letalidade: {mortes / n * 100:.2f} %",
        f"Idade: média {dados['Idade'].mean():.1f} anos, desvio padrão {dados['Idade'].std():.1f}, "
        f"mediana {dados['Idade'].median():.0f}",
        f"Sexo feminino: {(dados['Sexo'] == 'Feminino').mean() * 100:.1f} % | "
        f"Hospitalizados: {(dados['Hospitalizado'] == 'Sim').mean() * 100:.1f} %",
        f"Províncias afetadas: {dados['Provincia'].nunique()} | Municípios afetados: {dados['Municipio'].nunique()}",
    ]
    top_mun = dados["Municipio"].value_counts().head(3)
    linhas.append("Municípios com mais casos: " + ", ".join(f"{m} ({c})" for m, c in top_mun.items()))
    semanas = dados["Semana_Epi"].value_counts()
    linhas.append(f"Semana epidemiológica com mais casos: S{semanas.idxmax()} ({semanas.max()} casos)")
    for rotulo, col in [("Fonte de água mais frequente", "Fonte_Agua"), ("Local de defecação mais frequente", "Defecacao")]:
        validos = dados.loc[dados[col] != "S/I", col]
        if len(validos):
            linhas.append(f"{rotulo} (sem contar S/I): {validos.value_counts().idxmax()}")
    return "\n".join(linhas)


def L(texto):
    """As fontes base do PDF só aceitam latin-1 (acentos portugueses incluídos)."""
    return str(texto).encode("latin-1", "replace").decode("latin-1")


def gerar_pdf(dados, filtros, titulo, autor, modificado):
    n = len(dados)
    mortes = int(dados["Obito"].sum())
    pdf = FPDF()
    pdf.set_auto_page_break(True, 15)
    pdf.add_page()

    def secao(texto):
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, L(texto), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)

    def tabela(cabecalho, linhas):
        pdf.set_font("Helvetica", "", 9)
        with pdf.table(first_row_as_headings=True) as t:
            r = t.row()
            for h in cabecalho:
                r.cell(L(h))
            for linha in linhas:
                r = t.row()
                for v in linha:
                    r.cell(L(v))
        pdf.set_font("Helvetica", "", 10)

    pdf.set_font("Helvetica", "B", 17)
    pdf.multi_cell(0, 9, L(titulo), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    info = (f"Gerado em {datetime.now():%d/%m/%Y %H:%M}" + (f" | Autor: {autor}" if autor else "")
            + f" | Fonte: {os.path.basename(RUTA_EXCEL)} (guardado em {datetime.fromtimestamp(modificado):%d/%m/%Y %H:%M})")
    pdf.multi_cell(0, 5, L(info), new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 5, L("Filtros: " + ("; ".join(filtros) if filtros else "nenhum (todos os casos)")),
                   new_x="LMARGIN", new_y="NEXT")

    secao("1. Indicadores principais")
    hosp = (dados["Hospitalizado"] == "Sim").mean() * 100
    fem = (dados["Sexo"] == "Feminino").mean() * 100
    for linha in [
        f"Período das notificações: {dados['Data_Notificacao'].min():%d/%m/%Y} a {dados['Data_Notificacao'].max():%d/%m/%Y}",
        f"Casos: {n} | Óbitos: {mortes} | Letalidade: {mortes / n * 100:.2f} %",
        f"Idade: média {dados['Idade'].mean():.1f} anos (desvio padrão {dados['Idade'].std():.1f}), mediana {dados['Idade'].median():.0f}",
        f"Sexo feminino: {fem:.1f} % | Hospitalizados: {hosp:.1f} %",
        f"Províncias afetadas: {dados['Provincia'].nunique()} | Municípios afetados: {dados['Municipio'].nunique()}",
    ]:
        pdf.multi_cell(0, 6, L(linha), new_x="LMARGIN", new_y="NEXT")

    secao("2. Curva epidémica (casos por semana epidemiológica)")
    sem = dados.groupby("Semana_Epi").agg(Casos=("Obito", "size"), Obitos=("Obito", "sum"))
    sem = sem.reindex(range(int(sem.index.min()), int(sem.index.max()) + 1), fill_value=0)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.bar(sem.index, sem["Casos"] - sem["Obitos"], color="#3b78b5", label="Casos sem óbito")
    ax.bar(sem.index, sem["Obitos"], bottom=sem["Casos"] - sem["Obitos"], color="#c0392b", label="Óbitos")
    ax.set_xlabel("Semana epidemiológica")
    ax.set_ylabel("Casos")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    pdf.image(buf, w=180)
    pdf.multi_cell(0, 5, L(f"Pico na semana {sem['Casos'].idxmax()} com {sem['Casos'].max()} casos."),
                   new_x="LMARGIN", new_y="NEXT")

    secao("3. Províncias com mais casos")
    g = agrupar(dados, "Provincia").sort_values("Casos", ascending=False).head(10)
    idade_prov = dados.groupby("Provincia")["Idade"].mean()
    tabela(["Província", "Casos", "Óbitos", "Letalidade (%)", "Idade média"],
           [[r.Provincia, r.Casos, r.Obitos, f"{r.Letalidade:.2f}", f"{idade_prov[r.Provincia]:.1f}"]
            for r in g.itertuples()])

    secao("4. Municípios com mais casos")
    g = agrupar(dados, "Municipio").sort_values("Casos", ascending=False).head(10)
    tabela(["Município", "Casos", "Óbitos", "Letalidade (%)"],
           [[r.Municipio, r.Casos, r.Obitos, f"{r.Letalidade:.2f}"] for r in g.itertuples()])

    secao("5. Faixa etária")
    g = agrupar(dados, "Faixa_Etaria").set_index("Faixa_Etaria")
    ordem = [x for x in ORDEN_IDADE + ["S/I"] if x in g.index]
    tabela(["Faixa etária", "Casos", "Óbitos", "Letalidade (%)"],
           [[x, g.loc[x, "Casos"], g.loc[x, "Obitos"], f"{g.loc[x, 'Letalidade']:.2f}"] for x in ordem])

    secao("6. Fatores de risco (sem contar «S/I»)")
    for rotulo, col in [("Fonte de água", "Fonte_Agua"), ("Local de defecação", "Defecacao")]:
        validos = dados.loc[dados[col] != "S/I", col]
        if len(validos):
            cont = validos.value_counts().head(5)
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(0, 6, L(rotulo), new_x="LMARGIN", new_y="NEXT")
            tabela([rotulo, "Casos", "% dos casos com informação"],
                   [[k, v, f"{v / len(validos) * 100:.1f}"] for k, v in cont.items()])

    pdf.ln(4)
    if DEMO:
        pdf.set_font("Helvetica", "B", 9)
        pdf.multi_cell(0, 5, L("ATENÇÃO: dados sintéticos de demonstração, não correspondem a casos reais."),
                       new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "I", 8)
    pdf.multi_cell(0, 4, L("Letalidade = óbitos / casos notificados. S/I = sem informação. "
                           "Dados de notificação; podem conter atrasos e subnotificação."),
                   new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


with t6:
    st.subheader("Estatísticas descritivas (com os filtros atuais)")
    dias = f.groupby("Data_Notificacao").size()
    dias = dias.reindex(pd.date_range(dias.index.min(), dias.index.max()), fill_value=0)
    semanas = f.groupby("Semana_Epi").size()
    semanas = semanas.reindex(range(int(semanas.index.min()), int(semanas.index.max()) + 1), fill_value=0)
    nomes = ["Média", "Desvio padrão", "Mediana", "Mínimo", "Máximo"]

    def estat(serie):
        return [serie.mean(), serie.std(), serie.median(), serie.min(), serie.max()]

    tabela = pd.DataFrame({"Idade (anos)": estat(f["Idade"]),
                           "Casos por dia": estat(dias),
                           "Casos por semana": estat(semanas)}, index=nomes).round(2)
    st.dataframe(tabela, width="stretch")
    st.caption("Os «casos por dia/semana» contam também os dias e semanas sem casos (valor 0).")

    st.subheader("Tabela por província ou município")
    c1, c2 = st.columns(2)
    nivel2 = c1.radio("Nível da tabela", ["Província", "Município"], horizontal=True, key="nivel_tab")
    minimo2 = c2.slider("Mínimo de casos", 1, 200, 1, key="min_tab")
    col2 = "Provincia" if nivel2 == "Província" else "Municipio"
    g = f.groupby(col2).agg(
        Casos=("Obito", "size"),
        Obitos=("Obito", "sum"),
        Idade_media=("Idade", "mean"),
        Idade_desvio=("Idade", "std"),
        Idade_mediana=("Idade", "median"),
        Hospitalizados=("Hospitalizado", lambda x: (x == "Sim").mean() * 100),
        Feminino=("Sexo", lambda x: (x == "Feminino").mean() * 100),
    ).reset_index()
    g["Letalidade"] = g["Obitos"] / g["Casos"] * 100
    g = g[g["Casos"] >= minimo2].sort_values("Casos", ascending=False)
    g = g[[col2, "Casos", "Obitos", "Letalidade", "Idade_media", "Idade_desvio", "Idade_mediana",
           "Hospitalizados", "Feminino"]].round(2)
    g.columns = [nivel2, "Casos", "Óbitos", "Letalidade (%)", "Idade média", "Desvio padrão idade",
                 "Idade mediana", "Hospitalizados (%)", "Sexo feminino (%)"]
    st.dataframe(g, hide_index=True, width="stretch")
    st.download_button("⬇️ Descarregar esta tabela em CSV", g.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"colera_por_{col2.lower()}.csv", mime="text/csv")

    st.subheader("Resumo em texto de uma zona")
    zonas = ["Todos os casos (filtros atuais)"] + sorted(f["Provincia"].unique())
    zona = st.selectbox("Zona", zonas, key="zona_resumo")
    if st.button("📄 Gerar resumo", type="primary"):
        dados_zona = f if zona == zonas[0] else f[f["Provincia"] == zona]
        st.session_state["resumo"] = texto_resumo(dados_zona, zona)
    if "resumo" in st.session_state:
        st.code(st.session_state["resumo"], language=None)
        st.download_button("⬇️ Descarregar resumo (.txt)", st.session_state["resumo"].encode("utf-8"),
                           file_name="resumo_colera.txt", mime="text/plain")

with t7:
    st.subheader("Informe em PDF")
    st.write("O informe usa **os filtros atuais** da barra lateral: "
             + ("; ".join(descr) if descr else "sem filtros (todos os casos)") + ".")
    titulo = st.text_input("Título do informe", "Informe epidemiológico: cólera em Angola, 2025")
    autor = st.text_input("Autor (opcional)", "")
    if st.button("📑 Gerar informe", type="primary"):
        with st.spinner("A gerar o PDF..."):
            st.session_state["pdf"] = gerar_pdf(f, descr, titulo, autor, modificado)
    if "pdf" in st.session_state:
        st.success("Informe pronto.")
        st.download_button("⬇️ Descarregar informe (PDF)", st.session_state["pdf"],
                           file_name="informe_colera.pdf", mime="application/pdf")

if not VISITA:
    with abas[8]:
        st.subheader("Últimos 10 registos do Excel (as últimas linhas do ficheiro)")
        st.dataframe(df.tail(10), hide_index=True, width="stretch")
        st.subheader("Casos com os filtros atuais")
        st.dataframe(f, hide_index=True, width="stretch")
        st.download_button("⬇️ Descarregar estes casos em CSV", f.to_csv(index=False).encode("utf-8-sig"),
                           file_name="colera_filtrado.csv", mime="text/csv")
