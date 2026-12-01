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
    recebidas_filtradas: pd.DataFrame | None = None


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
    st.caption("Selecione as opções desejadas em cada filtro.")
    selecao, disponiveis = {}, {}
    escolhas = st.session_state.setdefault("filtros_compartilhados", {})
    filtros = [(c, valores) for c, valores in FILTROS.items() if c != "grupo"]
    for painel, (coluna, (rotulo, opcoes, _)) in zip(st.columns(len(filtros)), filtros):
        presentes = set(rotular(contexto.analise.dados, coluna).dropna())
        disponiveis[coluna] = [o for o in opcoes if o in presentes]
        if coluna not in escolhas:
            escolhas[coluna] = list(disponiveis[coluna])
        else:
            escolhas[coluna] = [o for o in escolhas[coluna] if o in disponiveis[coluna]]
        with painel:
            with st.popover(rotulo, use_container_width=True):
                st.caption("Opções")
                chaves = [f"f_{pagina}_{coluna}_{indice}" for indice in range(len(disponiveis[coluna]))]

                def definir_opcoes(col: str, opcoes_filtro: list[str], chaves_filtro: list[str]) -> None:
                    escolhas[col] = list(opcoes_filtro)
                    for chave in chaves_filtro:
                        st.session_state[chave] = True

                def atualizar_opcao(col: str, opcao: str, chave: str) -> None:
                    selecionadas = set(escolhas[col])
                    if st.session_state[chave]:
                        selecionadas.add(opcao)
                    else:
                        selecionadas.discard(opcao)
                    escolhas[col] = list(selecionadas)

                st.button("Selecionar todas", key=f"todas_{pagina}_{coluna}",
                          on_click=definir_opcoes, args=(coluna, disponiveis[coluna], chaves), use_container_width=True)
                for indice, opcao in enumerate(disponiveis[coluna]):
                    chave = chaves[indice]
                    st.session_state[chave] = opcao in escolhas[coluna]
                    st.checkbox(opcao, key=chave, on_change=atualizar_opcao,
                                args=(coluna, opcao, chave))
                selecao[coluna] = escolhas[coluna]
    contexto.filtrados = aplicar_filtros(contexto.analise.dados, selecao, disponiveis)
    contexto.recebidas_filtradas = aplicar_filtros(contexto.analise.recebidas, selecao, disponiveis)
    contexto.filtros_ativos = filtros_ativos(selecao, disponiveis)
    if st.session_state.get("proteger_recortes_publicos") and contexto.filtros_ativos:
        n = len(contexto.filtrados)
        excluidos = len(contexto.analise.dados) - n
        if n < 5 or excluidos < 5:
            st.warning("Selecione um recorte maior para proteger a privacidade dos participantes.")
            st.stop()
    aviso_filtros(contexto)
