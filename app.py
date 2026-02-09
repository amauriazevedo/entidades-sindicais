# ================================
# BLOCO 1 - IMPORTS E CONFIGURAÇÃO
# ================================
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Mapa de Entidades Sindicais", layout="wide")

# ================================
# BLOCO 2 - CARREGAMENTO DOS DADOS
# ================================
@st.cache_data
def load_data():
    path = "EntidadesSindicais.xlsx"
    raw = pd.read_excel(path, header=None)
    header_row = None
    for i in range(len(raw)):
        if raw.iloc[i].astype(str).str.contains("CNPJ").any():
            header_row = i
            break
    df = pd.read_excel(path, header=header_row)
    return df

df = load_data()

st.title("📍 Mapa de Entidades Sindicais")

# ================================
# BLOCO 3 - FILTROS (SIDEBAR)
# ================================
st.sidebar.header("Filtros")

central = st.sidebar.selectbox(
    "Central Sindical",
    ["Todas"] + sorted(df["Central sindical"].dropna().unique().tolist())
)

confed = st.sidebar.selectbox(
    "Confederação",
    ["Todas"] + sorted(df["Confederacao"].dropna().unique().tolist())
)

# 🔎 Consulta por Federação (AGORA NA LATERAL)
st.sidebar.markdown("---")
st.sidebar.subheader("🔎 Consulta por Federação")

if "Federacao" in df.columns:
    lista_feds = sorted(df["Federacao"].dropna().unique().tolist())
    fed_sel = st.sidebar.selectbox("Selecione a Federação", ["Selecione..."] + lista_feds)
else:
    fed_sel = "Selecione..."

# ================================
# BLOCO 4 - FILTRO PRINCIPAL
# (VÍNCULO SOMENTE PELO CAMPO 'Confederacao')
# ================================
fdf = df.copy()

if central != "Todas":
    fdf = fdf[fdf["Central sindical"] == central]

if confed != "Todas":
    fdf = fdf[fdf["Confederacao"] == confed]

# ================================
# BLOCO 5 - TRATAMENTO DE FILIADOS
# ================================
if "Total de Sindicalizados / Filiados" in fdf.columns:
    fdf["Total de Sindicalizados / Filiados"] = (
        fdf["Total de Sindicalizados / Filiados"]
        .astype(str)
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False)
    )
    fdf["Total de Sindicalizados / Filiados"] = pd.to_numeric(
        fdf["Total de Sindicalizados / Filiados"], errors="coerce"
    ).fillna(0)
    total_filiados = int(fdf["Total de Sindicalizados / Filiados"].sum())
else:
    total_filiados = 0

# ================================
# BLOCO 6 - MÉTRICAS (CARDS)
# ================================
if "Grau" in fdf.columns:
    grau_norm = fdf["Grau"].astype(str).str.upper()
    total_federacoes = grau_norm.str.contains("FEDER", na=False).sum()
else:
    total_federacoes = 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Entidades", len(fdf))
col2.metric("Confederações", fdf["Confederacao"].nunique())
col3.metric("Federações", int(total_federacoes))
col4.metric("Total de Filiados", f"{total_filiados:,}".replace(",", "."))

# ================================
# BLOCO 7 - PREPARAÇÃO DO MAPA
# ================================
uf_coords = {
    "AC": (-8.77, -70.55), "AL": (-9.71, -35.73), "AP": (1.41, -51.77), "AM": (-3.07, -61.66),
    "BA": (-12.96, -38.51), "CE": (-3.71, -38.54), "DF": (-15.83, -47.86), "ES": (-19.19, -40.34),
    "GO": (-16.64, -49.31), "MA": (-2.55, -44.30), "MT": (-12.64, -55.42), "MS": (-20.51, -54.54),
    "MG": (-18.10, -44.38), "PA": (-5.53, -52.29), "PB": (-7.06, -35.55), "PR": (-24.89, -51.55),
    "PE": (-8.28, -35.07), "PI": (-8.28, -43.68), "RJ": (-22.84, -43.15), "RN": (-5.22, -36.52),
    "RS": (-30.01, -51.22), "RO": (-11.22, -62.80), "RR": (1.89, -61.22), "SC": (-27.33, -49.44),
    "SP": (-23.55, -46.64), "SE": (-10.90, -37.07), "TO": (-10.25, -48.25)
}

map_df = fdf.copy()

# Normaliza UF
if "UF da sede" in map_df.columns:
    map_df["UF_norm"] = map_df["UF da sede"].astype(str).str.strip().str.upper()
else:
    map_df["UF_norm"] = None

map_df["lat"] = map_df["UF_norm"].map(lambda x: uf_coords.get(x, (None, None))[0])
map_df["lon"] = map_df["UF_norm"].map(lambda x: uf_coords.get(x, (None, None))[1])

# Separa os que têm e não têm coordenadas
map_ok = map_df.dropna(subset=["lat", "lon"])
map_missing = map_df[map_df["lat"].isna() | map_df["lon"].isna()]

# Hover
if "Município" in map_ok.columns:
    map_ok["hover"] = map_ok["Denominação"].astype(str) + " - " + map_ok["Município"].astype(str)
else:
    map_ok["hover"] = map_ok["Denominação"].astype(str) + " (" + map_ok["UF_norm"].astype(str) + ")"

# ================================
# BLOCO 8 - MAPA
# ================================
st.subheader("🗺️ Distribuição Geográfica das Entidades")

st.markdown(f"**Entidades no filtro atual:** {len(fdf)}")
st.markdown(f"**Entidades exibidas no mapa:** {len(map_ok)}")

if len(map_missing) > 0:
    st.warning(f"⚠️ {len(map_missing)} entidades não aparecem no mapa por falta de UF válida ou UF não reconhecida.")

if len(map_ok) > 0 and "Total de Sindicalizados / Filiados" in map_ok.columns:
    fig = px.scatter_geo(
        map_ok,
        lat="lat",
        lon="lon",
        color="Total de Sindicalizados / Filiados",
        size="Total de Sindicalizados / Filiados",
        hover_name="hover",
        scope="south america",
        projection="natural earth",
        title="Distribuição das Entidades (tamanho e cor = nº de filiados)",
        size_max=40,
        color_continuous_scale="Viridis"
    )
    fig.update_layout(height=750)
    st.plotly_chart(fig, use_container_width=True, key="mapa_entidades")
else:
    st.info("Sem dados suficientes para exibir o mapa com os filtros atuais.")

# ================================
# BLOCO 9 - CONFEDERAÇÃO POR GRAU
# ================================
st.subheader("🏛️ Estrutura da Confederação (por Grau)")

if confed != "Todas" and "Grau" in fdf.columns:
    base_conf = fdf.copy()
    base_conf["Grau_norm"] = base_conf["Grau"].astype(str).str.strip().str.upper()

    federacoes = base_conf[base_conf["Grau_norm"].str.contains("FEDER", na=False)]
    sindicatos = base_conf[base_conf["Grau_norm"].str.contains("SIND", na=False)]

    st.markdown(f"### 🏛️ Federações vinculadas ({len(federacoes)})")
    st.dataframe(federacoes[["Denominação", "CNPJ", "UF da sede", "Grau"]], use_container_width=True)

    st.markdown(f"### 🏢 Sindicatos vinculados ({len(sindicatos)})")
    st.dataframe(sindicatos[["Denominação", "CNPJ", "UF da sede", "Grau"]], use_container_width=True)

else:
    st.info("Selecione uma Confederação e verifique se a coluna 'Grau' existe.")

# ================================
# BLOCO 10 - RESULTADO DA CONSULTA POR FEDERAÇÃO
# ================================
if fed_sel != "Selecione..." and "Federacao" in df.columns:
    st.subheader("🔎 Sindicatos da Federação Selecionada")

    sind_da_fed = df[df["Federacao"] == fed_sel]

    st.markdown(f"**Total de entidades encontradas:** {len(sind_da_fed)}")

    cols = ["Denominação", "CNPJ", "UF da sede", "Confederacao", "Grau"]
    cols = [c for c in cols if c in sind_da_fed.columns]

    st.dataframe(sind_da_fed[cols], use_container_width=True)

# ================================
# BLOCO 11 - TABELA GERAL
# ================================
st.subheader("📋 Entidades Filtradas (visão atual)")

st.markdown(f"**Total de entidades nesta visão:** {len(fdf)}")

cols_to_show = [
    "Denominação",
    "CNPJ",
    "UF da sede",
    "Central sindical",
    "Confederacao",
    "Federacao",
    "Grau",
    "Total de Sindicalizados / Filiados"
]

cols_to_show = [c for c in cols_to_show if c in fdf.columns]

st.dataframe(fdf[cols_to_show], use_container_width=True)
