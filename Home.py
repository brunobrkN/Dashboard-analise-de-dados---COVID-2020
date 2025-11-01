import pandas as pd
import streamlit as st
import os, json
import altair as alt
import plotly.express as px

#Limpeza  e transformação dos dados da tabela covid - com base nos dados de covid disponbilizado nos sites oficiais do governo.
if not os.path.exists('databases/covid2020_mensal.csv'):
    covid_pt1 = pd.read_csv('databases/covid2020_pt1.csv', sep=';')
    covid_pt2 = pd.read_csv('databases/covid2020_pt2.csv', sep=';')
    covid_df = pd.concat([covid_pt1, covid_pt2])
    covid_df = covid_df.rename(
        columns={'data': 'Mês', 'regiao': 'Região', 'estado': 'Sigla', 'casosAcumulado': 'Total de casos',
                 'obitosAcumulado': 'Total de óbitos'})
    covid_df['Mês'] = pd.to_datetime(covid_df['Mês'])
    covid_df = covid_df[covid_df['municipio'].isnull()]
    covid_df = covid_df[covid_df['Região'] != 'Brasil']
    covid_df = covid_df[['Mês', 'Região', 'Sigla', 'Total de casos', 'Total de óbitos']]
    covid_df.set_index('Mês', inplace=True)
    covid_formatado = (covid_df.groupby(['Sigla', 'Região']).apply(
        lambda x: x.resample('M').agg({'Total de casos': 'max', 'Total de óbitos': 'max'})).reset_index())
    covid_formatado['Mês'] = covid_formatado['Mês'].dt.strftime('%m-%Y')
    covid_formatado.set_index('Mês', inplace=True)
    covid_formatado.to_csv('databases/covid2020_mensal.csv')

#Limpeza e transformação dos dados da tabela de população - IBGE
if not os.path.exists('databases/populacao_uf.csv'):
    populacao_df = pd.read_excel('databases/populacao.xlsx')
    populacao_df.rename(columns={'Unnamed: 1': 'Estado', 'Unnamed: 2': 'População estimada 2020'}, inplace=True)
    localidades_df = pd.read_json('databases/localidades.json')
    localidades_df = localidades_df[['sigla','nome']]
    localidades_df = localidades_df.rename(columns ={'sigla':'UF'})
    populacao_df_uf = pd.merge(populacao_df, localidades_df, left_on='Estado', right_on='nome', how='left')
    populacao_df_uf = populacao_df_uf[['Estado','UF','População estimada 2020']]
    populacao_df_uf = populacao_df_uf.dropna(how ='any')
    populacao_df_uf.set_index('UF', inplace=True)
    populacao_df_uf.sort_index(inplace=True)
    populacao_df_uf.to_csv('databases/populacao_uf.csv')

@st.cache_data()
def populacao():
    return pd.read_csv('databases/populacao_uf.csv', index_col=0)


@st.cache_data()
def covid():
    return pd.read_csv('databases/covid2020_mensal.csv', index_col=0)


@st.cache_data()
def get_total_mensal():
    """
    Retorna um dataframe com dados de covid mensais no Brasil.
    :return:
    """
    covid_data = covid()
    total_mensal = covid_data[['Total de casos', 'Total de óbitos']]
    total_mensal = total_mensal.groupby(total_mensal.index).sum()
    total_mensal = total_mensal.diff()
    total_mensal = total_mensal.reset_index()
    total_mensal['Mês'] = pd.to_datetime(total_mensal['Mês'])

    return total_mensal


@st.cache_data()
def get_metricas_totais():
    """
    Retorna as métricas totais de casos, óbitos, taxa de letalidade, casos por 100 mil habitantes e
    óbitos por 100 mil habitantes.
    :return:
    """
    covid_data = covid()
    covid_2020 = covid_data.loc['12-2020']

    casos_tot = covid_2020['Total de casos'].sum()
    obitos_tot = covid_2020['Total de óbitos'].sum()
    taxa_letal = obitos_tot / casos_tot
    populacao_total = populacao()['População estimada 2020'].sum()
    casos_100_mil = casos_tot / (
            populacao_total / 100000)
    obitos_100_mil = obitos_tot / (
            populacao_total / 100000)
    return casos_tot, obitos_tot, taxa_letal, casos_100_mil, obitos_100_mil


@st.cache_data()
def get_estadual_anual():
    """
    Retorna um dataframe com o total anual por estado
    :return:
    """
    covid_data = covid()
    return covid_data.groupby(['Sigla']).max()




#----------------------------------------------------------------------------------------------------------------------

st.set_page_config(layout='wide', page_title='Painel de monitoramento')
titulo = 'Painel de monitoramento COVID-19 no Brasil (2020)'
image,title = st.columns((5, 20))
with image:
    st.image('databases/covid_19.png', width=100)
with title:
    st.markdown(f'<h1 style="vertical-align: middle; display: inline-block;">{titulo}</h1>', unsafe_allow_html=True)

st.divider()
# Dados totais usando metric
casos_total, obitos_total, taxa_letalidade, casos_por_100mil, obitos_por_100mil = get_metricas_totais()

casos, obitos, letalidade, casos_100mil, obitos_100mil = st.columns(5)
casos.metric('Total de casos', f'{casos_total/1000000:.2f} Mi')
obitos.metric('Total de óbitos' , f'{obitos_total/1000:.0f} Mil')
letalidade.metric('Taxa de letalidade' , f'{taxa_letalidade*100:.2f}%')
casos_100mil.metric('Total de casos / 100mil' , f'{casos_por_100mil/1000:.2f}mil')
obitos_100mil.metric('Total de óbitos / 100mil' , f'{obitos_por_100mil:.2f}')

st.divider()

col1, col2 = st.columns(2)

col1 = col1.container(border=1,width=1000, height=600)
col2 = col2.container(border=1,width=1000, height=600)

with col1:
# Mapa de coroplético
    st.write("# Total de casos")

    por_estado_anual = get_estadual_anual().reset_index()

    with open('databases/br_states.json', 'r') as f:
        geojson = json.load(f)
    fig = px.choropleth(
        por_estado_anual,
        geojson=geojson,
        locations='Sigla',
        color='Total de casos',
        locationmode='geojson-id',
        scope='south america',
        color_continuous_scale="Blues",
        range_color=(por_estado_anual['Total de casos'].min(), por_estado_anual['Total de casos'].max()),
        hover_name='Sigla',

    )
    fig.update_geos(
        fitbounds="locations",
        visible=False,
        bgcolor="#0E1117"
    )
    fig.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0})
    st.plotly_chart(fig)

with col2:
# Gráfico de linhas (total/temporal)
    df_total_mensal = get_total_mensal()

    st.write("# Total de casos e óbitos por mês")

    base = alt.Chart(df_total_mensal).encode(
        alt.X('Mês:T', title='Ano e mês', axis=alt.Axis(format='%m-%Y')))

    line_casos = base.mark_line(color='lightBlue').encode(
        alt.Y('Total de casos:Q', axis=alt.Axis(title='Total de casos', titleColor='lightBlue'))
    )
    line_obitos = base.mark_line(color='blue').encode(
        alt.Y('Total de óbitos:Q', axis=alt.Axis(title='Total de óbitos', titleColor='blue', orient='right'))
    )
    alt_chart = alt.layer(line_casos, line_obitos).resolve_scale(y='independent')

    st.altair_chart(alt_chart)
