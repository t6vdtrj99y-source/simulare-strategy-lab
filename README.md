# Simulare Strategy Lab

Assistente de terminal para testar combinações de **preço, propaganda e prazo de pagamento** no cenário Chocolate I. O programa avalia todas as combinações permitidas e mostra três estratégias:

- **Conservador:** prioriza lucro no caso adverso, margem e atendimento da demanda.
- **Mediano:** equilibra lucro esperado, participação, volume e risco de ruptura.
- **Dominação do mercado:** prioriza participação e volume, mas penaliza escolhas com prejuízo.

O projeto não afirma possuir a fórmula oficial do Simulare. Ele transforma as evidências disponíveis em um modelo recalibrável. Conforme surgirem dados reais, os percentuais podem ser atualizados sem alterar o motor.

## Como executar

É necessário Python 3.10 ou mais recente. Não há bibliotecas externas.

```bash
python3 main.py
```

Para ver um exemplo completo sem responder às perguntas:

```bash
python3 main.py --demo
```

Para rodar os testes:

```bash
python3 -m unittest discover -s tests -v
```

## O que o terminal pergunta

### Base do mercado

- período da decisão;
- demanda individual no P0;
- número de empresas;
- conjuntura econômica;
- crescimento acumulado;
- efeito de notícias.

### Sua empresa

- preço anterior;
- propaganda dos dois períodos anteriores;
- vantagem ou perda de fidelidade;
- ajuste especial do mediador;
- demanda esperada por ruptura dos concorrentes.

### Concorrentes

- preços atual e anterior médios;
- propaganda atual e sua memória;
- prazo médio;
- fidelidade média.

### Operação

- estoque disponível;
- custo unitário;
- custo financeiro mensal;
- orçamento de propaganda;
- incerteza da previsão;
- faixa e intervalo dos preços que serão testados.

## Onde colocar as porcentagens descobertas

Edite [`config/parametros.json`](config/parametros.json). Os valores atuais de elasticidade e efeito de propaganda são **hipóteses iniciais**, não descobertas confirmadas.

| Campo | Significado |
| --- | --- |
| `seasonality_pct` | índices oficiais relativos ao P0 |
| `advertising_cost` | custos oficiais dos pacotes |
| `advertising_lift_pct` | aumento estimado de demanda/atratividade de cada pacote |
| `advertising_memory_weights` | pesos do período atual, anterior e de dois períodos atrás |
| `price_elasticity_vs_market` | sensibilidade ao preço relativo à média |
| `price_elasticity_vs_previous` | sensibilidade à mudança contra o próprio preço anterior |
| `price_cliff_ratio` | razão contra a média que aciona a penalização forte |
| `price_cliff_penalty_pct` | perda estimada ao atingir a região crítica |
| `term_effect_pct_per_15_days` | efeito estimado para cada 15 dias extras de prazo médio |
| `market_expansion_strength` | quanto o marketing conjunto altera o mercado total |
| `market_expansion_limit_pct` | limite de expansão/contração comercial do mercado |
| `default_uncertainty_pct` | margem de erro padrão |

## Modelo utilizado

O tamanho do mercado parte de:

```text
mercado = demanda_individual_P0
          × número_de_empresas
          × sazonalidade
          × conjuntura
          × crescimento
          × notícias
```

A participação é calculada pela atratividade relativa:

```text
atratividade = preço × propaganda × prazo × fidelidade
participação = atratividade_da_empresa / soma_das_atratividades
```

Depois são aplicados o ajuste do mediador, a captura por ruptura, a incerteza, o limite de estoque, o custo da propaganda e o valor financeiro dos recebimentos parcelados.

O preço usa duas comparações: média do mercado e preço próprio anterior. A partir da razão crítica de 120% da média, entra a penalização forte configurável.

## Resultados

Para cada estratégia, o programa mostra as três melhores combinações e informa:

- preço, pacote de propaganda e condição de pagamento;
- demanda central e intervalo de incerteza;
- vendas limitadas pelo estoque;
- participação de mercado;
- lucro esperado e lucro no caso adverso;
- margem e nível de atendimento.

Ao final, a análise pode ser salva em `outputs/ultima_analise.json` para comparação entre rodadas.

## Limitações importantes

- Se houver ruptura em concorrentes, intervenção do mediador ou notícia não informada, o resultado pode mudar muito.
- Vendas não devem ser confundidas com demanda.
- Dados médios dos concorrentes perdem detalhes; dados individuais permitirão uma versão mais precisa.
- As recomendações dependem diretamente das porcentagens configuradas. Antes de usar decisões reais, calibre o arquivo com os relatórios das rodadas.
