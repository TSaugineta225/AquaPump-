"""Camada visual da interface Qt e diagnóstico da página WebEngine do AquaPump.

A interface base continua a ser gerada pelo Qt Designer/PySide6. O tema e os
ajustes de apresentação são aplicados em tempo de execução para não se perderem
quando Ui_main.py voltar a ser gerado.
"""
from __future__ import annotations

import logging

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget
from PySide6.QtWebEngineCore import QWebEnginePage

logger = logging.getLogger(__name__)


class AquaPumpWebPage(QWebEnginePage):
    """Página WebEngine que encaminha erros JavaScript para o logger Python."""

    def javaScriptConsoleMessage(self, level, message, line_number, source_id):
        text = f"WebEngine JS [{source_id}:{line_number}] {message}"
        try:
            level_name = str(level).lower()
            if "error" in level_name or "2" == level_name:
                logger.error(text)
            elif "warning" in level_name or "1" == level_name:
                logger.warning(text)
            else:
                logger.info(text)
        except Exception:
            logger.info(text)


_UI_STYLESHEET = r"""
/* Base e superfícies */
QWidget {
    font-family: "Segoe UI", "Inter", Arial, sans-serif;
    font-size: 9.5pt;
    color: #24364b;
}
QWidget#AquaPump {
    background: #f3f6fa;
}
QWidget#page, QWidget#scrollAreaWidgetContents_2,
QWidget#scrollAreaWidgetContents_5, QWidget#janela_definicoes,
QWidget#Banco_dados, QWidget#unidade, QWidget#page_2, QWidget#page_6 {
    background: #f7f9fc;
}

/* Barra superior e marca */
QWidget#brandHeader {
    background: transparent;
    border: 0;
}
QLabel#brandTitle {
    color: #143b5b;
    font-size: 13pt;
    font-weight: 800;
    letter-spacing: 0.4px;
}
QLabel#brandSubtitle {
    color: #75869a;
    font-size: 7.5pt;
    font-weight: 600;
    letter-spacing: 1px;
}

/* Entradas de dados */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox,
QTextEdit, QPlainTextEdit {
    background: #ffffff;
    color: #24364b;
    border: 1px solid #d3deea;
    border-radius: 7px;
    padding: 7px 9px;
    min-height: 25px;
    selection-background-color: #1d70ad;
    selection-color: #ffffff;
}
QLineEdit:hover, QComboBox:hover, QSpinBox:hover,
QDoubleSpinBox:hover, QTextEdit:hover, QPlainTextEdit:hover {
    border-color: #a9c2d8;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus,
QDoubleSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #3987bd;
    background: #ffffff;
}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled,
QDoubleSpinBox:disabled, QTextEdit:disabled {
    color: #91a0af;
    background: #eef2f6;
}
QComboBox::drop-down {
    width: 26px;
    border: 0;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    color: #24364b;
    border: 1px solid #d3deea;
    selection-background-color: #e7f1f8;
    selection-color: #174e77;
    outline: 0;
    padding: 4px;
}

/* Botões */
QPushButton, QToolButton {
    background: #ffffff;
    color: #2e4962;
    border: 1px solid #d4dfeb;
    border-radius: 7px;
    padding: 7px 12px;
    min-height: 27px;
    font-weight: 600;
}
QPushButton:hover, QToolButton:hover {
    background: #edf4fa;
    border-color: #a9c4da;
    color: #174f79;
}
QPushButton:pressed, QToolButton:pressed {
    background: #dceaf5;
    border-color: #8fb3cf;
}
QPushButton:disabled, QToolButton:disabled {
    color: #9aa8b6;
    background: #eef2f5;
    border-color: #e1e7ed;
}
QPushButton[uiRole="primary"] {
    color: #ffffff;
    background: #176da8;
    border: 1px solid #176da8;
}
QPushButton[uiRole="primary"]:hover {
    color: #ffffff;
    background: #125b91;
    border-color: #125b91;
}
QPushButton[uiRole="primary"]:pressed {
    background: #0f4d7b;
}
QPushButton[uiRole="toolbar"] {
    background: transparent;
    border: 1px solid transparent;
    color: #415970;
    padding: 7px 12px;
    min-height: 30px;
}
QPushButton[uiRole="toolbar"]:hover {
    background: #eaf1f7;
    border-color: #e0e9f1;
}
QPushButton[uiRole="danger"] {
    color: #a33c45;
    background: #fff8f8;
    border-color: #f0dadd;
}
QPushButton[uiRole="danger"]:hover {
    color: #8c2832;
    background: #fff0f1;
    border-color: #e6bfc4;
}
QPushButton:checked {
    color: #155d90;
    background: #e6f1f8;
    border-color: #b8d2e5;
}
QToolButton {
    padding: 5px;
    min-width: 28px;
    min-height: 28px;
}
QToolButton#abrir_layout_3, QToolButton#pesquisar_3,
QToolButton#projeto, QToolButton#exportar_2,
QToolButton#relatorio_3, QToolButton#grafico_icon,
QToolButton#configuracoes_2, QToolButton#sair_3 {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 7px;
}
QToolButton#abrir_layout_3:hover, QToolButton#pesquisar_3:hover,
QToolButton#projeto:hover, QToolButton#exportar_2:hover,
QToolButton#relatorio_3:hover, QToolButton#grafico_icon:hover,
QToolButton#configuracoes_2:hover, QToolButton#sair_3:hover {
    background: #eaf2f8;
    border-color: #dce8f1;
}

/* Painéis e navegação */
QFrame#frame_4, QFrame#frame_6 {
    background: #ffffff;
    border: 1px solid #e0e7ef;
    border-radius: 10px;
}
QFrame#frame_7, QFrame#frame_8, QFrame#frame_9,
QFrame#frame_10, QFrame#frame_11 {
    background: #ffffff;
    border: 1px solid #e2e9f0;
    border-radius: 9px;
}
QWidget#janel_direita {
    background: #ffffff;
    border-left: 1px solid #dce5ee;
}
QWidget#widget_2 {
    background: #ffffff;
    border-top: 1px solid #dce5ee;
}
QWidget#janela_graficos {
    background: #ffffff;
    border: 1px solid #e0e7ef;
    border-radius: 9px;
}
QWidget#scrollAreaWidgetContents_2,
QWidget#scrollAreaWidgetContents_5 {
    background: #ffffff;
}
QScrollArea, QStackedWidget, QTabWidget::pane {
    background: transparent;
    border: 0;
}
QScrollBar:vertical {
    background: #f1f4f7;
    width: 9px;
    margin: 2px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #c5d2df;
    min-height: 28px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover { background: #9eb4c8; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QSplitter::handle {
    background: #e3eaf1;
}
QSplitter::handle:hover {
    background: #a9c6dc;
}

/* Secções, métricas e gráficos */
QGroupBox {
    background: #ffffff;
    border: 1px solid #dfe7ef;
    border-radius: 9px;
    margin-top: 14px;
    padding: 13px 10px 9px 10px;
    color: #29465f;
    font-weight: 700;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 11px;
    padding: 0 6px;
    color: #264762;
    background: #ffffff;
}
QLabel#label_2 {
    color: #1d3f5c;
    font-size: 11pt;
    font-weight: 750;
    padding: 5px 2px;
}
QLabel#label_11, QLabel#label_12 {
    color: #1c4666;
    font-size: 13pt;
    font-weight: 750;
}
QLabel#vazao_label_2, QLabel#diametro_label,
QLabel#label_14, QLabel#label, QLabel#perdas,
QLabel#label_5, QLabel#label_13 {
    color: #64778a;
    font-size: 8.5pt;
}
QLabel#vazao_resul, QLabel#diametro_resul,
QLabel#seccao_resul, QLabel#velocidade_resul,
QLabel#perdas_resul, QLabel#label_18, QLabel#label_19 {
    color: #174f79;
    font-size: 9.5pt;
    font-weight: 750;
    background: #f0f6fb;
    border: 1px solid #e2edf5;
    border-radius: 5px;
    padding: 5px 7px;
}
QHeaderView::section {
    background: #edf3f8;
    color: #36536d;
    border: 0;
    border-bottom: 1px solid #d8e2eb;
    padding: 8px;
    font-weight: 700;
}
QTableView, QListWidget {
    background: #ffffff;
    alternate-background-color: #f7fafc;
    border: 1px solid #dce5ed;
    border-radius: 7px;
    gridline-color: #edf1f5;
    selection-background-color: #e4f0f8;
    selection-color: #174f79;
}
QTabBar::tab {
    background: #eef3f7;
    color: #5c7185;
    border: 1px solid #dbe4ec;
    padding: 8px 13px;
    margin-right: 3px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}
QTabBar::tab:selected {
    background: #ffffff;
    color: #176da8;
    font-weight: 700;
    border-bottom-color: #ffffff;
}
QToolTip {
    background: #1b344a;
    color: #ffffff;
    border: 1px solid #36556f;
    border-radius: 4px;
    padding: 6px 8px;
}
"""


_CHART_PRESENTATION = {
    "altura": ("Altura manométrica × caudal", "Caudal", "Altura manométrica"),
    "potencia": ("Potência × caudal", "Caudal", "Potência"),
    "rendimento": ("Rendimento × caudal", "Caudal", "Rendimento"),
    "npsh": ("NPSH requerido × caudal", "Caudal", "NPSH requerido"),
    "serie": ("Associação de bombas em série", "Caudal", "Altura manométrica"),
    "paralelo": ("Associação de bombas em paralelo", "Caudal", "Altura manométrica"),
}


def _definir_papel(widget, papel: str) -> None:
    try:
        widget.setProperty("uiRole", papel)
        widget.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
    except Exception:
        logger.debug("Não foi possível aplicar papel visual a %r", widget, exc_info=True)


def _limpar_estilos_legados(root) -> None:
    """Remove folhas locais do Designer para que o tema único seja consistente."""
    try:
        for child in root.findChildren(QWidget):
            # A página do mapa é HTML/Leaflet; não deve receber intervenção visual Qt.
            if child.objectName() == "view":
                continue
            if child.styleSheet():
                child.setStyleSheet("")
    except Exception:
        logger.debug("Não foi possível limpar todos os estilos antigos", exc_info=True)


def _adicionar_marca_superior(window, root) -> None:
    """Adiciona uma identificação discreta à barra já existente."""
    try:
        layout = getattr(window, "horizontalLayout_4", None)
        if layout is None or root.findChild(QWidget, "brandHeader") is not None:
            return

        marca = QWidget(root)
        marca.setObjectName("brandHeader")
        marca_layout = QVBoxLayout(marca)
        marca_layout.setContentsMargins(12, 0, 5, 0)
        marca_layout.setSpacing(0)

        titulo = QLabel("AquaPump", marca)
        titulo.setObjectName("brandTitle")
        subtitulo = QLabel("DIMENSIONAMENTO HIDRÁULICO", marca)
        subtitulo.setObjectName("brandSubtitle")
        marca_layout.addWidget(titulo)
        marca_layout.addWidget(subtitulo)
        layout.addWidget(marca, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    except Exception:
        logger.debug("Não foi possível adicionar a marca superior", exc_info=True)


def _configurar_controlos(window, root) -> None:
    """Normaliza alturas, cursores, papéis de acção e tooltips dos ícones."""
    toolbar = ("arquivo_2", "config_2", "relatorio_2", "ajuda_2")
    primary = ("aplicar", "selecionar", "salvar", "salvar_2", "salvar_projecto")
    danger = ("sair_2", "sair_3")

    for name in toolbar:
        widget = getattr(window, name, None)
        if widget is not None:
            _definir_papel(widget, "toolbar")
            widget.setMinimumHeight(36)
            widget.setMaximumWidth(150)

    for name in primary:
        widget = getattr(window, name, None)
        if widget is not None:
            _definir_papel(widget, "primary")

    for name in danger:
        widget = getattr(window, name, None)
        if widget is not None:
            _definir_papel(widget, "danger")

    # Botões principais da navegação, cujos ícones não têm texto visível.
    tooltips = {
        "abrir_layout_3": "Abrir ou recolher a barra lateral",
        "pesquisar_3": "Pesquisar no projecto",
        "projeto": "Aceder às operações do projecto",
        "exportar_2": "Exportar dados do projecto",
        "relatorio_3": "Abrir opções de relatório",
        "grafico_icon": "Abrir cálculos e gráficos",
        "configuracoes_2": "Abrir definições do AquaPump",
        "sair_3": "Sair da aplicação",
        "fechar_perfil": "Fechar o perfil longitudinal",
        "opcoes_perfil": "Opções do perfil longitudinal",
        "expandir_2": "Expandir o perfil longitudinal",
        "fechar_lateral_2": "Fechar o painel de resultados",
        "definicoes_direita_3": "Escolher o gráfico apresentado",
    }
    for name, tip in tooltips.items():
        widget = getattr(window, name, None)
        if widget is not None:
            widget.setToolTip(tip)
            try:
                widget.setAccessibleName(tip)
                widget.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            except Exception:
                pass

    # Campos de entrada e botões ficam com alturas consistentes.
    try:
        for name in ("Vazao_2", "Vazao"):
            field = getattr(window, name, None)
            if field is not None:
                field.setMinimumHeight(38)
                field.setMaximumHeight(42)
        for child in root.findChildren(QWidget):
            cls = child.metaObject().className()
            if cls in ("QPushButton", "QToolButton"):
                child.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
    except Exception:
        logger.debug("Não foi possível normalizar os controlos", exc_info=True)


def aplicar_estilo_interface(window) -> None:
    """Aplica tema, espaçamento e hierarquia visual à janela principal."""
    root = getattr(window, "_ui_container", window)

    # Limpar regras locais do Qt Designer que conflituam com o tema unificado.
    _limpar_estilos_legados(root)
    root.setStyleSheet(_UI_STYLESHEET)
    _adicionar_marca_superior(window, root)
    _configurar_controlos(window, root)

    if hasattr(window, "setMinimumSize"):
        window.setMinimumSize(1080, 690)

    # Ritmo visual e margens dos principais contentores.
    try:
        if hasattr(window, "verticalLayout_8"):
            window.verticalLayout_8.setContentsMargins(10, 7, 10, 10)
            window.verticalLayout_8.setSpacing(7)
        if hasattr(window, "horizontalLayout_4"):
            window.horizontalLayout_4.setContentsMargins(5, 3, 5, 5)
            window.horizontalLayout_4.setSpacing(5)
        if hasattr(window, "verticalLayout_7"):
            window.verticalLayout_7.setContentsMargins(7, 7, 7, 7)
            window.verticalLayout_7.setSpacing(7)
        if hasattr(window, "verticalLayout_9"):
            window.verticalLayout_9.setContentsMargins(8, 8, 8, 8)
            window.verticalLayout_9.setSpacing(8)
        if hasattr(window, "verticalLayout_10"):
            window.verticalLayout_10.setContentsMargins(8, 5, 8, 8)
            window.verticalLayout_10.setSpacing(8)
        if hasattr(window, "horizontalLayout_31"):
            window.horizontalLayout_31.setContentsMargins(8, 5, 8, 5)
            window.horizontalLayout_31.setSpacing(7)
        if hasattr(window, "stackedWidget_3"):
            window.stackedWidget_3.setMinimumHeight(190)
        if hasattr(window, "splitter"):
            window.splitter.setHandleWidth(6)
        if hasattr(window, "splitter_2"):
            window.splitter_2.setHandleWidth(6)
    except Exception:
        logger.debug("Não foi possível ajustar os espaçamentos", exc_info=True)

    # Atribuir área útil ao mapa; painéis recolhidos continuam recolhidos.
    def ajustar_splitters():
        try:
            if hasattr(window, "splitter_2"):
                splitter = window.splitter_2
                splitter.setStretchFactor(0, 4)
                splitter.setStretchFactor(1, 1)
                if splitter.width() > 0:
                    # Painel de resultados fica mais estreito que a área do mapa.
                    splitter.setSizes([int(splitter.width() * 0.76), int(splitter.width() * 0.24)])
            if hasattr(window, "splitter"):
                splitter = window.splitter
                splitter.setStretchFactor(0, 5)
                splitter.setStretchFactor(1, 1)
                if splitter.height() > 0:
                    # O perfil longitudinal usa menos espaço que o mapa.
                    splitter.setSizes([int(splitter.height() * 0.82), int(splitter.height() * 0.18)])
        except Exception:
            logger.debug("Não foi possível ajustar automaticamente os splitters", exc_info=True)

    QTimer.singleShot(0, ajustar_splitters)


def aplicar_estilo_grafico(grafico, tipo: str | None = None) -> None:
    """Padroniza gráficos Matplotlib sem alterar os dados ou as curvas calculadas."""
    if getattr(grafico, "_aquapump_theme_installed", False):
        return

    tipo = (tipo or getattr(grafico, "_aquapump_chart_type", "") or "").lower()
    titulo, xlabel, ylabel = _CHART_PRESENTATION.get(
        tipo, ("Resultados hidráulicos", "Caudal", "Parâmetro")
    )

    def style_axes():
        try:
            figure = grafico.figure
            figure.set_facecolor("#ffffff")
            for ax in figure.axes:
                ax.set_facecolor("#ffffff")
                ax.set_axisbelow(True)
                ax.tick_params(
                    axis="both", which="major", labelsize=8.5,
                    colors="#5d7185", length=3.2, width=0.75,
                )
                ax.xaxis.label.set_color("#536b80")
                ax.yaxis.label.set_color("#536b80")
                ax.xaxis.label.set_size(9)
                ax.yaxis.label.set_size(9)

                # Preencher apenas rótulos/títulos ausentes: os rótulos definidos
                # pelo módulo de cálculo têm sempre prioridade.
                if not ax.get_title().strip():
                    ax.set_title(titulo, loc="left", pad=10, fontsize=10.5, weight="bold")
                if not ax.get_xlabel().strip():
                    ax.set_xlabel(xlabel)
                if not ax.get_ylabel().strip():
                    ax.set_ylabel(ylabel)

                ax.grid(
                    True, which="major", axis="both",
                    color="#e7edf3", linestyle="-", linewidth=0.65,
                )
                ax.margins(x=0.035, y=0.075)
                for spine_name, spine in ax.spines.items():
                    if spine_name in ("top", "right"):
                        spine.set_visible(False)
                    else:
                        spine.set_color("#cbd7e2")
                        spine.set_linewidth(0.8)

                # Realçar legibilidade sem substituir cores nem valores das curvas.
                for line in ax.get_lines():
                    line.set_linewidth(max(float(line.get_linewidth() or 0), 1.9))
                    line.set_solid_capstyle("round")
                    line.set_solid_joinstyle("round")

                legend = ax.get_legend()
                if legend is not None:
                    legend.set_frame_on(True)
                    legend.get_frame().set_facecolor("#ffffff")
                    legend.get_frame().set_edgecolor("#dce5ed")
                    legend.get_frame().set_linewidth(0.8)
                    legend.get_frame().set_alpha(0.96)
                    for label in legend.get_texts():
                        label.set_color("#405970")
                        label.set_fontsize(8)

            figure.tight_layout(pad=1.5)
            grafico.canvas.draw_idle()
        except Exception:
            logger.debug("Não foi possível aplicar o tema ao gráfico", exc_info=True)

    original_plotar_dados = getattr(grafico, "plotar_dados", None)
    if callable(original_plotar_dados):
        def plotar_dados_com_tema(*args, **kwargs):
            result = original_plotar_dados(*args, **kwargs)
            style_axes()
            return result
        grafico.plotar_dados = plotar_dados_com_tema

    original_plotar_curva_completa = getattr(grafico, "plotar_curva_completa", None)
    if callable(original_plotar_curva_completa):
        def plotar_curva_completa_com_tema(*args, **kwargs):
            result = original_plotar_curva_completa(*args, **kwargs)
            style_axes()
            return result
        grafico.plotar_curva_completa = plotar_curva_completa_com_tema

    if hasattr(grafico, "toolbar"):
        grafico.toolbar.setStyleSheet("""
            QToolBar { background: #f8fafc; border: 0; spacing: 5px; padding: 4px; }
            QToolButton { background: transparent; border: 0; border-radius: 5px; padding: 4px; }
            QToolButton:hover { background: #e8f1f8; }
        """)
    if hasattr(grafico, "setStyleSheet"):
        grafico.setStyleSheet(
            "background: #ffffff; border: 1px solid #e1e8ef; border-radius: 8px;"
        )
    grafico._aquapump_chart_type = tipo
    grafico._aquapump_theme_installed = True
    style_axes()
