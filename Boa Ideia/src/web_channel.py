"""Objectos QWebChannel do AquaPump: dados, parâmetros e modelo hidráulico."""
from __future__ import annotations
import json
from PySide6.QtCore import QObject, Signal, Slot


class Dados:
    def enviar_dados(self, vazao, tempo, altura, potencia, view):
        valores = [float(vazao), float(tempo), float(altura), float(potencia)]
        payload = json.dumps(valores, allow_nan=False)
        view.page().runJavaScript(
            "(function(v){ if(window.receber_dados) window.receber_dados.apply(window,v); })(" + payload + ");"
        )

    def enviar_unidades(self, unidade_vazao, unidade_diametro, unidade_altura, unidade_potencia, view):
        valores = [str(unidade_vazao), str(unidade_diametro), str(unidade_altura), str(unidade_potencia)]
        payload = json.dumps(valores, ensure_ascii=False)
        view.page().runJavaScript(
            "(function(v){ if(window.receber_unidades) window.receber_unidades.apply(window,v); })(" + payload + ");"
        )


class Altura_Geometrica(QObject):
    altura_recebida = Signal(float)
    @Slot(float)
    def altura_(self, valor):
        self.altura_recebida.emit(float(valor))


class Dimensao_Tubulacao(QObject):
    comprimento_recebido = Signal(float)
    @Slot(float)
    def comprimento_(self, valor):
        self.comprimento_recebido.emit(float(valor))


class Acessorios_sistema(QObject):
    modelo = Signal(object)

    @Slot('QVariant')
    def modelo_hidraulico(self, modelo):
        if isinstance(modelo, dict):
            self.modelo.emit(modelo)

    @Slot('QVariant')
    def lista_acessorios(self, lista):
        if isinstance(lista, list):
            self.modelo.emit({"pipes": [], "components": lista})


class CurvasBombasChannel(QObject):
    """Ponte unidireccional de dados de curvas do motor Python para Chart.js."""
    dados_atualizados = Signal(object)
    solicitar_dados = Signal()

    @Slot()
    def solicitar(self):
        """O JavaScript chama este método ao ligar o QWebChannel."""
        self.solicitar_dados.emit()
