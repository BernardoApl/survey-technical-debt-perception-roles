"""Dashboard público a partir de tabelas agregadas, sem CSV bruto."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.componentes import cabecalho_pagina, secao
from app.graficos import (alfa_com_ic, alfa_por_item, barras_divergentes, caixa_de_unidades,
                          correlacoes_validade, fmt, funil_descartes, margem, metas_amostra, mostrar,
                          temas_abertos)
from app.rqs_dados import (METRICAS, conclusao, figura_escores, figura_exploracao, figura_proporcoes,
                           tabela_proporcoes, tabela_testes)
from src.config import ENUNCIADOS, ITENS_CONSTRUTO, MINIMO_GESTAO, MINIMO_VALIDAS, META_GESTAO, META_VALIDAS, META_ALFA, OPCOES_B3, OPCOES_B5, RAIZ

ARQUIVO_PUBLICO = RAIZ / "data" / "publico" / "resultados.json"
RQS = {
    "RQ1": ("Nível percebido", "Técnicos e gestores percebem o mesmo nível de dívida técnica?",
            "O nível percebido (NIV) não difere entre papéis."),
    "RQ2": ("Impacto percebido", "A percepção do impacto da dívida técnica difere entre papéis?",
            "O impacto percebido (IMP) não difere entre papéis."),
    "RQ3": ("Priorização e prática", "Como a dívida técnica deveria ser priorizada e como é tratada na prática?",
            "Postura, prática percebida, frequência e quem decide não diferem entre papéis; postura não difere da prática."),
    "RQ4": ("Experiência e porte", "A percepção está associada à experiência e ao porte da empresa?",
            "Não há correlação entre nível, impacto ou postura e experiência ou porte."),
}
ITENS = {
    "RQ1": ["C1", "C2", "C3", "C4", "C5", "C6"],
    "RQ2": ["D1", "D2", "D3", "D4", "D5"],
    "RQ3": ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"],
    "RQ4": ["B3", "B5", "C1", "C2", "C3", "C4", "D1", "D2", "D3", "D4", "E1", "E3", "E5"],
}


def _figura_rq4(tabela: pd.DataFrame, variavel: str) -> go.Figure:
    opcoes = OPCOES_B3 if variavel == "B3" else OPCOES_B5
    fig = go.Figure()
    for escore, cor in (("NIV", "#567DAF"), ("IMP", "#D88D64"), ("POS", "#709775")):
        sub = tabela[(tabela.variavel == variavel) & (tabela.escore == escore)].set_index("categoria")
        fig.add_scatter(x=opcoes, y=[sub.loc[i, "mediana"] if i in sub.index else None
                                     for i in range(1, len(opcoes) + 1)],
                        customdata=[int(sub.loc[i, "n"]) if i in sub.index else 0
                                    for i in range(1, len(opcoes) + 1)],
                        name=escore, mode="lines+markers", line=dict(color=cor),
                        hovertemplate="%{x}<br>Mediana: %{y}<br>n: %{customdata}<extra>%{fullData.name}</extra>")
    fig.update_layout(yaxis_title="Mediana do escore", height=340, margin=dict(t=25, b=55))
    return fig


def _rqs(d: dict) -> None:
    freq = pd.DataFrame(d["frequencias"])
    escores = pd.DataFrame(d["escores_por_grupo"])
    testes = pd.DataFrame(d["testes_rq"])
    st.title("Questões de pesquisa")
    st.markdown("**Amostra e mínimos planejados**")
    fig_amostra = go.Figure()
    fig_amostra.add_bar(name="Respostas válidas", x=["Total", "Gestão"],
                        y=[d["amostra"]["validas"], d["amostra"]["gestao"]],
                        marker_color="#7AA2D6", textposition="outside")
    fig_amostra.add_bar(name="Mínimo planejado", x=["Total", "Gestão"],
                        y=[MINIMO_VALIDAS, MINIMO_GESTAO], marker_color="#E0A07A",
                        textposition="outside")
    fig_amostra.update_layout(barmode="group", yaxis_title="Participantes", height=300)
    mostrar(fig_amostra)
    st.caption("O gráfico compara os participantes com os mínimos planejados; não estima o poder estatístico.")
    st.caption("Margens de erro a 95% são indicativas, pois a amostra é por conveniência.")
    abas = st.tabs(list(RQS))
    for indice, (rq, (titulo, pergunta, h0)) in enumerate(RQS.items()):
        with abas[indice]:
            st.header(f"{rq} · {titulo}")
            st.markdown(f"**Pergunta:** {pergunta}  \n**H0:** {h0}")
            if rq in METRICAS:
                mostrar(figura_escores(escores, METRICAS[rq]))
            itens = {"RQ1": [("C6", "M3 · Tipos de dívida técnica")],
                     "RQ2": [("D5", "M5 · Maior efeito")],
                     "RQ3": [("E7", "M9 · Frequência"), ("E8", "M10 · Quem decide")]}.get(rq, [])
            for item, nome in itens:
                st.subheader(nome)
                mostrar(figura_proporcoes(freq, item))
                with st.expander(f"Ver proporções e margens · {item}"):
                    st.dataframe(tabela_proporcoes(freq, item), hide_index=True, width="stretch")
            if rq == "RQ4":
                agrupados = pd.DataFrame(d["rq4_medianas"], columns=["variavel", "escore", "categoria", "n", "mediana"])
                for variavel in ("B3", "B5"):
                    st.subheader("Experiência" if variavel == "B3" else "Porte da empresa")
                    mostrar(_figura_rq4(agrupados, variavel))
            st.markdown("**Testes previstos e conclusões por comparação**")
            st.dataframe(tabela_testes(testes, rq), hide_index=True, width="stretch")
            for _, linha in testes[testes.rq.eq(rq)].iterrows():
                st.write(conclusao(linha))
            with st.expander(f"Explorar respostas · {rq}"):
                item = st.selectbox("Pergunta do formulário", ITENS[rq],
                                    format_func=lambda codigo: f"{codigo} · {ENUNCIADOS[codigo]}",
                                    key=f"publico_item_{rq}")
                tabela = tabela_proporcoes(freq, item)
                opcoes = list(dict.fromkeys(tabela["Resposta"].tolist()))
                opcao = st.selectbox("Opção de resposta", ["Todas as opções", *opcoes], key=f"publico_opcao_{rq}")
                if opcao != "Todas as opções":
                    tabela = tabela[tabela.Resposta.eq(opcao)]
                if tabela["%"].notna().any():
                    st.caption("Percentuais por recorte; passe o cursor sobre as barras para ver contagens e margens.")
                    mostrar(figura_exploracao(tabela))
                else:
                    st.info("Não há respostas disponíveis para esta seleção.")
                st.dataframe(tabela, hide_index=True, width="stretch")
                if item == "C6":
                    st.caption("Múltipla escolha. Nos tipos de dívida, o denominador exclui quem respondeu apenas 'Não sei'.")


def renderizar(caminho: Path = ARQUIVO_PUBLICO) -> None:
    d = json.loads(Path(caminho).read_text(encoding="utf-8"))
    st.sidebar.caption("Relatório · resultados agregados")
    nomes = {"Perfil da amostra": "1 · Amostra — perfil e seleção",
             "Questões de pesquisa": "2.1 · Questões de pesquisa",
             "Itens Likert": "2.2 · Itens Likert",
             "Confiabilidade": "2.3 · Confiabilidade",
             "Respostas abertas": "3.1 · Respostas abertas",
             "Metodologia e desvios": "3.2 · Metodologia e desvios"}
    pagina = st.sidebar.radio("Etapas do relatório", list(nomes), format_func=nomes.get)
    if pagina == "Questões de pesquisa":
        _rqs(d)
    elif pagina == "Perfil da amostra":
        cabecalho_pagina(pagina)
        amostra = d["amostra"]
        freq = pd.DataFrame(d["frequencias"])
        with secao(1, "Tamanho da amostra", chave="publico-tamanho"):
            cols = st.columns(4)
            for col, label, chave in zip(cols, ["Recebidas", "Válidas", "Técnicos", "Gestão"],
                                         ["recebidas", "validas", "tecnico", "gestao"]):
                with col.container(key=f"metrica-amostra-{chave}"):
                    st.metric(label, amostra[chave])
            colunas_margem = st.columns(3)
            for col, label, chave in zip(colunas_margem, ["Margem · válidas", "Margem · técnicos", "Margem · gestão"],
                                         ["validas", "tecnico", "gestao"]):
                classe = "boa" if amostra[chave] and margem(amostra[chave]) <= 10 else "alta" if amostra[chave] else "indefinida"
                with col.container(key=f"metrica-amostra-margem-{classe}-{chave}"):
                    valor = f"±{fmt(margem(amostra[chave]))} p.p." if amostra[chave] else "—"
                    st.metric(label, valor, help="Margem indicativa de 95%, calculada com o tamanho deste grupo.")
            st.caption("Cores: verde até 10 p.p.; vermelho acima de 10 p.p. Limite visual, não uma garantia de precisão.")
        with secao(2, "Do formulário à análise", chave="publico-funil"):
            mostrar(funil_descartes(amostra))
            st.caption("Descartes do arquivo recebido, pela primeira regra em que cada resposta falhou.")
            with st.expander("Ver descartes por etapa"):
                st.dataframe(pd.DataFrame(list(amostra["descartes_por_etapa"].items()),
                                          columns=["Etapa", "Descartadas"]), hide_index=True, width="stretch")
        with secao(3, "Técnicos e gestores", chave="publico-grupos"):
            # O gráfico recebe somente contagens agregadas, sem registros individuais.
            grupos = pd.Series(["técnico"] * amostra["tecnico"] + ["gestão"] * amostra["gestao"] +
                               [None] * amostra["sem_grupo"], dtype="object")
            mostrar(caixa_de_unidades(grupos, META_GESTAO))
            st.caption(f"Técnicos: {amostra['tecnico']} · Gestão: {amostra['gestao']} · "
                       f"Sem grupo: {amostra['sem_grupo']}")
        with secao(4, "Papel principal", chave="publico-papeis"):
            mostrar(figura_proporcoes(freq, "B2"))
        with secao(5, "Perfil das respostas válidas", chave="publico-perfil"):
            colunas = st.columns(2, gap="large")
            for i, item in enumerate(("B3", "B4", "B5", "B6", "B7", "B8")):
                with colunas[i % 2]:
                    st.markdown(f"**{ENUNCIADOS[item]}**")
                    mostrar(figura_proporcoes(freq, item))
    elif pagina == "Itens Likert":
        st.title(pagina)
        dist, conc = pd.DataFrame(d["distribuicao_likert"]), pd.DataFrame(d["concordancia_likert"])
        for item in ITENS_CONSTRUTO["NIV"] + ITENS_CONSTRUTO["IMP"]:
            st.markdown(f"**{item}.** {ENUNCIADOS[item]}")
            mostrar(barras_divergentes(dist[dist.item.eq(item)], conc[conc.item.eq(item)]))
        st.dataframe(conc, hide_index=True, width="stretch")
    elif pagina == "Confiabilidade":
        cabecalho_pagina(pagina, "Consistência dos construtos e relação entre medidas semelhantes.")
        alfa = pd.DataFrame(d["confiabilidade"])
        itens = pd.DataFrame(d["confiabilidade_itens"])
        validade = pd.DataFrame(d["validade_convergente"])
        with secao(1, "Alfa de Cronbach", chave="publico-conf-alfa"):
            st.caption("Pontos mostram o alfa; barras mostram o intervalo de confiança de 95%. A linha indica a meta de 0,70.")
            if alfa["alfa"].notna().any():
                mostrar(alfa_com_ic(alfa, META_ALFA, {}))
            else:
                st.info("Não há dados suficientes para calcular o alfa.")
            with st.expander("Ver dados do alfa"):
                st.dataframe(alfa, hide_index=True, width="stretch")
        with secao(2, "Alfa ao remover cada item", chave="publico-conf-itens"):
            st.caption("Compare cada ponto com a linha do alfa original do respectivo construto.")
            mostrar(alfa_por_item(itens, alfa))
            with st.expander("Ver dados por item"):
                st.dataframe(itens, hide_index=True, width="stretch")
        with secao(3, "Validade convergente", chave="publico-conf-validade"):
            st.caption("Correlação de Spearman; passe o cursor sobre os pontos para consultar n e p.")
            mostrar(correlacoes_validade(validade))
            with st.expander("Ver dados de validade"):
                st.dataframe(validade, hide_index=True, width="stretch")
    elif pagina == "Respostas abertas":
        cabecalho_pagina(pagina, "Frequência dos temas identificados nas respostas.")
        contagens = d.get("respostas_abertas_contagens", {})
        if contagens:
            with secao(1, "Respostas recebidas", chave="publico-abertas-respostas"):
                fig = go.Figure(go.Bar(x=list(contagens), y=list(contagens.values()),
                                       text=list(contagens.values()), textposition="outside",
                                       marker_color="#7AA2D6"))
                fig.update_layout(height=300, yaxis_title="Respostas", margin={"t": 30, "b": 30})
                mostrar(fig)
        registros = d.get("frequencia_abertas", [])
        if registros:
            abertas = pd.DataFrame(registros)
            campo = st.radio("Pergunta", ["F1", "F2"], horizontal=True,
                             format_func=lambda item: f"{item} · {ENUNCIADOS[item]}")
            tabela = abertas[abertas["item"] == campo]
            total = tabela[(tabela["recorte"] == "total") & (tabela["k"] > 0)]
            if not total.empty:
                st.caption("Percentuais por grupo; uma resposta pode receber mais de um tema. Barras de erro mostram a margem indicativa de 95%.")
                mostrar(temas_abertos(tabela))
                with st.expander("Ver frequências dos temas"):
                    st.dataframe(tabela, hide_index=True, width="stretch")
            else:
                st.info("Não há temas codificados disponíveis para esta pergunta.")
    else:
        cabecalho_pagina(pagina, "Plano da pesquisa, amostra e mudanças em relação ao protocolo.")
        with secao(1, "Amostra e metas planejadas", chave="publico-metodologia-metas"):
            st.caption("As barras mostram os números observados; os marcadores indicam as metas do protocolo.")
            mostrar(metas_amostra(d["amostra"]["validas"], d["amostra"]["gestao"], META_VALIDAS, META_GESTAO))
            if d["amostra"]["gestao"] < MINIMO_GESTAO:
                st.warning(f"A gestão tem {d['amostra']['gestao']} participantes, abaixo do mínimo planejado de {MINIMO_GESTAO}. As comparações por papel são provisórias.")
        with secao(2, "Seleção das respostas", chave="publico-metodologia-selecao"):
            st.caption("Respostas restantes após cada etapa de descarte do arquivo disponível.")
            mostrar(funil_descartes(d["amostra"]))
            with st.expander("Ver descartes por etapa"):
                st.dataframe(pd.DataFrame(list(d["amostra"]["descartes_por_etapa"].items()),
                                          columns=["Etapa", "Descartadas"]), hide_index=True, width="stretch")
        with secao(3, "Testes das questões de pesquisa", chave="publico-metodologia-testes"):
            testes = pd.DataFrame(d["testes_rq"])
            testes["executado"] = testes["p_holm"].notna()
            contagem = (testes.groupby(["rq", "executado"]).size().unstack(fill_value=0)
                        .reindex(["RQ1", "RQ2", "RQ3", "RQ4"], fill_value=0))
            total = len(testes)
            executados = int(testes["executado"].sum())
            significativos = int((testes["p_holm"].notna() & (testes["p_holm"] <= 0.05)).sum())
            c1, c2, c3 = st.columns(3)
            c1.metric("Testes previstos", total)
            c2.metric("Com resultado", executados)
            c3.metric("p ajustado ≤ 0,05", significativos)
            figura = go.Figure()
            for estado, nome, cor in ((True, "Com resultado", "#7AA2D6"),
                                      (False, "Sem resultado", "#E0A07A")):
                valores = contagem[estado] if estado in contagem else [0] * len(contagem)
                figura.add_bar(name=nome, x=contagem.index, y=valores, marker_color=cor,
                               text=[str(v) if v else "" for v in valores], textposition="auto",
                               hovertemplate="%{x}: %{y} teste(s)<extra>%{fullData.name}</extra>")
            figura.update_layout(barmode="stack", height=300, margin={"t": 35, "b": 45},
                                 xaxis_title="Questão de pesquisa",
                                 yaxis={"title": "Número de testes", "dtick": 1, "rangemode": "tozero"},
                                 legend={"orientation": "h", "y": 1.02, "yanchor": "bottom"})
            mostrar(figura)
            st.caption("Os resultados usam ajuste de Holm. Um teste sem evidência suficiente para rejeitar a hipótese não demonstra que os grupos são iguais.")
