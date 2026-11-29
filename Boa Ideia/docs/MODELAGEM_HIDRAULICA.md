# AquaPump — modelo hidráulico, curvas e limites actuais

## Curvas de fabricante

As bombas mantêm as grandezas em SI no motor Python: caudal em m³/s, altura em m, potência absorvida no eixo em W, rendimento como fracção e NPSHr em m. O gráfico JavaScript converte apenas para apresentação: m³/h, kW e percentagem. O armazenamento e as operações numéricas não dependem das unidades de apresentação.

Na janela de registo da bomba, a potência absorvida no eixo é opcional. Se for introduzida, deve representar potência no eixo, não a potência eléctrica nominal do motor. Se só for introduzido o rendimento, a potência é derivada de ρgQH/η; se só for introduzida a potência, o rendimento é calculado a partir de ρgQH/P. As legendas dos gráficos identificam as grandezas derivadas.

As curvas são interpoladas com PCHIP, sem extrapolação. Uma consulta fora do intervalo medido de caudal ou altura é rejeitada. Quando P e η são fornecidos simultaneamente, a consistência energética é verificada; diferenças superiores a 8 pontos percentuais geram um aviso para revisão dos dados.

## Associação em série

O caudal é comum a todos os elementos e as alturas manométricas somam-se. O domínio de caudal da associação é a intersecção das faixas disponíveis dos elementos. As potências no eixo somam-se quando todas as curvas P estão disponíveis. O NPSHr não é somado: a validação deve continuar a considerar cada bomba individualmente.

## Associação em paralelo

A altura manométrica é comum e os caudais dos ramos somam-se. A construção da curva exige que todas as bombas incluam o ponto medido Q=0, para que a altura de fecho não seja estimada por extrapolação. As curvas H(Q) têm de ser monotónicas decrescentes e a associação só é calculada dentro da faixa comum medida. Acima da altura de fecho de um ramo, esse ramo é considerado inactivo.

O modelo assume uma válvula de retenção/isolamento por ramo. Não simula escoamento inverso, transientes de arranque, golpe de aríete ou comportamento de válvulas durante a comutação. O NPSHr é calculado e apresentado por bomba, usando o caudal do respectivo ramo; não existe um NPSHr equivalente único para o conjunto.

Associações aninhadas podem combinar subconjuntos em série e paralelo. A mesma instância física de bomba não pode ser seleccionada mais de uma vez no mesmo conjunto. Diferenças de rotação nominal são assinaladas, mas o motor não sincroniza variadores de frequência.

## Curva do sistema e ponto de operação

Quando há uma linha de tubulação no mapa, a curva do sistema é construída pelo `ModeloHidraulico` existente, amostrando as perdas do traçado para o caudal total do conjunto. A altura geométrica é uma diferença de cotas com sinal, não deve ser forçada a zero quando a origem está acima do destino. Sem um modelo de tubulação no mapa, o dimensionador simples existente pode fornecer a curva. Os pontos de operação são calculados pela intersecção numérica entre a curva do elemento e a curva do sistema. Se a curva do sistema não puder ser calculada com os dados disponíveis, o gráfico não inventa um ponto de operação.

## Limite actual da modelação de redes

O solver `ModeloHidraulico` que acompanha o projecto ainda resolve apenas uma linha aberta, contínua e sem ramificações, com o mesmo caudal em todos os troços. Rejeita troços desligados, nós com mais de duas ligações e circuitos fechados. O mapa distingue DN comercial de diâmetro interno real. Quando o segundo não é fornecido, o DN é usado como aproximação e o resultado identifica explicitamente os troços afectados. Este pacote integra o solver com a curva do sistema e as associações de bombas, mas não transforma o solver numa análise de redes ramificadas.

Uma futura análise de redes exige mais dados do que a geometria desenhada no mapa: nós de entrada/saída, cotas e cargas de fronteira, reservatórios ou depósitos, consumos por nó, direcção dos equipamentos, localização das bombas, válvulas de retenção e estados das válvulas. Só depois se deve implementar a continuidade nos nós e a conservação de energia nos ramos com um solver de rede não linear. Sem essas condições, distribuir caudais por uma rede desenhada seria uma estimativa sem base suficiente.

## Gráficos

Os seis gráficos de bombas são agora renderizados em JavaScript com Chart.js dentro do WebEngine. Python continua responsável pelas curvas, associação, perdas, intersecção e pontos de operação; QWebChannel apenas transporta os dados prontos para apresentação. Matplotlib fica oculto e é usado apenas para manter a exportação estática para PDF.

Chart.js é carregado por CDN (jsDelivr, com fallback unpkg), tal como as bibliotecas cartográficas actuais. Sem acesso à Internet, os gráficos interactivos apresentam um aviso e não geram curvas simuladas.
