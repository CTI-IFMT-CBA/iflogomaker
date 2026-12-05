"""Aplicacao web interativa (Streamlit).

Execute com:

    streamlit run iflogomaker/app.py

ou

    iflogomaker web
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:  # permite rodar o arquivo diretamente
    sys.path.insert(0, str(RAIZ))

import streamlit as st  # noqa: E402

from iflogomaker import __version__  # noqa: E402
from iflogomaker.api import (  # noqa: E402
    ErroValidacao,
    nome_base,
    pacote_zip,
    preparar,
    renderizar,
)
from iflogomaker.colors import (  # noqa: E402
    CINZA50,
    FUNDO_ESCURO,
    PRETO,
    VERDE,
    VERMELHO,
)
from iflogomaker.config import Especificacao  # noqa: E402
from iflogomaker.presets import (  # noqa: E402
    campi,
    institutos,
    por_sigla,
    tipos_estrutura,
)
from iflogomaker.renderer_svg import renderizar as renderizar_svg  # noqa: E402

ESQUEMAS = {
    "Colorida (positiva)": "colorida",
    "Colorida sobre fundo escuro": "colorida-escura",
    "Monocromatica positiva": "mono-positiva",
    "Monocromatica negativa": "mono-negativa",
    "Escala de cinza": "cinza",
}

VARIACOES = {
    "horizontal": {
        "Institucional (INSTITUTO FEDERAL)": "institucional",
        "Marca + nome do instituto": "nome",
        "Marca + nome + campus/estrutura": "nome-estrutura",
        "Institucional completa (DE EDUCACAO...)": "completa",
        "Completa + nome do instituto": "completa-nome",
    },
    "vertical": {
        "Institucional (INSTITUTO / FEDERAL)": "institucional",
        "Marca + nome do instituto": "nome",
        "Marca + nome + campus/estrutura": "nome-estrutura",
    },
}

FUNDOS = {
    "Transparente": "transparente",
    "Caixa branca de protecao": "branco",
    "Fundo escuro": "escuro",
}

FUNDOS_PREVIEW = {
    "Claro": "#F7F7F7",
    "Escuro": "#1C1C1C",
    "Xadrez": None,
}


def _css_xadrez() -> str:
    return (
        "background-color:#ffffff;"
        "background-image:"
        "linear-gradient(45deg,#e6e6e6 25%,transparent 25%),"
        "linear-gradient(-45deg,#e6e6e6 25%,transparent 25%),"
        "linear-gradient(45deg,transparent 75%,#e6e6e6 75%),"
        "linear-gradient(-45deg,transparent 75%,#e6e6e6 75%);"
        "background-size:18px 18px;"
        "background-position:0 0,0 9px,9px -9px,-9px 0;"
    )


def _svg_inline(svg: str) -> str:
    if svg.startswith("<?xml"):
        svg = svg.split("?>", 1)[1].lstrip()
    return svg.replace("<svg ", '<svg style="max-width:100%;height:auto" ', 1)


def _espec_da_interface() -> Especificacao:
    nomes = [i.sigla for i in institutos()]
    escolha = st.session_state.get("sigla", nomes[0])
    registro = por_sigla(escolha) if escolha != "Personalizado" else None

    if registro is not None:
        nome_instituto = registro.nome
    else:
        nome_instituto = st.session_state.get("nome_custom", "").strip()
    return Especificacao(
        instituto=nome_instituto or None,
        sigla=registro.sigla if registro else None,
        estrutura=st.session_state.get("campus_nome") or None,
        tipo_estrutura=st.session_state.get("tipo_estrutura", "Campus"),
        layout=st.session_state.get("layout", "horizontal"),
        variacao=st.session_state.get("variacao", "nome"),
        esquema=st.session_state.get("esquema", "colorida"),
        fundo=st.session_state.get("fundo", "transparente"),
        altura=float(st.session_state.get("altura", 25)),
        unidade="mm",
        reserva=bool(st.session_state.get("reserva", False)),
        cooperada=bool(st.session_state.get("cooperada", False)),
        quebrar_nome=bool(st.session_state.get("quebrar_nome", False)),
    )


def _barra_lateral() -> None:
    st.sidebar.header("Identidade")
    nomes = [i.sigla for i in institutos()] + ["Personalizado"]
    if "sigla" not in st.session_state:
        st.session_state["sigla"] = "IFMT"
    sigla = st.sidebar.selectbox("Instituto", nomes, key="sigla")
    registro = por_sigla(sigla) if sigla != "Personalizado" else None

    if st.session_state.get("_sigla_anterior") != sigla:
        st.session_state["campus_sel"] = "(sem estrutura)"
        st.session_state["_sigla_anterior"] = sigla
        st.session_state["campus_custom"] = ""

    if registro:
        st.sidebar.caption(registro.nome_completo)
        lista_campi = list(campi(registro.sigla))
    else:
        lista_campi = []
    opcoes_campus = ["(sem estrutura)"] + lista_campi + ["Outro (digitar)"]
    escolha_campus = st.sidebar.selectbox(
        "Campus / estrutura",
        opcoes_campus,
        key="campus_sel",
        help="A lista do IFMT e um exemplo; escolha 'Outro' para digitar.",
    )
    if escolha_campus == "(sem estrutura)":
        st.session_state["campus_nome"] = ""
    elif escolha_campus == "Outro (digitar)":
        st.session_state["campus_nome"] = st.sidebar.text_input(
            "Nome da estrutura", key="campus_custom"
        )
    else:
        st.session_state["campus_nome"] = escolha_campus
    st.session_state["tipo_estrutura"] = st.sidebar.selectbox(
        "Tipo de estrutura",
        list(tipos_estrutura()),
        key="tipo_estrutura_sel",
    )
    if registro is None:
        if "nome_custom_input" not in st.session_state:
            st.session_state["nome_custom_input"] = "Nome do Instituto"
        st.session_state["nome_custom"] = st.sidebar.text_input(
            "Nome exibido na marca", key="nome_custom_input"
        )

    st.sidebar.divider()
    st.sidebar.header("Assinatura")
    layout = st.sidebar.radio(
        "Orientacao",
        ["horizontal", "vertical"],
        format_func=lambda v: "Horizontal" if v == "horizontal" else "Vertical",
        key="layout",
    )
    mapa = VARIACOES[layout]
    if st.session_state.get("variacao_rotulo") not in mapa:
        padrao = "Marca + nome do instituto"
        st.session_state["variacao_rotulo"] = (
            padrao if padrao in mapa else list(mapa.keys())[0]
        )
    st.sidebar.selectbox(
        "Variacao",
        list(mapa.keys()),
        format_func=lambda rotulo: rotulo,
        key="variacao_rotulo",
    )
    st.session_state["variacao"] = mapa[st.session_state["variacao_rotulo"]]
    st.session_state["esquema"] = ESQUEMAS[
        st.sidebar.selectbox("Esquema cromatico", list(ESQUEMAS.keys()), key="esquema_rotulo")
    ]
    st.session_state["fundo"] = FUNDOS[
        st.sidebar.selectbox("Fundo de exportacao", list(FUNDOS.keys()), key="fundo_rotulo")
    ]
    st.session_state["altura"] = st.sidebar.slider(
        "Altura do simbolo (mm)",
        min_value=8.0,
        max_value=120.0,
        value=float(st.session_state.get("altura", 25.0)),
        step=0.5,
        help="Minimo normativo para impressao: 10 mm (manual, p. 13).",
    )
    st.session_state["reserva"] = st.sidebar.checkbox(
        "Reserva de integridade (1x)",
        value=bool(st.session_state.get("reserva", False)),
    )
    st.session_state["cooperada"] = st.sidebar.checkbox(
        "Assinatura cooperada (3x)",
        value=bool(st.session_state.get("cooperada", False)),
    )
    if st.session_state["cooperada"]:
        st.sidebar.caption("Afastamento de 3 modulos para marcas externas.")
    if layout == "vertical":
        st.session_state["quebrar_nome"] = st.sidebar.checkbox(
            "Quebrar nome em duas linhas",
            value=bool(st.session_state.get("quebrar_nome", False)),
        )

    st.sidebar.divider()
    st.sidebar.header("Exportacao")
    st.session_state["dpi"] = st.sidebar.select_slider(
        "Resolucao (DPI)", options=[72, 150, 300, 600], value=300
    )
    st.session_state["texto_svg"] = st.sidebar.radio(
        "Texto no SVG",
        ["curvas", "fonte"],
        format_func=lambda v: "Contornos (fiel)" if v == "curvas" else "Fonte embutida",
        horizontal=True,
    )
    st.session_state["cmyk"] = st.sidebar.checkbox(
        "PDF em CMYK (impressao)", value=False
    )


def _painel_diagnostico(espec: Especificacao, desenho, problemas) -> None:
    st.subheader("Diagnostico")
    m = desenho.espec.metricas
    st.markdown(
        f"- **Modulo x:** {desenho.x:.2f} mm\n"
        f"- **Simbolo:** {m.largura_simbolo * desenho.x:.1f} x "
        f"{m.altura_simbolo * desenho.x:.1f} mm\n"
        f"- **Arquivo:** {desenho.largura:.1f} x {desenho.altura:.1f} mm\n"
        f"- **Reserva:** {'1x' if desenho.margens.esquerda > 0 else 'sem'}"
    )
    if problemas:
        for problema in problemas:
            if problema.erro:
                st.error(str(problema))
            else:
                st.warning(str(problema))
    else:
        st.success("Conforme o Manual de Aplicacao (2015).")
    with st.expander("Especificacao tecnica"):
        st.code(
            f"layout={espec.layout.value} variacao={espec.variacao.value} "
            f"esquema={espec.esquema.value} fundo={espec.fundo.value}\n"
            f"x={desenho.x:.4f}mm altura_simbolo={espec.altura_mm:.3f}mm "
            f"margem_esq={desenho.margens.esquerda:.3f}mm"
            f" margem_dir={desenho.margens.direita:.3f}mm",
            language="text",
        )


def _botoes_download(desenho, dpi: int, texto_svg: str, cmyk: bool) -> None:
    base = nome_base(desenho)
    st.subheader("Downloads")
    tex_completo = st.checkbox(
        "TikZ como documento completo (com preâmbulo)",
        value=False,
        help="Desmarcado: trecho para colar em um artigo. Marcado: .tex compilável.",
    )
    col1, col2, col3 = st.columns(3)
    svg = renderizar(desenho, "svg", texto_svg=texto_svg)
    col1.download_button(
        "SVG vetorial",
        svg,
        file_name=f"{base}.svg",
        mime="image/svg+xml",
        use_container_width=True,
    )
    col2.download_button(
        "PDF vetorial",
        renderizar(desenho, "pdf", cmyk=cmyk),
        file_name=f"{base}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
    col3.download_button(
        "PNG transparente",
        renderizar(desenho, "png-transparente", dpi=dpi),
        file_name=f"{base}-transparente.png",
        mime="image/png",
        use_container_width=True,
    )
    col1.download_button(
        "PNG fundo branco",
        renderizar(desenho, "png-branco", dpi=dpi),
        file_name=f"{base}-fundo-branco.png",
        mime="image/png",
        use_container_width=True,
    )
    col2.download_button(
        "JPG",
        renderizar(desenho, "jpg", dpi=dpi),
        file_name=f"{base}.jpg",
        mime="image/jpeg",
        use_container_width=True,
    )
    col3.download_button(
        "Codigo TikZ (.tex)",
        renderizar(desenho, "tex", tex_completo=tex_completo),
        file_name=f"{base}.tex",
        mime="application/x-tex",
        use_container_width=True,
    )
    st.download_button(
        "Pacote LaTeX completo (.zip)",
        pacote_zip(desenho, dpi=dpi),
        file_name=f"{base}-iflogomaker.zip",
        mime="application/zip",
        use_container_width=True,
    )


def _rodape() -> None:
    """Rodapé com autoria, contato, licença, citação e aviso de independência."""
    st.divider()
    st.markdown(
        "**iflogomaker** — gerador independente da marca Instituto Federal. "
        "Não é um produto oficial do MEC, da Setec ou dos Institutos Federais; "
        "projeto de hobby, sem fins comerciais."
    )
    st.markdown(
        "Autor: **Robert de Amorim Pontes** · "
        "[robert.pontes@ifmt.edu.br](mailto:robert.pontes@ifmt.edu.br) · "
        "[ORCID 0009-0005-6606-7755](https://orcid.org/0009-0005-6606-7755) · "
        "[Repositório](https://github.com/CTI-IFMT-CBA/iflogomaker) · "
        "[Pacote LaTeX](https://github.com/CTI-IFMT-CBA/iflogomaker-latex)"
    )
    st.caption(
        "Licença: código [MIT](https://github.com/CTI-IFMT-CBA/iflogomaker/blob/main/LICENSE) · "
        "pacote LaTeX [LPPL 1.3c](https://github.com/CTI-IFMT-CBA/iflogomaker-latex/blob/main/LICENSE) · "
        "Open Sans SIL OFL 1.1.  "
        "Como citar: PONTES, Robert de Amorim. iflogomaker: gerador paramétrico "
        "da marca Instituto Federal. 2026. DOI: "
        "[10.5281/zenodo.24867270](https://doi.org/10.5281/zenodo.24867270)."
    )


def main() -> None:
    st.set_page_config(
        page_title="Marca Instituto Federal",
        page_icon="🟩",
        layout="wide",
    )
    st.title("Gerador da Marca Instituto Federal")
    st.caption(
        f"Manual de Aplicacao da Marca IF, 3. ed. (2015) - v{__version__}"
    )
    _barra_lateral()
    espec = _espec_da_interface()

    try:
        desenho, problemas = preparar(espec, dpi=st.session_state.get("dpi", 300))
    except ErroValidacao as exc:
        st.error("A combinacao escolhida viola o manual:")
        for problema in exc.problemas:
            st.error(str(problema))
        st.info(
            "Dicas: para a versao vertical use 'nome' ou 'nome-estrutura'; "
            "a altura minima do simbolo e 10 mm."
        )
        return

    col_preview, col_lado = st.columns([2.1, 1])
    with col_preview:
        st.subheader("Pre-visualizacao")
        controles = st.columns([1.2, 0.8, 0.8])
        fundo_preview = controles[0].radio(
            "Fundo da pre-visualizacao",
            list(FUNDOS_PREVIEW.keys()),
            horizontal=True,
            label_visibility="collapsed",
        )
        guidas = controles[1].checkbox("Grade de construcao", value=False)
        sombra = controles[2].checkbox("Sombra de pagina", value=True)

        svg = renderizar_svg(desenho, texto="curvas", guias=guidas)
        if fundo_preview == "Xadrez":
            estilo_fundo = _css_xadrez()
        elif fundo_preview == "Escuro":
            estilo_fundo = "background-color:#1C1C1C;"
        else:
            estilo_fundo = "background-color:#F7F7F7;"
        sombra_css = "box-shadow:0 6px 24px rgba(0,0,0,.14);" if sombra else ""
        st.markdown(
            f'<div style="{estilo_fundo}padding:28px;border-radius:12px;'
            f'display:flex;align-items:center;justify-content:center;'
            f'min-height:220px;{sombra_css}">{_svg_inline(svg)}</div>',
            unsafe_allow_html=True,
        )
        st.caption(
            "A grade, quando ativada, mostra os modulos de x, as linhas de base "
            "e o limite da reserva - nunca e exportada."
        )
    with col_lado:
        _painel_diagnostico(espec, desenho, problemas)

    st.divider()
    _botoes_download(
        desenho,
        dpi=st.session_state.get("dpi", 300),
        texto_svg=st.session_state.get("texto_svg", "curvas"),
        cmyk=st.session_state.get("cmyk", False),
    )

    with st.expander("Cores oficiais"):
        colunas = st.columns(3)
        for coluna, cor in zip(colunas, (VERDE, VERMELHO, PRETO), strict=False):
            with coluna:
                st.markdown(
                    f'<div style="background:{cor.hex};height:46px;border-radius:8px;'
                    f'border:1px solid #0002"></div>',
                    unsafe_allow_html=True,
                )
                st.caption(
                    f"{cor.nome}: {cor.hex} | RGB{cor.rgb_declarado} | "
                    f"CMYK{tuple(round(c * 100) for c in cor.cmyk)} | {cor.pantone}"
                )
        st.caption(f"Cinza 50%: {CINZA50.hex} | fundo escuro: {FUNDO_ESCURO.hex}")

    with st.expander("Regras do manual aplicadas"):
        st.markdown(
            "- Simbolo: malha 3x4, modulo x, gutter 0,20x, raio 0,10x, "
            "circulo 1,10x centrado na celula (1,1).\n"
            "- Reducao maxima: simbolo nunca menor que 1 cm (impressao) ou 30 px (tela).\n"
            "- Versao vertical nunca leva 'DE EDUCACAO, CIENCIA E TECNOLOGIA'.\n"
            "- Proibido rotacionar, distorcer, aplicar contorno, sombra ou trocar a fonte.\n"
            "- Reserva de integridade de 1x; assinatura cooperada com 3x."
        )

    _rodape()


if __name__ == "__main__":
    main()
