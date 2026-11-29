"""Solver hidráulico para uma linha principal de tubagens em série.

Suporta dimensionamento automático ou diâmetro interno manual em cada troço,
perdas distribuídas/localizadas, curva do sistema e perfil HGL/EGL. Redes
ramificadas e malhadas são recusadas explicitamente: não são resolvidas por
um solver de linha em série.
"""
from __future__ import annotations

import math
from typing import Any

from calculos.perdas_cargas import Perdas

try:
    from calculos.dimensionamento_tubulação import Tubulacao, ErroDimensionamento
except ImportError:
    from dimensionamento_tubulação import Tubulacao, ErroDimensionamento


class ErroModeloHidraulico(ValueError):
    pass


class ModeloHidraulico:
    TOLERANCIA_LIGACAO_SVG = 12.0
    G = 9.80665
    MATERIAIS = {
        "pvc": ("Cobre, latão, aço revestido de epóxi, PVC, plásticos em geral, tubos extrudados", "Plástico"),
        "pead": ("Cobre, latão, aço revestido de epóxi, PVC, plásticos em geral, tubos extrudados", "Plástico"),
        "prfv": ("Cobre, latão, aço revestido de epóxi, PVC, plásticos em geral, tubos extrudados", "Plástico"),
        "aço carbono": ("Aço comercial novo", "Aço soldado novo"),
        "ferro fundido": ("Ferro fundido novo", "Ferro Fundido novo"),
        "betão": ("Concreto com acabamento normal", "Concreto com acabamento comum"),
        "concreto": ("Concreto com acabamento normal", "Concreto com acabamento comum"),
        "cobre": ("Cobre, latão, aço revestido de epóxi, PVC, plásticos em geral, tubos extrudados", "Cobre"),
    }

    @staticmethod
    def _num(valor: Any, nome: str, minimo: float | None = None) -> float:
        try:
            n = float(valor)
        except (TypeError, ValueError):
            raise ErroModeloHidraulico(f"Valor inválido para {nome}: {valor!r}.")
        if not math.isfinite(n) or (minimo is not None and n < minimo):
            raise ErroModeloHidraulico(f"{nome} deve ser finito e >= {minimo}.")
        return n

    @staticmethod
    def _obter(item: dict, *keys, default=None):
        for key in keys:
            if key in item and item[key] is not None:
                return item[key]
        return default

    @classmethod
    def _node_id(cls, point, nodes):
        x, y = point
        for idx, (nx, ny) in enumerate(nodes):
            if math.hypot(x - nx, y - ny) <= cls.TOLERANCIA_LIGACAO_SVG:
                return idx
        nodes.append((x, y))
        return len(nodes) - 1

    @classmethod
    def ordenar_trocos(cls, pipes: list[dict]) -> list[dict]:
        if not pipes:
            raise ErroModeloHidraulico("O esquema não contém tubagens.")
        nodes, adjacency, seen = [], {}, set()
        for i, pipe in enumerate(pipes):
            if not isinstance(pipe, dict):
                raise ErroModeloHidraulico(f"Troço na posição {i} inválido.")
            pid = str(cls._obter(pipe, "id", default=f"troco_{i+1}"))
            if pid in seen:
                raise ErroModeloHidraulico(f"Identificador duplicado: {pid}.")
            seen.add(pid)
            coords = [cls._num(cls._obter(pipe, key), f"{key} de {pid}")
                      for key in ("x1", "y1", "x2", "y2")]
            if math.hypot(coords[2]-coords[0], coords[3]-coords[1]) <= 1e-6:
                raise ErroModeloHidraulico(f"O troço {pid} tem extremidades coincidentes.")
            a = cls._node_id((coords[0], coords[1]), nodes)
            b = cls._node_id((coords[2], coords[3]), nodes)
            adjacency.setdefault(a, []).append((b, pipe))
            adjacency.setdefault(b, []).append((a, pipe))
        first = next(iter(adjacency))
        visited, stack = set(), [first]
        while stack:
            node = stack.pop()
            if node in visited:
                continue
            visited.add(node)
            stack.extend(n for n, _ in adjacency[node])
        if len(visited) != len(adjacency):
            raise ErroModeloHidraulico("Existem tubagens desconectadas. Ligue-as ponta-a-ponta.")
        if any(len(edges) > 2 for edges in adjacency.values()):
            raise ErroModeloHidraulico("Rede ramificada detectada. Esta versão resolve apenas uma linha em série.")
        ends = [node for node, edges in adjacency.items() if len(edges) == 1]
        if len(ends) != 2:
            raise ErroModeloHidraulico("A linha deve ter duas extremidades; circuitos fechados não são suportados.")
        ordered, used, current = [], set(), ends[0]
        while True:
            candidates = [(n, p) for n, p in adjacency[current]
                          if str(cls._obter(p, "id", default="")) not in used]
            if not candidates:
                break
            if len(candidates) != 1:
                raise ErroModeloHidraulico("A cadeia de tubagens é ambígua.")
            nxt, pipe = candidates[0]
            used.add(str(cls._obter(pipe, "id", default="")))
            ordered.append(pipe)
            current = nxt
        if len(ordered) != len(pipes):
            raise ErroModeloHidraulico("Nem todos os troços pertencem à linha principal.")
        return ordered

    @classmethod
    def _orientar_cadeia(cls, pipes):
        if not pipes:
            return []
        first = pipes[0]
        if len(pipes) == 1:
            return [(first, True)]
        first_ends = [(float(first["x1"]), float(first["y1"])),
                      (float(first["x2"]), float(first["y2"]))]
        second_ends = [(float(pipes[1]["x1"]), float(pipes[1]["y1"])),
                       (float(pipes[1]["x2"]), float(pipes[1]["y2"]))]
        forward = min(math.hypot(a[0]-b[0], a[1]-b[1]) for a in (first_ends[0],) for b in second_ends) > cls.TOLERANCIA_LIGACAO_SVG
        # Se x1 da primeira não toca a segunda, a orientação começa em x1.
        oriented = [(first, forward)]
        previous = first_ends[1] if forward else first_ends[0]
        for pipe in pipes[1:]:
            p1 = (float(pipe["x1"]), float(pipe["y1"]))
            p2 = (float(pipe["x2"]), float(pipe["y2"]))
            d1 = math.hypot(previous[0]-p1[0], previous[1]-p1[1])
            d2 = math.hypot(previous[0]-p2[0], previous[1]-p2[1])
            if min(d1, d2) > cls.TOLERANCIA_LIGACAO_SVG:
                raise ErroModeloHidraulico("Não foi possível orientar a cadeia de tubagens.")
            fwd = d1 <= d2
            oriented.append((pipe, fwd))
            previous = p2 if fwd else p1
        return oriented

    @classmethod
    def calcular(cls, modelo: dict, vazao_m3s: float, metodo: str = "darcy",
                 material_darcy_padrao: str | None = None,
                 material_hazen_padrao: str | None = None) -> dict:
        if not isinstance(modelo, dict):
            raise ErroModeloHidraulico("Modelo recebido não é válido.")
        q = cls._num(vazao_m3s, "caudal", minimo=0.0)
        if q <= 0:
            raise ErroModeloHidraulico("Introduza um caudal positivo.")
        pipes = modelo.get("pipes") or modelo.get("tubulacoes") or []
        components = modelo.get("components") or modelo.get("acessorios") or []
        ordered = cls.ordenar_trocos(pipes)
        by_id = {str(cls._obter(p, "id")): p for p in ordered}
        grouped = {pid: [] for pid in by_id}
        for i, component in enumerate(components):
            pid = cls._obter(component, "troco_id", "pipe_id")
            if not isinstance(component, dict) or not pid or str(pid) not in by_id:
                raise ErroModeloHidraulico(f"Acessório {i+1} não está associado a um troço válido.")
            grouped[str(pid)].append(component)

        method = str(metodo or "darcy").strip().lower()
        if method not in {"darcy", "hazen", "hazen-williams", "hazen_williams"}:
            raise ErroModeloHidraulico(f"Método de perdas não suportado: {metodo!r}.")
        use_darcy = method == "darcy"
        hours = cls._num(modelo.get("tempo_funcionamento_h_dia", 24.0),
                         "tempo de funcionamento", minimo=0.001)
        if hours > 24:
            raise ErroModeloHidraulico("O tempo de funcionamento não pode exceder 24 h/dia.")
        dimensionador = Tubulacao()
        results, warnings = [], []
        total_dist, total_local, total_length = 0.0, 0.0, 0.0

        for pipe in ordered:
            pid = str(cls._obter(pipe, "id"))
            length = cls._num(cls._obter(pipe, "comprimento_m", "lengthM", "length_m"),
                              f"comprimento do troço {pid}", minimo=0.001)
            material = str(cls._obter(pipe, "material", default="PVC")).strip()
            material_key = material.casefold()
            if material_key not in cls.MATERIAIS:
                raise ErroModeloHidraulico(f"Material '{material}' do troço {pid} não tem correspondência.")

            auto = bool(cls._obter(pipe, "dimensionamento_automatico", "diametro_automatico", default=False))
            if auto:
                try:
                    design = dimensionador.dimensionar(
                        vazao_m3s=q,
                        tempo_h_dia=hours,
                        metodo=cls._obter(pipe, "metodo_dimensionamento", default=None),
                        diametros_mm=cls._obter(pipe, "diametros_internos_referencia_mm", default=None),
                    )
                except ErroDimensionamento as exc:
                    raise ErroModeloHidraulico(f"Troço {pid}: {exc}") from exc
                d_mm = design.diametro_interno_selecionado_m * 1000.0
                theoretical_mm = design.diametro_teorico_m * 1000.0
                diameter_origin = "automatico"
                design_method = design.metodo
                warnings.append(f"Troço {pid}: {design.observacao}")
            else:
                raw_d = cls._obter(pipe, "diametro_interno_mm", "diametro_dn", "dn")
                if raw_d is None:
                    raise ErroModeloHidraulico(f"Troço {pid}: introduza o diâmetro interno ou active o automático.")
                d_mm = cls._num(raw_d, f"diâmetro interno do troço {pid}", minimo=0.001)
                theoretical_mm = None
                diameter_origin = str(cls._obter(pipe, "diametro_origem", default="manual"))
                design_method = "manual"
            d_m = d_mm / 1000.0
            area = math.pi * d_m * d_m / 4.0
            darcy_material, hazen_material = cls.MATERIAIS[material_key]
            engine = Perdas(
                vazao_m3s=q, diametro_m=d_m, area=area,
                material_darcy=darcy_material if use_darcy else material_darcy_padrao,
                material_hazen=hazen_material if not use_darcy else material_hazen_padrao,
            )
            fittings = []
            for fitting in grouped[pid]:
                fd = dict(fitting)
                canonical = Perdas._resolver_acessorio(cls._obter(fd, "tipo", "type", default="")) or ""
                is_valve = canonical.startswith("Válvula") or canonical in {"Comporta Aberta", "Controlador de Vazão"}
                if not is_valve:
                    fd["estado"] = "normalmente aberto"
                fittings.append(fd)
            engine.definir_acessorios_lista(fittings)
            if not engine.configuracao_acessorios_valida:
                details = "; ".join(engine.obter_avisos_acessorios())
                raise ErroModeloHidraulico(f"Troço {pid}: válvula fechada ou acessório inválido. {details}")
            h_dist = float(engine.calcular_perda_carga_darcy(length) if use_darcy
                           else engine.calcular_perda_carga_hazen_williams(length))
            h_local = float(engine.calcular_perdas_localizadas())
            velocity = float(q / area)
            if not all(math.isfinite(v) and v >= 0 for v in (h_dist, h_local, velocity)):
                raise ErroModeloHidraulico(f"Troço {pid}: cálculo hidráulico não finito.")
            results.append({
                "id": pid, "comprimento_m": length, "diametro_interno_mm": d_mm,
                "diametro_nominal_mm": cls._obter(pipe, "dn_nominal_mm", default=None),
                "diametro_teorico_mm": theoretical_mm, "diametro_origem": diameter_origin,
                "metodo_dimensionamento": design_method, "material": material,
                "caudal_m3s": q, "velocidade_ms": velocity,
                "perda_distribuida_m": h_dist, "perda_localizada_m": h_local,
                "perda_total_m": h_dist + h_local, "numero_acessorios": len(fittings),
                "profundidade_eixo_m": cls._num(
                    cls._obter(pipe, "profundidade_eixo_m", default=modelo.get("profundidade_eixo_m", 1.2)),
                    f"profundidade do eixo do troço {pid}", minimo=0.0,
                ),
            })
            total_dist += h_dist
            total_local += h_local
            total_length += length
            warnings.extend(engine.obter_avisos_acessorios())

        return {
            "valido": True, "tipo_rede": "linha_principal_em_serie",
            "metodo": "darcy" if use_darcy else "hazen-williams",
            "caudal_m3s": q, "tempo_funcionamento_h_dia": hours,
            "comprimento_total_m": total_length,
            "perdas_distribuidas_m": total_dist,
            "perdas_localizadas_m": total_local,
            "perdas_totais_m": total_dist + total_local,
            "trocos": results, "avisos": list(dict.fromkeys(warnings)),
            "nota": "Dimensionamento automático preliminar. Confirmar diâmetro interno e classe de pressão nas fichas dos fabricantes.",
        }

    @classmethod
    def calcular_curva_sistema(cls, modelo: dict, altura_geometrica_m: float,
                               vazoes_m3s, metodo: str = "darcy",
                               material_darcy_padrao: str | None = None,
                               material_hazen_padrao: str | None = None,
                               vazao_projeto_m3s: float | None = None) -> dict:
        """Calcula Hsistema(Q) com os diâmetros FIXOS da instalação.

        Se existirem troços em modo automático, primeiro dimensiona-os a uma
        vazão de projecto (argumento vazao_projeto_m3s ou, na ausência, o
        ponto central da grelha de vazões). Depois congela esses diâmetros e
        recalcula as perdas para cada Q da curva. Não redimensiona a tubagem
        em cada ponto da curva, pois isso representaria instalações diferentes.
        """
        import copy

        h_geo = cls._num(altura_geometrica_m, "altura geométrica", minimo=0.0)
        qs = [cls._num(q, "caudal", minimo=0.0) for q in vazoes_m3s]
        if len(qs) < 2 or any(q <= 0 for q in qs) or any(b <= a for a, b in zip(qs, qs[1:])):
            raise ErroModeloHidraulico("A curva requer pelo menos dois caudais positivos e crescentes.")

        fixed_model = copy.deepcopy(modelo)
        auto_pipes = [p for p in (fixed_model.get("pipes") or fixed_model.get("tubulacoes") or [])
                      if bool(cls._obter(p, "dimensionamento_automatico", "diametro_automatico", default=False))]
        design_flow = None
        selected_diameters = []
        if auto_pipes:
            design_flow = cls._num(
                vazao_projeto_m3s if vazao_projeto_m3s is not None
                else fixed_model.get("vazao_projeto_m3s", qs[len(qs) // 2]),
                "caudal de projecto", minimo=0.0,
            )
            hours = cls._num(fixed_model.get("tempo_funcionamento_h_dia", 24.0),
                             "tempo de funcionamento", minimo=0.001)
            if hours > 24:
                raise ErroModeloHidraulico("O tempo de funcionamento não pode exceder 24 h/dia.")
            dimensionador = Tubulacao()
            for pipe in auto_pipes:
                pid = str(cls._obter(pipe, "id", default="troço"))
                design = dimensionador.dimensionar(
                    design_flow, hours,
                    metodo=cls._obter(pipe, "metodo_dimensionamento", default=None),
                    diametros_mm=cls._obter(pipe, "diametros_internos_referencia_mm", default=None),
                )
                d_mm = design.diametro_interno_selecionado_m * 1000.0
                pipe["dimensionamento_automatico"] = False
                pipe["diametro_interno_mm"] = d_mm
                pipe["diametro_origem"] = "automatico_congelado_para_curva"
                pipe["diametro_teorico_mm"] = design.diametro_teorico_m * 1000.0
                selected_diameters.append({
                    "id": pid,
                    "diametro_teorico_mm": design.diametro_teorico_m * 1000.0,
                    "diametro_interno_mm": d_mm,
                    "velocidade_no_caudal_de_projecto_ms": design.velocidade_ms,
                })

        points = []
        for q in qs:
            result = cls.calcular(
                fixed_model, q, metodo,
                material_darcy_padrao, material_hazen_padrao,
            )
            points.append({
                "Q_m3s": q, "Q_m3h": q * 3600.0,
                "altura_geometrica_m": h_geo,
                "perdas_distribuidas_m": result["perdas_distribuidas_m"],
                "perdas_localizadas_m": result["perdas_localizadas_m"],
                "perdas_totais_m": result["perdas_totais_m"],
                "H_sistema_m": h_geo + result["perdas_totais_m"],
            })
        return {
            "valido": True,
            "tipo": "curva_sistema_calculada",
            "q_dimensionamento_m3s": design_flow,
            "diametros_fixos": selected_diameters,
            "pontos": points,
            "nota": "Os diâmetros são seleccionados uma vez no caudal de projecto e mantidos fixos em toda a curva.",
        }

    @classmethod
    def gerar_perfil_longitudinal(cls, modelo: dict, resultado: dict,
                                  cota_piezometrica_inicial_m: float) -> dict:
        """Gera terreno, eixo, HGL e EGL ao longo de uma linha em série.

        A HGL inicial é uma condição de fronteira. A EGL começa como HGL +
        carga de velocidade. As perdas distribuídas são aplicadas ao longo
        de cada troço e as perdas localizadas são aplicadas exactamente na
        progressiva dos acessórios.
        """
        if not isinstance(modelo, dict) or not isinstance(resultado, dict) or not resultado.get("valido"):
            raise ErroModeloHidraulico("Modelo ou resultado inválido para o perfil.")
        hgl0 = cls._num(cota_piezometrica_inicial_m, "cota piezométrica inicial")
        geo = modelo.get("perfil_geografico") or []
        if len(geo) < 2:
            raise ErroModeloHidraulico("Obtenha pelo menos duas cotas do terreno no mapa.")
        geo_points = sorted((
            cls._num(p.get("progressiva_m"), "progressiva geográfica", minimo=0.0),
            cls._num(p.get("terreno_m"), "cota do terreno"),
        ) for p in geo)
        if any(b[0] <= a[0] for a, b in zip(geo_points, geo_points[1:])):
            raise ErroModeloHidraulico("As progressivas do perfil geográfico devem ser crescentes e únicas.")
        geo_length = cls._num(
            modelo.get("comprimento_perfil_geografico_m", geo_points[-1][0]),
            "comprimento geográfico", minimo=0.001,
        )
        ordered = cls.ordenar_trocos(modelo.get("pipes") or [])
        oriented = cls._orientar_cadeia(ordered)
        result_by_id = {str(t["id"]): t for t in resultado.get("trocos", [])}
        if len(result_by_id) != len(oriented):
            raise ErroModeloHidraulico("Resultado sem dados para todos os troços.")
        components = modelo.get("components") or []
        segments, events, cumulative = [], [], 0.0
        for pipe, forward in oriented:
            pid = str(cls._obter(pipe, "id"))
            if pid not in result_by_id:
                raise ErroModeloHidraulico(f"Resultado sem o troço {pid}.")
            r = result_by_id[pid]
            length = cls._num(r.get("comprimento_m"), f"comprimento {pid}", minimo=0.001)
            depth = cls._num(
                r.get("profundidade_eixo_m", cls._obter(pipe, "profundidade_eixo_m", default=modelo.get("profundidade_eixo_m", 1.2))),
                f"profundidade do eixo {pid}", minimo=0.0,
            )
            fittings = [c for c in components
                        if str(cls._obter(c, "troco_id", "pipe_id", default="")) == pid]
            k_values = [max(0.0, cls._num(cls._obter(c, "coeficiente_k", "k", default=0.0), "K", minimo=0.0))
                        for c in fittings]
            k_total = sum(k_values)
            h_local = cls._num(r.get("perda_localizada_m", 0.0), f"perda localizada {pid}", minimo=0.0)
            for fitting, kval in zip(fittings, k_values):
                raw_pos = cls._num(
                    cls._obter(fitting, "posicao_m", "position_m", default=0.0),
                    f"posição do acessório {pid}", minimo=0.0,
                )
                local_pos = min(length, raw_pos)
                if not forward:
                    local_pos = length - local_pos
                share = kval / k_total if k_total > 0 else (1.0 / len(fittings) if fittings else 0.0)
                events.append({
                    "s": cumulative + local_pos,
                    "loss": h_local * share,
                    "name": cls._obter(fitting, "nome", "tipo", default="Acessório"),
                    "pipe_id": pid,
                })
            if h_local > 0 and not fittings:
                events.append({
                    "s": cumulative + length, "loss": h_local,
                    "name": "Perda localizada agregada", "pipe_id": pid,
                })
            segments.append({
                "id": pid, "start": cumulative, "end": cumulative + length,
                "length": length,
                "velocity": cls._num(r.get("velocidade_ms"), f"velocidade {pid}", minimo=0.0),
                "hdist": cls._num(r.get("perda_distribuida_m"), f"perda distribuída {pid}", minimo=0.0),
                "depth": depth,
            })
            cumulative += length

        scale = cumulative / geo_length
        warnings = []
        if abs(scale - 1.0) > 0.02:
            warnings.append("O comprimento geográfico difere mais de 2% do comprimento hidráulico; as cotas foram ajustadas proporcionalmente.")

        def terrain_at(chainage: float) -> float:
            gpos = chainage / scale
            if gpos <= geo_points[0][0]:
                return geo_points[0][1]
            if gpos >= geo_points[-1][0]:
                return geo_points[-1][1]
            for (d0, z0), (d1, z1) in zip(geo_points, geo_points[1:]):
                if d0 <= gpos <= d1:
                    ratio = (gpos - d0) / max(1e-12, d1 - d0)
                    return z0 + ratio * (z1 - z0)
            return geo_points[-1][1]

        # Preparar posições de amostragem, limites dos troços e acessórios.
        geo_chainages = [max(0.0, min(cumulative, d * scale)) for d, _ in geo_points]
        event_by_position: dict[float, list[dict]] = {}
        for event in events:
            event_by_position.setdefault(round(event["s"], 7), []).append(event)

        first_velocity = segments[0]["velocity"]
        egl_current = hgl0 + first_velocity ** 2 / (2.0 * cls.G)
        points = []
        for seg in segments:
            positions = {seg["start"], seg["end"]}
            positions.update(s for s in geo_chainages if seg["start"] < s < seg["end"])
            positions.update(
                round(event["s"], 7) for event in events
                if event["pipe_id"] == seg["id"]
                and seg["start"] - 1e-8 <= event["s"] <= seg["end"] + 1e-8
            )
            ordered_positions = sorted(positions)
            previous = seg["start"]
            for s in ordered_positions:
                if s > previous:
                    egl_current -= seg["hdist"] * ((s - previous) / seg["length"])
                terrain = terrain_at(s)
                axis = terrain - seg["depth"]
                velocity_head = seg["velocity"] ** 2 / (2.0 * cls.G)
                hgl_before = egl_current - velocity_head
                points.append({
                    "progressiva_m": s, "troco_id": seg["id"],
                    "cota_terreno_m": terrain, "cota_conduta_m": axis,
                    "hgl_m": hgl_before, "egl_m": egl_current,
                    "pressao_estatica_m": hgl_before - axis,
                    "velocidade_ms": seg["velocity"],
                })
                for event in event_by_position.get(round(s, 7), []):
                    if event["pipe_id"] != seg["id"]:
                        continue
                    egl_current -= event["loss"]
                    hgl_after = egl_current - velocity_head
                    points.append({
                        "progressiva_m": s, "troco_id": seg["id"],
                        "cota_terreno_m": terrain, "cota_conduta_m": axis,
                        "hgl_m": hgl_after, "egl_m": egl_current,
                        "pressao_estatica_m": hgl_after - axis,
                        "velocidade_ms": seg["velocity"],
                        "evento": "perda_localizada",
                        "acessorio": event["name"],
                        "perda_localizada_m": event["loss"],
                    })
                previous = s

        points.sort(key=lambda p: p["progressiva_m"])
        return {
            "valido": True,
            "unidades": {"distancia": "m", "cota": "m", "carga": "m", "pressao": "m.c.a."},
            "cota_piezometrica_inicial_m": hgl0,
            "comprimento_total_m": cumulative,
            "pontos": points,
            "acessorios": events,
            "avisos": warnings + [
                "As cotas do terreno provêm de um modelo digital de elevação e não substituem levantamento topográfico.",
                "A profundidade definida representa a distância do terreno ao eixo da tubagem, não o recobrimento.",
                "HGL/EGL dependem da cota piezométrica inicial e do sentido de escoamento informados.",
            ],
        }
