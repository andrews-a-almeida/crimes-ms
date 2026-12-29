# Problemas encontrados

## 1. A publicação nova da SEJUSP perdeu o ano de 2015

**O que aconteceu:** o projeto começou com a base publicada em dez/2025 (2015 a 2025). Ao baixar a versão de set/2026, o ano de 2015 tinha sumido. A SEJUSP publica uma janela de cerca de 10 anos.

**Solução:** o script junta as duas publicações. De cada ocorrência fica a versão mais recente, e da publicação antiga entram só as 612 ocorrências anteriores à primeira data da nova.

**Detalhe:** o campo `_id` não serve para cruzar as publicações, porque muda de uma para outra. A chave usada é o número da ocorrência (`Nº/ANO`).

## 2. Ocorrências retiradas pela SEJUSP

**O que aconteceu:** 8 ocorrências da publicação antiga não aparecem na nova, mesmo estando dentro do período que a nova cobre.

**Solução:** como estão dentro da janela da publicação nova, a ausência indica que a SEJUSP retirou esses registros (por reclassificação ou duplicidade, provavelmente). Elas não entram no modelo, e o script informa a quantidade a cada execução.

## 3. Horário 00:00:00

**O que aconteceu:** 82 ocorrências estão registradas exatamente à meia-noite. Em bases de registro policial, esse valor costuma indicar hora não preenchida. Contá-las como "Madrugada" aumentaria esse período artificialmente.

**Solução:** as ocorrências continuam em todos os totais, mas o período fica "Não informado". A coluna `hora_informada` permite separar esses casos.

## 4. Cartão mostrando "6 mil" em vez de 6.009

**O que aconteceu:** o visual de cartão novo do Power BI não oferece a opção de unidades de exibição, e mudar o formato da medida não resolveu.

**Solução:** medidas de texto com `FORMAT([Ocorrências], "#,0")` nos cartões com números grandes.

## 5. Azure Maps pedindo login

**O que aconteceu:** o visual Azure Maps (que substitui os mapas antigos do Bing) exige entrar com uma conta Microsoft corporativa ou de escola. Contas pessoais não são aceitas.

**Solução:** troca para o **mapa de formas**, que funciona sem login e permite carregar um contorno próprio. O contorno dos 79 municípios de MS foi convertido de GeoJSON para TopoJSON. Para um mapa por município, pintar a área pela taxa fica mais claro do que usar bolhas.

**Detalhe:** a primeira malha testada tinha 78 municípios, porque faltava Paraíso das Águas (criado em 2013). Foi usada outra fonte, com os 79 municípios, e os códigos foram conferidos com a base.

## 6. Mapa aparecendo como um quadrado cinza

**O que aconteceu:** ao carregar o contorno, o mapa mostrava só um quadrado cinza.

**Causa:** os polígonos estavam desenhados no sentido anti-horário. A biblioteca de mapas do Power BI (d3) espera o sentido horário e, no outro sentido, interpreta cada município como "o mundo inteiro menos o município". A área total calculada era de 992 esferorradianos, em vez de 0,009.

**Solução:** inversão da orientação com `geojson-rewind --clockwise` antes de gerar o TopoJSON.

## 7. Municípios cinza: o mapa não reconhecia os códigos

**O que aconteceu:** com o contorno certo, todos os municípios continuavam cinza.

**Causa:** no modelo, o código IBGE é um número inteiro. No arquivo do mapa, ele é texto. O mapa de formas compara os valores como texto e não encontrava nenhum correspondente.

**Solução:** coluna calculada `cod_mapa = FORMAT(dim_municipio[cod_ibge], "0")`, usada na Localização do mapa.

## 8. Filtro "N superior" removeu o filtro de bairro vazio

**O que aconteceu:** a tabela de bairros tinha um filtro para esconder "Não informado". Ao mudar o filtro do mesmo campo para "N superior" (Top 10), o filtro anterior foi substituído, porque o Power BI aceita um tipo de filtro por campo no visual.

**Solução:** a exclusão foi para dentro da medida, com `KEEPFILTERS(fato_cvli[bairro] <> "Não informado")`. O Top 10 passou a considerar só bairros informados.

## 9. Top 10 com barra de rolagem

**O que aconteceu:** o gráfico mostrava 9 barras e uma barra de rolagem.

**Causa:** o Power BI tem uma altura mínima de 20 px por categoria e não permite valores menores.

**Solução:** aumentar a altura do visual de 300 para 340 px.
