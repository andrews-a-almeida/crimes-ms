# Crimes violentos letais em Mato Grosso do Sul (2015–2026)

Painel em **Power BI** sobre os crimes violentos letais intencionais (CVLI) em Mato Grosso do Sul, com dados públicos da SEJUSP-MS e população do IBGE. Os dados são preparados em **Python**, que junta duas publicações da SEJUSP, classifica cada ocorrência e confere a qualidade antes de gerar as tabelas do modelo.

![Página Visão geral](docs/img/visao_geral.png)
![Página Onde](docs/img/onde.png)

Ao escolher um município no filtro, o mapa destaca a cidade e a tabela mostra os 10 bairros com mais ocorrências. No exemplo abaixo, Campo Grande:

![Página Onde com Campo Grande selecionado](docs/img/exemplo.png)

## Como funciona o fluxo

```
SEJUSP-MS (CVLI, 2 publicações)  +  IBGE (população 2025)
   │  python/prepara_dados.py     junção, categorias e verificações
   ▼
data/processed/fato_cvli.csv, dim_municipio.csv
   │  Power Query (parâmetro PastaDados)
   ▼
Power BI: modelo estrela + medidas DAX + 2 páginas
```

## Ferramentas utilizadas

- **Python** (`pandas`, `xlrd`): leitura, junção das publicações, criação de colunas e verificações de qualidade.
- **Power BI Desktop**: Power Query, modelo estrela, DAX, tema próprio (JSON) e mapa de formas com contorno personalizado (TopoJSON).
- **Node.js** (`topojson-server`, `geojson-rewind`): conversão da malha dos municípios para TopoJSON.

## Sobre os dados

| Fonte | Conteúdo |
| --- | --- |
| SEJUSP-MS: CVLI, publicação de dez/2025 | 5.585 ocorrências, de 01/01/2015 a 14/12/2025 |
| SEJUSP-MS: CVLI, publicação de set/2026 | 5.397 ocorrências, de 01/01/2016 a 14/09/2026 |
| IBGE: estimativas de população 2025 | 79 municípios de MS, 2.924.631 habitantes |
| Malha municipal de MS ([municipal-brazilian-geodata](https://github.com/luizpedone/municipal-brazilian-geodata)) | contorno dos 79 municípios, convertido para TopoJSON |

**Por que duas publicações?** A SEJUSP publica uma janela de cerca de 10 anos. Na versão de 2026, o ano de 2015 saiu da base. Para manter a série completa, o script usa a versão nova de cada ocorrência e completa com a versão antiga apenas o que ficou fora da janela.

| Etapa | Ocorrências |
| --- | --- |
| Publicação nova (todas usadas) | 5.397 |
| Publicação antiga, anteriores a 01/01/2016 (2015) | 612 |
| Presentes nas duas: fica a versão nova | 4.965 |
| Retiradas pela SEJUSP na versão nova (não entram) | 8 |
| **Total no modelo** | **6.009** |

A chave usada para cruzar as publicações é o número da ocorrência (`Nº/ANO`). O campo `_id` não serve como chave, porque muda de uma publicação para outra.

## Modelo no Power BI

Modelo estrela com uma tabela fato e duas dimensões:

- `fato_cvli`: uma linha por ocorrência (data, hora, período do dia, município, bairro, categoria).
- `dim_municipio`: código IBGE, nome e população estimada em 2025.
- `dCalendario`: tabela de datas criada em DAX e marcada como tabela de datas, com ordenação correta de meses e dias da semana.

As medidas principais são Ocorrências, a contagem por categoria, a **Taxa por 100 mil habitantes** (ocorrências divididas pela população vezes os anos do período selecionado) e a variação anual. As fórmulas e as decisões do modelo estão em [`docs/modelo_powerbi.md`](docs/modelo_powerbi.md).

## Principais resultados

- **6.009 ocorrências** entre jan/2015 e set/2026. A taxa média do estado é **17,6 por 100 mil habitantes por ano**.
- As ocorrências caíram de 612 em 2015 para 452 em 2024 (**−26%**). De 2018 a 2025, ficaram entre 450 e 500 por ano.
- **86% são homicídios dolosos.** Os feminicídios somam 400 casos (6,7%).
- A **noite** concentra 38% dos casos. **Sábado e domingo** somam 43%, bem acima dos 29% que corresponderiam a 2 dos 7 dias da semana.
- As maiores taxas estão nos municípios da **fronteira com o Paraguai**:

| Município | Ocorrências | Taxa por 100 mil hab./ano |
| --- | --- | --- |
| Coronel Sapucaia | 111 | 64,6 |
| Paranhos | 85 | 54,3 |
| Japorã | 41 | 41,5 |
| Antônio João | 47 | 41,3 |
| Aral Moreira | 52 | 39,9 |
| Ponta Porã | 458 | 39,7 |
| Campo Grande (referência) | 1.551 | 13,8 |

Campo Grande tem o maior número absoluto de casos, mas uma das menores taxas. Por isso o mapa é colorido pela taxa, e não pela contagem.

## Decisões de tratamento

- **Categoria principal:** uma ocorrência pode reunir mais de um crime. A categoria segue a prioridade Feminicídio > Roubo seguido de morte > Homicídio doloso > Lesão corporal seguida de morte > Outros.
- **Hora 00:00:00:** 82 ocorrências estão registradas exatamente à meia-noite, o que costuma indicar hora não preenchida. Elas entram em todos os totais, mas aparecem como período "Não informado", com a coluna `hora_informada` para identificá-las.
- **Bairro vazio:** 1.550 ocorrências não têm bairro. Elas entram nos totais e ficam fora apenas do ranking de bairros.
- **Verificações:** o script interrompe a execução se encontrar ocorrência repetida, ocorrência fora de MS, código IBGE com mais de um nome ou município sem população.

## Problemas encontrados

Os problemas e as soluções estão registrados em [`docs/problemas_encontrados.md`](docs/problemas_encontrados.md). Os principais foram:

- **Mapa sem login:** o Azure Maps exige conta corporativa da Microsoft. O mapa foi feito como **mapa de formas**, com o contorno dos municípios de MS em TopoJSON.
- **Contorno invertido:** o primeiro arquivo do mapa desenhava cada município "pelo avesso", e o Power BI mostrava um quadrado cinza. A orientação dos polígonos foi corrigida.
- **Código IBGE como número:** o mapa não ligava os dados aos municípios porque o código estava como número no modelo e como texto no mapa. Foi criada uma coluna de código em texto.

## Como executar

```bash
pip install -r requirements.txt

# 1. Baixar em data/raw:
#    - CVLI da SEJUSP-MS (as duas publicações): cvli_2025-12.csv e cvli_2026-09.csv
#    - Estimativas de população do IBGE 2025: POP2025_20260113.xls
python python/prepara_dados.py
```

2. Abrir `powerbi/crimes_ms.pbix` e, em **Transformar dados → Editar parâmetros**, apontar `PastaDados` para a pasta `data/processed/` desta cópia do projeto.
3. **Atualizar.** O tema está em `powerbi/tema_crimes_ms.json` e o contorno do mapa em `data/geo/municipios_ms.topojson`.

## Limitações

- A taxa usa a população estimada de 2025 para todos os anos. Em municípios que cresceram muito no período, a taxa dos anos antigos fica um pouco subestimada.
- Em municípios pequenos, poucos casos mudam muito a taxa. Uma taxa alta em município com menos de 10 mil habitantes deve ser lida junto com o número de ocorrências.
- 2026 tem dados apenas até 14/09.

## Próximos passos

- Usar a população estimada de cada ano, em vez de apenas 2025.
- Adicionar a idade e o sexo das vítimas, se a SEJUSP publicar esses campos.
- Publicar o painel no Power BI Service com atualização agendada.
