# Mapa de Suscetibilidade a Inundações - Blumenau/SC

Repositório da atividade de reprodução e adaptação de um mapa de suscetibilidade a inundações com a metodologia HAND (*Height Above Nearest Drainage*).

**Estudante:** Nathan James Arrais Vasconcelos  
**Região selecionada:** Blumenau/SC  
**Método:** HAND com WhiteboxTools

## Estrutura

- `notebooks/notebook_blumenau_hand.ipynb`: notebook final com todo o processo executável.
- `relatorio/relatorio_tecnico_blumenau.pdf`: relatório técnico final.
- `relatorio/relatorio_tecnico_blumenau.docx`: versão editável do relatório.
- `mapas/`: mapa final em PNG e PDF.
- `rasters/`: DEM reprojetado, raster HAND e raster classificado de suscetibilidade.
- `dados/`: limite municipal e ottobacias usados como insumos vetoriais.
- `requirements.txt`: dependências Python usadas no processamento.

## Produtos principais

O mapa classifica a suscetibilidade em quatro classes com base nos limiares HAND:

- Alta: HAND <= 5 m
- Média: 5 m < HAND <= 15 m
- Baixa: 15 m < HAND <= 40 m
- Muito baixa: HAND > 40 m

O resultado representa suscetibilidade a inundações, não risco completo. Uma análise de risco exigiria também dados de exposição, vulnerabilidade e impactos potenciais.
