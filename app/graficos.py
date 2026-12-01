"""Gráficos do dashboard (Plotly) e cores fixas.

Técnico × gestão têm as mesmas cores em todas as páginas. Use `mostrar(figura)`
para exibir: ele aplica o tema do projeto (o do Lab04), vírgula decimal e
esconde a barra de ferramentas. Coloque os gráficos dentro de `secao(...)`.
"""

from __future__ import annotations

import itertools
import math

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# Tons suaves, que convivem com o fundo nos temas claro e escuro.
CORES_GRUPO = {"técnico": "#7AA2D6", "gestão": "#E0A07A", "sem grupo": "#8A8F98"}
ROTULOS_GRUPO = {"técnico": "Técnico", "gestão": "Gestão", "sem grupo": "Sem grupo (pendente)"}
# Categorias ordenadas (do menor ao maior): tons de um mesmo cinza-azulado.
SEQUENCIAL = ["#DCE3EC", "#B4C1D3", "#8597B0", "#56698A", "#2F3F5C"]
# Categorias sem ordem (ex.: tipo de empresa).
QUALITATIVA = ["#7C9CBF", "#E3B04B", "#8CBF88", "#C98BB9", "#E08E79", "#A1A1AA"]


def fmt(x: float, casas: int = 1) -> str:
    """Número no formato brasileiro: 1.234,5"""
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_percentual(x: float) -> str:
    """Percentual com uma casa apenas quando necessária."""
    return fmt(x).removesuffix(",0")


def margem(n: int, p: float = 0.5) -> float:
    """Margem de erro a 95% de uma proporção, em pontos percentuais (protocolo, Seção 2)."""
    return 100 * 1.96 * math.sqrt(p * (1 - p) / n) if n else float("nan")


def _texto_legivel(cor: str) -> str:
    r, g, b = (int(cor[i:i + 2], 16) for i in (1, 3, 5))
    return "#111113" if 0.299 * r + 0.587 * g + 0.114 * b > 150 else "#ffffff"


FONTE = "Inter, system-ui, sans-serif"
COR_TEXTO = "#111113"
COR_SUAVE = "#6b6b76"
COR_GRADE = "#e7e7ea"

# Balão ao passar o mouse: fundo branco, texto escuro e borda visível em qualquer gráfico.
HOVER = {"bgcolor": "#ffffff", "bordercolor": "#A1A1AA",
         "font": {"family": FONTE, "size": 12, "color": COR_TEXTO}}

pio.templates["survey"] = go.layout.Template(
    layout=go.Layout(
        font={"family": FONTE, "size": 12, "color": COR_SUAVE},
        title={"font": {"family": FONTE, "size": 15, "color": COR_TEXTO}, "x": 0, "xanchor": "left"},
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        xaxis={"gridcolor": COR_GRADE, "linecolor": COR_GRADE, "tickcolor": COR_GRADE,
               "zeroline": False, "fixedrange": True, "title": {"font": {"color": COR_SUAVE}}},
        yaxis={"gridcolor": COR_GRADE, "linecolor": COR_GRADE, "tickcolor": COR_GRADE,
               "zeroline": False, "fixedrange": True, "tickfont": {"color": COR_TEXTO}},
        hoverlabel=HOVER,
    )
)
pio.templates.default = "plotly_white+survey"


_contador = itertools.count()


def mostrar(figura: go.Figure, chave: str | None = None) -> None:
    """Exibe a figura no seu próprio cartão branco, com o tema do projeto."""
    # Fundo explícito: o Streamlit preenche com a cor secundária do tema o que a figura não define.
    figura.update_layout(separators=",.", paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                         hoverlabel=HOVER)
    with st.container(key=f"grafico-{next(_contador)}"):
        st.plotly_chart(figura, theme=None, width="stretch", key=chave, config={"displayModeBar": False})


# ---------------------------------------------------------------------------
# Funil dos descartes
# ---------------------------------------------------------------------------
def funil_descartes(resumo: dict) -> go.Figure:
    """Recebidas -> cada etapa de descarte (só as que descartaram alguém) -> válidas."""
    rotulos, valores, textos = ["Recebidas"], [resumo["recebidas"]], [str(resumo["recebidas"])]
    restantes = resumo["recebidas"]
    for etapa, n in resumo["descartes_por_etapa"].items():
        if not n:
            continue
        restantes -= n
        rotulos.append(f"− {etapa.split(' - ', 1)[1]}")
        valores.append(restantes)
        textos.append(f"{restantes}  (−{n})")
    rotulos.append("Válidas")
    valores.append(resumo["validas"])
    textos.append(str(resumo["validas"]))

    cores = ["#56698A"] + ["#B4C1D3"] * (len(valores) - 2) + ["#2F3F5C"]
    figura = go.Figure(go.Funnel(
        y=rotulos, x=valores, text=textos, textinfo="text", textposition="inside",
        marker={"color": cores}, connector={"line": {"width": 0}, "fillcolor": "rgba(150,160,180,.15)"},
        textfont={"color": [_texto_legivel(c) for c in cores]},
        hovertemplate="%{y}: %{x} respostas<extra></extra>",
    ))
    figura.update_layout(height=70 + 44 * len(rotulos), margin={"l": 0, "r": 0, "t": 10, "b": 10})
    return figura


# ---------------------------------------------------------------------------
# Quadradinhos: uma grande caixa em que cada quadrado é uma pessoa
# ---------------------------------------------------------------------------
COR_VAGA_GESTAO = "#F2DCCB"  # areia clara: quanto faltou para a meta de gestão


def caixa_de_unidades(grupo: pd.Series, meta_gestao: int, colunas: int = 10) -> go.Figure:
    """Grade com um quadrado por resposta válida, preenchida linha a linha.

    Ordem: técnicos, gestores, as vagas que faltam para a meta de gestão (em
    laranja claro) e, por último, quem ainda está sem grupo.
    """
    contagem = grupo.fillna("sem grupo").value_counts()
    n_gestao = int(contagem.get("gestão", 0))
    blocos = [
        (0, int(contagem.get("técnico", 0)), "Técnico"),
        (1, n_gestao, "Gestão"),
        (2, max(meta_gestao - n_gestao, 0), f"Faltou para a meta de {meta_gestao} de gestão"),
        (3, int(contagem.get("sem grupo", 0)), "Sem grupo (pendente)"),
    ]
    celulas = [(valor, rotulo) for valor, n, rotulo in blocos for _ in range(n)]
    linhas = max(1, math.ceil(len(celulas) / colunas))
    z = [[None] * colunas for _ in range(linhas)]
    texto = [[""] * colunas for _ in range(linhas)]
    for k, (valor, rotulo) in enumerate(celulas):
        z[k // colunas][k % colunas] = valor
        texto[k // colunas][k % colunas] = rotulo

    cores = [CORES_GRUPO["técnico"], CORES_GRUPO["gestão"], COR_VAGA_GESTAO, CORES_GRUPO["sem grupo"]]
    escala = []
    for k, cor in enumerate(cores):  # escala em degraus: um valor inteiro = uma cor
        escala += [[k / len(cores), cor], [(k + 1) / len(cores), cor]]
    figura = go.Figure(go.Heatmap(
        z=z, text=texto, zmin=-0.5, zmax=len(cores) - 0.5, colorscale=escala, showscale=False,
        xgap=4, ygap=4, hoverongaps=False, hovertemplate="%{text}<extra></extra>",
    ))
    figura.update_layout(
        height=40 + 34 * linhas, margin={"l": 0, "r": 0, "t": 10, "b": 10},
        xaxis={"visible": False, "constrain": "domain"},
        yaxis={"visible": False, "autorange": "reversed", "scaleanchor": "x", "constrain": "domain"},
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return figura


# ---------------------------------------------------------------------------
# Papéis: técnicos à esquerda, gestores à direita
# ---------------------------------------------------------------------------
NOMES_CURTOS = {"Desenvolvedor(a) (front-end, back-end, mobile ou full stack)": "Desenvolvedor(a)"}


def piramide_papeis(papel: pd.Series, grupo: pd.Series) -> go.Figure:
    """Cada lado ordenado do papel mais frequente para o menos frequente."""
    tabela = pd.DataFrame({"papel": papel.map(lambda p: NOMES_CURTOS.get(p, p)), "grupo": grupo})
    lados = {
        g: tabela[tabela["grupo"] == g]["papel"].value_counts()
        for g in ("técnico", "gestão")
    }
    linhas = max(len(lados["técnico"]), len(lados["gestão"]), 1)
    maior = max([s.max() for s in lados.values() if len(s)] + [1])

    figura = go.Figure()
    for chave, sinal, lado_texto in (("técnico", -1, "outside"), ("gestão", 1, "outside")):
        serie = lados[chave]
        figura.add_bar(
            y=list(range(len(serie))), x=[sinal * v for v in serie.values], orientation="h",
            marker_color=CORES_GRUPO[chave], showlegend=False, width=0.7,
            text=[f"{nome} · {v}" for nome, v in serie.items()], textposition=lado_texto,
            cliponaxis=False,
            hovertemplate=[f"{nome}: {v}<extra>{ROTULOS_GRUPO[chave]}</extra>" for nome, v in serie.items()],
        )
    passo = max(1, math.ceil(maior / 4))
    ticks = list(range(-passo * 4, passo * 4 + 1, passo))
    limite = maior * 2.1
    figura.update_layout(
        barmode="overlay", height=90 + 34 * linhas, margin={"l": 10, "r": 10, "t": 36, "b": 10},
        xaxis={"range": [-limite, limite], "tickvals": ticks, "ticktext": [str(abs(t)) for t in ticks],
               "zeroline": True, "zerolinewidth": 1.5, "title": None},
        yaxis={"autorange": "reversed", "visible": False},
    )
    for x, texto, cor in ((-limite, "◀ Técnicos", CORES_GRUPO["técnico"]),
                          (limite, "Gestores ▶", CORES_GRUPO["gestão"])):
        figura.add_annotation(x=x, y=-0.9, text=f"<b>{texto}</b>", showarrow=False,
                              xanchor="left" if x < 0 else "right", font={"color": cor, "size": 13})
    return figura


# ---------------------------------------------------------------------------
# Barras do perfil: uma barra por categoria, cada uma na sua cor
# ---------------------------------------------------------------------------
def paleta_categorias(n: int, ordinal: bool) -> list[str]:
    """Tons de cinza-azulado (claro -> escuro) para categorias ordenadas; cores distintas sem ordem."""
    if not ordinal:
        return QUALITATIVA[:n]
    passo = (len(SEQUENCIAL) - 1) / max(n - 1, 1)
    return [SEQUENCIAL[round(i * passo)] for i in range(n)]


def barras_perfil(categoria: pd.Series, opcoes: list[str], titulo: str,
                  ordinal: bool = True) -> go.Figure:
    """Barras horizontais com o número de respostas por categoria e o rótulo "n (x%)"."""
    contagem = categoria.value_counts()
    ordem = [o for o in opcoes if o in contagem.index] + [o for o in contagem.index if o not in opcoes]
    contagem = contagem.reindex(ordem)
    total = contagem.sum()
    figura = go.Figure(go.Bar(
        y=ordem, x=contagem.values, orientation="h",
        marker_color=paleta_categorias(len(ordem), ordinal), marker_line={"width": 0},
        text=[f"{fmt_percentual(100 * n / total)}% ({n})" for n in contagem.values], textposition="outside",
        cliponaxis=False, hovertemplate="%{y}: %{x} respostas<extra></extra>",
    ))
    figura.update_layout(
        title=titulo, height=120 + 32 * len(ordem), margin={"t": 50, "b": 10, "r": 80},
        yaxis={"type": "category", "categoryorder": "array", "categoryarray": ordem[::-1],
               "title": None},
        xaxis={"title": "Respostas", "range": [0, contagem.max() * 1.25]},
    )
    return figura


# ---------------------------------------------------------------------------
# Itens Likert: barras divergentes com o neutro no centro (#10)
# ---------------------------------------------------------------------------
# Discordo (vermelho) <-> concordo (azul), dois tons por lado e cinza no neutro.
CORES_LIKERT = {
    "Discordo totalmente": "#C23B3C",
    "Discordo parcialmente": "#F2A3A1",
    "Neutro": "#D4D4D8",
    "Concordo parcialmente": "#84B9F3",
    "Concordo totalmente": "#1B64BE",
}
ROTULOS_RECORTE = {"total": "Total", "técnico": "Técnico", "gestão": "Gestão"}


def legenda_likert() -> str:
    """Legenda em HTML, uma só por página (os gráficos não repetem a legenda)."""
    return " &nbsp; ".join(
        f"<span style='color:{cor};font-size:1.2em'>■</span> {opcao}"
        for opcao, cor in CORES_LIKERT.items()
    )


def barras_divergentes(distribuicao: pd.DataFrame, concordancia: pd.DataFrame) -> go.Figure:
    """Um item: uma barra por recorte (total, técnico, gestão), centrada no neutro.

    `distribuicao` e `concordancia` são as linhas do item vindas de
    src.describe.distribuicao_likert e concordancia_likert. Recortes sem
    respostas não aparecem. À direita: % de concordância ± margem de erro.
    """
    conc = concordancia.set_index("recorte")
    recortes = [r for r in ROTULOS_RECORTE if r in conc.index and conc.at[r, "n"] > 0]
    pct = distribuicao.pivot_table(index="recorte", columns="opcao", values="pct",
                                   aggfunc="first").reindex(recortes)
    k = distribuicao.pivot_table(index="recorte", columns="opcao", values="k",
                                 aggfunc="first").reindex(recortes)
    rotulos = [f"{ROTULOS_RECORTE[r]} (n={int(conc.at[r, 'n'])})" for r in recortes]

    figura = go.Figure()
    # Lado esquerdo do centro para fora: metade do neutro, discordo parcialmente, totalmente.
    lados = [("Neutro", -0.5), ("Discordo parcialmente", -1), ("Discordo totalmente", -1),
             ("Neutro", 0.5), ("Concordo parcialmente", 1), ("Concordo totalmente", 1)]
    for opcao, fator in lados:
        valores = pct[opcao].fillna(0) if opcao in pct else pd.Series(0, index=recortes)
        contagens = k[opcao].fillna(0) if opcao in k else pd.Series(0, index=recortes)
        figura.add_bar(
            y=rotulos, x=(fator * valores).tolist(), orientation="h", name=opcao,
            marker={"color": CORES_LIKERT[opcao], "line": {"color": "#ffffff", "width": 1.5}},
            showlegend=False,
            customdata=[[fmt(v), int(c), int(conc.at[r, "n"])]
                        for v, c, r in zip(valores, contagens, recortes)],
            hovertemplate=(f"%{{y}}<br>{opcao}: %{{customdata[0]}}% "
                           "(%{customdata[1]} de %{customdata[2]})<extra></extra>"),
        )
    for rotulo, r in zip(rotulos, recortes):
        figura.add_annotation(
            x=1, xref="paper", xanchor="left", y=rotulo, showarrow=False, align="left",
            text=f"<b>{fmt_percentual(conc.at[r, 'pct'])}% ({int(conc.at[r, 'k'])})</b> ± {fmt(conc.at[r, 'margem_pp'])}",
            font={"color": COR_TEXTO, "size": 12},
        )
    figura.update_layout(
        barmode="relative", bargap=0.35, height=60 + 38 * len(recortes),
        margin={"l": 10, "r": 120, "t": 10, "b": 30},
        xaxis={"range": [-100, 100], "tickvals": [-100, -50, 0, 50, 100],
               "ticktext": ["100%", "50%", "0", "50%", "100%"], "zeroline": True,
               "zerolinecolor": "#a1a1aa", "zerolinewidth": 1},
        yaxis={"autorange": "reversed", "title": None},
    )
    return figura


# ---------------------------------------------------------------------------
# Confiabilidade: alfa com IC 95% e a meta do protocolo (#10)
# ---------------------------------------------------------------------------
COR_PONTO = "#2F3F5C"
COR_META = "#C23B3C"


def alfa_com_ic(confiabilidade: pd.DataFrame, meta: float, nomes: dict[str, str]) -> go.Figure:
    """Um ponto por construto com o IC 95% e uma linha tracejada na meta."""
    tabela = confiabilidade.dropna(subset=["alfa"])
    rotulos = [nomes.get(c, c) for c in tabela["construto"]]
    figura = go.Figure(go.Scatter(
        x=tabela["alfa"], y=rotulos, mode="markers+text",
        marker={"size": 11, "color": COR_PONTO, "line": {"color": "#ffffff", "width": 2}},
        error_x={"type": "data", "symmetric": False, "thickness": 2, "width": 6, "color": COR_PONTO,
                 "array": (tabela["ic95_superior"] - tabela["alfa"]).tolist(),
                 "arrayminus": (tabela["alfa"] - tabela["ic95_inferior"]).tolist()},
        text=[f"{fmt(a, 2)}" for a in tabela["alfa"]], textposition="top center",
        textfont={"color": COR_TEXTO}, cliponaxis=False,
        customdata=[[fmt(a, 2), fmt(i, 2), fmt(s, 2), int(n)] for a, i, s, n in
                    zip(tabela["alfa"], tabela["ic95_inferior"], tabela["ic95_superior"],
                        tabela["n"])],
        hovertemplate=("%{y}<br>α = %{customdata[0]} "
                       "(IC 95%: %{customdata[1]} a %{customdata[2]})<br>"
                       "n = %{customdata[3]}<extra></extra>"),
    ))
    menor = min([meta - 0.2, *tabela["ic95_inferior"].dropna().tolist()])
    figura.add_vline(x=meta, line={"color": COR_META, "dash": "dash", "width": 1.5})
    figura.add_annotation(x=meta, y=1.02, yref="paper", showarrow=False, yanchor="bottom",
                          text=f"meta {fmt(meta, 2)}", font={"color": COR_META, "size": 12})
    figura.update_layout(
        height=100 + 55 * len(rotulos), margin={"l": 10, "r": 20, "t": 50, "b": 30},
        xaxis={"range": [menor - 0.05, 1.02], "title": "α de Cronbach (IC 95%)"},
        yaxis={"autorange": "reversed", "title": None},
        showlegend=False,
    )
    return figura


def alfa_por_item(itens: pd.DataFrame, alfa: pd.DataFrame) -> go.Figure:
    """Compara o alfa após remover cada item com o alfa original do construto."""
    figura = go.Figure()
    originais = alfa.set_index("construto")["alfa"]
    for indice, (construto, grupo) in enumerate(itens.groupby("construto", sort=False)):
        cor = QUALITATIVA[indice % len(QUALITATIVA)]
        nomes = [f"{construto} · {item}" for item in grupo["item"]]
        figura.add_scatter(x=grupo["alfa_sem_item"], y=nomes, mode="markers", name=construto,
                           marker={"color": cor, "size": 10}, customdata=grupo["n"],
                           hovertemplate="%{y}<br>α sem item: %{x:.3f}<br>n = %{customdata}<extra></extra>")
        original = originais.get(construto)
        if pd.notna(original):
            figura.add_scatter(x=[original] * len(nomes), y=nomes, mode="markers", name=f"{construto} · original",
                               marker={"color": cor, "symbol": "line-ns-open", "size": 17, "line": {"width": 2}},
                               hovertemplate="%{y}<br>α original: %{x:.3f}<extra></extra>")
    figura.update_layout(height=max(300, 100 + 34 * len(itens)), margin={"t": 35, "b": 40},
                         xaxis_title="Alfa de Cronbach", yaxis={"autorange": "reversed", "automargin": True},
                         legend={"orientation": "h", "y": 1.02, "yanchor": "bottom"})
    return figura


def correlacoes_validade(validade: pd.DataFrame) -> go.Figure:
    """Mostra rho de Spearman sem substituir valores ausentes por zero."""
    rotulos = [f"{x} × {y}" for x, y in zip(validade["x"], validade["y"])]
    figura = go.Figure(go.Scatter(
        x=validade["rho"], y=rotulos, mode="markers+text", marker={"size": 12, "color": COR_PONTO},
        text=[fmt(x, 2) if pd.notna(x) else "" for x in validade["rho"]], textposition="top center",
        customdata=validade[["n", "p_valor"]],
        hovertemplate="%{y}<br>ρ = %{x:.3f}<br>n = %{customdata[0]}<br>p = %{customdata[1]:.4f}<extra></extra>"))
    figura.add_vline(x=0, line={"color": "#a1a1aa", "width": 1})
    figura.update_layout(height=max(220, 100 + 55 * len(rotulos)), margin={"t": 25, "b": 40},
                         xaxis={"range": [-1.05, 1.05], "title": "ρ de Spearman"},
                         yaxis={"autorange": "reversed", "automargin": True})
    return figura


def temas_abertos(tabela: pd.DataFrame) -> go.Figure:
    """Frequência dos temas por grupo; uma resposta pode receber vários códigos."""
    total = tabela[(tabela["recorte"] == "total") & (tabela["k"] > 0)]
    ordem = total.sort_values("k", ascending=False)["nome"].tolist()
    figura = go.Figure()
    for grupo in ("técnico", "gestão"):
        parte = tabela[tabela["recorte"] == grupo].set_index("nome").reindex(ordem)
        parte = parte[parte["n"].fillna(0) > 0]
        if parte.empty:
            continue
        figura.add_bar(y=parte.index, x=parte["pct"], orientation="h", name=ROTULOS_GRUPO[grupo],
                       marker_color=CORES_GRUPO[grupo],
                       text=[f"{fmt(p)}%" for p in parte["pct"]], textposition="outside", cliponaxis=False,
                       error_x={"type": "data", "array": parte["margem_pp"], "color": COR_SUAVE, "thickness": 1},
                       customdata=parte[["k", "n", "margem_pp"]],
                       hovertemplate="%{y}<br>%{x:.1f}% ± %{customdata[2]:.1f} p.p.<br>%{customdata[0]} de %{customdata[1]}<extra>%{fullData.name}</extra>")
    figura.update_layout(barmode="group", height=max(260, 120 + 55 * len(ordem)),
                         margin={"l": 10, "r": 55, "t": 50, "b": 40},
                         xaxis={"title": "% de respostas no grupo", "range": [0, 115], "ticksuffix": "%"},
                         yaxis={"autorange": "reversed", "automargin": True},
                         legend={"orientation": "h", "y": 1.02, "yanchor": "bottom"})
    return figura


def metas_amostra(validas: int, gestao: int, meta_validas: int, meta_gestao: int) -> go.Figure:
    """Contagens observadas e metas planejadas, com escala em respostas."""
    nomes = ["Respostas válidas", "Participantes de gestão"]
    valores = [validas, gestao]
    metas = [meta_validas, meta_gestao]
    fig = go.Figure(go.Bar(y=nomes, x=valores, orientation="h", marker_color=["#7AA2D6", "#E0A07A"],
                           text=[str(v) for v in valores], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x} respostas<extra></extra>"))
    fig.add_scatter(y=nomes, x=metas, mode="markers", name="Meta planejada",
                    marker={"symbol": "line-ns-open", "size": 20, "color": "#2F3F5C", "line": {"width": 3}},
                    hovertemplate="%{y}<br>Meta: %{x}<extra></extra>")
    fig.update_layout(height=230, margin={"t": 40, "b": 40, "r": 40},
                      xaxis={"title": "Número de respostas", "range": [0, max(*valores, *metas, 1) * 1.2]},
                      yaxis={"autorange": "reversed", "automargin": True},
                      legend={"orientation": "h", "y": 1.03})
    return fig


def estados_desvios(estados: list[str]) -> go.Figure:
    """Quantidade de entradas de desvio por situação informada."""
    contagem = pd.Series(estados, dtype="object").value_counts()
    cores = {"Ocorreu": "#7AA2D6", "A resolver": "#D88D64", "A preencher": "#E3B04B", "Não ocorreu": "#8CBF88"}
    fig = go.Figure(go.Bar(x=contagem.values, y=contagem.index, orientation="h",
                           marker_color=[cores.get(s, "#8597B0") for s in contagem.index],
                           text=contagem.values, textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x} registro(s)<extra></extra>"))
    fig.update_layout(height=max(200, 100 + 45 * len(contagem)), margin={"t": 15, "r": 40, "b": 40},
                      xaxis={"title": "Registros", "dtick": 1, "range": [0, max(contagem.max() if len(contagem) else 0, 1) * 1.2]},
                      yaxis={"autorange": "reversed", "automargin": True})
    return fig
