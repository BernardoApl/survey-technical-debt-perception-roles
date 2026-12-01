"""Estado compartilhado entre a barra lateral (streamlit_app.py) e as páginas."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from app.dados import Analise


@dataclass
class Contexto:
    nome_analise: str
    analise: Analise  # amostra completa (usar nos testes das RQs)
    filtrados: pd.DataFrame  # respostas válidas depois dos filtros da barra lateral
    filtros_ativos: list[str]
    sintetico: bool


def guardar(contexto: Contexto) -> None:
    st.session_state["contexto"] = contexto


def obter() -> Contexto:
    return st.session_state["contexto"]


def aviso_filtros(contexto: Contexto) -> None:
    """Mostra quantas respostas passam pelos filtros, nas páginas que os usam."""
    total = len(contexto.analise.dados)
    if contexto.filtros_ativos:
        st.info(
            f"Filtros ativos ({', '.join(contexto.filtros_ativos)}): "
            f"{len(contexto.filtrados)} de {total} respostas válidas."
        )


def filtrar_pagina(contexto: Contexto, pagina: str) -> None:
    """Exibe os filtros de segmento aplicáveis à página."""
    from app.filtros import FILTROS, aplicar_filtros, filtros_ativos, rotular

    st.subheader("Filtros por segmento")
    st.caption("Marque uma ou mais opções em cada filtro. Sem seleção, todas são incluídas.")
    selecao, disponiveis = {}, {}
    filtros = [(c, valores) for c, valores in FILTROS.items() if c != "grupo"]
    for painel, (coluna, (rotulo, opcoes, _)) in zip(st.columns(len(filtros)), filtros):
        presentes = set(rotular(contexto.analise.dados, coluna).dropna())
        disponiveis[coluna] = [o for o in opcoes if o in presentes]
        with painel:
            with st.popover(rotulo, use_container_width=True):
                st.caption("Opções")
                chaves = [f"f_{pagina}_{coluna}_{indice}" for indice in range(len(disponiveis[coluna]))]

                def definir_opcoes(valor: bool, chaves_filtro: list[str]) -> None:
                    for chave in chaves_filtro:
                        st.session_state[chave] = valor

                st.button("Selecionar todas", key=f"todas_{pagina}_{coluna}",
                          on_click=definir_opcoes, args=(True, chaves), use_container_width=True)
                st.button("Limpar seleção", key=f"limpar_{pagina}_{coluna}",
                          on_click=definir_opcoes, args=(False, chaves), use_container_width=True)
                selecao[coluna] = [opcao for indice, opcao in enumerate(disponiveis[coluna])
                                   if st.checkbox(opcao, key=chaves[indice])]
    contexto.filtrados = aplicar_filtros(contexto.analise.dados, selecao, disponiveis)
    contexto.filtros_ativos = filtros_ativos(selecao, disponiveis)
    if st.session_state.get("proteger_recortes_publicos") and contexto.filtros_ativos:
        n = len(contexto.filtrados)
        excluidos = len(contexto.analise.dados) - n
        if n < 5 or excluidos < 5:
            st.warning("Selecione um recorte maior para proteger a privacidade dos participantes.")
            st.stop()
    aviso_filtros(contexto)
