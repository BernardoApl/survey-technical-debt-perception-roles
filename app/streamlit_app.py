"""Dashboard do survey de dívida técnica.

Uso: streamlit run app/streamlit_app.py
Usa os resultados agregados publicados ou, localmente, os dados brutos disponíveis.
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import streamlit as st  # noqa: E402

from app import componentes, graficos  # noqa: E402

from app import contexto  # noqa: E402
from app import dados as dados_app  # noqa: E402
from app import publico  # noqa: E402
from app.dados import NOME_PERIODO, preparar  # noqa: E402

st.set_page_config(page_title="Dívida técnica por papel", page_icon="📊", layout="wide")
st.html(f"<style>{(Path(__file__).parent / 'estilo.css').read_text(encoding='utf-8')}</style>")

try:
    csv_privado = st.secrets.get("respostas_csv")
except FileNotFoundError:
    csv_privado = None
if csv_privado:
    destino = dados_app.CSV_BRUTO
    conteudo = csv_privado.encode("utf-8")
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not destino.exists() or destino.read_bytes() != conteudo:
        destino.write_bytes(conteudo)
    st.session_state["proteger_recortes_publicos"] = True
else:
    st.session_state["proteger_recortes_publicos"] = False

# No Cloud o CSV bruto não existe: usar somente a fotografia agregada publicada.
if not dados_app.CSV_BRUTO.exists() and publico.ARQUIVO_PUBLICO.exists():
    publico.renderizar(publico.ARQUIVO_PUBLICO)
    st.stop()
if not dados_app.CSV_BRUTO.exists():
    st.error("Os resultados agregados não estão disponíveis. Verifique os dados publicados.")
    st.stop()

PAGINAS = Path(__file__).parent / "paginas"
navegacao = st.navigation(
    {
        "Amostra": [
            st.Page(PAGINAS / "perfil.py", title="Perfil da amostra", default=True),
        ],
        "Resultados": [
            st.Page(PAGINAS / "likert.py", title="Itens Likert"),
            st.Page(PAGINAS / "rqs.py", title="Questões de pesquisa"),
            st.Page(PAGINAS / "confiabilidade.py", title="Confiabilidade"),
            st.Page(PAGINAS / "abertas.py", title="Respostas abertas"),
        ],
        "Estudo": [
            st.Page(PAGINAS / "instrumento.py", title="O que foi medido"),
            st.Page(PAGINAS / "metodologia.py", title="Metodologia e desvios"),
        ],
    }
)

analise, e_sintetico = preparar()

contexto.guardar(
    contexto.Contexto(
        nome_analise=NOME_PERIODO,
        analise=analise,
        filtrados=analise.dados,
        filtros_ativos=[],
        sintetico=e_sintetico,
    )
)

if e_sintetico:
    st.error(
        "**DADOS SINTÉTICOS.** Não há `data/raw/respostas.csv`; os números abaixo são "
        "fictícios e servem só para desenvolvimento."
    )

navegacao.run()
