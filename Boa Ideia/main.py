import os
import re
import sys
import json
import logging
import img.img_rc

# ================== Qt Imports ==================
from PySide6.QtCore import (
    Qt, QUrl, QEvent, QSize, QPoint, QTimer, Signal, Slot, QSettings, QStringListModel,
    QPropertyAnimation, QEasingCurve
)
from PySide6.QtGui import (
    QIcon, QAction, QDoubleValidator, QSurfaceFormat, QPixmap
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QMenu, QCompleter, QToolButton,
    QMessageBox, QFileDialog, QVBoxLayout, QSizePolicy,
    QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QComboBox,
    QListWidget, QListWidgetItem, QAbstractItemView, QPushButton
)
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest

# ================== Bibliotecas Externas ==================
from qframelesswindow import FramelessMainWindow as FramelessWindow
from matplotlib import pyplot as plt
import numpy as np
import CoolProp.CoolProp as CP
from scipy.constants import g

# ================== Importacoes Locais (GUI) ==================
from gui.Ui_main import Ui_AquaPump
from gui.main_about import Dialog

# ================== Importacoes Locais (Scripts) ==================
from src.pdf_gen import PDF
from src.csv_gen import CSV
from src.menus import Menus
from src.definicoes import Definicoes
from src.requisicoes import Pesquisa
from src.conexoes_sinais import ConexoesUI
from src.configurações import Configuracoes
from src.JavaScript import Mapa
from src.animações import Animações
from src.historico import HistoricoManager
from src.gestor_database import GestorDatabase
from src.Observações import Observacoes
from src.web_channel import (
    Dados, Altura_Geometrica, Dimensao_Tubulacao, Acessorios_sistema,
    CurvasBombasChannel
)

# ================== Importacoes Locais (Calculos) ==================
from calculos.perdas_cargas import Perdas
from calculos.curvas_bomba import Grafico
from calculos.unidades import ConversorUnidades
from calculos.dimensionamento_tubulação import Tubulacao
from src.modelo_hidraulico import ModeloHidraulico, ErroModeloHidraulico
from src.interface_aquapump import AquaPumpWebPage, aplicar_estilo_interface, aplicar_estilo_grafico

# Os modelos de bombas são importados de forma diferida na inicialização do
# módulo de associações, para que a aplicação base continue a abrir mesmo
# quando esses ficheiros ainda não foram instalados.

# ================== Logging Configuration ==================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ================== WebEngine Configurations ==================
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu-vsync --disable-frame-rate-limit")


# ==========================================================
#                       MAIN WINDOW
# ==========================================================
class MainWindow(FramelessWindow, Ui_AquaPump):
    """
    Classe principal da aplicação AquaPump para dimensionamento de sistemas de bombeamento.
    """
    bomba_encontrada = Signal(dict)
    def __init__(self, parent=None):
        """Inicializa a janela principal e todos os seus componentes."""
        super().__init__(parent)
        # Ui_AquaPump foi gerada para QWidget, não para QMainWindow.
        # O conteúdo deve ficar no centralWidget do FramelessWindow.
        self._ui_container = QWidget(self)
        self.setupUi(self._ui_container)
        self.setCentralWidget(self._ui_container)
        aplicar_estilo_interface(self)
        self.exportar_csv.setText("Exportar Excel")
        self._historico_path = None
        self.modelo_hidraulico_dados = None
        self.modelo_hidraulico_resultado = None
        self.modelo_hidraulico_erro = None
        self.modelo_hidraulico_perfil = None
        self._modelo_hidraulico_pendente = None
        self._modelo_hidraulico_timer = QTimer(self)
        self._modelo_hidraulico_timer.setSingleShot(True)
        self._modelo_hidraulico_timer.setInterval(90)
        self._modelo_hidraulico_timer.timeout.connect(self._processar_modelo_hidraulico_pendente)

        # ================== INICIALIZAÇÃO DE ATRIBUTOS ==================
        
        # ---------- Configurações da Janela ----------
        self.setWindowTitle("AquaPump")
        # O ícone é definido na QApplication para contornar o crash no QtFrameless.setWindowIcon.
        self.ex_3 = chr(0x00B3)   # Expoente para m³

        # ---------- Atributos de Cálculo do Sistema ----------
        self.vazao = 0.0
        self.tempo = 0.0
        self.diametro_tubulacao = 0.0
        self.comprimento_tubulacao_val = 0.0
        self.altura_geometrica_val = 0.0
        self.localizadas = 0.0
        self.perdas_totais = 0.0
        self.altura_manometrica = 0.0
        self.potencia_requerida = 0.0

        # Estado inicial neutro: não apresentar dados de uma bomba fictícia.
        self.modelo.setText("Nenhuma bomba seleccionada")
        self.vazao_label.setText("Caudal nominal: —")
        self.altura_3.setText("Altura manométrica nominal: —")
        self.potencia_3.setText("Potência nominal: —")
        self.label_10.clear()

        # ---------- Inicialização de Classes Auxiliares ----------
        self._inicializar_classes_auxiliares()
        
        # ---------- Configurações de Interface ----------
        self._configurar_validadores()
        self._configurar_combobox()
        self._configurar_placeholders()
        
        # ---------- WebEngine + Mapa ----------
        self._configurar_webengine()
        
        # ---------- Configurações de Rede ----------
        self._configurar_rede()
        
        # ---------- Conexões de Sinais ----------
        self._configurar_conexoes()
        
        # ---------- Inicialização de Gráficos e Associações ----------
        self._inicializar_graficos()
        self._inicializar_gestor_bombas()
        # Os parâmetros só podem ser recalculados depois de os gráficos existirem.
        self.atualizar_parametros_entrada()
        self.mudanca_dinamica_perdas_carga()

        # ---------- Inicialização de pequenos sinais ------
        self.pequeno_sinal()
        
    # ================== MÉTODOS DE INICIALIZAÇÃO ==================

    def _inicializar_classes_auxiliares(self):
        """Inicializa todas as classes auxiliares utilizadas na aplicação."""
        self.animações = Animações()
        self.relatorio_pdf = PDF()
        self.definicoes = Definicoes(parent=self)
        self.config = Configuracoes()
        self.menu = Menus(parent=self, config=self.config)
        self.conversor = ConversorUnidades()
        self._diametro = Tubulacao()
        self.historico_manager = HistoricoManager(self)
        self.janela_sobre = Dialog()
        
        # Carregar base de dados
        db_caminho = self.caminho_dados(r'data/aquapump.db')
        try:
            self.gestor_db = GestorDatabase(db_caminho)
            logger.info('Base de dados Carregada com sucesso')
        except Exception as e:
            self.gestor_db = None
            logger.warning(f"Erro ao carregar base de dados devido a {e}")

        # Os parâmetros iniciais são calculados no __init__, depois de
        # _inicializar_graficos(), para evitar chamadas prematuras aos gráficos.
        
    def pequeno_sinal(self):
        self.bomba_encontrada.connect(self.iniciar_consulta)

    def _configurar_validadores(self):
        """Configura validadores para campos de entrada numéricos."""
        validator = QDoubleValidator(0.0, 10000.0, 6)
        validator.setNotation(QDoubleValidator.StandardNotation)
        self.Vazao_2.setValidator(validator)
        self.Vazao.setValidator(validator)

    def _configurar_combobox(self):
        """Preenche listas vazias e evita duplicar opções já definidas no Designer."""
        unidades = {
            "icone_2": ["m³/h", "m³/s", "L/s", "L/min", "L/h", "gal/min", "ft³/s"],
            "caudal_box": ["m³/h", "m³/s", "L/s", "L/min", "L/h"],
            "diametro_box": ["m", "cm", "mm", "in", "ft"],
            "comprimento_box": ["m", "cm", "mm", "km", "ft", "in"],
            "altura_box": ["m", "cm", "mm", "ft"],
            "potencia_box": ["kilowatt", "watt", "megawatt", "horsepower", "cv"],
        }
        for nome, opcoes in unidades.items():
            combo = getattr(self, nome, None)
            if combo is not None and combo.count() == 0:
                combo.addItems(opcoes)
                combo.setCurrentIndex(0)

        if self.hazen_will.count() == 0:
            self.hazen_will.addItems(Perdas.get_lista_materiais_hazen())
        self.hazen_will.setHidden(True)
        if self.darcy.count() == 0:
            self.darcy.addItems(Perdas.get_lista_materiais_darcy())

    def _configurar_placeholders(self):
        """Configura textos de placeholder para campos de entrada."""
        self.Vazao_2.setPlaceholderText(f"Vazão em {self.icone_2.currentText()}")
        self.Vazao.setPlaceholderText("Tempo em horas")

    def _configurar_webengine(self):
        """Configura o WebEngine, WebChannel e integração com JavaScript."""
        # Canais de comunicação com JavaScript
        self.altura_geometrica_channel = Altura_Geometrica()
        self.comprimento_tubulacao_channel = Dimensao_Tubulacao()
        self.acessorios_channel = Acessorios_sistema()
        self.curvas_bombas_channel = CurvasBombasChannel()
        self.curvas_bombas_channel.solicitar_dados.connect(self.publicar_curvas_bombas)
        self._payload_curvas_bombas_ultimo = None
        self.acessorios_channel.modelo.connect(self.receber_modelo_hidraulico)
        self.altura_geometrica_channel.altura_recebida.connect(self.receber_altura)
        self.comprimento_tubulacao_channel.comprimento_recebido.connect(self.receber_comprimento)
        self.dados = Dados()

        # Configuração do WebChannel
        self._canal = QWebChannel()
        self.page = AquaPumpWebPage(self)
        self.view.setPage(self.page)
        self.page.setWebChannel(self._canal)
        settings = self.page.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        self.page.loadFinished.connect(self._diagnosticar_carregamento_mapa)

        # Registar todos os objectos antes de carregar o HTML/JavaScript.
        self._canal.registerObject("altura", self.altura_geometrica_channel)
        self._canal.registerObject("comprimento", self.comprimento_tubulacao_channel)
        self._canal.registerObject("acessorios", self.acessorios_channel)
        self._canal.registerObject("curvas_bombas", self.curvas_bombas_channel)

        self.mapinha = Mapa()
        self.page.setHtml(self.mapinha.html_code, QUrl("file:///"))
        self.icone_2.view().setMinimumWidth(60)

    def _diagnosticar_carregamento_mapa(self, sucesso):
        """Verifica o carregamento do documento, Leaflet e ponte QWebChannel."""
        if not sucesso:
            logger.error("O documento do mapa falhou ao carregar no QtWebEngine.")
            return
        self.page.runJavaScript(
            "({leaflet:typeof L!=='undefined', bridge:typeof QWebChannel!=='undefined', charts:typeof Chart!=='undefined', ready:!!window.aquapumpReady})",
            lambda result: logger.info("Estado do mapa QtWebEngine: %s", result)
        )
        # A página pode concluir o carregamento antes de o JS ligar o QWebChannel;
        # o método solicitar() volta a pedir estes dados depois da ligação.
        QTimer.singleShot(250, self.publicar_curvas_bombas)

    def _configurar_rede(self):
        """Configura o gerenciador de rede para download de imagens."""
        self.network_manager = QNetworkAccessManager()
        self.network_manager.finished.connect(self._on_image_downloaded)
        self._imagem_request_label = None

    def _configurar_conexoes(self):
        """Configura todas as conexões de sinais da interface."""
        # Os canais do mapa são ligados directamente em _configurar_webengine.
        # Desactivar o antigo conector legado que esperava acessorios_channel.lista.
        ConexoesUI._conectar_mapa = lambda _self: None
        self.conexoes = ConexoesUI(
            parent=self, menu=self.menu, animacoes=self.animações, configuracoes=self.config
        )
        # O menu original expõe apenas os três primeiros gráficos, apesar de
        # a UI já possuir seis páginas no stackedWidget_3.
        # A substituição é feita no objecto de menu, sem editar o código gerado.
        self.menu.menu_selecao_graficos = self._menu_selecao_graficos_completo

    def _inicializar_graficos(self):
        """Cria cartões de acesso aos gráficos JavaScript e mantém figuras ocultas para PDF."""
        self.grafico_altura = Grafico(self)
        self.grafico_potencia = Grafico(self)
        self.grafico_rendimento = Grafico(self)
        self.grafico_npsh = Grafico(self)
        self.grafico_serie = Grafico(self)
        self.grafico_paralelo = Grafico(self)

        self._grafico_page_ids = {
            "altura": (self.altura, self.grafico_altura, "Curva H × Q", "Altura manométrica em função da vazão."),
            "potencia": (self.potencia, self.grafico_potencia, "Curva P × Q", "Potência absorvida no eixo, segundo os dados fornecidos."),
            "rendimento": (self.rendimento, self.grafico_rendimento, "Rendimento × Q", "Rendimento informado pelo fabricante ou derivado de P e H."),
            "npsh": (self.npsh_2, self.grafico_npsh, "NPSHr × Q", "NPSH requerido por bomba; não é um valor equivalente do conjunto."),
            "serie": (self.serie, self.grafico_serie, "Associação em série", "Comparação das bombas individuais com as curvas combinadas em série."),
            "paralelo": (self.paralelo, self.grafico_paralelo, "Associação em paralelo", "Comparação das bombas individuais com as curvas combinadas em paralelo."),
        }
        for key, (container, grafico, titulo, descricao) in self._grafico_page_ids.items():
            grafico.hide()  # utilizado apenas quando se gera o PDF; não é um gráfico visível da UI
            layout = container.layout()
            if layout is None:
                layout = QVBoxLayout(container)
            else:
                while layout.count():
                    item = layout.takeAt(0)
                    widget = item.widget()
                    if widget is not None and widget is not grafico:
                        widget.deleteLater()
            layout.setContentsMargins(18, 18, 18, 18)
            layout.setSpacing(10)
            label = QLabel(f"<b>{titulo}</b><br>{descricao}<br><br>Este gráfico é renderizado no painel interactivo do mapa, com zoom, legendas e pontos de operação.")
            label.setWordWrap(True)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setObjectName(f"label_grafico_{key}")
            abrir = QPushButton("Abrir gráfico interactivo no mapa")
            abrir.setObjectName(f"btn_abrir_grafico_{key}")
            abrir.setProperty("uiRole", "primary")
            abrir.clicked.connect(lambda checked=False, chart_key=key: self._abrir_grafico_bomba_js(chart_key))
            layout.addStretch(1)
            layout.addWidget(label)
            layout.addWidget(abrir, 0, Qt.AlignmentFlag.AlignHCenter)
            layout.addStretch(1)

    def _inicializar_gestor_bombas(self):
        """Liga o motor de associação aos dois espaços de gráfico existentes.

        O gestor recebe ui=None de propósito: os cálculos principais e os
        resultados apresentados no painel continuam sob responsabilidade do
        MainWindow. Assim evitamos duplicar sinais e sobrescrever resultados.
        """
        try:
            from src.bomba import Bomba as BombaModel
            from src.gestor_bombas import GestorBombas as GestorBombasModel

            self._BombaModel = BombaModel
            self.gestor_bombas = GestorBombasModel(
                ui=None,
                parent=self,
                carregar_demo=False,
                construir_graficos=False,
                conectar_sinais=False,
            )
            # Os seis gráficos são agora renderizados na página JavaScript.
            # O Matplotlib permanece oculto apenas para exportação PDF.
            self.gestor_bombas.graficos = {}
            self.gestor_bombas.atualizar_graficos = self.atualizar_graficos_curvas
            self.acessorios_lista = []
            self._acessorios_gestor_sincronizados = None
            self._criar_controlos_gestor_bombas()
            self._sincronizar_gestor_bombas()
            self.atualizar_graficos_curvas()
        except Exception as exc:
            self.gestor_bombas = None
            self._BombaModel = None
            logger.exception("Não foi possível inicializar o gestor de associações: %s", exc)
            QMessageBox.warning(
                self,
                "Associação de bombas",
                "O módulo de associação não foi iniciado. Verifique os módulos "
                "src/bomba.py, src/associacao_bombas.py e src/gestor_bombas.py.\n\n"
                f"Detalhe: {exc}",
            )

    def _criar_controlos_gestor_bombas(self):
        """Acrescenta controlos ao cabeçalho já existente, sem alterar Ui_main.py."""
        layout = getattr(self, "horizontalLayout_31", None)
        if layout is None:
            logger.warning("Não foi encontrado o cabeçalho dos gráficos para inserir os controlos.")
            return

        self.btn_adicionar_bomba = QPushButton("Adicionar bomba", self.janela_graficos)
        self.btn_adicionar_bomba.setObjectName("btn_adicionar_bomba")
        self.btn_adicionar_bomba.setProperty("uiRole", "primary")
        self.btn_adicionar_bomba.setToolTip(
            "Introduzir os pontos das curvas fornecidas pelo fabricante"
        )
        self.btn_associar_bombas = QPushButton("Associar bombas", self.janela_graficos)
        self.btn_associar_bombas.setObjectName("btn_associar_bombas")
        self.btn_associar_bombas.setProperty("uiRole", "primary")
        self.btn_associar_bombas.setToolTip(
            "Seleccionar duas ou mais bombas e criar uma associação em série ou paralelo"
        )
        self.btn_gerir_bombas = QPushButton("Gerir bombas", self.janela_graficos)
        self.btn_gerir_bombas.setObjectName("btn_gerir_bombas")
        self.btn_gerir_bombas.setToolTip("Consultar e remover bombas registadas no projecto")
        self.btn_adicionar_bomba.clicked.connect(self._adicionar_bomba_ui)
        self.btn_associar_bombas.clicked.connect(self._criar_associacao_ui)
        self.btn_gerir_bombas.clicked.connect(self._gerir_bombas_ui)

        # Os botões ficam antes do espaçador existente no cabeçalho.
        layout.insertWidget(1, self.btn_adicionar_bomba)
        layout.insertWidget(2, self.btn_associar_bombas)
        layout.insertWidget(3, self.btn_gerir_bombas)

    def _menu_selecao_graficos_completo(self):
        """Menu para as seis páginas que já existem em Ui_main.py."""
        menu = QMenu(self)
        paginas = (
            ("Curva H vs Q (Altura vs Vazão)", 0),
            ("Curva de Potência vs Vazão", 1),
            ("Curva de Rendimento vs Vazão", 2),
            ("NPSH requerido vs Vazão", 3),
            ("Associação em Série", 4),
            ("Associação em Paralelo", 5),
        )
        for titulo, indice in paginas:
            acao = QAction(titulo, self)
            acao.triggered.connect(
                lambda checked=False, i=indice, t=titulo: self._selecionar_pagina_grafico(i, t)
            )
            menu.addAction(acao)
        return menu

    def _selecionar_pagina_grafico(self, indice: int, titulo: str):
        self.label_2.setText(titulo)
        self.stackedWidget_3.setCurrentIndex(indice)
        chaves = ("altura", "potencia", "rendimento", "npsh", "serie", "paralelo")
        if 0 <= indice < len(chaves):
            self._abrir_grafico_bomba_js(chaves[indice])

    def _abrir_grafico_bomba_js(self, chave: str = "altura"):
        """Abre e selecciona o gráfico correspondente dentro do WebEngine."""
        if not getattr(self, "page", None):
            return
        chave_json = json.dumps(str(chave))
        self.page.runJavaScript(
            f"if(window.mostrar_grafico_bomba)window.mostrar_grafico_bomba({chave_json});"
        )

    @staticmethod
    def _ler_lista_numerica(texto: str, nome: str, obrigatoria: bool = True):
        """Lê números separados por ponto e vírgula ou espaços; aceita vírgula decimal."""
        texto = str(texto or "").strip()
        if not texto:
            if obrigatoria:
                raise ValueError(f"Preencha a lista de {nome}.")
            return None
        partes = [p for p in re.split(r"[;\s]+", texto) if p]
        try:
            valores = [float(p.replace(",", ".")) for p in partes]
        except ValueError as exc:
            raise ValueError(
                f"A lista de {nome} contém um valor não numérico. "
                "Use ponto e vírgula ou espaços para separar os valores."
            ) from exc
        if len(valores) < 2:
            raise ValueError(f"A lista de {nome} deve conter pelo menos dois pontos.")
        if not np.all(np.isfinite(valores)):
            raise ValueError(f"A lista de {nome} contém valores inválidos.")
        return np.asarray(valores, dtype=float)

    def _adicionar_bomba_ui(self):
        """Regista uma bomba a partir dos pontos das curvas do fabricante."""
        if self.gestor_bombas is None:
            QMessageBox.warning(self, "Associação", "O gestor de bombas não está disponível.")
            return

        dialogo = QDialog(self)
        dialogo.setWindowTitle("Adicionar curva de uma bomba")
        dialogo.setMinimumWidth(430)
        raiz = QVBoxLayout(dialogo)
        formulario = QFormLayout()

        campos = {
            "nome": QLineEdit(),
            "rpm": QLineEdit("3500"),
            "q": QLineEdit(),
            "h": QLineEdit(),
            "p": QLineEdit(),
            "eta": QLineEdit(),
            "npsh": QLineEdit(),
        }
        campos["q"].setPlaceholderText("0; 5; 10; 15; 20  (m³/h)")
        campos["h"].setPlaceholderText("40; 38; 34; 27; 15  (m)")
        campos["p"].setPlaceholderText("0,8; 1,0; 1,4; 1,7; 1,9  (kW) — opcional")
        campos["eta"].setPlaceholderText("0; 35; 55; 68; 45  (%) — opcional")
        campos["npsh"].setPlaceholderText("1,5; 1,8; 2,4; 3,5; 5  (m) — opcional")
        campos["nome"].setPlaceholderText("Fabricante / modelo")

        formulario.addRow("Nome / modelo:", campos["nome"])
        formulario.addRow("Rotação (rpm):", campos["rpm"])
        formulario.addRow("Caudais (m³/h):", campos["q"])
        formulario.addRow("Alturas (m):", campos["h"])
        formulario.addRow("Potência absorvida no eixo (kW):", campos["p"])
        formulario.addRow("Rendimento (%):", campos["eta"])
        formulario.addRow("NPSH requerido (m):", campos["npsh"])
        raiz.addLayout(formulario)
        nota = QLabel(
            "Introduza os pontos na mesma ordem e na mesma quantidade. A potência deve ser a potência "
            "absorvida no eixo (não a potência eléctrica nominal do motor). Se a potência não for "
            "fornecida, pode ser estimada a partir do rendimento; se o rendimento não for fornecido, "
            "pode ser calculado a partir da potência. A vazão é convertida internamente para m³/s."
        )
        nota.setWordWrap(True)
        raiz.addWidget(nota)
        botoes = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botoes.accepted.connect(dialogo.accept)
        botoes.rejected.connect(dialogo.reject)
        raiz.addWidget(botoes)

        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            nome = campos["nome"].text().strip()
            if not nome:
                raise ValueError("Indique o nome ou modelo da bomba.")
            texto_rpm = campos["rpm"].text().strip()
            rpm = float(texto_rpm.replace(",", ".")) if texto_rpm else None
            caudais = self._ler_lista_numerica(campos["q"].text(), "caudais")
            alturas = self._ler_lista_numerica(campos["h"].text(), "alturas")
            potencias_kw = self._ler_lista_numerica(
                campos["p"].text(), "potências", obrigatoria=False
            )
            rendimentos = self._ler_lista_numerica(
                campos["eta"].text(), "rendimentos", obrigatoria=False
            )
            npsh = self._ler_lista_numerica(
                campos["npsh"].text(), "NPSH", obrigatoria=False
            )

            bomba = self._BombaModel(nome=nome, rpm=rpm)
            bomba.definir_dados(
                Q=caudais / 3600.0,
                H=alturas,
                P=None if potencias_kw is None else potencias_kw * 1000.0,
                eta=rendimentos,
                npsh_r=npsh,
            )
            self.gestor_bombas.adicionar_bomba(bomba)
            self.atualizar_graficos_curvas()
            QMessageBox.information(
                self, "Bomba adicionada", f"A curva de '{nome}' foi adicionada ao projecto."
            )
        except Exception as exc:
            QMessageBox.warning(self, "Dados da bomba inválidos", str(exc))

    def _criar_associacao_ui(self):
        """Cria associações seleccionando bombas ou subconjuntos já registados."""
        gestor = getattr(self, "gestor_bombas", None)
        if gestor is None:
            QMessageBox.warning(self, "Associação", "O gestor de bombas não está disponível.")
            return
        if len(gestor.bombas) < 2:
            QMessageBox.information(
                self, "Associar bombas",
                "Introduza pelo menos duas bombas com curvas de fabricante antes de criar uma associação."
            )
            return

        dialogo = QDialog(self)
        dialogo.setWindowTitle("Configurar associação hidráulica")
        dialogo.setMinimumSize(580, 560)
        raiz = QVBoxLayout(dialogo)
        formulario = QFormLayout()
        nome = QLineEdit("Associação personalizada")
        tipo = QComboBox()
        tipo.addItem("Em série — mesma vazão", "serie")
        tipo.addItem("Em paralelo — mesma altura", "paralelo")
        formulario.addRow("Nome do conjunto:", nome)
        formulario.addRow("Configuração:", tipo)
        raiz.addLayout(formulario)

        explicacao = QLabel()
        explicacao.setWordWrap(True)
        explicacao.setObjectName("associationExplanation")
        raiz.addWidget(explicacao)

        lista = QListWidget()
        lista.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        lista.setAlternatingRowColors(True)
        raiz.addWidget(QLabel("Seleccione os elementos que formam este conjunto:"))
        for indice, bomba in enumerate(gestor.bombas):
            qmax = float(bomba.Q_max()) * 3600.0
            try:
                h0_text = f"{float(bomba.H_shutoff()):.1f} m"
                shutoff_ok = True
            except Exception:
                h0_text = "não disponível (sem ponto Q=0)"
                shutoff_ok = False
            item = QListWidgetItem(
                f"BOMBA · {bomba.nome}    |    Qmáx {qmax:.2f} m³/h    |    H₀ {h0_text}"
            )
            item.setData(Qt.ItemDataRole.UserRole, ("bomba", indice))
            if not shutoff_ok:
                item.setToolTip("Esta bomba não pode participar numa associação em paralelo sem ponto de fecho medido Q=0.")
            lista.addItem(item)

        # Grupos manuais podem ser reutilizados em associações aninhadas.
        # As duas associações automáticas são excluídas para evitar duplicações
        # e escolhas ambíguas entre o conjunto automático e o personalizado.
        automaticas = {"Série (todas)", "Paralelo (todas)"}
        for nome_assoc, associacao in gestor.associacoes.items():
            if nome_assoc in automaticas:
                continue
            tipo_assoc = "série" if associacao.tipo == "serie" else "paralelo"
            item = QListWidgetItem(f"SUBCONJUNTO · {nome_assoc}    |    {tipo_assoc}")
            item.setData(Qt.ItemDataRole.UserRole, ("associacao", nome_assoc))
            lista.addItem(item)

        def actualizar_explicacao(*_):
            if tipo.currentData() == "serie":
                explicacao.setText(
                    "SÉRIE — todas as bombas recebem o mesmo caudal; as alturas manométricas somam-se. "
                    "A faixa válida é a intersecção dos intervalos de caudal das curvas. "
                    "É adequada quando se pretende aumentar a altura disponível."
                )
            else:
                explicacao.setText(
                    "PARALELO — todas as bombas trabalham à mesma altura manométrica; os caudais dos ramos somam-se. "
                    "Cada bomba tem de incluir o ponto de fecho Q=0 e uma curva H(Q) decrescente. "
                    "O modelo assume válvula de retenção em cada ramo e não extrapola fora da faixa medida."
                )
        tipo.currentIndexChanged.connect(actualizar_explicacao)
        actualizar_explicacao()

        botoes = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botoes.accepted.connect(dialogo.accept)
        botoes.rejected.connect(dialogo.reject)
        raiz.addWidget(botoes)
        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            seleccionados = [item.data(Qt.ItemDataRole.UserRole) for item in lista.selectedItems()]
            if len(seleccionados) < 2:
                raise ValueError("Seleccione pelo menos dois elementos.")
            nome_associacao = nome.text().strip()
            if not nome_associacao:
                raise ValueError("Indique um nome para a associação.")
            refs = [indice if tipo_ref == "bomba" else nome_ref for tipo_ref, nome_ref in seleccionados]
            tipo_associacao = tipo.currentData()
            self.gestor_bombas.criar_associacao(nome_associacao, tipo_associacao, refs)
            self.atualizar_graficos_curvas()
            pagina = 4 if tipo_associacao == "serie" else 5
            titulo = "Associação em Série" if pagina == 4 else "Associação em Paralelo"
            self._selecionar_pagina_grafico(pagina, titulo)
            QMessageBox.information(
                self, "Associação criada", f"'{nome_associacao}' foi criada e validada com as curvas disponíveis."
            )
        except Exception as exc:
            QMessageBox.warning(self, "Não foi possível associar", str(exc))

    def _gerir_bombas_ui(self):
        """Lista bombas e associações registadas e permite remover uma bomba."""
        gestor = getattr(self, "gestor_bombas", None)
        if gestor is None:
            QMessageBox.warning(self, "Gestão de bombas", "O gestor de bombas não está disponível.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Bombas registadas no projecto")
        dialog.setMinimumSize(560, 430)
        root = QVBoxLayout(dialog)
        root.addWidget(QLabel("Curvas de fabricante introduzidas"))
        pump_list = QListWidget()

        def refresh_list():
            pump_list.clear()
            for index, pump in enumerate(gestor.bombas):
                q_max_value = getattr(pump, "Q_max", 0.0)
                h0_value = getattr(pump, "H_shutoff", 0.0)
                q_bep_value = getattr(pump, "Q_bep", 0.0)
                q_max = float(q_max_value() if callable(q_max_value) else q_max_value or 0.0) * 3600.0
                try:
                    h0 = float(h0_value() if callable(h0_value) else h0_value or 0.0)
                    h0_text = f"{h0:.2f} m"
                except Exception:
                    h0_text = "não disponível"
                q_bep_raw = q_bep_value() if callable(q_bep_value) else q_bep_value
                q_bep = float(q_bep_raw or 0.0) * 3600.0
                item = QListWidgetItem(
                    f"{index + 1}. {pump.nome}    ·    Qmáx {q_max:.2f} m³/h    ·    "
                    f"H₀ {h0_text}    ·    Q(BEP) {q_bep:.2f} m³/h"
                )
                item.setData(Qt.ItemDataRole.UserRole, index)
                pump_list.addItem(item)
            if not gestor.bombas:
                pump_list.addItem(QListWidgetItem("Nenhuma bomba registada."))

        refresh_list()
        root.addWidget(pump_list, 1)
        root.addWidget(QLabel("Associações existentes"))
        assoc_list = QListWidget()

        def refresh_associations():
            assoc_list.clear()
            for name, association in gestor.associacoes.items():
                assoc_list.addItem(f"{name}  ·  {'Série' if association.tipo == 'serie' else 'Paralelo'}")
            if not gestor.associacoes:
                assoc_list.addItem("Nenhuma associação criada.")

        refresh_associations()
        root.addWidget(assoc_list)

        controls = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        remove_button = controls.addButton("Remover bomba seleccionada", QDialogButtonBox.ButtonRole.ActionRole)
        remove_button.setEnabled(bool(gestor.bombas))
        controls.rejected.connect(dialog.reject)
        controls.accepted.connect(dialog.accept)
        close_button = controls.button(QDialogButtonBox.StandardButton.Close)
        if close_button is not None:
            close_button.clicked.connect(dialog.accept)
        remove_button.clicked.connect(lambda: self._remover_bomba_seleccionada(
            gestor, pump_list, refresh_list, refresh_associations, remove_button, dialog
        ))
        root.addWidget(controls)
        dialog.exec()

    def _remover_bomba_seleccionada(
        self, gestor, pump_list, refresh_list, refresh_associations, remove_button, dialog
    ):
        item = pump_list.currentItem()
        if item is None or item.data(Qt.ItemDataRole.UserRole) is None:
            QMessageBox.information(dialog, "Remover bomba", "Seleccione uma bomba válida na lista.")
            return
        index = int(item.data(Qt.ItemDataRole.UserRole))
        name = gestor.bombas[index].nome
        answer = QMessageBox.question(
            dialog, "Confirmar remoção",
            f"Remover '{name}'? As associações que dependem desta bomba também serão removidas."
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            gestor.remover_bomba(index)
            refresh_list()
            refresh_associations()
            remove_button.setEnabled(bool(gestor.bombas))
            self.atualizar_graficos_curvas()
            if not gestor.bombas:
                for grafico in (self.grafico_altura, self.grafico_potencia, self.grafico_rendimento,
                                self.grafico_npsh, self.grafico_serie, self.grafico_paralelo):
                    grafico.limpar()
            QMessageBox.information(dialog, "Gestão de bombas", f"'{name}' foi removida.")
        except Exception as exc:
            QMessageBox.warning(dialog, "Não foi possível remover", str(exc))

    def _sincronizar_gestor_bombas(self):
        """Mantém a curva do sistema das associações alinhada com o dimensionamento.

        Não escreve nos labels da janela nem executa o cálculo principal; apenas
        actualiza os parâmetros usados pela curva do sistema nos gráficos de série
        e paralelo.
        """
        gestor = getattr(self, "gestor_bombas", None)
        if gestor is None:
            return
        # O gestor de curvas de bombas usa actualmente um único diâmetro e
        # comprimento equivalentes. Não o alimentar com uma rede de vários
        # troços evita apresentar uma curva do sistema tecnicamente enganadora.
        modelo = getattr(self, "modelo_hidraulico_dados", None)
        if isinstance(modelo, dict) and modelo.get("pipes"):
            logger.info(
                "Curva do sistema do gestor de bombas não sincronizada: "
                "falta ainda adaptar o solver de bombas ao modelo multi-troço."
            )
            return
        try:
            parametros = {}
            altura = float(self.altura_geometrica_val)
            comprimento = max(0.0, float(self.comprimento_tubulacao_val))
            if not np.isclose(gestor.H_geometrico, altura):
                parametros["H_geometrico"] = altura
            if not np.isclose(gestor.comprimento_m, comprimento):
                parametros["comprimento_m"] = comprimento

            diametro = float(self.diametro_tubulacao)
            if np.isfinite(diametro) and diametro > 0 and not np.isclose(
                gestor.perdas.diametro_m, diametro
            ):
                parametros["diametro_m"] = diametro

            material_darcy = self.darcy.currentText().strip()
            material_hazen = self.hazen_will.currentText().strip()
            if material_darcy and gestor.material_darcy != material_darcy:
                parametros["material"] = material_darcy
            if material_hazen and gestor.material_hazen != material_hazen:
                parametros["material_hazen"] = material_hazen

            metodo = "darcy" if self.radioButton_10.isChecked() else "hazen"
            if gestor.metodo_perdas != metodo:
                parametros["metodo_perdas"] = metodo

            tempo = float(self.tempo)
            if np.isfinite(tempo) and 0 < tempo <= 24 and not np.isclose(
                gestor.tempo_funcionamento_h, tempo
            ):
                parametros["tempo_funcionamento_h"] = tempo

            acessorios = list(getattr(self, "acessorios_lista", []))
            if self._acessorios_gestor_sincronizados != acessorios:
                parametros["acessorios"] = acessorios
                self._acessorios_gestor_sincronizados = list(acessorios)

            if parametros:
                gestor.configurar_sistema(**parametros)
        except Exception as exc:
            logger.warning("Não foi possível sincronizar a curva do sistema das associações: %s", exc)

    # ================== MÉTODOS DE CARREGAMENTO DE ARQUIVOS ==================

    def caminho_dados(self, caminho_relactivo):
        """
        Garante que os arquivos sejam carregados tanto nos testes de Python como no .exe.
        
        Args:
            caminho_relactivo: Caminho relativo do arquivo
            
        Returns:
            str: Caminho absoluto do arquivo
        """
        if hasattr(sys, "_MEIPASS"):
            base = sys._MEIPASS
        else:
            base = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base, caminho_relactivo)

    # ================== MÉTODOS DE CÁLCULO DO SISTEMA ==================

    def actualizar_vazao(self):
        """Retorna a unidade de vazão selecionada."""
        return self.icone_2.currentText()

    def atualizar_parametros_entrada(self):
        """Lê os valores de entrada (vazão, tempo) e recalcula o sistema."""
        texto_vazao = self.Vazao_2.text().strip().replace(',', '.')
        self.vazao_geral = float(texto_vazao) if texto_vazao else 0.0
        self.vazao = self.conversor.converter_vazao(self.vazao_geral, self.icone_2.currentText(), 'm³/s')
        print("Vazão atualizada:", self.vazao, "m³/s")
        self.vazao_resul.setText(f"{self.vazao_geral} {self.icone_2.currentText()}")

        texto_tempo = self.Vazao.text().strip().replace(',', '.')
        self.tempo = float(texto_tempo) if texto_tempo else 0.0

        self.calculo_diametro_tubulacao()
        self.perdas_carga()
        self.recalcular_sistema_completo()

    def calculo_diametro_tubulacao(self):
        """Calcula o diâmetro da tubulação."""
        self.diametro_tubulacao = self._diametro.calcular_diametro(
            self.vazao, self.tempo
        )
        self.diametro_resul.setText(f"{self.diametro_tubulacao:.3f} {self.comprimento_box.currentText()}")
        self.seccao_resul.setText(f"{self._diametro.area_seccao():.3f} m²")

        print(f"Diâmetro da tubulação calculado: {self.diametro_tubulacao} m ")
        print(f"Área da seção calculada: {self._diametro.area_seccao():.6f}")
        
    def perdas_carga(self):
        """Instancia a classe de Perdas com os parâmetros atuais de forma segura."""
        vazao_m3s = max(self.vazao, 1e-9)  # Garantir vazão mínima
        diametro_seguro = max(self.diametro_tubulacao, 0.001)  # Diâmetro mínimo de 1mm
        area_segura = max(self._diametro.area_seccao(), 1e-6)  # Área mínima
        
        try:
            self.perdas = Perdas(
                vazao_m3s,
                diametro_seguro,
                area_segura,
                self.darcy.currentText(),
                self.hazen_will.currentText()
            )
        except Exception as e:
            logger.error(f"Erro ao instanciar classe Perdas: {e}")
            # Fallback: criar instância com valores padrão seguros
            self.perdas = Perdas(0.001, 0.1, 0.007854, self.darcy.currentText(), self.hazen_will.currentText())

        # A classe Perdas é recriada quando caudal/tempo mudam. Reaplicar a
        # lista do editor evita perder acessórios e os K/DN definidos pelo utilizador.
        acessorios_guardados = getattr(self, "acessorios_lista", None)
        if acessorios_guardados is not None:
            try:
                self.perdas.definir_acessorios_lista(acessorios_guardados)
                self.localizadas = self.perdas.calcular_perdas_localizadas()
            except (TypeError, ValueError, AttributeError) as erro:
                logger.warning("Não foi possível restaurar acessórios após actualizar parâmetros: %s", erro)
                self.localizadas = 0.0

    def calcular_potencia(self):
        """Calcula a potencia em KW."""
        self.potencia_requerida = self._diametro.calcular_potencia(self.altura_manometrica, self.vazao)
        self.label_19.setText(f"{self.potencia_requerida:.3f} {self.potencia_box.currentText()}")
        print("Potência calculada:", self.potencia_requerida, "KW")

    def calcular_altura_manometrica(self):
        """Calcula a altura manométrica."""
        self.altura_manometrica = self.altura_geometrica_val + self.perdas_totais
        self.label_18.setText(f"{self.altura_manometrica:.3f} {self.comprimento_box.currentText()}")
        print("Altura manométrica calculada:", self.altura_manometrica)

    def _enviar_perfil_hidraulico_js(self, resultado):
        """Gera HGL/EGL com condições de fronteira explícitas e envia ao SVG."""
        modelo = getattr(self, "modelo_hidraulico_dados", None)
        if not isinstance(modelo, dict) or not isinstance(resultado, dict):
            return

        # A cota piezométrica inicial é uma condição de fronteira; nunca é
        # inferida da altura geométrica ou da perda total.
        cota_inicial = modelo.get("cota_piezometrica_inicial_m")
        if cota_inicial is None:
            cota_inicial = getattr(self, "cota_piezometrica_inicial_m", None)
        if cota_inicial is None:
            self.page.runJavaScript("window.limpar_perfil_hidraulico && window.limpar_perfil_hidraulico();")
            return

        try:
            perfil = ModeloHidraulico.gerar_perfil_longitudinal(
                modelo=modelo,
                resultado=resultado,
                cota_piezometrica_inicial_m=float(cota_inicial),
            )
            payload = json.dumps(perfil, ensure_ascii=False, allow_nan=False)
            self.page.runJavaScript(
                "window.receber_perfil_hidraulico && window.receber_perfil_hidraulico(" + payload + ");"
            )
            self.modelo_hidraulico_perfil = perfil
        except (ErroModeloHidraulico, TypeError, ValueError, KeyError) as exc:
            self.modelo_hidraulico_perfil = None
            logger.info("Perfil hidráulico ainda não disponível: %s", exc)
            self.page.runJavaScript("window.limpar_perfil_hidraulico && window.limpar_perfil_hidraulico();")

    @staticmethod
    def _enriquecer_diametros_resultado(modelo, resultado):
        """Distingue DN comercial do diâmetro interno efectivamente usado."""
        if not isinstance(modelo, dict) or not isinstance(resultado, dict):
            return resultado
        pipes = modelo.get("pipes") or modelo.get("tubulacoes") or []
        by_id = {str(p.get("id")): p for p in pipes if isinstance(p, dict)}
        avisos = list(resultado.get("avisos", []) or [])
        assumidos = []
        for troco in resultado.get("trocos", []) or []:
            pipe = by_id.get(str(troco.get("id")), {})
            nominal = pipe.get("diametro_dn", pipe.get("dn"))
            interno_informado = pipe.get("diametro_interno_mm")
            if interno_informado is None or str(interno_informado).strip() == "":
                interno_usado = nominal
                assumido = True
                assumidos.append(str(troco.get("id")))
            else:
                interno_usado = interno_informado
                assumido = False
            if interno_usado is not None:
                interno_usado = float(interno_usado)
            troco["diametro_nominal_mm"] = None if nominal is None else float(nominal)
            troco["diametro_interno_mm"] = interno_usado
            troco["diametro_interno_assumido_mm"] = interno_usado  # compatibilidade
            troco["diametro_interno_assumido"] = assumido
        if assumidos:
            avisos.append(
                "O DN foi usado como aproximação do diâmetro interno nos troços: "
                + ", ".join(assumidos)
                + ". Introduza o diâmetro interno real da ficha técnica para melhorar a precisão."
            )
        resultado["avisos"] = list(dict.fromkeys(avisos))
        resultado["nota_diametros"] = (
            "Foram usados diâmetros internos introduzidos pelo utilizador."
            if not assumidos else
            "Em alguns troços, o DN comercial foi usado como aproximação do diâmetro interno."
        )
        resultado["nota"] = (
            resultado["nota_diametros"]
            + " O solver desta versão calcula apenas uma linha hidráulica aberta em série."
        )
        return resultado

    def _calcular_perdas_esquema_hidraulico(self):
        """Calcula a linha principal por troços com DN e material próprios.

        Devolve None quando o editor ainda não enviou troços, para manter o
        fluxo legado (mapa + parâmetros globais) sem alterações.
        """
        modelo = getattr(self, "modelo_hidraulico_dados", None)
        if not isinstance(modelo, dict) or not modelo.get("pipes"):
            return None

        metodo = "darcy" if self.radioButton_10.isChecked() else "hazen"
        resultado = ModeloHidraulico.calcular(
            modelo=modelo,
            vazao_m3s=self.vazao,
            metodo=metodo,
            material_darcy_padrao=self.darcy.currentText(),
            material_hazen_padrao=self.hazen_will.currentText(),
        )
        resultado = self._enriquecer_diametros_resultado(modelo, resultado)
        self.modelo_hidraulico_resultado = resultado
        self.modelo_hidraulico_erro = None
        self._enviar_perfil_hidraulico_js(resultado)
        return resultado

    @Slot()
    def recalcular_sistema_completo(self):
        """Recalcula o sistema; usa o modelo por troços quando existe esquema."""
        modelo_ativo = bool(
            isinstance(getattr(self, "modelo_hidraulico_dados", None), dict)
            and self.modelo_hidraulico_dados.get("pipes")
        )

        if self.vazao <= 1e-9 or (not modelo_ativo and self.diametro_tubulacao <= 1e-6):
            self.perdas_totais = 0.0
            self.localizadas = 0.0
            self.altura_manometrica = self.altura_geometrica_val
            self.potencia_requerida = 0.0
            self.perdas_resul.setText(f"0.000 {self.comprimento_box.currentText()}")
            self.label_18.setText(f"{self.altura_geometrica_val:.3f} {self.comprimento_box.currentText()}")
            self.label_19.setText(f"0.000 {self.potencia_box.currentText()}")
            self._sincronizar_gestor_bombas()
            try:
                self.atualizar_graficos_curvas()
            except Exception as exc:
                logger.warning("Erro ao actualizar gráficos com valores mínimos: %s", exc)
            return

        if not hasattr(self, "perdas") or (not modelo_ativo and self.diametro_tubulacao <= 1e-6):
            logger.warning("Parâmetros insuficientes para cálculo de perdas")
            self._sincronizar_gestor_bombas()
            return

        try:
            if modelo_ativo:
                resultado = self._calcular_perdas_esquema_hidraulico()
                perda_distribuida = resultado["perdas_distribuidas_m"]
                self.localizadas = resultado["perdas_localizadas_m"]
                self.comprimento_tubulacao_val = resultado["comprimento_total_m"]
                linhas_tooltip = ["Perdas por troço:"]
                for troco in resultado.get("trocos", []):
                    linhas_tooltip.append(
                        f"{troco['id']}: distribuída {troco['perda_distribuida_m']:.3f} m; "
                        f"localizada {troco['perda_localizada_m']:.3f} m; "
                        f"total {troco['perda_total_m']:.3f} m"
                    )
                linhas_tooltip.append(resultado.get("nota", ""))
                self.perdas_resul.setToolTip("\n".join(linhas_tooltip))
                for aviso in resultado.get("avisos", []):
                    logger.warning("Modelo hidráulico: %s", aviso)
            else:
                self.perdas_resul.setToolTip("")
                perda_distribuida = 0.0
                if self.comprimento_tubulacao_val > 1e-6:
                    if self.radioButton_10.isChecked():
                        self.perdas.definir_material_darcy(self.darcy.currentText())
                        perda_distribuida = self.perdas.calcular_perda_carga_darcy(
                            self.comprimento_tubulacao_val
                        )
                    elif self.radioButton_9.isChecked():
                        self.perdas.definir_material_hazen(self.hazen_will.currentText())
                        perda_distribuida = self.perdas.calcular_perda_carga_hazen_williams(
                            self.comprimento_tubulacao_val
                        )
                # Mantém o cálculo localizado do fluxo anterior.
                self.localizadas = self.perdas.calcular_perdas_localizadas()

            self.perdas_totais = max(0.0, perda_distribuida + self.localizadas)
            self.calcular_potencia()
            self.perdas_resul.setText(
                f"{self.perdas_totais:.3f} {self.comprimento_box.currentText()}"
            )
            logger.info("Perdas totais calculadas: %.6f m", self.perdas_totais)
            self.calcular_altura_manometrica()
            # Sincronizar primeiro: a curva do sistema tem de usar o diâmetro,
            # tempo, materiais e acessórios acabados de recalcular.
            self._sincronizar_gestor_bombas()
            self.atualizar_graficos_curvas()

        except (ErroModeloHidraulico, ValueError, TypeError, AttributeError, ZeroDivisionError) as exc:
            self.modelo_hidraulico_erro = str(exc)
            self.modelo_hidraulico_resultado = None
            logger.error("Modelo hidráulico não calculado: %s", exc)
            # Não publicar um resultado hidráulico fictício. O utilizador vê
            # explicitamente que o esquema precisa de correcção.
            self.perdas_totais = 0.0
            self.localizadas = 0.0
            self.altura_manometrica = 0.0
            self.potencia_requerida = 0.0
            self.perdas_resul.setText("Verificar esquema")
            self.perdas_resul.setToolTip(f"Modelo hidráulico inválido: {exc}")
            self.label_18.setText("Modelo inválido")
            self.label_19.setText("—")
            return
        except Exception as exc:
            logger.error("Erro no cálculo do sistema hidráulico: %s", exc, exc_info=True)
            self.perdas_totais = 0.0
            self.altura_manometrica = self.altura_geometrica_val
            return

        self._sincronizar_gestor_bombas()

    # ================== MÉTODOS DE COMUNICAÇÃO COM JAVASCRIPT ==================

    @Slot('QVariant')
    def receber_modelo_hidraulico(self, modelo):
        """Recebe o modelo do mapa e agrupa actualizações rápidas em lote."""
        if not isinstance(modelo, dict):
            logger.warning("O editor enviou um modelo hidráulico num formato inválido.")
            return
        pipes = modelo.get("pipes", [])
        components = modelo.get("components", [])
        if not isinstance(pipes, list) or not isinstance(components, list):
            logger.warning("O modelo hidráulico contém listas inválidas.")
            return
        self._modelo_hidraulico_pendente = modelo
        self._modelo_hidraulico_timer.start(90)

    def _processar_modelo_hidraulico_pendente(self):
        """Aplica a última versão recebida, evitando recálculos a cada pixel arrastado."""
        modelo = self._modelo_hidraulico_pendente
        self._modelo_hidraulico_pendente = None
        if not isinstance(modelo, dict):
            return
        self.modelo_hidraulico_dados = modelo
        self.acessorios_lista = list(modelo.get("components", []))
        if hasattr(self, "perdas"):
            try:
                self.perdas.definir_acessorios_lista(self.acessorios_lista)
            except Exception as exc:
                logger.warning("Não foi possível sincronizar acessórios: %s", exc)
        self.recalcular_sistema_completo()

    @Slot(list)
    def definir_acessorios(self, lista):
        """Recebe a lista de acessórios do JS e recalcula o sistema."""
        if not hasattr(self, 'perdas'):
            return
        self.acessorios_lista = list(lista or [])
        self.perdas.definir_acessorios_lista(self.acessorios_lista)
        try:
            self.localizadas = self.perdas.calcular_perdas_localizadas()
        except (ValueError, AttributeError):
            self.localizadas = 0.0
        self.recalcular_sistema_completo()

    @Slot(float)
    def receber_comprimento(self, comprimento):
        """Recebe o comprimento da tubulação do JS e recalcula o sistema."""
        self.comprimento_tubulacao_val = comprimento
        print("Comprimento da tubulação recebido:", comprimento)
        self.recalcular_sistema_completo()

    @Slot(float)
    def receber_altura(self, altura):
        """Recebe a altura geométrica do JS e recalcula o sistema."""
        self.altura_geometrica_val = altura
        print("Altura geométrica recebida:", altura)
        self.recalcular_sistema_completo()

    def enviar_js(self):
        """Envia dados de entrada (vazão, tempo) para o JavaScript."""
        self.exibir_dados_calculados()
        self.dados.enviar_dados(self.vazao, self.tempo, self.altura_manometrica_ex, self.potencia_exe, self.view)
    
    def enviar_unidades_js(self):
        """Envia unidades selecionadas para o JavaScript."""
        self.unidades_exibicao()
        self.dados.enviar_unidades(self.unidade_vazao, self.unidade_diametro, self.unidade_altura, self.unidade_potencia, self.view)

    # ================== MÉTODOS DE GRÁFICOS ==================

    @staticmethod
    def _pontos_grafico(q, y, label, color, kind="curve"):
        q_values = np.asarray(q, dtype=float).reshape(-1)
        y_values = np.asarray(y, dtype=float).reshape(-1)
        count = min(q_values.size, y_values.size)
        data = []
        for x, value in zip(q_values[:count], y_values[:count]):
            if np.isfinite(x) and np.isfinite(value):
                data.append({"x": float(x) * 3600.0, "y": float(value)})
        if len(data) < 1:
            return None
        return {"label": str(label), "color": str(color), "kind": kind, "data": data}

    def _obter_curva_sistema_para_bombas(self, q_max_m3s: float):
        """Devolve uma função H(Q) a partir do mapa ou do dimensionador simples."""
        modelo = getattr(self, "modelo_hidraulico_dados", None)
        if isinstance(modelo, dict) and modelo.get("pipes"):
            altura_geo = float(self.altura_geometrica_val)
            if not np.isfinite(altura_geo):
                raise ValueError("A altura geométrica deve ser um valor finito.")
            metodo = "darcy" if self.radioButton_10.isChecked() else "hazen"
            material_darcy = self.darcy.currentText().strip() or None
            material_hazen = self.hazen_will.currentText().strip() or None
            q_max = max(float(q_max_m3s), 1e-6)
            q_axis = np.linspace(0.0, q_max, 241)
            h_axis = np.empty_like(q_axis)
            h_axis[0] = altura_geo
            for index, q in enumerate(q_axis[1:], start=1):
                result = ModeloHidraulico.calcular(
                    modelo=modelo,
                    vazao_m3s=float(q),
                    metodo=metodo,
                    material_darcy_padrao=material_darcy,
                    material_hazen_padrao=material_hazen,
                )
                result = self._enriquecer_diametros_resultado(modelo, result)
                h_axis[index] = altura_geo + float(result["perdas_totais_m"])
            if not np.all(np.isfinite(h_axis)):
                raise ValueError("O modelo do mapa produziu valores não finitos na curva do sistema.")
            tolerancia = max(1e-8, float(np.max(np.abs(h_axis))) * 1e-7)
            if np.any(np.diff(h_axis) < -tolerancia):
                raise ValueError("A curva do sistema não é crescente com o caudal. Verifique diâmetros, materiais e acessórios.")
            return lambda q: float(np.interp(float(q), q_axis, h_axis)), q_axis, h_axis

        gestor = getattr(self, "gestor_bombas", None)
        if gestor is not None:
            try:
                comprimento = float(getattr(gestor, "comprimento_m", 0.0) or 0.0)
                h_estatica = float(getattr(gestor, "H_geometrico", 0.0) or 0.0)
                acessorios = list(getattr(self, "acessorios_lista", []) or [])
                diametro = float(getattr(getattr(gestor, "perdas", None), "diametro_m", 0.0) or 0.0)
                if abs(h_estatica) <= 1e-9 and comprimento <= 1e-9 and not acessorios:
                    raise ValueError(
                        "Defina o desnível estático ou desenhe/introduza uma conduta "
                        "com comprimento antes de calcular a curva do sistema."
                    )
                if comprimento > 1e-9 and diametro <= 0:
                    raise ValueError("O sistema simples precisa de um diâmetro positivo.")
                h_fn = gestor._H_sistema_fn()
                q_axis = np.linspace(0.0, max(float(q_max_m3s), 1e-6), 241)
                h_axis = np.asarray([float(h_fn(float(q))) for q in q_axis], dtype=float)
                if np.all(np.isfinite(h_axis)):
                    return h_fn, q_axis, h_axis
            except Exception as exc:
                logger.info("Curva do sistema indisponível no dimensionador simples: %s", exc)
        raise ValueError("Não existe informação suficiente para construir a curva do sistema.")

    @staticmethod
    def _origem_grandeza(elemento, grandeza: str) -> str:
        """Indica se a grandeza vem do fabricante ou foi derivada pelo modelo."""
        origem = getattr(elemento, "origem_dados", None)
        if isinstance(origem, dict) and origem.get(grandeza):
            return str(origem[grandeza])
        filhos = getattr(elemento, "elementos", None)
        if filhos:
            origens = [MainWindow._origem_grandeza(filho, grandeza) for filho in filhos]
            if any("derivada" in valor for valor in origens):
                return "derivada"
            if origens and all(valor == "fabricante" for valor in origens):
                return "fabricante"
        return "desconhecida"

    def _construir_payload_curvas_bombas(self) -> dict:
        """Prepara curvas, ponto de projecto e pontos de operação para Chart.js.

        A curva do sistema é independente do catálogo: pode ser apresentada
        antes de registar qualquer bomba. Quando existem curvas de bombas, os
        pontos de funcionamento são encontrados numericamente pela intersecção
        H_bomba(Q) = H_sistema(Q), sem extrapolar dados do fabricante.
        """
        gestor = getattr(self, "gestor_bombas", None)
        pumps = list(getattr(gestor, "bombas", []) or []) if gestor else []
        associations = list(getattr(gestor, "associacoes", {}).items()) if gestor else []
        warnings = list(getattr(gestor, "avisos_associacoes", []) or []) if gestor else []
        resultado_hidraulico = getattr(self, "modelo_hidraulico_resultado", None)
        if isinstance(resultado_hidraulico, dict):
            warnings.extend(resultado_hidraulico.get("avisos", []) or [])

        payload = {
            "summary": {"bombas": len(pumps), "associacoes": len(associations)},
            "charts": {
                "altura": {"datasets": [], "empty": "Ainda não existe uma curva do sistema calculável."},
                "potencia": {"datasets": [], "empty": "A potência no eixo não foi fornecida para as bombas."},
                "rendimento": {"datasets": [], "empty": "Não foram fornecidos dados de rendimento."},
                "npsh": {"datasets": [], "empty": "Não foram fornecidas curvas NPSHr por bomba."},
                "serie": {"datasets": [], "empty": "Ainda não existe uma associação em série válida."},
                "paralelo": {"datasets": [], "empty": "Ainda não existe uma associação em paralelo válida."},
            },
            "warnings": [],
            "empty_reason": None,
            "design_point": None,
            "operating_points": [],
            "operation_failures": [],
        }

        for pump in pumps:
            for aviso in getattr(pump, "avisos_dados", []) or []:
                warnings.append(f"{pump.nome}: {aviso}")
        for name, association in associations:
            for aviso in getattr(association, "avisos", []) or []:
                warnings.append(f"{name}: {aviso}")

        colors = ("#1769aa", "#e07a32", "#188a78", "#8b62aa", "#c14b55", "#718096", "#b18a22", "#3983a5")
        entities = []
        for index, pump in enumerate(pumps):
            entities.append((pump, "bomba", index, str(pump.nome), colors[index % len(colors)]))
        valid_associations = []
        for index, (name, association) in enumerate(associations):
            valid_associations.append((association, association.tipo, index, str(name)))
            entities.append((association, association.tipo, index, str(name), colors[(index + len(pumps)) % len(colors)]))

        # O caudal de projecto define a escala inicial dos gráficos mesmo antes
        # de se conhecer a bomba. A escala não é uma hipótese de desempenho: é
        # apenas o intervalo apresentado para a curva calculada do sistema.
        try:
            q_design = float(getattr(self, "vazao", 0.0) or 0.0)
        except (TypeError, ValueError):
            q_design = 0.0
        if not np.isfinite(q_design) or q_design < 0:
            q_design = 0.0
            warnings.append("O caudal de projecto não é válido; não foi possível marcar o ponto de projecto.")

        q_limits = []
        for element, *_ in entities:
            try:
                qv = float(element.Q_max())
                if np.isfinite(qv) and qv > 0:
                    q_limits.append(qv)
            except Exception:
                pass
        q_catalog_max = max(q_limits, default=0.0)
        q_display_max = max(q_catalog_max, q_design * 1.5)

        system_fn = None
        system_curve = None
        if q_display_max > 0:
            try:
                # O pequeno acréscimo no domínio garante que o ponto de projecto
                # fica dentro da curva mesmo quando coincide com o caudal informado.
                q_display_max = max(q_display_max, q_design * 1.05)
                system_fn, q_system, h_system = self._obter_curva_sistema_para_bombas(q_display_max)
                system_curve = self._pontos_grafico(
                    q_system, h_system, "Curva do sistema", "#263746", "system"
                )
                if system_curve:
                    payload["charts"]["altura"]["datasets"].append(system_curve)
                    # As comparações de série/paralelo recebem a mesma curva
                    # de resistência quando houver elementos para a comparar.
                    if any(kind == "serie" for _, kind, *_ in valid_associations):
                        payload["charts"]["serie"]["datasets"].append(system_curve)
                    if any(kind == "paralelo" for _, kind, *_ in valid_associations):
                        payload["charts"]["paralelo"]["datasets"].append(system_curve)
            except Exception as exc:
                warnings.append(f"Curva do sistema não apresentada: {exc}")

        # Ponto de projecto: requisito do sistema (Q de projecto, H do sistema),
        # independente da existência de qualquer bomba no catálogo.
        if system_fn is not None and q_design > 0:
            try:
                h_design = float(system_fn(q_design))
                if not np.isfinite(h_design):
                    raise ValueError("A altura calculada não é finita.")
                rho = None
                for source in (getattr(self, "perdas", None), getattr(gestor, "perdas", None), (pumps[0] if pumps else None), gestor):
                    candidate = getattr(source, "rho", None) if source is not None else None
                    try:
                        candidate = float(candidate)
                    except (TypeError, ValueError):
                        continue
                    if np.isfinite(candidate) and candidate > 0:
                        rho = candidate
                        break
                if rho is None:
                    rho = 998.2  # aproximação de água; identificada como tal no payload
                    rho_source = "aproximação para água a temperatura ambiente"
                else:
                    rho_source = "propriedade do fluido carregada pelo motor"
                p_hyd = rho * 9.80665 * q_design * h_design
                payload["design_point"] = {
                    "Q_m3s": q_design,
                    "Q_m3h": q_design * 3600.0,
                    "H_m": h_design,
                    "P_hidraulica_W": p_hyd if h_design > 0 else None,
                    "rho_kgm3": rho,
                    "rho_origem": rho_source,
                    "tipo": "ponto_de_projecto",
                }
                design_marker = self._pontos_grafico(
                    [q_design], [h_design], "Ponto de projecto", "#d58b20", "design"
                )
                if design_marker:
                    payload["charts"]["altura"]["datasets"].append(design_marker)
                    if any(kind == "serie" for _, kind, *_ in valid_associations):
                        payload["charts"]["serie"]["datasets"].append(design_marker)
                    if any(kind == "paralelo" for _, kind, *_ in valid_associations):
                        payload["charts"]["paralelo"]["datasets"].append(design_marker)
                if h_design <= 0:
                    warnings.append(
                        "A altura líquida requerida no ponto de projecto é nula ou negativa. "
                        "Verifique se o desnível disponível permite escoamento por gravidade."
                    )
            except Exception as exc:
                warnings.append(f"Ponto de projecto indisponível: {exc}")

        # Sem bombas, a curva do sistema continua a ser um resultado útil:
        # permite definir o dever hidráulico antes de escolher um equipamento.
        if not entities:
            if system_curve:
                payload["empty_reason"] = (
                    "Curva do sistema calculada. Ainda não existem bombas registadas; "
                    "use o ponto de projecto como requisito para a selecção posterior."
                )
            else:
                payload["empty_reason"] = (
                    "Introduza um caudal de projecto e defina o sistema hidráulico "
                    "para calcular a curva de resistência antes de seleccionar a bomba."
                )
            payload["warnings"] = list(dict.fromkeys(str(w) for w in warnings if w))
            return payload

        # Curvas e pontos individuais ou combinados. A associação usa exactamente
        # o mesmo H_sistema(Q); não se estima uma curva de catálogo para o conjunto.
        for element, type_, index, name, color in entities:
            try:
                curve = element.curva(240)
            except Exception as exc:
                warnings.append(f"Curva de '{name}' ignorada: {exc}")
                continue

            q = np.asarray(curve.get("Q", []), dtype=float)
            h = np.asarray(curve.get("H", []), dtype=float)
            dataset_h = self._pontos_grafico(q, h, name, color)
            if dataset_h:
                payload["charts"]["altura"]["datasets"].append(dataset_h)
                if type_ == "serie":
                    payload["charts"]["serie"]["datasets"].append(dataset_h)
                elif type_ == "paralelo":
                    payload["charts"]["paralelo"]["datasets"].append(dataset_h)
                elif type_ == "bomba":
                    if any(kind == "serie" for _, kind, *_ in valid_associations):
                        payload["charts"]["serie"]["datasets"].append(dataset_h)
                    if any(kind == "paralelo" for _, kind, *_ in valid_associations):
                        payload["charts"]["paralelo"]["datasets"].append(dataset_h)

            if "P" in curve:
                origem_p = self._origem_grandeza(element, "P")
                label_p = name if origem_p == "fabricante" else f"{name} · potência derivada"
                dataset_p = self._pontos_grafico(q, np.asarray(curve["P"], dtype=float) / 1000.0, label_p, color)
                if dataset_p:
                    payload["charts"]["potencia"]["datasets"].append(dataset_p)
            if "eta" in curve:
                origem_eta = self._origem_grandeza(element, "eta")
                label_eta = name if origem_eta == "fabricante" else f"{name} · rendimento derivado"
                dataset_eta = self._pontos_grafico(q, np.asarray(curve["eta"], dtype=float) * 100.0, label_eta, color)
                if dataset_eta:
                    payload["charts"]["rendimento"]["datasets"].append(dataset_eta)
            if type_ == "bomba" and "npsh_r" in curve:
                dataset_n = self._pontos_grafico(q, np.asarray(curve["npsh_r"], dtype=float), name, color)
                if dataset_n:
                    payload["charts"]["npsh"]["datasets"].append(dataset_n)

            if system_fn is None:
                payload["operation_failures"].append({
                    "name": name, "type": type_,
                    "reason": "A curva do sistema não pôde ser construída com os dados do projecto."
                })
                continue

            try:
                op = element.ponto_operacao(system_fn)
                q_op = float(op["Q"])
                h_op = float(op["H"])
                op_map = {"Q": q_op, "H": h_op}
                for key in ("P", "eta", "npsh_r"):
                    if op.get(key) is not None and np.isfinite(float(op[key])):
                        op_map[key] = float(op[key])

                # Condições por bomba física: em paralelo, Q é repartido por ramo;
                # em série, todas as bombas recebem o caudal do conjunto.
                branches = []
                if type_ in {"serie", "paralelo"} and hasattr(element, "condicoes_por_bomba"):
                    try:
                        branches = element.condicoes_por_bomba(q_op)
                    except Exception as branch_exc:
                        warnings.append(f"Não foi possível decompor os ramos de '{name}': {branch_exc}")

                q_delta = None
                if q_design > 0:
                    q_delta = (q_op - q_design) / q_design * 100.0
                operation = {
                    "name": name,
                    "type": type_,
                    "mode": type_ if type_ in {"serie", "paralelo"} else "individual",
                    "Q_m3s": q_op,
                    "Q_m3h": q_op * 3600.0,
                    "H_m": h_op,
                    "P_shaft_W": op_map.get("P"),
                    "P_shaft_kW": op_map.get("P", np.nan) / 1000.0 if "P" in op_map else None,
                    "eta_fraction": op_map.get("eta"),
                    "eta_percent": op_map.get("eta", np.nan) * 100.0 if "eta" in op_map else None,
                    # NPSHr não é uma grandeza agregada válida para o conjunto.
                    # Nas associações é apresentado individualmente por ramo.
                    "NPSHr_m": op_map.get("npsh_r") if type_ == "bomba" else None,
                    "deviation_Q_design_percent": q_delta,
                    "branches": branches,
                    "warnings": list(op.get("avisos", []) or []),
                }
                payload["operating_points"].append(operation)

                # Marcadores no plano H×Q.
                op_h = self._pontos_grafico([q_op], [h_op], f"Operação · {name}", color, "operation")
                if op_h:
                    payload["charts"]["altura"]["datasets"].append(op_h)
                    if type_ == "serie": payload["charts"]["serie"]["datasets"].append(op_h)
                    elif type_ == "paralelo": payload["charts"]["paralelo"]["datasets"].append(op_h)
                    elif type_ == "bomba":
                        if any(kind == "serie" for _, kind, *_ in valid_associations):
                            payload["charts"]["serie"]["datasets"].append(op_h)
                        if any(kind == "paralelo" for _, kind, *_ in valid_associations):
                            payload["charts"]["paralelo"]["datasets"].append(op_h)

                if "P" in op_map:
                    marker = self._pontos_grafico([q_op], [op_map["P"] / 1000.0], f"Operação · {name}", color, "operation")
                    if marker: payload["charts"]["potencia"]["datasets"].append(marker)
                if "eta" in op_map:
                    marker = self._pontos_grafico([q_op], [op_map["eta"] * 100.0], f"Operação · {name}", color, "operation")
                    if marker: payload["charts"]["rendimento"]["datasets"].append(marker)

                if type_ == "bomba" and "npsh_r" in op_map:
                    marker = self._pontos_grafico([q_op], [op_map["npsh_r"]], f"Operação · {name}", color, "operation")
                    if marker: payload["charts"]["npsh"]["datasets"].append(marker)

                if type_ in {"serie", "paralelo"}:
                    pump_colors = {str(p.nome): colors[i % len(colors)] for i, p in enumerate(pumps)}
                    for branch in branches:
                        if branch.get("NPSHr") is None:
                            continue
                        branch_name = str(branch.get("nome", "Bomba do conjunto"))
                        base_name = branch_name.split(" · ramo")[0]
                        marker = self._pontos_grafico(
                            [branch["Q"]], [branch["NPSHr"]],
                            f"Operação {name} · {branch_name}",
                            pump_colors.get(base_name, color), "operation"
                        )
                        if marker: payload["charts"]["npsh"]["datasets"].append(marker)
            except Exception as exc:
                payload["operation_failures"].append({
                    "name": name, "type": type_, "reason": str(exc)
                })
                warnings.append(f"Ponto de funcionamento de '{name}' indisponível: {exc}")

        payload["warnings"] = list(dict.fromkeys(str(w) for w in warnings if w))
        payload["summary"]["associacoes"] = len(valid_associations)
        if payload["operating_points"]:
            payload["summary"]["pontos_calculados"] = len(payload["operating_points"])
        if not any(chart["datasets"] for chart in payload["charts"].values()):
            payload["empty_reason"] = "Não há dados suficientes para apresentar curvas. Verifique o projecto e as curvas fornecidas."
        elif not payload["operating_points"] and payload["operation_failures"]:
            payload["empty_reason"] = "As curvas foram apresentadas, mas não foi encontrada intersecção válida com a curva do sistema."
        return payload

    def publicar_curvas_bombas(self):
        """Publica o último conjunto de curvas através do QWebChannel."""
        payload = getattr(self, "_payload_curvas_bombas_ultimo", None)
        if payload is None:
            try:
                payload = self._construir_payload_curvas_bombas()
                self._payload_curvas_bombas_ultimo = payload
            except Exception as exc:
                logger.warning("Não foi possível preparar os dados dos gráficos JS: %s", exc)
                return
        try:
            self.curvas_bombas_channel.dados_atualizados.emit(payload)
        except Exception as exc:
            logger.debug("A página JS ainda não está pronta para receber curvas: %s", exc)

    def atualizar_graficos_curvas(self):
        """Recalcula os dados e envia-os ao painel Chart.js, sem desenhar em Qt."""
        if not hasattr(self, "curvas_bombas_channel"):
            return
        try:
            self._payload_curvas_bombas_ultimo = self._construir_payload_curvas_bombas()
            self.publicar_curvas_bombas()
        except Exception as exc:
            logger.error("Erro ao preparar gráficos de bombas: %s", exc, exc_info=True)
            self._payload_curvas_bombas_ultimo = {
                "summary": {"bombas": 0, "associacoes": 0},
                "charts": {key: {"datasets": [], "empty": "Falha ao preparar os dados do gráfico."}
                           for key in ("altura", "potencia", "rendimento", "npsh", "serie", "paralelo")},
                "warnings": [str(exc)], "empty_reason": "Não foi possível preparar as curvas. Consulte o registo técnico."
            }
            self.publicar_curvas_bombas()

    def _atualizar_graficos_pdf(self):
        """Renderiza cópias estáticas apenas para o relatório PDF."""
        payload = getattr(self, "_payload_curvas_bombas_ultimo", None) or self._construir_payload_curvas_bombas()
        charts = payload.get("charts", {})
        mapping = {
            "altura": (self.grafico_altura, "H", 1.0, "m"),
            "potencia": (self.grafico_potencia, "P", 1e-3, "kW"),
            "rendimento": (self.grafico_rendimento, "eta", 1.0, "%"),
            "npsh": (self.grafico_npsh, "npsh_r", 1.0, "m"),
            "serie": (self.grafico_serie, "H", 1.0, "m"),
            "paralelo": (self.grafico_paralelo, "H", 1.0, "m"),
        }
        for key, (grafico, kind, yscale, unit) in mapping.items():
            datasets = charts.get(key, {}).get("datasets", [])
            curvas = []
            sistema = None
            pontos = []
            for dataset in datasets:
                points = dataset.get("data", [])
                # Chart.js recebe Q em m³/h, P em kW e eta em percentagem;
                # reutilizar exactamente as mesmas unidades no PDF.
                x = [float(point["x"]) for point in points]
                y = [float(point["y"]) for point in points]
                if dataset.get("kind") == "system":
                    sistema = {"x": x, "y": y, "label": dataset.get("label", "Curva do sistema"),
                               "cor": dataset.get("color", "#263746"), "linestyle": "--"}
                elif dataset.get("kind") == "operation":
                    if points:
                        pontos.append({"x": x[0], "y": y[0], "label": dataset.get("label"),
                                       "cor": dataset.get("color", "black"), "texto": dataset.get("label")})
                else:
                    curvas.append({"x": x, "y": y, "label": dataset.get("label"),
                                   "cor": dataset.get("color", "#1769aa")})
            if not curvas and sistema is None:
                grafico.limpar()
                continue
            grafico.plotar_dados(
                tipo_gráfico=kind, curvas=curvas or [], ponto_operacao=pontos or None,
                curva_sistema=sistema, fator_vazao=1.0, unidade_vazao="m³/h",
                unidade_y=unit, y_scale=1.0, titulo=f"AquaPump · {key.title()}"
            )

    def _limpar_graficos_emergencia(self):
        """Limpa todos os gráficos em caso de erro crítico."""
        try:
            for grafico in [self.grafico_altura, self.grafico_potencia, self.grafico_rendimento, self.grafico_npsh]:
                grafico.ax.clear()
                grafico.ax.grid(True, linestyle='--', linewidth=0.4, alpha=0.6)
                grafico.ax.set_title("Gráfico temporariamente indisponível")
                grafico.canvas.draw()
        except Exception as e:
            logger.error(f"Erro ao limpar gráficos de emergência: {e}")

    # ================== MÉTODOS DE EXIBIÇÃO DE DADOS ==================

    def exibir_dados_calculados(self):
        """Atualiza os resultados em SI para outras unidades."""
        try:
            self.vazao_ex = self.conversor.converter_vazao(self.vazao, 'm³/s', self.icone_2.currentText())
            
            self.diametro_t = self.conversor.converter_comprimento(
                self.diametro_tubulacao, 'm', self.diametro_box.currentText()
            )
            self.compr = self.conversor.converter_comprimento(
                self.comprimento_tubulacao_val, 'm', self.comprimento_box.currentText()
            )
            self.potencia_exe = self.conversor.converter_potencia(
                self.potencia_requerida, 'kilowatt', self.potencia_box.currentText()
            )
            self.altura_geometrica_ex = self.conversor.converter_comprimento(
                self.altura_geometrica_val, 'm', self.altura_box.currentText()
            )
            self.altura_manometrica_ex = self.conversor.converter_comprimento(
                self.altura_manometrica, 'm', self.altura_box.currentText()
            )

        except Exception as e:
            pass

    def unidades_exibicao(self):
        """Retorna as unidades atualmente selecionadas."""
        self.unidade_vazao = self.icone_2.currentText()
        self.unidade_diametro = self.diametro_box.currentText()
        self.unidade_altura = self.altura_box.currentText()
        self.unidade_potencia = self.potencia_box.currentText()

    # ================== MÉTODOS DE MAPA E PESQUISA ==================

    def pesquisa_mapa(self):
        """Executa pesquisa no mapa via JS."""
        texto = self.pesquisa_line.text().strip()
        # JSON encoding prevents quotes or special characters breaking JavaScript.
        argumento = json.dumps(texto, ensure_ascii=False)
        pesquisa = f"pesquisar_lugar({argumento})"
        self.view.page().runJavaScript(pesquisa)

    # ================== MÉTODOS DE EXPORTAÇÃO ==================

    def gerar_pdf(self):
        """Gera o relatório em PDF com os dados atuais."""
        try:
            self.exibir_dados_calculados()
            material = self.darcy.currentText() if self.radioButton_10.isChecked() else self.hazen_will.currentText()
            dados_relatorio = {
                'Vazão': (f"{self.vazao_ex:.3f}", f'{self.icone_2.currentText()}'),
                'Tempo de funcionamento': (f"{self.tempo:.1f}", 'horas'),
                'Comprimento da tubulação': (f"{self.compr:.3f}", f'{self.comprimento_box.currentText()}'),
                'Diâmetro da tubulação': (f"{self.diametro_t:.3f}", f'{self.diametro_box.currentText()}'),
                'Potência requerida': (f"{self.potencia_exe:.3f}", f'{self.potencia_box.currentText()}'),
                'Altura geométrica': (f"{self.altura_geometrica_ex:.3f}", f'{self.altura_box.currentText()}'),
                'Perdas totais': (f"{self.perdas_totais:.3f}", f'{self.altura_box.currentText()}'),
                'Altura manométrica': (f"{self.altura_manometrica_ex:.3f}", f'{self.altura_box.currentText()}'),
                'Material da Tubulação': (material, None),
            }

            self.atualizar_graficos_curvas()
            self._atualizar_graficos_pdf()

            self.relatorio_pdf.adicionar_titulos("Relatório do Sistema de Bombeamento")
            self.relatorio_pdf.adicionar_secao("Dados do Dimensionamento")
            self.relatorio_pdf.adicionar_conteudo(dados_relatorio)
            
            # O PDF recebe cópias Matplotlib das curvas reais; a UI interactiva
            # utiliza exclusivamente Chart.js dentro do WebEngine.
            if getattr(self.gestor_bombas, "bombas", None):
                self.relatorio_pdf.adicionar_secao("Curvas de fabricante e associação")
                self.relatorio_pdf.adicionar_grafico(
                    self.grafico_altura.figure,
                    self.grafico_potencia.figure,
                    self.grafico_rendimento.figure,
                )

            self.relatorio_pdf.gravar_pdf()
            
        except Exception as e:
            QMessageBox.critical(self, 'ERRO', f'Erro ao gerar PDF devido a {e}')

    def gerar_csv(self):
        """Gera relatório em formato CSV com os dados atuais."""
        try:
            self.exibir_dados_calculados()
            material = self.darcy.currentText() if self.radioButton_10.isChecked() else self.hazen_will.currentText()
            
            dados_relatorio = {
                'Vazão': (f"{self.vazao_ex:.3f}", f'{self.icone_2.currentText()}'),
                'Tempo de funcionamento': (f"{self.tempo:.1f}", 'horas'),
                'Comprimento da tubulação': (f"{self.compr:.3f}", f'{self.comprimento_box.currentText()}'),
                'Diâmetro da tubulação': (f"{self.diametro_t:.3f}", f'{self.diametro_box.currentText()}'),
                'Potência requerida': (f"{self.potencia_exe:.3f}", f'{self.potencia_box.currentText()}'),
                'Altura geométrica': (f"{self.altura_geometrica_ex:.3f}", f'{self.altura_box.currentText()}'),
                'Perdas totais': (f"{self.perdas_totais:.3f}", f'{self.altura_box.currentText()}'),
                'Altura manométrica': (f"{self.altura_manometrica_ex:.3f}", f'{self.altura_box.currentText()}'),
                'Material da Tubulação': (material, None),
            }
            
            csv_exporter = CSV()
            
            # Adicionar metadados
            csv_exporter.adicionar_metadados(
                "Relatório do Sistema de Bombeamento - AquaPump",
                "1.0",
                "Relatório gerado automaticamente pelo sistema AquaPump"
            )
            
            csv_exporter.adicionar_secao("DADOS DO SISTEMA DE BOMBEAMENTO")
            csv_exporter.adicionar_conjunto_dados(dados_relatorio)
            csv_exporter.adicionar_secao("GRÁFICOS DE CURVAS DA BOMBA - SIMULAÇÃO")
            
            # Gerar CSV
            sucesso = csv_exporter.exportar(parent=self)
            if sucesso:
                QMessageBox.information(self, "Sucesso", "Relatório Excel (.xlsx) gerado com sucesso!")
            else:
                QMessageBox.warning(self, "Aviso", "A exportação para Excel foi cancelada ou falhou.")
                
            return sucesso
            
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro ao gerar o relatório Excel: {str(e)}")
            return False
        
    # ================== MÉTODOS DE HISTÓRICO ==================

    def salvar_historico(self, caminho=None, como=False):
        """Guarda o estado actual em JSON; reutiliza o último caminho quando possível."""
        destino = None if como else (caminho or self._historico_path)
        dados_calculo = {
            # A vazão guardada é sempre SI. A unidade visual é guardada separadamente.
            "Vazao_total": float(self.vazao),
            "Vazao_total_m3s": float(self.vazao),
            "Unidade_vazao": self.icone_2.currentText(),
            "Diametro": float(self.diametro_tubulacao),
            "Perdas_de_Carga": float(self.perdas_totais),
            "Altura_Manometrica": float(self.altura_manometrica),
            "Altura_Geometrica": float(self.altura_geometrica_val),
            "Comprimento_Tubulacao": float(self.comprimento_tubulacao_val),
            "Tempo": float(self.tempo),
            "Material_Tubulacao": self.darcy.currentText() if self.radioButton_10.isChecked() else self.hazen_will.currentText(),
            "Formula_Utilizada": "Darcy-Weisbach" if self.radioButton_10.isChecked() else "Hazen-Williams",
        }
        if self.historico_manager.salvar_historico(dados_calculo, caminho=destino):
            # HistoricoManager devolve True por compatibilidade; o destino é mantido
            # pelo atributo quando foi escolhido pelo diálogo.
            caminho_final = getattr(self.historico_manager, "ultimo_caminho", None)
            if caminho_final:
                self._historico_path = caminho_final
                self.config.adicionar_projeto_recente(caminho_final)
                self.menu.atualizar_menu_recentes()
            QMessageBox.information(self, "Sucesso", "Projecto guardado com sucesso!")
            return True
        return False

    def carregar_historico(self, caminho=None):
        """Carrega um JSON e converte a vazão SI para a unidade actualmente escolhida."""
        dados = self.historico_manager.carregar_historico(caminho=caminho)
        if not isinstance(dados, dict):
            return False

        controlos = (
            self.Vazao_2, self.Vazao, self.icone_2,
            self.radioButton_10, self.radioButton_9, self.darcy, self.hazen_will,
        )
        estados_sinais = [(widget, widget.blockSignals(True)) for widget in controlos]
        try:
            unidade = str(dados.get("Unidade_vazao", self.icone_2.currentText()))
            indice = self.icone_2.findText(unidade)
            if indice >= 0:
                self.icone_2.setCurrentIndex(indice)

            vazao_si = float(dados.get("Vazao_total_m3s", dados.get("Vazao_total", 0.0)))
            vazao_display = self.conversor.converter_vazao(
                vazao_si, "m³/s", self.icone_2.currentText()
            )
            tempo = float(dados.get("Tempo", 0.0))
            self.Vazao_2.setText(f"{vazao_display:.8g}")
            self.Vazao.setText(f"{tempo:.8g}")

            formula = dados.get("Formula_Utilizada", "Darcy-Weisbach")
            material = dados.get("Material_Tubulacao", "")
            if formula == "Darcy-Weisbach":
                self.radioButton_10.setChecked(True)
                indice_material = self.darcy.findText(material)
                if indice_material >= 0:
                    self.darcy.setCurrentIndex(indice_material)
            else:
                self.radioButton_9.setChecked(True)
                indice_material = self.hazen_will.findText(material)
                if indice_material >= 0:
                    self.hazen_will.setCurrentIndex(indice_material)

            self.altura_geometrica_val = float(
                dados.get("Altura_Geometrica", self.altura_geometrica_val)
            )
            self.comprimento_tubulacao_val = float(
                dados.get("Comprimento_Tubulacao", self.comprimento_tubulacao_val)
            )
            self._historico_path = (
                getattr(self.historico_manager, "ultimo_caminho", None) or caminho
            )
        except (TypeError, ValueError, KeyError) as exc:
            logger.exception("Histórico inválido: %s", exc)
            QMessageBox.warning(
                self, "Histórico inválido",
                f"Não foi possível carregar o projecto: {exc}",
            )
            return False
        finally:
            for widget, estado_anterior in estados_sinais:
                widget.blockSignals(estado_anterior)

        if self._historico_path:
            self.config.adicionar_projeto_recente(self._historico_path)
            self.menu.atualizar_menu_recentes()

        self.atualizar_parametros_entrada()
        QMessageBox.information(self, "Sucesso", "Projecto carregado com sucesso!")
        return True

    # ================== MÉTODOS DE SELEÇÃO DE BOMBA ==================

    def selecionar_melhor_bomba(self):
        """
        Seleciona e exibe a melhor bomba para os parâmetros atuais do sistema.
        """
        if not hasattr(self, 'gestor_db') or not self.gestor_db:
            self._nenhuma_bomba_encontrada("Base de dados não disponível.")
            return

        try:
            # Converter para unidades usadas no banco de dados
            vazao_m3h = self.conversor.converter_vazao(self.vazao_geral, self.icone_2.currentText(), 'm³/h')
            altura_m = self.altura_manometrica
            logger.info(f"A vazao nominal e de {vazao_m3h} e a altura manometrica e de {altura_m}")

            # Buscar a melhor bomba
            bomba = self.gestor_db.selecionar_melhor_bomba(vazao_m3h, altura_m)

            if not bomba:
                self._nenhuma_bomba_encontrada("Nenhuma bomba compatível encontrada nos critérios de busca.")
                return

            # Exibir a bomba encontrada
            self._exibir_bomba(bomba)
            self.bomba_encontrada.emit(bomba)

        except Exception as e:
            logger.error(f"Erro no processo de seleção de bomba: {e}", exc_info=True)
            self._nenhuma_bomba_encontrada("Ocorreu um erro inesperado.")

    def _exibir_bomba(self, bomba: dict):
        """
        Exibe os dados de uma única bomba na interface.
        """
        self.label_12.setText("Melhor Bomba Encontrada")

        self.modelo.setText(f"<b>{bomba['fabricante']}</b> - {bomba['modelo']}")
        self.potencia_3.setText(f"<b>Potência:</b> {bomba['potencia_nominal_kW']} kW")
        self.vazao_label.setText(f"<b>Vazão Nominal:</b> {bomba['caudal_nominal_m3h']} m³/h")
        self.altura_3.setText(f"<b>Altura Nominal:</b> {bomba['altura_nominal_m']} m")

        # Variaveis para posterior uso
        self.modelo_bomba = bomba["modelo"]
        self.fabricante_bomba = bomba["fabricante"]

        # Carregar imagem
        caminho_imagem = bomba.get('caminho_imagem', '')
        self.label_10.setText("A carregar imagem...") 

        if caminho_imagem and caminho_imagem.startswith("http"):
            if "drive.google.com" in caminho_imagem:
                try:
                    file_id = caminho_imagem.split('/d/')[1].split('/')[0]
                    url_direto = f"https://drive.google.com/uc?export=view&id={file_id}"
                    request = QNetworkRequest(QUrl(url_direto))
                    self._imagem_request_label = self.label_10
                    self.network_manager.get(request)
                except IndexError:
                    logger.warning("URL do Google Drive mal formatado.")
                    self.label_10.setPixmap(QPixmap(u":/img/infeliz.png").scaled(250, 250, Qt.KeepAspectRatio))
            else:
                request = QNetworkRequest(QUrl(caminho_imagem))
                self._imagem_request_label = self.label_10
                self.network_manager.get(request)
        else:
            logger.warning("Caminho da imagem não é um URL válido.")
            self.label_10.setPixmap(QPixmap(u":/img/infeliz.png").scaled(250, 250, Qt.KeepAspectRatio))

    def _nenhuma_bomba_encontrada(self, motivo: str):
        """Mostra estado quando nenhuma bomba é encontrada"""
        logger.info(motivo)
        self.label_12.setText("Sugestão de Bomba")
        self.modelo.setText("Nenhuma bomba encontrada")
        self.vazao_label.setText("--")
        self.altura_3.setText("--")
        self.potencia_3.setText("--")
        self.label_10.setPixmap(QPixmap(u":/img/infeliz.png").scaled(150, 150, Qt.KeepAspectRatio))

    def _on_image_downloaded(self, reply):
        """Callback quando o QNetworkAccessManager termina o download da imagem."""
        if self._imagem_request_label is None:
            return

        if reply.error():
            logger.warning(f"Erro ao baixar imagem: {reply.errorString()}")
            self._imagem_request_label.setPixmap(QPixmap(u":/img/infeliz.png").scaled(150, 150, Qt.KeepAspectRatio))
        else:
            data = reply.readAll()
            pixmap = QPixmap()
            if pixmap.loadFromData(data):
                self._imagem_request_label.setPixmap(pixmap.scaled(150, 150, Qt.KeepAspectRatio))
            else:
                self._imagem_request_label.setPixmap(QPixmap(u":/img/infeliz.png").scaled(150, 150, Qt.KeepAspectRatio))

        self._imagem_request_label = None
        reply.deleteLater()
    
    # ================== MÉTODOS DE PESQUISA DE OBSERVAÇÕES ====
    def formatar_texto(self, text):
         text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
         return text
    
    def iniciar_consulta(self):
        self.thread = Observacoes(self.modelo_bomba, self.fabricante_bomba)
        self.thread.resultado.connect(self.mostrar_resultado)
        self.thread.finished.connect(self.on_finished)
        self.thread.start()
        self.textEdit.setText("Consultando...")
    
    def on_finished(self):
        self.thread.deleteLater()
        self.thread = None

    def mostrar_resultado(self, conteudo):
        if not conteudo:
            self.textEdit.setText("**Consultando ...**")
            return
        
        self.textEdit.setHtml(self.formatar_texto(conteudo))

    # ================== MÉTODOS DE INTERFACE ==================

    def mudanca_dinamica_perdas_carga(self):
        """Alterna entre lista de materiais Darcy e Hazen conforme opção selecionada."""
        self.darcy.setVisible(self.radioButton_10.isChecked())
        self.hazen_will.setVisible(self.radioButton_9.isChecked())

    def novo_projecto(self):
        """Reseta a aplicação para um novo projeto, limpando todos os dados."""
        reply = QMessageBox.question(
            self, 
            "Novo Projeto",
            "Tem certeza que deseja iniciar um novo projeto? Todos os dados não salvos serão perdidos.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.No:
            return
        
        try:
            # ---------- Reset dos campos de entrada ----------
            self._historico_path = None
            self.Vazao_2.clear()
            self.Vazao.clear()
            self.pesquisa_line.clear()
            
            # ---------- Reset dos parâmetros de cálculo ----------
            self.vazao = 0.0
            self.tempo = 0.0
            self.diametro_tubulacao = 0.0
            self.comprimento_tubulacao_val = 0.0
            self.altura_geometrica_val = 0.0
            self.localizadas = 0.0
            self.perdas_totais = 0.0
            self.altura_manometrica = 0.0
            self.acessorios_lista = []
            
            # ---------- Reset das seleções ----------
            self.icone_2.setCurrentIndex(0)  # Primeira unidade de vazão
            self.darcy.setCurrentIndex(0)    # Primeiro material Darcy
            self.hazen_will.setCurrentIndex(0)  # Primeiro material Hazen
            self.radioButton_10.setChecked(True)  # Darcy selecionado por padrão
            
            # ---------- Reset do mapa (via JavaScript) ----------
            self.view.page().runJavaScript("limpar_mapa();")
            if getattr(self, "gestor_bombas", None) is not None:
                self.gestor_bombas.limpar_bombas()
                self._acessorios_gestor_sincronizados = None

            self.atualizar_parametros_entrada()
            QMessageBox.information(self, "Novo Projeto", "Projeto reiniciado com sucesso!")
            
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao criar novo projeto: {str(e)}")

    # ================== MÉTODOS DE CONFIGURAÇÕES ==================

    def salvar_configuracoes(self):
        """Salva estado da janela e widgets."""
        self.config.salvar_geometria_janela(self)
        self.config.salvar_estado_splitter(self.splitter_2, "splitter_principal")
        self.config.salvar_estado_splitter(self.splitter, "splitter_mapa_perfil")
        self.config.salvar_indice_combobox(self.icone_2, "vazao_unidade_indice")
        self.config.salvar_indice_combobox(self.caudal_box, "caudal_unidade_indice")
        self.config.salvar_texto_combobox(self.darcy, "darcy_material_texto")
        self.config.salvar_texto_combobox(self.hazen_will, "hazen_material_texto")

    def restaurar_configuracoes(self):
        """Restaura estado salvo da janela e widgets."""
        self.config.restaurar_geometria_janela(self)
        self.config.restaurar_estado_splitter(self.splitter_2, "splitter_principal")
        self.config.restaurar_estado_splitter(self.splitter, "splitter_mapa_perfil")
        self.config.restaurar_indice_combobox(self.icone_2, "vazao_unidade_indice")
        self.config.restaurar_indice_combobox(self.caudal_box, "caudal_unidade_indice")
        self.config.restaurar_texto_combobox(self.darcy, "darcy_material_texto")
        self.config.restaurar_texto_combobox(self.hazen_will, "hazen_material_texto")

    # ================== EVENTOS ==================

    def closeEvent(self, event):
        """Salva configurações antes de fechar a janela."""
        self.salvar_configuracoes()
        if hasattr(self, 'gestor_db'):
            self.gestor_db.fechar()
        super().closeEvent(event)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(u":/img/logo_principal.png"))
    window = MainWindow()
    #app.setStyleSheet(qdarkstyle.load_stylesheet())
    window.show()
    sys.exit(app.exec())