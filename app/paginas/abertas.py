"""Respostas abertas (F1, F2): frequência dos códigos temáticos por grupo (#9, #5).

Lê o que `python -m src.abertas` grava (issue #5):
- data/processed/codigos_abertas.csv: resp_id, item, codigo (códigos finais, sem texto);
- data/processed/respostas_abertas.csv: item, grupo, codigos, texto (texto aprovado, sem resp_id);
- outputs/pendencias_abertas.json: o que ainda falta anonimizar, codificar ou decidir.

As frequências usam a mesma função de outputs/frequencia_codigos.csv e respeitam
os filtros. Os exemplos de texto não têm resp_id (docs/decisoes-analise.md,
item 9), por isso só podem ser separados por grupo, não pelos filtros de perfil.
Os textos originais são exibidos apenas na execução local para análise privada.
"""

import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import contexto
from app.componentes import cabecalho_pagina, nota, secao
from app.graficos import ROTULOS_GRUPO, mostrar, temas_abertos
from src import config
from src.abertas import frequencias, ler_livro
from src.config import ENUNCIADOS

CAMPOS = {
    "F1": "F1 · exemplo recente em que a dívida técnica afetou o trabalho (RQ2)",
    "F2": "F2 · o que mais dificulta a redução da dívida técnica (RQ3)",
}

ctx = contexto.obter()
cabecalho_pagina(
    "Respostas abertas",
    "Temas das perguntas abertas. A análise formal segue o procedimento de codificação e revisão do estudo.",
    ctx,
)
contexto.filtrar_pagina(ctx, "abertas")

csv_codigos = config.DIR_PROCESSADO / "codigos_abertas.csv"
csv_textos = config.DIR_PROCESSADO / "respostas_abertas.csv"
json_pendencias = config.DIR_SAIDAS / "pendencias_abertas.json"


with secao(1, "Respostas recebidas", chave="abertas-respostas"):
    contagens = [int(ctx.filtrados[c].fillna("").astype(str).str.strip().ne("").sum())
                 for c in CAMPOS]
    fig = go.Figure(go.Bar(x=list(CAMPOS), y=contagens, text=contagens,
                           textposition="outside", marker_color="#7AA2D6"))
    fig.update_layout(height=300, yaxis_title="Respostas", margin={"t": 30, "b": 30})
    mostrar(fig)
    st.caption("Quantidade de respostas preenchidas por pergunta no recorte selecionado.")

with secao(2, "Respostas por pergunta", chave="abertas-listas"):
    publico = st.session_state.get("proteger_recortes_publicos", False)
    if publico:
        st.caption("Textos anonimizados e aprovados para divulgação. As listas não são filtradas por perfil.")
        textos = pd.read_csv(csv_textos, dtype=str, keep_default_na=False) if csv_textos.exists() \
            else pd.DataFrame(columns=["item", "texto"])
    else:
        st.caption("Respostas do recorte selecionado, para consulta local.")
    abas = st.tabs(["F1 · Exemplo recente", "F2 · Dificuldades"])
    for aba, (item, pergunta) in zip(abas, CAMPOS.items()):
        with aba:
            st.markdown(f"**{item} · {ENUNCIADOS[item]}**")
            respostas = (textos.loc[textos["item"].eq(item), "texto"] if publico
                         else ctx.filtrados[item].fillna("").astype(str)).str.strip()
            respostas = respostas[respostas.ne("") & respostas.ne(config.REMOVIDO)]
            if respostas.empty:
                st.info("Não há respostas disponíveis para esta pergunta neste recorte.")
            else:
                st.caption(f"{len(respostas)} resposta(s) exibida(s).")
                if publico:
                    numeros = range(1, len(respostas) + 1)
                else:
                    numeros = ctx.filtrados.loc[respostas.index, "resp_id"].str.removeprefix("R").astype(int).tolist()
                tabela = pd.DataFrame({"Nº": numeros, "Resposta": respostas.tolist()})
                st.table(tabela.set_index("Nº"))


faltam = 0
if json_pendencias.exists():
    p = json.loads(json_pendencias.read_text(encoding="utf-8"))
    faltam = p["anonimizacao"] + sum(p["codificacao"].values()) + p["consenso"]
if not csv_codigos.exists():
    st.stop()

codigos = pd.read_csv(csv_codigos, dtype=str, keep_default_na=False)
dados = ctx.filtrados
codigos = codigos[codigos["resp_id"].isin(dados["resp_id"])]
if codigos.empty:
    st.stop()

finais = (codigos.groupby(["resp_id", "item"])["codigo"].agg(frozenset)
          .rename("codigos").reset_index())
grupo_por_resp = pd.Series(dados["grupo"].to_numpy(), index=dados["resp_id"])
livro = ler_livro()
tabela = frequencias(finais, grupo_por_resp, livro)

campo = st.radio("Pergunta", list(CAMPOS), format_func=CAMPOS.get, horizontal=True)
do_campo = tabela[tabela["item"] == campo]
n_total = int(do_campo.loc[do_campo["recorte"] == "total", "n"].max())
if not n_total:
    st.write("Nenhuma resposta codificada para esta pergunta.")
    st.stop()

# Só os códigos que aparecem no total, do mais ao menos frequente.
total = do_campo[(do_campo["recorte"] == "total") & (do_campo["k"] > 0)]
ordem = total.sort_values("k", ascending=False)["nome"].tolist()

with secao(3, "Códigos temáticos", chave="abertas-codigos"):
    if faltam:
        st.caption("Resultado parcial: inclui apenas as respostas com códigos finais.")
    nota(f"{n_total} resposta(s) a esta pergunta com códigos finais. O % é sobre quem respondeu "
         "em cada grupo; uma resposta pode ter mais de um código, então os % não somam 100. "
         "A barra de erro é a margem a 95% (protocolo, Seção 2).")
    mostrar(temas_abertos(do_campo))
    st.dataframe(
        do_campo[do_campo["nome"].isin(ordem) & (do_campo["n"] > 0)].assign(
            pct=lambda t: t["pct"].round(1), margem_pp=lambda t: t["margem_pp"].round(1),
        )[["nome", "codigo", "recorte", "n", "k", "pct", "margem_pp"]],
        hide_index=True, width="stretch",
        column_config={
            "nome": "Código", "codigo": "Id", "recorte": "Recorte", "n": "Responderam",
            "k": "Com o código",
            "pct": st.column_config.NumberColumn("%", format="%.1f"),
            "margem_pp": st.column_config.NumberColumn("± margem (p.p.)", format="%.1f"),
        },
    )

with secao(4, "Exemplos", chave="abertas-exemplos"):
    nota("Textos anonimizados e aprovados. Para que um relato não possa ser ligado ao perfil de "
         "quem respondeu, os exemplos não seguem os filtros de perfil, só o grupo.")
    textos = pd.read_csv(csv_textos, dtype=str, keep_default_na=False) if csv_textos.exists() \
        else pd.DataFrame(columns=["item", "grupo", "codigos", "texto"])
    nomes = dict(zip(livro["codigo"], livro["nome"]))
    codigo_por_nome = {v: k for k, v in nomes.items()}
    escolhido = st.selectbox("Código", ordem)
    codigo = codigo_por_nome[escolhido]
    exemplos = textos[(textos["item"] == campo)
                      & textos["codigos"].map(lambda c: codigo in c.split(";"))]
    if exemplos.empty:
        st.write("Nenhum exemplo com este código.")
    for _, linha in exemplos.iterrows():
        grupo = ROTULOS_GRUPO.get(linha["grupo"], "Sem grupo (pendente)")
        citacao = "\n> ".join(linha["texto"].splitlines())
        st.markdown(f"> {citacao}\n\n— {grupo}")
