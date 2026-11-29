"""Dimensionamento preliminar de tubulações por Bresse/Forchheimer.

Todas as grandezas internas usam SI. Os diâmetros comerciais listados são
valores de referência para selecção preliminar do diâmetro INTERNO. Devem ser
substituídos/confirmados pela tabela do fabricante, material e classe PN.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import CoolProp.CoolProp as CP
from scipy.constants import g


class ErroDimensionamento(ValueError):
    pass


DIAMETROS_INTERNOS_REFERENCIA_MM = (
    20, 25, 32, 40, 50, 63, 75, 90, 110, 125, 140, 160,
    180, 200, 225, 250, 280, 315, 355, 400, 450, 500,
    560, 630, 710, 800, 900, 1000, 1200, 1400, 1600,
)


@dataclass(frozen=True)
class ResultadoDiametro:
    vazao_m3s: float
    tempo_h_dia: float
    metodo: str
    diametro_teorico_m: float
    diametro_interno_selecionado_m: float
    velocidade_ms: float
    area_m2: float
    observacao: str

    def to_dict(self) -> dict:
        return asdict(self)


class Tubulacao:
    def __init__(
        self,
        velocidade_min_ms: float = 0.6,
        velocidade_max_ms: float = 2.0,
        coeficiente_bresse: float = 1.2,
        coeficiente_forchheimer: float = 1.3,
    ):
        self.rho = float(CP.PropsSI("D", "T", 293.15, "P", 101325, "Water"))
        self.peso_especifico = self.rho * g
        self.velocidade_min_ms = self._positivo(velocidade_min_ms, "velocidade mínima")
        self.velocidade_max_ms = self._positivo(velocidade_max_ms, "velocidade máxima")
        if self.velocidade_min_ms >= self.velocidade_max_ms:
            raise ErroDimensionamento("A velocidade mínima deve ser inferior à máxima.")
        self.coeficiente_bresse = self._positivo(coeficiente_bresse, "coeficiente de Bresse")
        self.coeficiente_forchheimer = self._positivo(coeficiente_forchheimer, "coeficiente de Forchheimer")
        self.D = 0.0
        self.ultimo_resultado: dict = {}

    @staticmethod
    def _positivo(valor, nome: str) -> float:
        try:
            n = float(valor)
        except (TypeError, ValueError):
            raise ErroDimensionamento(f"{nome} inválido.")
        if not math.isfinite(n) or n <= 0:
            raise ErroDimensionamento(f"{nome} deve ser positivo e finito.")
        return n

    def calcular_diametro_teorico(self, vazao: float, tempo: float = 24.0,
                                  metodo: str | None = None) -> float:
        q = self._positivo(vazao, "caudal")
        t = self._positivo(tempo, "tempo de funcionamento")
        if t > 24:
            raise ErroDimensionamento("O tempo de funcionamento não pode exceder 24 h/dia.")
        metodo = (metodo or ("bresse" if math.isclose(t, 24.0) else "forchheimer")).strip().lower()
        if metodo == "bresse":
            d = self.coeficiente_bresse * math.sqrt(q)
        elif metodo in {"forchheimer", "forcheimer"}:
            d = self.coeficiente_forchheimer * math.sqrt(q) * (t / 24.0) ** 0.25
        else:
            raise ErroDimensionamento("Método inválido. Utilize Bresse ou Forchheimer.")
        if not math.isfinite(d) or d <= 0:
            raise ErroDimensionamento("O diâmetro teórico calculado é inválido.")
        return d

    @staticmethod
    def calcular_area(diametro_m: float) -> float:
        d = Tubulacao._positivo(diametro_m, "diâmetro")
        return math.pi * d * d / 4.0

    @classmethod
    def calcular_velocidade(cls, vazao_m3s: float, diametro_m: float) -> float:
        q = cls._positivo(vazao_m3s, "caudal")
        return q / cls.calcular_area(diametro_m)

    def selecionar_diametro_interno(self, vazao_m3s: float, diametro_teorico_m: float,
                                    diametros_mm=None) -> tuple[float, float]:
        q = self._positivo(vazao_m3s, "caudal")
        d_teorico = self._positivo(diametro_teorico_m, "diâmetro teórico")
        serie = tuple(sorted(float(v) for v in (
            DIAMETROS_INTERNOS_REFERENCIA_MM if diametros_mm is None else diametros_mm
        )))
        if not serie or any(not math.isfinite(v) or v <= 0 for v in serie):
            raise ErroDimensionamento("A lista de diâmetros internos é inválida.")
        validos = []
        for mm in serie:
            d = mm / 1000.0
            v = self.calcular_velocidade(q, d)
            if d >= d_teorico and v <= self.velocidade_max_ms:
                validos.append((d, v))
        if validos:
            return validos[0]
        # Quando o diâmetro económico não respeita a velocidade máxima,
        # selecciona-se o primeiro diâmetro que respeita a velocidade.
        por_velocidade = []
        for mm in serie:
            d = mm / 1000.0
            v = self.calcular_velocidade(q, d)
            if v <= self.velocidade_max_ms:
                por_velocidade.append((d, v))
        if por_velocidade:
            return por_velocidade[0]
        raise ErroDimensionamento(
            "Nenhum diâmetro da série respeita a velocidade máxima. Acrescente diâmetros maiores."
        )

    def dimensionar(self, vazao_m3s: float, tempo_h_dia: float = 24.0,
                    metodo: str | None = None, diametros_mm=None) -> ResultadoDiametro:
        q = self._positivo(vazao_m3s, "caudal")
        d_teorico = self.calcular_diametro_teorico(q, tempo_h_dia, metodo)
        d, velocidade = self.selecionar_diametro_interno(q, d_teorico, diametros_mm)
        area = self.calcular_area(d)
        metodo_final = metodo or ("bresse" if math.isclose(tempo_h_dia, 24.0) else "forchheimer")
        if velocidade < self.velocidade_min_ms:
            nota = "Velocidade abaixo do limite mínimo configurado; avaliar deposição e custo."
        else:
            nota = "Diâmetro interno de referência; confirmar a dimensão real na ficha do fabricante."
        self.D = d
        resultado = ResultadoDiametro(q, float(tempo_h_dia), metodo_final, d_teorico,
                                      d, velocidade, area, nota)
        self.ultimo_resultado = resultado.to_dict()
        return resultado

    def calcular_diametro(self, vazao: float, tempo: float = 24.0) -> float:
        """Compatibilidade com a API antiga; devolve diâmetro em metros.

        Durante o arranque do AquaPump, os campos ainda estão vazios e o
        main.py chama este método com Q=0 e t=0. Nesse caso não existe um
        dimensionamento físico a efectuar: devolve-se apenas um diâmetro
        temporário de compatibilidade (100 mm) para manter os cálculos
        auxiliares/Qt inicializáveis. O resultado é marcado como inválido
        e NÃO deve ser apresentado como diâmetro dimensionado.

        Para Q>0, o tempo de funcionamento continua a ser obrigatório.
        """
        try:
            q = float(vazao)
        except (TypeError, ValueError):
            raise ErroDimensionamento("Caudal inválido.")

        if not math.isfinite(q) or q < 0:
            raise ErroDimensionamento("O caudal deve ser finito e não negativo.")

        if q <= 1e-12:
            self.D = 0.1  # Apenas valor temporário de compatibilidade.
            self.ultimo_resultado = {
                "valido": False,
                "estado": "aguarda_caudal",
                "caudal_m3s": q,
                "diametro_temporario_m": self.D,
                "observacao": (
                    "Sem caudal introduzido: nenhum dimensionamento foi efectuado."
                ),
            }
            return self.D

        return self.dimensionar(q, tempo).diametro_interno_selecionado_m

    def area_seccao(self) -> float:
        if self.D <= 0:
            raise ErroDimensionamento("Calcule primeiro o diâmetro.")
        return self.calcular_area(self.D)

    def calcular_potencia(self, H_geometrico: float, vazao: float) -> float:
        h, q = float(H_geometrico), float(vazao)
        if not math.isfinite(h) or not math.isfinite(q):
            raise ErroDimensionamento("Altura geométrica e caudal devem ser finitos.")
        return max(0.0, h * q * self.peso_especifico / 1000.0)
