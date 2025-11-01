import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px
import Home as home

st.set_page_config(layout='wide', page_title='Visão detalhada')
titulo = 'Painel de monitoramento COVID-19 no Brasil (2020)'
image,title = st.columns((5, 20))
with image:
    st.image('databases/covid_19.png', width=100)
with title:
    st.markdown(f'<h1 style="vertical-align: middle; display: inline-block;">{titulo}</h1>', unsafe_allow_html=True)

@st.cache_data()
def get_estadual_popualacional():
    """
    Retorna um dataframe com a junção das tabelas de dados da população e total anual por estado.
    :return:
    """
    estadual_anual = home.get_estadual_anual()
    populacao_data = home.populacao()
    return pd.merge(estadual_anual, populacao_data, left_on='Sigla', right_on='UF', how='right')


@st.cache_data()
def get_df_bolhas():
    """
    Retorna um dataframe com todos os dados necessários para criação do gráfico de bolhas.
    :return:
    """
    estadual_com_populacao = get_estadual_popualacional()
    estadual_com_populacao['Total de casos por 100 mil'] = estadual_com_populacao['Total de casos']/(estadual_com_populacao['População estimada 2020']/100000)
    estadual_com_populacao['Total de óbitos por 100 mil'] = estadual_com_populacao['Total de óbitos']/(estadual_com_populacao['População estimada 2020']/100000)
    estadual_com_populacao = estadual_com_populacao.drop(columns=['Total de casos','Total de óbitos','Região'])
    return estadual_com_populacao


@st.cache_data()
def get_df_regional_anual():
    """
    Retorna um dataframe com o total de casos e óbitos por região.
    :return:
    """
    total_por_regiao = home.get_estadual_anual().groupby(['Região']).sum()
    total_por_regiao = total_por_regiao.reset_index()
    return total_por_regiao


@st.cache_data()
def get_df_regional_mensal():
    """
    Retorna um dataframe com o total mensal por região.
    :return:
    """
    total_mensal_por_estado = home.covid()
    total_mensal_por_estado = total_mensal_por_estado.groupby(['Mês', 'Região', 'Sigla'])['Total de casos'].sum().reset_index()
    total_mensal_por_estado['Mês'] = pd.to_datetime(total_mensal_por_estado['Mês'], format='%m-%Y')
    total_mensal_por_estado = total_mensal_por_estado.groupby(['Mês', 'Região']).sum()
    total_mensal_por_estado['Total de casos'] = total_mensal_por_estado.groupby(['Região'])['Total de casos'].diff()
    return total_mensal_por_estado


tab1, tab2 = st.tabs(['Gráfico de comparação de escala','Visão geral por estado/região'])

with tab1:
    empty1, col2, empty3 = st.columns(3)
    with col2:

        # Diagrama de bolhas - total de casos/total de óbitos (por 100mil) + população (size)

        st.markdown(' ## Diagrama de bolhas ')
        tableau20_colors = [
            '#1f77b4', '#aec7e8', '#ff7f0e', '#ffbb78', '#2ca02c', '#98df8a',
            '#d62728', '#ff9896', '#9467bd', '#c5b0d5', '#8c564b', '#c49c94',
            '#e377c2', '#f7b6d2', '#7f7f7f', '#c7c7c7', '#bcbd22', '#dbdb8d',
            '#17becf', '#9edae5'
        ]
        df_bolhas = get_df_bolhas()
        estados = df_bolhas['Estado'].unique().tolist()
        selection = st.segmented_control(label='Selecione os estados para exibição', options=df_bolhas['Estado'], default=df_bolhas['Estado'],
                                         selection_mode='multi')
        df_bolhas_filtrado = df_bolhas[df_bolhas['Estado'].isin(selection)]

        cores_fixas = tableau20_colors[:len(estados)]
        mapa_cores = {estado: cor for estado, cor in zip(estados, cores_fixas)}
        color_scale = alt.Scale(
            domain=estados,
            range=cores_fixas,
            scheme='tableau20'
        )

        base = alt.Chart(df_bolhas_filtrado).mark_circle().encode(
            x='Total de óbitos por 100 mil:Q',
            y='Total de casos por 100 mil:Q',
            color=alt.Color('Estado', scale=color_scale),
            size=alt.Size('População estimada 2020:Q', scale=alt.Scale(range=[500, 2000])),

            tooltip=['Total de óbitos por 100 mil', 'Total de casos por 100 mil', 'População estimada 2020', 'Estado']
        ).properties( width=900, height=550).interactive()
        st.altair_chart(base, use_container_width=False)

with tab2:

    # Gráfico de pizza - proporção por região

    col1, col2= st.columns(2)
    with col1:
        st.markdown(' ### Proporção por região')

        df_regional = get_df_regional_anual()

        circle_chart = px.pie(
            df_regional,
            values = 'Total de casos',
            names = 'Região'
        )
        st.plotly_chart(circle_chart, use_container_width=False)
    with col2:

        # Gráfico de linhas - total de casos no Brasil detalhado (2020)

        st.markdown(' ### Total de casos - detalhado')

        total_mensal = home.get_total_mensal()

        base = alt.Chart(total_mensal).encode(
            alt.X('Mês:T', title='Ano e mês', axis=alt.Axis(format='%m-%Y')))

        line_casos = base.mark_line(color='lightBlue', point = True).encode(
            alt.Y('Total de casos:Q', axis=alt.Axis(title='Total de casos', titleColor='lightBlue'))
        )
        line_obitos = base.mark_line(color='blue',point = True).encode(
            alt.Y('Total de óbitos:Q', axis=alt.Axis(title='Total de óbitos', titleColor='blue', orient='right'))
        )

        text_casos = base.mark_text(
            align='center',
            baseline='top',
            dy=-20
        ).encode(

            alt.Y('Total de casos:Q'),
            text=alt.Text('Total de casos:Q',format='.2s'),
            color=alt.value('lightBlue')
        )
        text_obitos = base.mark_text(
            align='center',
            baseline='bottom',
            dy=15
        ).encode(

            alt.Y('Total de óbitos:Q'),
            text=alt.Text('Total de óbitos:Q',format='.2s'),
            color=alt.value('blue')
        )

        line_chart = alt.layer(line_casos,line_obitos,
                               text_casos, text_obitos).resolve_scale(y='independent')

        st.altair_chart(line_chart)

    col3,col4 = st.columns(2)

    with col3:

        # Gráfico de barras - comparativo de casos totais por estado

        df_grafico_estadual = home.get_estadual_anual().reset_index()
        st.markdown(' ### Total por estado')
        st.bar_chart(df_grafico_estadual,y = 'Total de casos', x = 'Sigla', y_label = 'Estado',horizontal = True,sort = f'-{'Total de casos'}')

    with col4:

        # Gráfico de linhas - comparativo de casos mensais por região

        st.markdown(' ### Mensal por região')

        df_grafico_regional = get_df_regional_mensal()

        base = alt.Chart(df_grafico_regional.reset_index()).mark_line(point = True).encode(
            x=alt.X('Mês:T', axis=alt.Axis(format='%m-%Y')),
            y=alt.Y('Total de casos:Q'),
            color = alt.Color('Região:N',title='Região')
        ).interactive()
        text_casos = base.mark_text(
            align='center',
            baseline='top',
            dy=-20
        ).encode(

            alt.Y('Total de casos:Q'),
            text=alt.Text('Total de casos:Q', format='.3s'),
            color=alt.value('darkGray')
        )

        comparativo_regional = alt.layer(base,text_casos)

        st.altair_chart(comparativo_regional)
