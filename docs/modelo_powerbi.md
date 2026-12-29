# Modelo do Power BI

## Tabelas e relacionamentos

```
dCalendario[Date]  1 ──── *  fato_cvli[data]
dim_municipio[cod_ibge]  1 ──── *  fato_cvli[cod_ibge]
```

| Tabela | Origem | Linhas | Observação |
| --- | --- | --- | --- |
| `fato_cvli` | `data/processed/fato_cvli.csv` | 6.009 | uma linha por ocorrência |
| `dim_municipio` | `data/processed/dim_municipio.csv` | 79 | código IBGE, nome e população 2025 |
| `dCalendario` | DAX | 2015–2026 | marcada como tabela de datas |
| `_Medidas` | | | tabela só para organizar as medidas |

As duas consultas do Power Query leem os CSVs a partir do parâmetro **`PastaDados`**. Para usar o arquivo em outra máquina, basta trocar o caminho no parâmetro. A opção de data/hora automática está desligada, porque o modelo tem tabela de calendário própria.

## Tabela de calendário

```dax
dCalendario =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2015, 1, 1 ), DATE ( 2026, 12, 31 ) ),
    "Ano", YEAR ( [Date] ),
    "Mês", MONTH ( [Date] ),
    "Nome do mês", FORMAT ( [Date], "mmm" ),
    "Dia da semana", FORMAT ( [Date], "dddd" ),
    "Nº dia da semana", WEEKDAY ( [Date], 2 ),
    "Tipo de dia", IF ( WEEKDAY ( [Date], 2 ) >= 6, "Fim de semana", "Dia útil" )
)
```

`Nome do mês` é classificado por `Mês`, e `Dia da semana` por `Nº dia da semana`. Assim, os gráficos seguem a ordem do calendário (segunda a domingo), e não a ordem alfabética.

## Medidas

**Contagens**

```dax
Ocorrências = COUNTROWS ( fato_cvli )

Homicídios = CALCULATE ( [Ocorrências], fato_cvli[categoria] = "Homicídio doloso" )
Feminicídios = CALCULATE ( [Ocorrências], fato_cvli[categoria] = "Feminicídio" )
Latrocínios = CALCULATE ( [Ocorrências], fato_cvli[categoria] = "Roubo seguido de morte" )

% do total =
DIVIDE (
    [Ocorrências],
    CALCULATE ( [Ocorrências], ALLSELECTED ( fato_cvli ) )
)
```

**Taxa por 100 mil habitantes**

A taxa precisa ser anual para poder comparar períodos de tamanhos diferentes. A medida `Anos com dados` calcula quantos anos o filtro cobre, limitada às datas que existem na base. Sem esse limite, selecionar 2026 contaria o ano inteiro, mas os dados vão só até 14/09.

```dax
População = SUM ( dim_municipio[populacao_2025] )

Anos com dados =
VAR inicio = MAX ( MIN ( dCalendario[Date] ), CALCULATE ( MIN ( fato_cvli[data] ), ALL ( fato_cvli ) ) )
VAR fim    = MIN ( MAX ( dCalendario[Date] ), CALCULATE ( MAX ( fato_cvli[data] ), ALL ( fato_cvli ) ) )
RETURN DIVIDE ( DATEDIFF ( inicio, fim, DAY ) + 1, 365.25 )

Taxa por 100 mil =
DIVIDE ( [Ocorrências], [População] * [Anos com dados] ) * 100000
```

Sem filtro, o período tem 11,70 anos e a taxa do estado é 17,6.

**Comparação com o ano anterior**

```dax
Ocorrências ano anterior =
CALCULATE ( [Ocorrências], SAMEPERIODLASTYEAR ( dCalendario[Date] ) )

Variação anual =
DIVIDE ( [Ocorrências] - [Ocorrências ano anterior], [Ocorrências ano anterior] )
```

**Tabela de bairros**

A tabela só mostra valores quando um município está selecionado. Sem essa regra, bairros com o mesmo nome em cidades diferentes ("Centro", por exemplo) seriam somados numa linha só. Os registros sem bairro ficam fora do ranking, mas continuam nos totais.

```dax
Ocorrências (bairro) =
IF (
    HASONEVALUE ( dim_municipio[municipio] ),
    CALCULATE (
        [Ocorrências],
        KEEPFILTERS ( fato_cvli[bairro] <> "Não informado" )
    )
)

Título bairros =
IF (
    HASONEVALUE ( dim_municipio[municipio] ),
    "Bairros com mais ocorrências em " & VALUES ( dim_municipio[municipio] ),
    "Escolha um município para ver os bairros"
)
```

**Cartões**

O cartão novo do Power BI não tem a opção de unidades de exibição e mostrava "6 mil" em vez de 6.009. Os cartões de Ocorrências e Homicídios usam medidas de texto:

```dax
Ocorrências (cartão) = FORMAT ( [Ocorrências], "#,0" )
Homicídios (cartão) = FORMAT ( [Homicídios], "#,0" )
```

## Coluna para o mapa

```dax
cod_mapa = FORMAT ( dim_municipio[cod_ibge], "0" )
```

O mapa de formas compara o código como texto com a chave `cod_ibge` do arquivo `municipios_ms.topojson`. Com o código como número, nenhum município era reconhecido.

## Páginas

| Página | Visuais |
| --- | --- |
| **Visão geral** | 5 cartões (ocorrências, homicídios, feminicídios, latrocínios e taxa), ocorrências por ano, por categoria, por período do dia e por dia da semana |
| **Onde** | mapa de formas colorido pela taxa, Top 10 municípios por taxa e Top 10 bairros do município selecionado |

Os filtros de **Ano** e **Município** ficam no topo das duas páginas. O tema (`powerbi/tema_crimes_ms.json`) define a paleta (azul-marinho #1F3A5F, terracota #C8553D e âmbar #E0A458), o fundo #F3F5F8 e os cartões brancos com borda arredondada.
