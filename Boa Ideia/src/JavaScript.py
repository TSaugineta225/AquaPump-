"""Editor geográfico do AquaPump com desenho, dimensionamento e perfil hidráulico.

Compatibilidade com MainWindow:
- Mapa().html_code é carregado em QWebEngineView.
- QWebChannel expõe os objectos altura, comprimento e acessorios.
- O modelo é enviado por acessorios.modelo_hidraulico(modelo).
- MainWindow pode devolver resultados por receber_resultado_hidraulico() e
  receber_perfil_hidraulico().
"""


class Mapa:
    def __init__(self):
        self.html_code = r'''<!DOCTYPE html>
<html lang="pt">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AquaPump — Editor hidráulico</title>
<script src="qrc:///qtwebchannel/qwebchannel.js"></script>
<style>
:root{font-family:"Segoe UI",Arial,sans-serif;color:#20364a;background:#f1f5f9;--line:#dce4ec;--blue:#1769aa;--muted:#718397;--panel:#fff}
*{box-sizing:border-box}html,body,#app{height:100%;width:100%;margin:0;overflow:hidden}body{font-size:13px}button,input,select,textarea{font:inherit}button{cursor:pointer}
#app{display:flex;flex-direction:column}#topbar{height:52px;flex:none;display:flex;align-items:center;gap:7px;padding:0 11px;background:#fff;border-bottom:1px solid var(--line);z-index:500}.brand{font-weight:800;color:#143b5b;margin-right:8px;white-space:nowrap}
.btn{height:31px;padding:0 10px;border:1px solid var(--line);border-radius:6px;background:#fff;color:#40576c;font-size:11px;font-weight:650;white-space:nowrap}.btn:hover{background:#f5f9fc}.btn.primary{background:var(--blue);border-color:var(--blue);color:white}.btn.danger{color:#b63b45}.btn:disabled{opacity:.4;cursor:not-allowed}.spacer{flex:1}#status{font-size:10px;color:var(--muted);max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#workspace{flex:1;min-height:0;display:grid;grid-template-columns:205px minmax(300px,1fr) 285px}.panel{min-height:0;background:#fff;display:flex;flex-direction:column}.left{border-right:1px solid var(--line)}.right{border-left:1px solid var(--line)}.panelHead{height:43px;flex:none;border-bottom:1px solid #e9eef3;padding:0 11px;display:flex;align-items:center;justify-content:space-between;font-size:11px;font-weight:800}.panelHead small{font-size:9px;color:#8795a4;font-weight:500}
#librarySearch{margin:9px;width:calc(100% - 18px);height:30px;padding:0 8px;border:1px solid var(--line);border-radius:5px;font-size:11px}#categories{display:flex;gap:4px;padding:0 9px 8px;overflow-x:auto}.cat{border:1px solid var(--line);background:#fff;border-radius:5px;padding:5px 7px;font-size:9px;color:#60758a}.cat.active{background:#eaf3fb;color:var(--blue);border-color:#b8d4e9}#componentList{display:grid;grid-template-columns:1fr 1fr;gap:5px;padding:0 8px 10px;overflow:auto;align-content:start}.componentCard{min-height:61px;border:1px solid #e1e8ef;border-radius:6px;background:white;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;color:#365168}.componentCard b{font-size:9px;text-align:center}.componentCard small{font-size:8px;color:#8997a6}.componentCard.selected{background:#eaf3fb;border-color:#1769aa}.libraryNote{margin-top:auto;padding:9px;border-top:1px solid #edf1f5;color:#8795a4;font-size:9px;line-height:1.4}
#mapArea{position:relative;min-width:0;min-height:0;background:#e6edf2}#map{height:100%;width:100%;background:#e6edf2}.mapOverlay{position:absolute;z-index:450;left:10px;top:10px;display:flex;gap:5px;align-items:center;flex-wrap:wrap;max-width:calc(100% - 20px)}.mapOverlay input{height:30px;border:1px solid var(--line);border-radius:5px;background:white;padding:0 7px;font-size:10px}.mapSearch{width:180px}.mapHint{position:absolute;z-index:450;left:10px;bottom:10px;max-width:390px;background:rgba(255,255,255,.95);border:1px solid var(--line);border-radius:6px;padding:7px 9px;font-size:9px;color:#5d7185;line-height:1.45;pointer-events:none}.fallback{display:none;position:absolute;inset:0;z-index:600;background:#f7fafc;align-items:center;justify-content:center;text-align:center;padding:20px}.fallbackCard{background:white;border:1px solid var(--line);border-radius:9px;padding:20px;max-width:420px}
#inspector{padding:11px;overflow:auto}.empty{padding:25px 8px;text-align:center;color:#8795a4;font-size:11px;line-height:1.6}.pill{display:inline-block;background:#edf5fa;color:#31658a;border-radius:4px;padding:4px 7px;font-size:9px;font-weight:800}.field{display:flex;flex-direction:column;gap:4px;margin:0 0 9px}.field label{font-size:10px;color:#60758a;font-weight:750}.field input,.field select,.field textarea{width:100%;min-width:0;height:30px;border:1px solid var(--line);border-radius:5px;padding:4px 7px;background:white;font-size:11px;color:#294158}.field textarea{height:54px;resize:vertical}.fieldRow{display:grid;grid-template-columns:1fr 1fr;gap:7px}.checkrow{display:flex;align-items:center;gap:7px;padding:7px 8px;border:1px solid #dce7ef;border-radius:5px;background:#f7fbfe;margin:7px 0 9px;font-size:10px;color:#38566f}.checkrow input{width:auto;height:auto}.help{font-size:9px;color:#8190a0;line-height:1.45;margin:0 0 9px}.resultBox{background:#f3f8fb;border:1px solid #d9e7f0;border-radius:6px;padding:8px;margin:8px 0;font-size:10px;line-height:1.55;color:#52697e}.resultBox strong{color:#1d527b}.actions{display:flex;gap:6px;margin-top:10px}.actions .btn{flex:1}
#profileModal,#schematicModal{display:none;position:fixed;inset:0;z-index:1500;background:rgba(16,34,52,.5);padding:20px;align-items:center;justify-content:center}#profileCard,#schematicCard{width:min(1150px,97vw);height:min(750px,94vh);background:white;border-radius:10px;display:flex;flex-direction:column;overflow:hidden;box-shadow:0 12px 50px #0004}#profileHeader,#schematicHeader{display:flex;align-items:center;gap:8px;padding:8px 12px;border-bottom:1px solid var(--line);min-height:48px;flex-wrap:wrap}#profileHeader strong,#schematicHeader strong{font-size:12px;color:#23445f}#profileControls{display:flex;align-items:center;gap:5px;flex-wrap:wrap;font-size:9px;color:#61768a}#profileControls input{width:66px;height:27px;border:1px solid var(--line);border-radius:4px;padding:3px;font-size:10px}#profileSummary{padding:8px 12px;display:flex;gap:8px 16px;flex-wrap:wrap;border-bottom:1px solid #edf1f5;color:#5d7185;font-size:10px}#profileSummary strong{color:#234d6d;margin-left:4px}#profileChart{flex:1;min-height:0;width:100%;background:#fbfdff}#profileFoot{padding:7px 12px;border-top:1px solid #edf1f5;font-size:9px;color:#8392a1;line-height:1.4}#schematicSvg{flex:1;width:100%;min-height:0;background:#fbfdff}
.leaflet-container{font-family:"Segoe UI",Arial,sans-serif}.accMarker{width:24px;height:24px;border:2px solid white;border-radius:50%;background:#216e9f;color:white;display:flex;align-items:center;justify-content:center;font-weight:800;box-shadow:0 1px 5px #0005}.accMarker.unattached{background:#bd7c24}.vertexHandle{width:13px;height:13px;border:2px solid #1478ba;border-radius:50%;background:white}.snapHalo{width:22px;height:22px;border:2px solid #16a085;border-radius:50%;background:#16a08530}
@media(max-width:950px){#workspace{grid-template-columns:170px minmax(250px,1fr) 245px}.brand{display:none}#status{max-width:130px}}@media(max-width:700px){#workspace{grid-template-columns:130px minmax(200px,1fr)}.right{display:none}#status{display:none}.mapSearch{width:120px}}

/* Navegação e resumo da barra lateral */
#leftTabs{display:flex;gap:5px;padding:8px 9px 6px;border-bottom:1px solid #edf1f5}
.leftTab{flex:1;border:1px solid var(--line);border-radius:6px;background:#fff;color:#60758a;padding:7px 5px;font-size:10px;font-weight:700}
.leftTab.active{background:#eaf3fb;border-color:#b8d4e9;color:var(--blue)}
.leftTab span{display:inline-flex;min-width:17px;height:17px;align-items:center;justify-content:center;border-radius:9px;background:#e9eff4;margin-left:3px;font-size:9px}
#leftProjectSummary{display:grid;grid-template-columns:repeat(3,1fr);gap:5px;padding:8px 9px;border-bottom:1px solid #edf1f5;background:#f8fbfd}
#leftProjectSummary span{display:flex;flex-direction:column;gap:2px;text-align:center;min-width:0}
#leftProjectSummary b{font-size:12px;color:#1d527b;font-variant-numeric:tabular-nums}
#leftProjectSummary small{font-size:8px;color:#8090a0}
#accessoryPane{display:flex;flex:1;min-height:0;flex-direction:column}
#pipePane{flex:1;min-height:0;overflow:auto;display:flex;flex-direction:column}
.pipePaneHead{padding:9px 10px 7px;display:flex;flex-direction:column;gap:3px;border-bottom:1px solid #edf1f5}
.pipePaneHead span{font-size:10px;font-weight:800;color:#38536a}
.pipePaneHead small{font-size:9px;color:#8493a1}
#pipeList{padding:7px;display:flex;flex-direction:column;gap:6px;overflow:auto}
.pipeListItem{width:100%;display:flex;flex-direction:column;gap:5px;text-align:left;border:1px solid #e0e8ef;border-radius:7px;background:#fff;padding:8px;color:#3d556b}
.pipeListItem:hover{background:#f6fafc;border-color:#a8c6dc}
.pipeListItem.selected{background:#eaf3fb;border-color:#6ca6d1;box-shadow:inset 3px 0 #1769aa}
.pipeListTop{display:flex;align-items:center;justify-content:space-between;gap:5px}
.pipeListTop strong{font-size:10px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pipeListTop em{font-size:8px;color:#6f8294;font-style:normal;border-radius:4px;background:#f0f4f7;padding:3px 5px}
.pipeListMeta{font-size:9px;color:#718497;line-height:1.45}
.pipeListMeta b{color:#38556c;font-weight:700}
.leftEmpty{padding:18px 10px;text-align:center;color:#8998a6;font-size:10px;line-height:1.5}
/* Painel de resultados */
#resultsModal{display:none;position:fixed;inset:0;z-index:1800;background:rgba(16,34,52,.55);padding:18px;align-items:center;justify-content:center}
#resultsCard{width:min(1240px,98vw);height:min(900px,96vh);background:#fff;border-radius:11px;box-shadow:0 14px 55px #0005;display:flex;flex-direction:column;overflow:hidden}
#resultsHeader{display:flex;align-items:center;gap:12px;padding:12px 16px;border-bottom:1px solid var(--line);min-height:58px}
#resultsHeader>div:first-child{display:flex;flex-direction:column;gap:3px}
#resultsHeader strong{font-size:14px;color:#203f58}
#resultsSubtitle{font-size:9px;color:#8292a1}
#resultMetrics{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:9px;padding:12px 14px;border-bottom:1px solid #edf1f5}
.resultMetric{min-width:0;padding:9px 10px;border:1px solid #e2eaf0;border-radius:7px;background:#fbfdff;display:flex;flex-direction:column;gap:5px}
.resultMetric small{font-size:9px;color:#7a8b9b}
.resultMetric strong{font-size:17px;font-weight:750;color:#204f70;font-variant-numeric:tabular-nums;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#resultCharts{flex:1;min-height:230px;display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:10px 14px}
.resultChartCard{min-width:0;min-height:0;border:1px solid #e2eaf0;border-radius:8px;display:flex;flex-direction:column;overflow:hidden}
.resultChartHead{padding:9px 11px 3px;display:flex;flex-direction:column;gap:2px}
.resultChartHead strong{font-size:11px;color:#294c67}
.resultChartHead small{font-size:9px;color:#8795a3}
.resultChartCard svg{width:100%;height:100%;min-height:160px;display:block;flex:1}
.chartFoot{padding:5px 9px;border-top:1px solid #edf1f5;font-size:8px;line-height:1.35;color:#8795a3}
.resultTableWrap{flex:0 0 auto;padding:0 14px 8px;min-height:90px;max-height:190px;display:flex;flex-direction:column}
.resultTableHead{display:flex;align-items:center;justify-content:space-between;padding:6px 1px;font-size:10px;color:#38566f}
.resultTableHead span{font-size:9px;color:#8795a3}
.resultTableScroll{overflow:auto;border:1px solid #e5ebf0;border-radius:6px}
#resultTable{border-collapse:collapse;width:100%;font-size:9px;white-space:nowrap;font-variant-numeric:tabular-nums}
#resultTable th{position:sticky;top:0;background:#f2f6f9;color:#597084;text-align:right;padding:7px 9px;font-weight:750;border-bottom:1px solid #dfe7ee}
#resultTable td{padding:6px 9px;border-bottom:1px solid #edf1f5;color:#415a70;text-align:right}
#resultTable th:first-child,#resultTable td:first-child{text-align:left}
#resultWarnings{padding:7px 15px;color:#6f8090;font-size:9px;line-height:1.45;max-height:58px;overflow:auto}
#resultWarnings .warningText{color:#8e631f}
.resultDisclaimer{padding:8px 15px;background:#f7fafc;border-top:1px solid #e8eef3;color:#7a8997;font-size:8px;line-height:1.45}
@media(max-width:850px){#resultMetrics{grid-template-columns:repeat(3,1fr)}#resultCharts{grid-template-columns:1fr;overflow:auto}#resultsCard{height:96vh}#resultTable{font-size:8px}}
@media(max-width:700px){#resultMetrics{grid-template-columns:repeat(2,1fr)}#resultsModal{padding:5px}#resultsCard{width:100%;height:99vh}}

</style>
</head>
<body>
<div id="app">
<header id="topbar"><div class="brand">AquaPump · Editor hidráulico</div>
<button id="drawPipeBtn" class="btn primary" disabled>＋ Traçar tubulação</button><button id="finishPipeBtn" class="btn" disabled>Concluir troço</button><button id="cancelBtn" class="btn" disabled>Cancelar</button><button id="profileBtn" class="btn" disabled>Perfil longitudinal</button><button id="schematicBtn" class="btn" disabled>Esquema</button><button id="resultsBtn" class="btn" type="button" disabled>Resultados e gráficos</button><button id="deleteBtn" class="btn danger" disabled>Eliminar</button><div class="spacer"></div><span id="status">A iniciar…</span></header>
<div id="workspace">
<aside class="panel left">
<div class="panelHead">Projecto <small id="leftElementCount">0 elementos</small></div>
<div id="leftTabs" role="tablist" aria-label="Painel de projecto">
<button class="leftTab active" type="button" data-left-tab="accessories">Acessórios</button>
<button class="leftTab" type="button" data-left-tab="pipes">Tubagens <span id="leftPipeCount">0</span></button>
</div>
<div id="leftProjectSummary"><span><b id="leftPipeTotal">0</b><small>Troços</small></span><span><b id="leftAccessoryTotal">0</b><small>Acessórios</small></span><span><b id="leftLengthTotal">0 m</b><small>Extensão</small></span></div>
<div id="accessoryPane">
<input id="librarySearch" type="search" placeholder="Pesquisar válvula, curva, filtro…">
<div id="categories"><button class="cat active" data-cat="todos">Todos</button><button class="cat" data-cat="curvas">Curvas</button><button class="cat" data-cat="valvulas">Válvulas</button><button class="cat" data-cat="transicoes">Transições</button><button class="cat" data-cat="outros">Outros</button></div><div id="componentList"></div>
<div class="libraryNote" id="libraryNote">Seleccione um acessório e clique sobre uma tubulação para o encaixar. O K pode ser alterado no painel.</div>
</div>
<div id="pipePane" style="display:none">
<div class="pipePaneHead"><span>Elementos desenhados</span><small>Seleccione um troço para editar</small></div>
<div id="pipeList"><div class="leftEmpty">Ainda não existem tubagens. Use “Traçar tubulação” no topo.</div></div>
</div>
</aside>
<main id="mapArea"><div id="map"></div><div class="mapOverlay"><input id="mapSearch" class="mapSearch" type="search" placeholder="Pesquisar local…"><button id="searchBtn" class="btn">Pesquisar</button><label style="height:30px;background:white;border:1px solid var(--line);border-radius:5px;padding:0 6px;display:flex;align-items:center;gap:4px;font-size:9px">Horas/dia <input id="operatingHours" type="number" min="0.1" max="24" step="0.5" value="24" style="width:43px"></label><label style="height:30px;background:white;border:1px solid var(--line);border-radius:5px;padding:0 6px;display:flex;align-items:center;gap:4px;font-size:9px">Snap (m) <input id="snapTolerance" type="number" min="0.2" max="20" step="0.2" value="5" style="width:42px"></label></div><div class="mapHint"><strong>Desenho:</strong> clique para marcar os vértices e escolha “Concluir troço”. No painel de propriedades pode definir o diâmetro interno manualmente ou deixar o motor calcular por troço.</div><div id="fallback" class="fallback"><div class="fallbackCard"><h3>Mapa indisponível</h3><p id="fallbackDetail">Não foi possível carregar a biblioteca cartográfica.</p><button id="retryBtn" class="btn primary">Tentar novamente</button></div></div></main>
<aside class="panel right"><div class="panelHead">Propriedades <small id="selectionType">Sem selecção</small></div><div id="inspector"><div class="empty">Seleccione uma tubulação ou um acessório.</div></div></aside>
</div></div>
<div id="profileModal" role="dialog" aria-modal="true"><section id="profileCard"><header id="profileHeader"><strong id="profileTitle">Perfil longitudinal</strong><div class="spacer"></div><div id="profileControls"><label>Profundidade padrão (m) <input id="profileDepth" type="number" min="0" max="100" step="0.1" value="1.2"></label><label>Amostragem (m) <input id="profileSpacing" type="number" min="10" max="500" step="10" value="40"></label><label>HGL inicial (m) <input id="initialHgl" type="number" step="0.01" placeholder="Obrigatória para HGL/EGL"></label><button id="refreshProfileBtn" class="btn">Actualizar</button></div><button id="closeProfileBtn" class="btn">Fechar</button></header><div id="profileSummary">O perfil será recolhido quando solicitado.</div><svg id="profileChart" viewBox="0 0 1200 610" preserveAspectRatio="none"></svg><div id="profileFoot">MDE não substitui levantamento topográfico. Confirme cotas e recobrimentos antes de utilizar em projecto executivo.</div></section></div>
<div id="schematicModal" role="dialog" aria-modal="true"><section id="schematicCard"><header id="schematicHeader"><strong>Esquema hidráulico da rede</strong><div class="spacer"></div><button id="closeSchematicBtn" class="btn">Fechar</button></header><div id="schematicSummary" style="padding:8px 12px;border-bottom:1px solid #edf1f5;font-size:10px;color:#60758a"></div><svg id="schematicSvg" viewBox="0 0 1200 580" preserveAspectRatio="xMidYMid meet"></svg></section></div>
<div id="resultsModal" role="dialog" aria-modal="true" aria-labelledby="resultsTitle">
<section id="resultsCard">
<header id="resultsHeader"><div><strong id="resultsTitle">Resultados do sistema hidráulico</strong><small id="resultsSubtitle">Resultados calculados a partir das tubagens desenhadas</small></div><div class="spacer"></div><button id="closeResultsBtn" class="btn">Fechar</button></header>
<div id="resultMetrics"><div class="resultMetric"><small>Caudal de cálculo</small><strong id="metricFlow">—</strong></div><div class="resultMetric"><small>Altura geométrica</small><strong id="metricGeo">—</strong></div><div class="resultMetric"><small>Perdas totais</small><strong id="metricLoss">—</strong></div><div class="resultMetric"><small>Altura manométrica</small><strong id="metricHead">—</strong></div><div class="resultMetric"><small>Comprimento</small><strong id="metricLength">—</strong></div></div>
<div id="resultCharts"><section class="resultChartCard"><div class="resultChartHead"><strong>Curva do sistema</strong><small>Altura requerida vs. caudal</small></div><svg id="systemCurveChart" viewBox="0 0 760 340" role="img" aria-label="Curva do sistema hidráulico"></svg><div class="chartFoot">Curva calculada com os diâmetros fixados no caudal de projecto. Não é uma curva da bomba.</div></section><section class="resultChartCard"><div class="resultChartHead"><strong>Perdas por troço</strong><small>Distribuídas e localizadas</small></div><svg id="lossChart" viewBox="0 0 760 340" role="img" aria-label="Perdas hidráulicas por troço"></svg><div class="chartFoot">As perdas são calculadas individualmente por troço, com o método seleccionado.</div></section></div>
<div class="resultTableWrap"><div class="resultTableHead"><strong>Resultados por troço</strong><span id="resultMethod">Método: —</span></div><div class="resultTableScroll"><table id="resultTable"><thead><tr><th>Troço</th><th>L (m)</th><th>Ø int. (mm)</th><th>v (m/s)</th><th>h distribuída (m)</th><th>h localizada (m)</th><th>h total (m)</th></tr></thead><tbody><tr><td colspan="7">Aguardando cálculo hidráulico.</td></tr></tbody></table></div></div>
<div id="resultWarnings">Os resultados aparecerão depois de introduzir caudal e desenhar uma linha de tubagens válida.</div>
<div class="resultDisclaimer">O editor resolve actualmente uma única linha em série. Redes ramificadas ou malhadas exigem um solver de distribuição de caudais. A curva da bomba só deve ser apresentada com dados reais de fabricante.</div>
</section></div>
<script>
(() => {
'use strict';
const ACCESSORIES = [
 {type:'ampliacao-gradual',name:'Ampliação gradual',category:'transicoes',k:.30,icon:'⇧'},
 {type:'comporta-aberta',name:'Comporta aberta',category:'valvulas',k:1,icon:'⊣'},
 {type:'controlador-de-vazao',name:'Controlador de vazão',category:'valvulas',k:2.5,icon:'◉'},
 {type:'cotovelo-ou-joelho-45',name:'Cotovelo / joelho 45°',category:'curvas',k:.4,icon:'↗'},
 {type:'cotovelo-ou-joelho-90',name:'Cotovelo / joelho 90°',category:'curvas',k:.9,icon:'↱'},
 {type:'crivo',name:'Crivo',category:'outros',k:.75,icon:'▦'},
 {type:'curva-22-5',name:'Curva 22,5°',category:'curvas',k:.1,icon:'⌁'},
 {type:'curva-45',name:'Curva 45°',category:'curvas',k:.2,icon:'↗'},
 {type:'curva-90',name:'Curva 90°',category:'curvas',k:.4,icon:'↱'},
 {type:'entrada-de-borda',name:'Entrada de borda',category:'outros',k:1,icon:'⇥'},
 {type:'entrada-normal',name:'Entrada normal',category:'outros',k:.5,icon:'⇢'},
 {type:'juncao',name:'Junção',category:'outros',k:.4,icon:'Y'},
 {type:'medidor-venturi',name:'Medidor Venturi',category:'outros',k:2.5,icon:'◈'},
 {type:'pequena-derivacao',name:'Pequena derivação',category:'outros',k:.02,icon:'┬'},
 {type:'reducao-gradual',name:'Redução gradual',category:'transicoes',k:.15,icon:'⇩'},
 {type:'saida-livre',name:'Saída de canalização',category:'outros',k:1,icon:'⇥'},
 {type:'te-passagem-directa',name:'Tê — passagem directa',category:'outros',k:.6,icon:'┬'},
 {type:'te-saida-bilateral',name:'Tê — saída bilateral',category:'outros',k:1.8,icon:'┼'},
 {type:'te-saida-de-lado',name:'Tê — saída lateral',category:'outros',k:1.3,icon:'┤'},
 {type:'valvula-borboleta',name:'Válvula borboleta',category:'valvulas',k:.3,icon:'◁'},
 {type:'valvula-angulo-aberta',name:'Válvula de ângulo aberta',category:'valvulas',k:5,icon:'⌞'},
 {type:'valvula-gaveta-aberta',name:'Válvula de gaveta aberta',category:'valvulas',k:.2,icon:'⊗'},
 {type:'valvula-de-pe',name:'Válvula de pé',category:'valvulas',k:1.75,icon:'⊣'},
 {type:'valvula-de-retencao',name:'Válvula de retenção',category:'valvulas',k:2.5,icon:'▷'},
 {type:'valvula-globo-aberta',name:'Válvula globo aberta',category:'valvulas',k:10,icon:'◉'}
];
const state={map:null,bridge:{},pipes:[],components:[],selectedPipeId:null,selectedComponentId:null,mode:'select',drawing:[],drawingLayer:null,pendingAccessory:null,vertexLayers:[],snapHalo:null,activeCategory:'todos',profileData:null,hydraulicProfile:null,elevationCache:new Map(),profileRequest:0,modelSendQueued:false};
const $=id=>document.getElementById(id);
const status=s=>{$('status').textContent=String(s||'');};
const num=(v,d=0)=>Number.isFinite(Number(v))?Number(v):d;
const uid=p=>`${p}_${Date.now().toString(36)}_${Math.random().toString(36).slice(2,7)}`;
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pipeById=id=>state.pipes.find(p=>p.id===id);
const componentById=id=>state.components.find(c=>c.id===id);
function mercatorXY(ll){const R=6378137,lat=Math.max(-85.05112878,Math.min(85.05112878,ll.lat))*Math.PI/180;return{x:R*ll.lng*Math.PI/180*60,y:R*Math.log(Math.tan(Math.PI/4+lat/2))*60};}
function routeLength(points){let total=0;for(let i=1;i<points.length;i++)total+=points[i-1].distanceTo(points[i]);return total;}
function snapTolerance(){return Math.max(.2,Math.min(20,num($('snapTolerance').value,5)));}
function selectedPipe(){return pipeById(state.selectedPipeId);}
function setMode(mode){state.mode=mode;if(state.map){if(mode==='draw')state.map.dragging.disable();else state.map.dragging.enable();}updateToolbar();}
function updateToolbar(){const drawing=state.mode==='draw';$('drawPipeBtn').disabled=!state.map;$('drawPipeBtn').classList.toggle('active',drawing);$('finishPipeBtn').disabled=!drawing||state.drawing.length<2;$('cancelBtn').disabled=!state.map||state.mode==='select';$('profileBtn').disabled=!state.map||!selectedPipe()||!!state.selectedComponentId;$('schematicBtn').disabled=!state.pipes.length;$('resultsBtn').disabled=!state.pipes.length;$('deleteBtn').disabled=!state.selectedPipeId&&!state.selectedComponentId;}
function materialOptions(value){return ['PVC','PEAD','PRFV','Aço carbono','Ferro fundido','Betão','Cobre'].map(x=>`<option ${x===value?'selected':''}>${x}</option>`).join('');}
function renderLibrary(){const q=$('librarySearch').value.trim().toLocaleLowerCase('pt');const items=ACCESSORIES.filter(a=>(state.activeCategory==='todos'||a.category===state.activeCategory)&&(!q||a.name.toLocaleLowerCase('pt').includes(q)));$('componentList').innerHTML=items.map(a=>`<button class="componentCard ${state.pendingAccessory?.type===a.type?'selected':''}" data-add="${a.type}" type="button"><b>${esc(a.icon)} ${esc(a.name)}</b><small>K inicial ${a.k.toFixed(2)}</small></button>`).join('');$('componentList').querySelectorAll('[data-add]').forEach(b=>b.addEventListener('click',()=>{state.pendingAccessory=ACCESSORIES.find(a=>a.type===b.dataset.add);setMode('placeAccessory');renderLibrary();status(`Acessório ${state.pendingAccessory.name}: clique sobre uma tubulação.`);}));}
$('librarySearch').addEventListener('input',renderLibrary);
$('categories').querySelectorAll('[data-cat]').forEach(b=>b.addEventListener('click',()=>{state.activeCategory=b.dataset.cat;$('categories').querySelectorAll('.cat').forEach(x=>x.classList.toggle('active',x===b));renderLibrary();}));
function updatePipeStyle(p){if(p.layer)p.layer.setStyle({color:p.id===state.selectedPipeId?'#d36b18':'#1769aa',weight:p.id===state.selectedPipeId?7:5,opacity:.98});}
function clearVertices(){state.vertexLayers.forEach(x=>state.map?.removeLayer(x));state.vertexLayers=[];}
function showVertices(p){clearVertices();if(!p||!state.map)return;p.latlngs.forEach((ll,i)=>{const marker=L.marker(ll,{draggable:true,keyboard:false,icon:L.divIcon({className:'',html:'<div class="vertexHandle"></div>',iconSize:[13,13],iconAnchor:[6.5,6.5]})}).addTo(state.map);marker.on('drag',e=>{p.latlngs[i]=e.target.getLatLng();p.lengthM=routeLength(p.latlngs);p.profileSamples=null;p.layer.setLatLngs(p.latlngs);});marker.on('dragend',()=>{p.lengthM=routeLength(p.latlngs);refreshAccessoryPositions(p);renderInspector();publishModel();});state.vertexLayers.push(marker);});}
function selectPipe(id){state.selectedPipeId=id;state.selectedComponentId=null;state.pipes.forEach(updatePipeStyle);clearVertices();const p=selectedPipe();if(p)showVertices(p);renderInspector();updateToolbar();publishModel();if(p)status(`${p.name} seleccionado · ${p.lengthM.toFixed(1)} m`);}
function selectComponent(id){state.selectedComponentId=id;state.selectedPipeId=null;state.pipes.forEach(updatePipeStyle);clearVertices();renderInspector();updateToolbar();}
function clearSelection(){state.selectedPipeId=null;state.selectedComponentId=null;state.pipes.forEach(updatePipeStyle);clearVertices();renderInspector();updateToolbar();}
function snapEndpoint(ll){let best=null;for(const p of state.pipes)for(const end of [p.latlngs[0],p.latlngs[p.latlngs.length-1]]){const d=ll.distanceTo(end);if(d<=snapTolerance()&&(!best||d<best.distance))best={ll:end,d};}return best;}
function addDrawingPoint(ll){const snap=snapEndpoint(ll);const point=snap?L.latLng(snap.ll.lat,snap.ll.lng):ll;const last=state.drawing[state.drawing.length-1];if(last&&last.distanceTo(point)<.5){status('Vértice demasiado próximo do anterior.');return;}state.drawing.push(point);if(state.drawingLayer)state.drawingLayer.setLatLngs(state.drawing);else state.drawingLayer=L.polyline(state.drawing,{color:'#159b83',weight:4,dashArray:'7 6'}).addTo(state.map);updateToolbar();status(`${state.drawing.length} vértice(s) definido(s).`);}
function createPipe(points){if(!Array.isArray(points)||points.length<2){status('Uma tubagem necessita de pelo menos dois vértices.');return;}const id=uid('pipe');const p={id,name:`Troço ${state.pipes.length+1}`,role:'adutora',material:'PVC',lengthM:routeLength(points),latlngs:points.map(x=>L.latLng(x.lat,x.lng)),diameterMode:'automatic',diameterInternalMm:100,depthM:1.2,notes:'',calculated:null,profileSamples:null,layer:null,chainStartM:0,profileReverse:false};p.layer=L.polyline(p.latlngs,{color:'#1769aa',weight:6,lineCap:'round',lineJoin:'round'}).addTo(state.map);p.layer.on('click',e=>{L.DomEvent.stop(e);if(state.mode==='draw'){addDrawingPoint(e.latlng);return;}if(state.mode==='placeAccessory'){placeAccessory(e.latlng,p.id);return;}selectPipe(p.id);});p.layer.bindTooltip(()=>`${esc(p.name)} · ${p.lengthM.toFixed(1)} m`,{sticky:true});state.pipes.push(p);selectPipe(id);publishModel();}
$('drawPipeBtn').addEventListener('click',()=>{state.drawing=[];if(state.drawingLayer)state.map.removeLayer(state.drawingLayer);state.drawingLayer=null;clearSelection();setMode('draw');status('Clique no mapa para inserir vértices; termine em “Concluir troço”.');});
$('finishPipeBtn').addEventListener('click',()=>{if(state.drawing.length<2)return;const pts=[...state.drawing];state.drawing=[];if(state.drawingLayer)state.map.removeLayer(state.drawingLayer);state.drawingLayer=null;setMode('select');createPipe(pts);});
$('cancelBtn').addEventListener('click',()=>{state.drawing=[];if(state.drawingLayer)state.map.removeLayer(state.drawingLayer);state.drawingLayer=null;state.pendingAccessory=null;clearSnapHalo();setMode('select');renderLibrary();status('Edição cancelada.');});
window.addEventListener('keydown',e=>{if(e.key==='Escape'&&state.mode!=='select')$('cancelBtn').click();if((e.key==='Backspace'||e.key==='Delete')&&state.mode==='draw'&&state.drawing.length){e.preventDefault();state.drawing.pop();if(state.drawingLayer)state.drawingLayer.setLatLngs(state.drawing);updateToolbar();}});
function closestPointOnPipe(ll,p){const q=state.map.latLngToLayerPoint(ll);let best=null,chain=0;const geom=routeLength(p.latlngs),scale=geom>0?p.lengthM/geom:1;for(let i=1;i<p.latlngs.length;i++){const aLL=p.latlngs[i-1],bLL=p.latlngs[i],a=state.map.latLngToLayerPoint(aLL),b=state.map.latLngToLayerPoint(bLL),dx=b.x-a.x,dy=b.y-a.y,len2=dx*dx+dy*dy;if(len2<1e-9)continue;const t=Math.max(0,Math.min(1,((q.x-a.x)*dx+(q.y-a.y)*dy)/len2)),pt=L.point(a.x+t*dx,a.y+t*dy),snapped=state.map.layerPointToLatLng(pt),dist=ll.distanceTo(snapped),seg=aLL.distanceTo(bLL);const candidate={ll:snapped,distM:dist,posM:(chain+t*seg)*scale};if(!best||candidate.distM<best.distM)best=candidate;chain+=seg;}return best;}
function addAccessory(ll,pipeId){const p=pipeById(pipeId);if(!p||!state.pendingAccessory)return;const hit=closestPointOnPipe(ll,p);if(!hit||hit.distM>snapTolerance()){status(`Aproxime o clique à tubulação (máximo ${snapTolerance().toFixed(1)} m).`);return;}const meta=state.pendingAccessory,c={id:uid('acc'),type:meta.type,name:meta.name,k:meta.k,dn:100,rotation:0,status:'normalmente aberto',pipeId:p.id,positionM:hit.posM,latlng:hit.ll,marker:null};c.marker=L.marker(c.latlng,{draggable:true,icon:accessoryIcon(c),zIndexOffset:700}).addTo(state.map);c.marker.on('click',e=>{if(e.originalEvent)L.DomEvent.stop(e.originalEvent);selectComponent(c.id);});c.marker.on('dragend',()=>{const ll2=c.marker.getLatLng(),candidate=state.pipes.map(pp=>({p:pp,hit:closestPointOnPipe(ll2,pp)})).filter(x=>x.hit).sort((a,b)=>a.hit.distM-b.hit.distM)[0];if(!candidate||candidate.hit.distM>snapTolerance()){c.marker.setLatLng(c.latlng);status('Movimento rejeitado: acessório fora da tolerância de encaixe.');return;}c.pipeId=candidate.p.id;c.positionM=candidate.hit.posM;c.latlng=candidate.hit.ll;c.marker.setLatLng(c.latlng);c.marker.setIcon(accessoryIcon(c));publishModel();renderInspector();});c.marker.bindTooltip(`${c.name} · ${p.name} · ${hit.posM.toFixed(1)} m`);state.components.push(c);state.pendingAccessory=null;setMode('select');renderLibrary();selectComponent(c.id);publishModel();status(`${c.name} colocado em ${p.name}.`);}
function accessoryIcon(c){const m=ACCESSORIES.find(a=>a.type===c.type);return L.divIcon({className:'',html:`<div class="accMarker">${esc(m?.icon||'•')}</div>`,iconSize:[24,24],iconAnchor:[12,12]});}
function placeAccessory(ll,pipeId){if(pipeId){addAccessory(ll,pipeId);return;}let best=null;for(const p of state.pipes){const hit=closestPointOnPipe(ll,p);if(hit&&(!best||hit.distM<best.hit.distM))best={p,hit};}if(best&&best.hit.distM<=snapTolerance())addAccessory(ll,best.p.id);else status('Não existe tubulação suficientemente próxima.');}
function pointAtChainage(p,s){const geom=routeLength(p.latlngs),scale=geom>0?geom/Math.max(.001,p.lengthM):1;let remain=Math.max(0,Math.min(p.lengthM,s))*scale;for(let i=1;i<p.latlngs.length;i++){const a=p.latlngs[i-1],b=p.latlngs[i],d=a.distanceTo(b);if(remain<=d||i===p.latlngs.length-1){const t=d>0?Math.min(1,remain/d):0;return L.latLng(a.lat+(b.lat-a.lat)*t,a.lng+(b.lng-a.lng)*t);}remain-=d;}return p.latlngs[p.latlngs.length-1];}
function refreshAccessoryPositions(p){state.components.filter(c=>c.pipeId===p.id).forEach(c=>{const ll=pointAtChainage(p,c.positionM);if(ll){c.latlng=ll;c.marker.setLatLng(ll);}});}
function deleteSelected(){if(state.selectedComponentId){const c=componentById(state.selectedComponentId);if(c?.marker)state.map.removeLayer(c.marker);state.components=state.components.filter(x=>x.id!==state.selectedComponentId);state.selectedComponentId=null;}else if(state.selectedPipeId){const id=state.selectedPipeId,p=pipeById(id);if(p?.layer)state.map.removeLayer(p.layer);state.components.filter(c=>c.pipeId===id).forEach(c=>state.map.removeLayer(c.marker));state.pipes=state.pipes.filter(x=>x.id!==id);state.components=state.components.filter(c=>c.pipeId!==id);state.selectedPipeId=null;}clearVertices();renderInspector();updateToolbar();publishModel();status('Elemento eliminado.');}
$('deleteBtn').addEventListener('click',deleteSelected);
function field(label,id,value,type='text',attrs=''){return `<div class="field"><label for="${id}">${label}</label><input id="${id}" type="${type}" value="${esc(value)}" ${attrs}></div>`;}
function renderInspector(){const panel=$('inspector');if(state.selectedComponentId){const c=componentById(state.selectedComponentId);if(!c){state.selectedComponentId=null;return renderInspector();}$('selectionType').textContent='Acessório';const p=pipeById(c.pipeId);panel.innerHTML=`<span class="pill">${esc(c.name)}</span><div style="height:9px"></div>${field('Coeficiente de perda K','accK',c.k,'number','min="0" step="0.01"')}${field('DN do acessório (mm)','accDn',c.dn,'number','min="1" step="1"')}<div class="field"><label>Estado</label><select id="accStatus"><option ${c.status==='normalmente aberto'?'selected':''}>normalmente aberto</option><option ${c.status==='aberto'?'selected':''}>aberto</option><option ${c.status==='fechado'?'selected':''}>fechado</option><option ${c.status==='parcialmente aberto'?'selected':''}>parcialmente aberto</option></select></div>${field('Posição no troço (m)','accPosition',c.positionM,'number','min="0" step="0.1"')}<div class="help">Associado a ${esc(p?.name||'troço removido')}.</div><div class="actions"><button id="deleteAccessory" class="btn danger">Eliminar acessório</button></div>`;$('accK').onchange=e=>{c.k=Math.max(0,num(e.target.value,c.k));publishModel();};$('accDn').onchange=e=>{c.dn=Math.max(1,num(e.target.value,c.dn));publishModel();};$('accStatus').onchange=e=>{c.status=e.target.value;publishModel();};$('accPosition').onchange=e=>{if(!p)return;const s=Math.max(0,Math.min(p.lengthM,num(e.target.value,c.positionM))),ll=pointAtChainage(p,s);c.positionM=s;c.latlng=ll;c.marker.setLatLng(ll);publishModel();};$('deleteAccessory').onclick=deleteSelected;return;}
 const p=selectedPipe();if(!p){$('selectionType').textContent='Sem selecção';panel.innerHTML='<div class="empty">Seleccione uma tubulação para editar propriedades e ver os resultados do dimensionamento.</div>';return;}$('selectionType').textContent='Tubulação';const calculated=p.calculated;panel.innerHTML=`<span class="pill">${esc(p.name)}</span><div style="height:9px"></div>${field('Identificação','pipeName',p.name)}<div class="field"><label for="pipeRole">Função hidráulica</label><select id="pipeRole"><option value="sucção" ${p.role==='sucção'?'selected':''}>Sucção</option><option value="recalque" ${p.role==='recalque'?'selected':''}>Recalque</option><option value="adutora" ${p.role==='adutora'?'selected':''}>Adutora</option><option value="derivação" ${p.role==='derivação'?'selected':''}>Derivação</option></select></div>${field('Comprimento de projecto (m)','pipeLength',p.lengthM,'number','min="0.01" step="0.01"')}<label class="checkrow"><input id="autoDiameter" type="checkbox" ${p.diameterMode==='automatic'?'checked':''}> Dimensionar diâmetro automaticamente</label>${p.diameterMode==='manual'?field('Diâmetro interno real (mm)','pipeDiameter',p.diameterInternalMm,'number','min="1" step="0.1"'):'<div class="help">O motor calcula o diâmetro teórico e selecciona um diâmetro interno de referência. Confirme o catálogo do fabricante.</div>'}<div class="field"><label for="pipeMaterial">Material</label><select id="pipeMaterial">${materialOptions(p.material)}</select></div>${field('Profundidade até ao eixo (m)','pipeDepth',p.depthM,'number','min="0" step="0.05"')}<div class="field"><label for="pipeNotes">Observações</label><textarea id="pipeNotes">${esc(p.notes)}</textarea></div>${calculated?`<div class="resultBox"><strong>Resultado do motor hidráulico</strong><br>Diâmetro teórico: ${calculated.diametro_teorico_mm!=null&&Number.isFinite(Number(calculated.diametro_teorico_mm))?Number(calculated.diametro_teorico_mm).toFixed(1):'—'} mm<br>Diâmetro interno seleccionado: <strong>${num(calculated.diametro_interno_mm).toFixed(1)} mm</strong><br>Velocidade: <strong>${num(calculated.velocidade_ms).toFixed(2)} m/s</strong><br>Perda distribuída: ${num(calculated.perda_distribuida_m).toFixed(3)} m<br>Perda localizada: ${num(calculated.perda_localizada_m).toFixed(3)} m</div>`:'<div class="resultBox">Aguardando cálculo hidráulico da aplicação…</div>'}<div class="help">Comprimento cartográfico: ${routeLength(p.latlngs).toFixed(2)} m. O comprimento de projecto é editável e é utilizado no cálculo das perdas.</div><div class="actions"><button id="zoomPipe" class="btn">Enquadrar</button><button id="deletePipe" class="btn danger">Eliminar</button></div>`;
 $('pipeName').onchange=e=>{p.name=e.target.value.trim()||p.name;publishModel();};$('pipeRole').onchange=e=>{p.role=e.target.value;publishModel();};$('pipeLength').onchange=e=>{p.lengthM=Math.max(.01,num(e.target.value,p.lengthM));p.profileSamples=null;refreshAccessoryPositions(p);renderInspector();publishModel();};$('autoDiameter').onchange=e=>{p.diameterMode=e.target.checked?'automatic':'manual';renderInspector();publishModel();};if($('pipeDiameter'))$('pipeDiameter').onchange=e=>{p.diameterInternalMm=Math.max(1,num(e.target.value,p.diameterInternalMm));publishModel();};$('pipeMaterial').onchange=e=>{p.material=e.target.value;publishModel();};$('pipeDepth').onchange=e=>{p.depthM=Math.max(0,num(e.target.value,p.depthM));publishModel();if(state.profileData)renderProfile();};$('pipeNotes').onchange=e=>{p.notes=e.target.value;publishModel();};$('zoomPipe').onclick=()=>state.map.fitBounds(p.layer.getBounds().pad(.2));$('deletePipe').onclick=deleteSelected;}
function orderedPipesForProfile(){if(!state.pipes.length)return[];const nodes=[],edges=state.pipes.map(p=>{const a=mercatorXY(p.latlngs[0]),b=mercatorXY(p.latlngs[p.latlngs.length-1]);const node=pt=>{let i=nodes.findIndex(n=>Math.hypot(n.x-pt.x,n.y-pt.y)<=12);if(i<0){nodes.push(pt);i=nodes.length-1;}return i;};return{pipe:p,a:node(a),b:node(b)};});const adj=new Map();edges.forEach((e,i)=>{[[e.a,e.b],[e.b,e.a]].forEach(([a,b])=>{if(!adj.has(a))adj.set(a,[]);adj.get(a).push({edge:i,other:b});});});if([...adj.values()].some(a=>a.length>2))return[];const ends=[...adj.entries()].filter(([,a])=>a.length===1).map(([id])=>id);if(ends.length!==2)return edges.length===1?[{pipe:edges[0].pipe,reverse:false}]:[];const out=[],used=new Set();let cur=ends[0];while(true){const next=(adj.get(cur)||[]).find(x=>!used.has(x.edge));if(!next)break;used.add(next.edge);const e=edges[next.edge];out.push({pipe:e.pipe,reverse:e.a!==cur});cur=next.other;}return used.size===edges.length?out:[];}
function publishModel(){const pipes=state.pipes.map(p=>{const a=mercatorXY(p.latlngs[0]),b=mercatorXY(p.latlngs[p.latlngs.length-1]);const auto=p.diameterMode==='automatic';return{id:p.id,nome:p.name,funcao:p.role,x1:a.x,y1:a.y,x2:b.x,y2:b.y,comprimento_m:num(p.lengthM),lengthM:num(p.lengthM),material:p.material,dimensionamento_automatico:auto,diametro_interno_mm:auto?null:num(p.diameterInternalMm),diametro_dn:auto?null:num(p.diameterInternalMm),dn:auto?null:num(p.diameterInternalMm),diametro_origem:auto?'automatico':'manual',profundidade_eixo_m:num(p.depthM,1.2),geometry:p.latlngs.map(ll=>({lat:ll.lat,lng:ll.lng}))};});const components=state.components.map(c=>({id:c.id,tipo:c.type,type:c.type,nome:c.name,nome_componente:c.name,dn:num(c.dn),diametro_dn:num(c.dn),posicao_m:num(c.positionM),position_m:num(c.positionM),orientacao:num(c.rotation),estado:c.status,coeficiente_k:num(c.k),k:num(c.k),troco_id:c.pipeId,pipe_id:c.pipeId,latitude:c.latlng?.lat,longitude:c.latlng?.lng}));const hglText=$('initialHgl').value.trim();const hgl=hglText!==''&&Number.isFinite(Number(hglText))?Number(hglText):null;const geo=buildGeoProfile();const model={versao_esquema:4,unidades:{comprimento:'m',diametro:'mm',caudal:'m3/s',cota:'m'},pipes,components,perfil_geografico:geo,comprimento_perfil_geografico_m:geo.length?geo[geo.length-1].progressiva_m:0,profundidade_eixo_m:num($('profileDepth').value,1.2),cota_piezometrica_inicial_m:hgl,tempo_funcionamento_h_dia:Math.max(.1,Math.min(24,num($('operatingHours').value,24)))};const bridge=state.bridge.acessorios;if(bridge&&typeof bridge.modelo_hidraulico==='function'){try{bridge.modelo_hidraulico(model);state.modelSendQueued=false;}catch(err){state.modelSendQueued=true;console.warn(err);}}else state.modelSendQueued=true;if(window.invalidarResultadosAquaPump)window.invalidarResultadosAquaPump();if(window.renderizarSidebarAquaPump)window.renderizarSidebarAquaPump(state.pipes,state.components);return model;}
function buildGeoProfile(){const ordered=orderedPipesForProfile();if(!ordered.length||ordered.some(x=>!Array.isArray(x.pipe.profileSamples)||x.pipe.profileSamples.length<2))return[];const out=[];let cumulative=0;ordered.forEach(({pipe,reverse})=>{pipe.chainStartM=cumulative;pipe.profileReverse=reverse;const samples=reverse?[...pipe.profileSamples].reverse():pipe.profileSamples; samples.forEach((s,i)=>{const local=reverse?pipe.lengthM-s.distance:s.distance;if(out.length&&i===0)return;out.push({progressiva_m:cumulative+local,latitude:s.lat,longitude:s.lng,terreno_m:s.elevation});});cumulative+=pipe.lengthM;});return out.length>=2?out:[];}
function interpolateGeo(a,b,t){const rad=Math.PI/180,deg=180/Math.PI,la=a.lat*rad,lb=b.lat*rad,oa=a.lng*rad,ob=b.lng*rad;const u=[Math.cos(la)*Math.cos(oa),Math.cos(la)*Math.sin(oa),Math.sin(la)],v=[Math.cos(lb)*Math.cos(ob),Math.cos(lb)*Math.sin(ob),Math.sin(lb)];const dot=Math.max(-1,Math.min(1,u[0]*v[0]+u[1]*v[1]+u[2]*v[2])),omega=Math.acos(dot);if(omega<1e-10)return{lat:a.lat+(b.lat-a.lat)*t,lng:a.lng+(b.lng-a.lng)*t};const so=Math.sin(omega),x=Math.sin((1-t)*omega)/so*u[0]+Math.sin(t*omega)/so*v[0],y=Math.sin((1-t)*omega)/so*u[1]+Math.sin(t*omega)/so*v[1],z=Math.sin((1-t)*omega)/so*u[2]+Math.sin(t*omega)/so*v[2];return{lat:Math.atan2(z,Math.hypot(x,y))*deg,lng:Math.atan2(y,x)*deg};}
function sampleRoute(points,spacing,max=180){if(points.length<2)throw new Error('O troço precisa de pelo menos dois vértices.');const cumulative=[0];for(let i=1;i<points.length;i++)cumulative.push(cumulative[i-1]+points[i-1].distanceTo(points[i]));const total=cumulative.at(-1);if(!Number.isFinite(total)||total<=0)throw new Error('Comprimento geográfico nulo.');const count=Math.max(2,Math.min(max,Math.ceil(total/Math.max(10,spacing))+1)),samples=[];let seg=0;for(let i=0;i<count;i++){const d=total*i/(count-1);while(seg<cumulative.length-2&&cumulative[seg+1]<d)seg++;const len=cumulative[seg+1]-cumulative[seg],t=len>0?(d-cumulative[seg])/len:0;samples.push({...interpolateGeo(points[seg],points[seg+1],t),distance:d});}return{samples,total};}
async function fetchElevations(points){const output=new Array(points.length),missing=[];points.forEach((p,i)=>{const key=`${p.lat.toFixed(5)},${p.lng.toFixed(5)}`;if(state.elevationCache.has(key))output[i]=state.elevationCache.get(key);else missing.push({i,p,key});});for(let start=0;start<missing.length;start+=20){const batch=missing.slice(start,start+20),locations=batch.map(x=>`${x.p.lat.toFixed(6)},${x.p.lng.toFixed(6)}`).join('|');const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),18000);let response;try{response=await fetch(`https://api.open-elevation.com/api/v1/lookup?locations=${encodeURIComponent(locations)}`,{signal:ctl.signal});}catch(e){if(e.name==='AbortError')throw new Error('O serviço de elevação excedeu 18 segundos.');throw e;}finally{clearTimeout(timer);}if(!response.ok)throw new Error(`Serviço de elevação HTTP ${response.status}.`);const json=await response.json();if(!Array.isArray(json.results)||json.results.length!==batch.length)throw new Error('O serviço devolveu cotas incompletas.');json.results.forEach((r,i)=>{const z=Number(r.elevation),ref=batch[i];if(!Number.isFinite(z))throw new Error('Cota inválida no serviço MDE.');state.elevationCache.set(ref.key,z);output[ref.i]=z;});}return output;}
async function openProfile(){const selected=selectedPipe();if(!selected)return;$('profileDepth').value=String(selected.depthM);const ordered=orderedPipesForProfile();const chain=ordered.length===state.pipes.length?ordered:[{pipe:selected,reverse:false}];$('profileModal').style.display='flex';$('profileTitle').textContent=chain.length>1?'Perfil longitudinal da linha principal':`Perfil longitudinal · ${selected.name}`;$('profileSummary').textContent='A recolher cotas do terreno…';$('profileChart').innerHTML='';const request=++state.profileRequest,spacing=Math.max(10,Math.min(500,num($('profileSpacing').value,40)));try{let cumulative=0,all=[];for(const item of chain){const p=item.pipe,route=sampleRoute(p.latlngs,spacing),elev=await fetchElevations(route.samples);if(request!==state.profileRequest)return;const scale=p.lengthM/route.total;p.profileSamples=route.samples.map((s,i)=>({...s,distance:s.distance*scale,elevation:elev[i]}));p.chainStartM=cumulative;p.profileReverse=item.reverse;const orderedSamples=item.reverse?[...p.profileSamples].reverse():p.profileSamples;orderedSamples.forEach((s,i)=>{const local=item.reverse?p.lengthM-s.distance:s.distance;if(all.length&&i===0)return;all.push({...s,distance:cumulative+local,depthM:p.depthM,pipeId:p.id});});cumulative+=p.lengthM;}if(all.length<2)throw new Error('Não foram obtidas cotas suficientes.');state.profileData={total:cumulative,samples:all};publishModel();const first=all[0],last=all.at(-1);if(state.bridge.altura?.altura_)state.bridge.altura.altura_(Math.abs(last.elevation-first.elevation));if(state.bridge.comprimento?.comprimento_)state.bridge.comprimento.comprimento_(cumulative);renderProfile();status(`Perfil actualizado · ${cumulative.toFixed(1)} m`);}catch(e){if(request!==state.profileRequest)return;state.profileData=null;$('profileSummary').textContent=`Não foi possível obter o perfil: ${e.message}`;$('profileChart').innerHTML='';status('Falha ao obter cotas do terreno.');}}
function renderProfile(){const d=state.profileData;if(!d)return;const data=d.samples.filter(p=>Number.isFinite(p.distance)&&Number.isFinite(p.elevation));if(data.length<2)return;const W=1200,H=610,pad={l:82,r:38,t:60,b:66},total=Math.max(.01,d.total);const terrain=data.map(p=>p.elevation),axis=data.map(p=>p.elevation-(Number.isFinite(p.depthM)?p.depthM:1.2)),hp=(state.hydraulicProfile?.pontos||[]).filter(p=>Number.isFinite(Number(p.progressiva_m))&&Number.isFinite(Number(p.hgl_m))&&Number.isFinite(Number(p.egl_m)));let levels=[...terrain,...axis,...hp.flatMap(p=>[Number(p.hgl_m),Number(p.egl_m)])],lo=Math.min(...levels),hi=Math.max(...levels);if(hi-lo<1){const m=(hi+lo)/2;lo=m-.5;hi=m+.5;}const padZ=(hi-lo)*.12;lo-=padZ;hi+=padZ;const x=s=>pad.l+Math.max(0,Math.min(total,s))/total*(W-pad.l-pad.r),y=z=>H-pad.b-(z-lo)/(hi-lo)*(H-pad.t-pad.b),path=vals=>data.map((p,i)=>`${i?'L':'M'}${x(p.distance)},${y(vals[i])}`).join(' ');const grid=[];for(let i=0;i<=6;i++){const z=hi-(hi-lo)*i/6,yy=y(z);grid.push(`<line x1="${pad.l}" y1="${yy}" x2="${W-pad.r}" y2="${yy}" stroke="#e7edf3"/><text x="${pad.l-9}" y="${yy+4}" text-anchor="end" fill="#63778b" font-size="10">${z.toFixed(2)}</text>`);const s=total*i/6,xx=x(s);grid.push(`<line x1="${xx}" y1="${pad.t}" x2="${xx}" y2="${H-pad.b}" stroke="#edf1f5"/><text x="${xx}" y="${H-pad.b+18}" text-anchor="middle" fill="#63778b" font-size="10">${s.toFixed(0)}</text>`);}const hpath=k=>hp.map((p,i)=>`${i?'L':'M'}${x(Number(p.progressiva_m))},${y(Number(p[k]))}`).join(' ');const hgl=hp.length>1?hpath('hgl_m'):'',egl=hp.length>1?hpath('egl_m'):'';const terrainPath=path(terrain),axisPath=path(axis),markers=data.filter((p,i)=>i===0||i===data.length-1||i%Math.max(1,Math.floor(data.length/10))===0).map(p=>`<circle cx="${x(p.distance)}" cy="${y(p.elevation)}" r="3.2" fill="#98784c"><title>${p.distance.toFixed(1)} m · ${p.elevation.toFixed(2)} m</title></circle>`).join('');const accessoryMarks=state.components.map(c=>{const p=pipeById(c.pipeId);if(!p)return'';const local=p.profileReverse?p.lengthM-c.positionM:c.positionM,s=p.chainStartM+local,sample=data.reduce((best,v)=>Math.abs(v.distance-s)<Math.abs(best.distance-s)?v:best,data[0]);return `<path d="M ${x(s)} ${y(sample.elevation)-9} l 5 5 l -5 5 l -5 -5 z" fill="#7654a4"><title>${esc(c.name)}</title></path>`;}).join('');$('profileChart').innerHTML=`<rect width="${W}" height="${H}" fill="#fbfdff"/>${grid.join('')}<path d="${terrainPath} L ${x(total)} ${H-pad.b} L ${x(0)} ${H-pad.b} Z" fill="#b2915b22"/><path d="${terrainPath}" fill="none" stroke="#98784c" stroke-width="2.8"/><path d="${axisPath}" fill="none" stroke="#2474a7" stroke-width="3.2"/>${hgl?`<path d="${hgl}" fill="none" stroke="#16845b" stroke-width="2.5" stroke-dasharray="8 4"/>`:''}${egl?`<path d="${egl}" fill="none" stroke="#bd6a22" stroke-width="2.5" stroke-dasharray="3 4"/>`:''}${markers}${accessoryMarks}<line x1="${pad.l}" y1="${H-pad.b}" x2="${W-pad.r}" y2="${H-pad.b}" stroke="#91a2b2"/><line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${H-pad.b}" stroke="#91a2b2"/><text x="${W/2}" y="${H-15}" text-anchor="middle" fill="#52677b" font-size="11">Progressiva (m)</text><text x="18" y="${H/2}" transform="rotate(-90 18 ${H/2})" text-anchor="middle" fill="#52677b" font-size="11">Cota altimétrica (m)</text><g font-size="11" fill="#455b70"><text x="${pad.l}" y="25">Terreno (MDE)</text><text x="${pad.l+130}" y="25">Eixo da tubagem</text>${hgl?`<text x="${pad.l+285}" y="25" fill="#16845b">HGL</text>`:''}${egl?`<text x="${pad.l+350}" y="25" fill="#bd6a22">EGL</text>`:''}<text x="${pad.l+405}" y="25" fill="#7654a4">Acessórios</text></g>`;const first=data[0],last=data.at(-1),rise=last.elevation-first.elevation;$('profileSummary').innerHTML=`<span>Comprimento<strong>${total.toFixed(1)} m</strong></span><span>Cota inicial<strong>${first.elevation.toFixed(2)} m</strong></span><span>Cota final<strong>${last.elevation.toFixed(2)} m</strong></span><span>Desnível<strong>${rise>=0?'+':''}${rise.toFixed(2)} m</strong></span><span>Amostras<strong>${data.length}</strong></span><span>HGL/EGL<strong>${hp.length>1?'calculadas':'sem condição inicial'}</strong></span>`;$('profileFoot').textContent='Perfil do terreno obtido por modelo digital de elevação. O eixo da tubagem usa a profundidade definida em cada troço. Não substitui levantamento topográfico nem verificação do recobrimento.';}
$('profileBtn').addEventListener('click',openProfile);$('refreshProfileBtn').addEventListener('click',openProfile);$('closeProfileBtn').addEventListener('click',()=>{$('profileModal').style.display='none';state.profileRequest++;});$('profileDepth').addEventListener('change',()=>{const p=selectedPipe();if(p){p.depthM=Math.max(0,num($('profileDepth').value,p.depthM));if(state.profileData)state.profileData.samples.filter(s=>s.pipeId===p.id).forEach(s=>s.depthM=p.depthM);publishModel();}if(state.profileData)renderProfile();});$('initialHgl').addEventListener('change',publishModel);$('operatingHours').addEventListener('change',publishModel);
function openSchematic(){if(!state.pipes.length)return;const rows=orderedPipesForProfile().length===state.pipes.length?[orderedPipesForProfile().map(x=>x.pipe)]:state.pipes.map(p=>[p]);const pieces=[];let totalAcc=0;rows.forEach((row,ri)=>{const y=95+ri*Math.min(145,400/Math.max(1,rows.length)),left=90,right=1110,space=18,lengths=row.map(p=>Math.max(1,p.lengthM)),sum=lengths.reduce((a,b)=>a+b,0),usable=right-left-(row.length-1)*space;let cursor=left;row.forEach((p,i)=>{const width=usable*lengths[i]/sum,x1=cursor,x2=x1+width;cursor=x2+space;pieces.push(`<line x1="${x1}" y1="${y}" x2="${x2}" y2="${y}" stroke="#2876a8" stroke-width="7" stroke-linecap="round"/><text x="${(x1+x2)/2}" y="${y-23}" text-anchor="middle" fill="#25465f" font-size="13" font-weight="700">${esc(p.name)} · ${esc(p.role)}</text><text x="${(x1+x2)/2}" y="${y+28}" text-anchor="middle" fill="#63788b" font-size="10">${p.calculated?`Øint ${p.calculated.diametro_interno_mm.toFixed(1)} mm`:(p.diameterMode==='manual'?`Øint ${p.diameterInternalMm} mm`:'Øint por calcular')} · ${p.lengthM.toFixed(1)} m · ${esc(p.material)}</text>`);state.components.filter(c=>c.pipeId===p.id).forEach(c=>{totalAcc++;const xx=x1+width*Math.max(0,Math.min(1,c.positionM/p.lengthM));pieces.push(`<circle cx="${xx}" cy="${y}" r="10" fill="white" stroke="#6b4ca5" stroke-width="2"/><text x="${xx}" y="${y+4}" text-anchor="middle" fill="#6b4ca5" font-size="11">${esc(ACCESSORIES.find(a=>a.type===c.type)?.icon||'•')}</text>`);});});});$('schematicSvg').innerHTML=`<rect width="1200" height="580" fill="#fbfdff"/><defs><pattern id="g" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="#edf1f5"/></pattern></defs><rect width="1200" height="580" fill="url(#g)"/>${pieces.join('')}`;$('schematicSummary').textContent=`${state.pipes.length} troço(s) · ${totalAcc} acessório(s). Representação esquemática; não está à escala.`;$('schematicModal').style.display='flex';}
$('schematicBtn').addEventListener('click',openSchematic);$('closeSchematicBtn').addEventListener('click',()=>{$('schematicModal').style.display='none';});
function initWebChannel(){if(typeof QWebChannel==='undefined'||!window.qt?.webChannelTransport){status('Mapa carregado; WebChannel ainda não ligado.');return;}new QWebChannel(qt.webChannelTransport,ch=>{state.bridge=ch.objects||{};status('Mapa ligado ao motor hidráulico.');if(state.modelSendQueued)publishModel();});}
window.selecionar_troco=function(id){const p=pipeById(String(id));if(!p)return false;selectPipe(p.id);if(p.layer&&state.map)state.map.fitBounds(p.layer.getBounds().pad(.2));return true;};
window.receber_resultado_hidraulico=function(result){if(!result||!Array.isArray(result.trocos))return false;result.trocos.forEach(r=>{const p=pipeById(String(r.id));if(p){p.calculated=r;if(r.diametro_interno_mm)p.diameterInternalMm=Number(r.diametro_interno_mm);}});if(selectedPipe())renderInspector();if(window.renderizarSidebarAquaPump)window.renderizarSidebarAquaPump(state.pipes,state.components);if(window.renderizarResultadosAquaPump)window.renderizarResultadosAquaPump(result,state.pipes,state.components);return true;};
window.receber_perfil_hidraulico=function(result){state.hydraulicProfile=result&&result.valido&&Array.isArray(result.pontos)?result:null;if(state.profileData)renderProfile();return !!state.hydraulicProfile;};
window.limpar_perfil_hidraulico=function(){state.hydraulicProfile=null;if(state.profileData)renderProfile();};
window.limpar_mapa=function(){state.pipes.forEach(p=>p.layer&&state.map?.removeLayer(p.layer));state.components.forEach(c=>c.marker&&state.map?.removeLayer(c.marker));state.pipes=[];state.components=[];state.selectedPipeId=null;state.selectedComponentId=null;state.profileData=null;state.hydraulicProfile=null;clearVertices();renderInspector();updateToolbar();publishModel();status('Projecto limpo.');};
window.pesquisar_lugar=async function(q){const value=String(q||'').trim();if(!value||!state.map)return;try{const r=await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=1&q=${encodeURIComponent(value)}`);if(!r.ok)throw new Error(`HTTP ${r.status}`);const rows=await r.json();if(!rows.length){status('Local não encontrado.');return;}state.map.setView([Number(rows[0].lat),Number(rows[0].lon)],15);status(`Mapa centrado em ${rows[0].display_name||value}`);}catch(e){status(`Falha na pesquisa: ${e.message}`);}};
$('searchBtn').addEventListener('click',()=>window.pesquisar_lugar($('mapSearch').value));$('mapSearch').addEventListener('keydown',e=>{if(e.key==='Enter')window.pesquisar_lugar(e.target.value);});
function loadCss(url){return new Promise(ok=>{const l=document.createElement('link');l.rel='stylesheet';l.href=url;l.onload=()=>ok(true);l.onerror=()=>ok(false);document.head.appendChild(l);});}
function loadScript(url){return new Promise(ok=>{const s=document.createElement('script');s.src=url;s.onload=()=>ok(true);s.onerror=()=>{s.remove();ok(false);};document.head.appendChild(s);});}
async function boot(){renderLibrary();initWebChannel();const css=['https://unpkg.com/leaflet@1.9.4/dist/leaflet.css','https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.css'];const js=['https://unpkg.com/leaflet@1.9.4/dist/leaflet.js','https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js'];for(const u of css)if(await loadCss(u))break;for(const u of js){if(window.L||await loadScript(u))if(window.L)break;}if(!window.L){$('fallback').style.display='flex';$('fallbackDetail').textContent='As CDNs Leaflet não responderam. O mapa requer acesso à Internet para carregar bibliotecas e mapas-base.';return;}state.map=L.map('map',{center:[-25.9667,32.5833],zoom:15,doubleClickZoom:false});const streets=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; OpenStreetMap contributors'}),sat=L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,attribution:'Tiles &copy; Esri'});streets.addTo(state.map);L.control.layers({'Mapa':streets,'Satélite':sat}).addTo(state.map);L.control.scale({metric:true,imperial:false}).addTo(state.map);state.map.on('click',e=>{if(state.mode==='draw')addDrawingPoint(e.latlng);else if(state.mode==='placeAccessory')placeAccessory(e.latlng);else if(!e.originalEvent?.target?.closest?.('.leaflet-interactive'))clearSelection();});state.map.whenReady(()=>{setTimeout(()=>state.map.invalidateSize(),100);$('drawPipeBtn').disabled=false;updateToolbar();window.aquapumpReady=true;status('Mapa pronto.');});}
$('retryBtn').addEventListener('click',()=>{$('fallback').style.display='none';boot();});if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',boot,{once:true});else boot();
})();
</script>
<script>
(() => {
'use strict';
const $ = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const n = (value, fallback=0) => Number.isFinite(Number(value)) ? Number(value) : fallback;
const fmt = (value, digits=2) => Number.isFinite(Number(value)) ? Number(value).toFixed(digits) : '—';
let lastResult = null;
let leftMode = 'accessories';

function setLeftMode(mode) {
  leftMode = mode;
  $('accessoryPane').style.display = mode === 'accessories' ? 'flex' : 'none';
  $('pipePane').style.display = mode === 'pipes' ? 'flex' : 'none';
  document.querySelectorAll('[data-left-tab]').forEach(button => {
    button.classList.toggle('active', button.dataset.leftTab === mode);
  });
}
document.querySelectorAll('[data-left-tab]').forEach(button => {
  button.addEventListener('click', () => setLeftMode(button.dataset.leftTab));
});

window.renderizarSidebarAquaPump = function(pipes=[], components=[]) {
  const totalLength = pipes.reduce((sum,p) => sum + n(p.lengthM), 0);
  $('leftElementCount').textContent = `${pipes.length + components.length} elementos`;
  $('leftPipeCount').textContent = String(pipes.length);
  $('leftPipeTotal').textContent = String(pipes.length);
  $('leftAccessoryTotal').textContent = String(components.length);
  $('leftLengthTotal').textContent = `${fmt(totalLength,1)} m`;
  if (!pipes.length) {
    $('pipeList').innerHTML = '<div class="leftEmpty">Ainda não existem tubagens. Use “Traçar tubulação” no topo.</div>';
    return;
  }
  $('pipeList').innerHTML = pipes.map((p,index) => {
    const c = p.calculated || {};
    const diam = c.diametro_interno_mm ?? (p.diameterMode === 'manual' ? p.diameterInternalMm : null);
    const accessoryCount = components.filter(x => String(x.pipeId) === String(p.id)).length;
    const selected = document.querySelector('#inspector .pill')?.textContent === p.name;
    const modeLabel = p.diameterMode === 'manual' ? 'Manual' : 'Automático';
    return `<button class="pipeListItem ${selected?'selected':''}" type="button" data-select-pipe="${esc(p.id)}">
      <span class="pipeListTop"><strong>${esc(p.name || `Troço ${index+1}`)}</strong><em>${modeLabel}</em></span>
      <span class="pipeListMeta">${esc(p.role || 'Conduta')} · ${fmt(p.lengthM,1)} m · ${esc(p.material || '—')}</span>
      <span class="pipeListMeta">Ø int. <b>${diam == null ? 'por calcular' : `${fmt(diam,1)} mm`}</b> · v <b>${c.velocidade_ms == null ? '—' : `${fmt(c.velocidade_ms,2)} m/s`}</b> · acessórios <b>${accessoryCount}</b></span>
    </button>`;
  }).join('');
  $('pipeList').querySelectorAll('[data-select-pipe]').forEach(button => {
    button.addEventListener('click', () => window.selecionar_troco?.(button.dataset.selectPipe));
  });
};

function drawSystemCurve(curve, summary={}) {
  const svg = $('systemCurveChart');
  const points = Array.isArray(curve?.pontos) ? curve.pontos.filter(p => Number.isFinite(Number(p.Q_m3h)) && Number.isFinite(Number(p.H_sistema_m))) : [];
  const W=760,H=340,pad={l:66,r:24,t:20,b:48};
  if (points.length < 2) {
    svg.innerHTML = `<rect width="${W}" height="${H}" fill="#fff"/><text x="${W/2}" y="${H/2}" text-anchor="middle" fill="#8493a1" font-size="13">A curva aparecerá após um cálculo válido.</text>`;
    return;
  }
  const xs=points.map(p=>Number(p.Q_m3h)), ys=points.map(p=>Number(p.H_sistema_m));
  const xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(0,...ys),ymax=Math.max(...ys);
  const xspan=Math.max(1e-9,xmax-xmin),yspan=Math.max(1e-9,ymax-ymin);
  const x=v=>pad.l+(v-xmin)/xspan*(W-pad.l-pad.r);
  const y=v=>H-pad.b-(v-ymin)/yspan*(H-pad.t-pad.b);
  const path=points.map((p,i)=>`${i?'L':'M'}${x(Number(p.Q_m3h)).toFixed(2)},${y(Number(p.H_sistema_m)).toFixed(2)}`).join(' ');
  const grid=[];
  for(let i=0;i<=5;i++){
    const xv=xmin+xspan*i/5,yv=ymin+yspan*i/5;
    grid.push(`<line x1="${pad.l}" y1="${y(yv)}" x2="${W-pad.r}" y2="${y(yv)}" stroke="#eaf0f4"/><text x="${pad.l-10}" y="${y(yv)+4}" text-anchor="end" fill="#718497" font-size="10">${yv.toFixed(1)}</text>`);
    grid.push(`<line x1="${x(xv)}" y1="${pad.t}" x2="${x(xv)}" y2="${H-pad.b}" stroke="#f0f3f6"/><text x="${x(xv)}" y="${H-pad.b+18}" text-anchor="middle" fill="#718497" font-size="10">${xv.toFixed(2)}</text>`);
  }
  const qop=n(summary.caudal_m3s)*3600, hop=n(summary.altura_manometrica_m);
  const hasOp=Number.isFinite(qop)&&qop>=xmin&&qop<=xmax&&hop>=ymin&&hop<=ymax;
  svg.innerHTML=`<rect width="${W}" height="${H}" fill="#fff"/>${grid.join('')}<path d="${path}" fill="none" stroke="#1769aa" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>${points.map(p=>`<circle cx="${x(Number(p.Q_m3h))}" cy="${y(Number(p.H_sistema_m))}" r="2.3" fill="#1769aa"/>`).join('')}${hasOp?`<circle cx="${x(qop)}" cy="${y(hop)}" r="6" fill="#c16b24" stroke="#fff" stroke-width="2"><title>Ponto de cálculo: ${qop.toFixed(2)} m³/h, ${hop.toFixed(2)} m</title></circle>`:''}<line x1="${pad.l}" y1="${H-pad.b}" x2="${W-pad.r}" y2="${H-pad.b}" stroke="#90a1b0"/><line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${H-pad.b}" stroke="#90a1b0"/><text x="${W/2}" y="${H-8}" text-anchor="middle" fill="#52677b" font-size="11">Caudal (m³/h)</text><text x="17" y="${H/2}" text-anchor="middle" transform="rotate(-90 17 ${H/2})" fill="#52677b" font-size="11">Altura requerida (m)</text>`;
}

function drawLossChart(pipes=[]) {
  const svg=$('lossChart'),W=760,rowH=48,pad={l:145,r:38,t:18,b:36};
  if(!pipes.length){svg.innerHTML=`<rect width="${W}" height="340" fill="#fff"/><text x="${W/2}" y="170" text-anchor="middle" fill="#8493a1" font-size="13">Sem dados de perdas por troço.</text>`;return;}
  const rows=pipes.map(p=>({name:String(p.nome||p.id),dist:n(p.perda_distribuida_m),local:n(p.perda_localizada_m)}));
  const maxValue=Math.max(0.001,...rows.map(r=>r.dist+r.local));
  const plotW=W-pad.l-pad.r,barH=14,H=Math.max(160,pad.t+rows.length*rowH+pad.b);
  svg.setAttribute('viewBox',`0 0 ${W} ${H}`);
  const html=[];
  for(let i=0;i<=4;i++){
    const value=maxValue*i/4,xx=pad.l+plotW*i/4;
    html.push(`<line x1="${xx}" y1="${pad.t}" x2="${xx}" y2="${H-pad.b}" stroke="#edf1f5"/><text x="${xx}" y="${H-12}" text-anchor="middle" fill="#718497" font-size="9">${value.toFixed(2)}</text>`);
  }
  rows.forEach((r,i)=>{
    const yy=pad.t+i*rowH+8,wd=r.dist/maxValue*plotW,wl=r.local/maxValue*plotW;
    html.push(`<text x="${pad.l-10}" y="${yy+11}" text-anchor="end" fill="#546d81" font-size="10">${esc(r.name.length>18?r.name.slice(0,16)+'…':r.name)}</text><rect x="${pad.l}" y="${yy}" width="${Math.max(0,wd)}" height="${barH}" rx="3" fill="#1769aa"><title>Perda distribuída: ${r.dist.toFixed(4)} m</title></rect><rect x="${pad.l+wd}" y="${yy}" width="${Math.max(0,wl)}" height="${barH}" rx="3" fill="#d28a37"><title>Perda localizada: ${r.local.toFixed(4)} m</title></rect><text x="${Math.min(W-pad.r-2,pad.l+wd+wl+7)}" y="${yy+11}" fill="#52677b" font-size="9">${(r.dist+r.local).toFixed(3)} m</text>`);
  });
  svg.innerHTML=`<rect width="${W}" height="${H}" fill="#fff"/>${html.join('')}<rect x="${pad.l}" y="${H-27}" width="9" height="9" rx="2" fill="#1769aa"/><text x="${pad.l+14}" y="${H-19}" fill="#718497" font-size="9">Distribuída</text><rect x="${pad.l+100}" y="${H-27}" width="9" height="9" rx="2" fill="#d28a37"/><text x="${pad.l+114}" y="${H-19}" fill="#718497" font-size="9">Localizada</text>`;
}

function renderTable(result) {
  const tbody=$('resultTable').querySelector('tbody');
  tbody.innerHTML=(result.trocos||[]).map(p=>`<tr><td>${esc(p.nome||p.id)}</td><td>${fmt(p.comprimento_m,2)}</td><td>${fmt(p.diametro_interno_mm,1)}</td><td>${fmt(p.velocidade_ms,2)}</td><td>${fmt(p.perda_distribuida_m,3)}</td><td>${fmt(p.perda_localizada_m,3)}</td><td><strong>${fmt(p.perda_total_m,3)}</strong></td></tr>`).join('') || '<tr><td colspan="7">Sem resultados por troço.</td></tr>';
}

window.invalidarResultadosAquaPump=function(){lastResult=null;$('resultWarnings').textContent='O modelo foi alterado. A aguardar novo cálculo hidráulico.';$('metricFlow').textContent='—';$('metricGeo').textContent='—';$('metricLoss').textContent='—';$('metricHead').textContent='—';$('metricLength').textContent='—';$('systemCurveChart').innerHTML='<text x="380" y="170" text-anchor="middle" fill="#8493a1" font-size="13">A aguardar recálculo.</text>';$('lossChart').innerHTML='<text x="380" y="170" text-anchor="middle" fill="#8493a1" font-size="13">A aguardar recálculo.</text>';$('resultTable').querySelector('tbody').innerHTML='<tr><td colspan="7">A aguardar cálculo hidráulico.</td></tr>';};
window.renderizarResultadosAquaPump=function(result,pipes=[],components=[]) {
  if(!result||!Array.isArray(result.trocos))return false;
  lastResult=result;
  const summary=result.resumo_editor||{};
  $('metricFlow').textContent=summary.caudal_m3h==null?'—':`${fmt(summary.caudal_m3h,2)} m³/h`;
  $('metricGeo').textContent=summary.altura_geometrica_m==null?'—':`${fmt(summary.altura_geometrica_m,2)} m`;
  $('metricLoss').textContent=`${fmt(result.perdas_totais_m,3)} m`;
  $('metricHead').textContent=summary.altura_manometrica_m==null?'—':`${fmt(summary.altura_manometrica_m,2)} m`;
  $('metricLength').textContent=`${fmt(result.comprimento_total_m,1)} m`;
  $('resultMethod').textContent=`Método: ${result.metodo||'—'}`;
  $('resultsSubtitle').textContent=`${pipes.length} troço(s) · ${components.length} acessório(s) · ${result.tipo_rede==='linha_principal_em_serie'?'linha em série':'rede'}`;
  drawSystemCurve(result.curva_sistema,summary);
  drawLossChart(result.trocos);
  renderTable(result);
  const warnings=[...(result.avisos||[])];
  if(result.nota)warnings.push(result.nota);
  $('resultWarnings').innerHTML=warnings.length?warnings.map(w=>`<div class="warningText">• ${esc(w)}</div>`).join(''):'Sem avisos do motor hidráulico.';
  window.renderizarSidebarAquaPump?.(pipes,components);
  return true;
};

$('resultsBtn').addEventListener('click',()=>{
  if(!lastResult){$('resultsModal').style.display='flex';$('resultWarnings').textContent='Ainda não existem resultados. Introduza um caudal e verifique se a rede desenhada forma uma linha contínua válida.';return;}
  $('resultsModal').style.display='flex';
});
$('closeResultsBtn').addEventListener('click',()=>$('resultsModal').style.display='none');
$('resultsModal').addEventListener('click',e=>{if(e.target.id==='resultsModal')$('resultsModal').style.display='none';});
window.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('resultsModal').style.display==='flex')$('resultsModal').style.display='none';});
window.renderizarSidebarAquaPump([],[]);
})();
</script>
</body>
</html>'''
