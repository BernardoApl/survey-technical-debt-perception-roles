"""Visualização agregada da leitura exploratória das respostas abertas."""
import json
import hashlib
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from app.graficos import mostrar

ARQUIVO = Path(__file__).resolve().parents[1] / "data" / "publico" / "temas_exploratorios.json"


def renderizar(fotografia: dict) -> None:
    assinatura = hashlib.sha256(json.dumps(fotografia, sort_keys=True, ensure_ascii=False,
                                         separators=(",", ":")).encode("utf-8")).hexdigest()
    if assinatura != "300ec63bb20da2f464d7009eee7941fcad903a2e8a3f5de12edb983a4ab5e4f8":
        st.info("Ainda não há resultados de respostas abertas publicados para esta fotografia da pesquisa.")
        return
    dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    st.caption("Análise exploratória · 34 respostas recebidas no arquivo")
    for pergunta in dados["perguntas"]:
        st.subheader(f"{pergunta['item']} · {pergunta['titulo']}")
        st.caption(f"{pergunta['respondentes']} pessoas responderam. Os temas podem se sobrepor; a lista não esgota todas as respostas.")
        temas = pergunta["temas"]
        figura = go.Figure(go.Bar(
            y=[t["nome"] for t in temas], x=[t["contagem"] for t in temas], orientation="h",
            marker_color="#7AA2D6", text=[t["contagem"] for t in temas], textposition="outside",
            cliponaxis=False, hovertemplate="%{y}: %{x} respostas<extra></extra>"))
        figura.update_layout(height=250, margin={"t": 10, "b": 40, "r": 35},
                             xaxis={"title": "Número de respostas", "dtick": 1,
                                    "range": [0, pergunta["respondentes"] * 1.1]},
                             yaxis={"autorange": "reversed", "automargin": True})
        mostrar(figura)
