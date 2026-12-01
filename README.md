# Simulare Strategy Lab

A Python-based command-line decision support tool for exploring combinations of **pricing, advertising, and payment terms** in the Chocolate I business simulation scenario. It evaluates every permitted combination and ranks recommendations across three strategic profiles:

- **Conservative:** prioritizes profit under adverse conditions, margins, and demand fulfillment.
- **Balanced:** balances expected profit, market share, sales volume, and stockout risk.
- **Market Domination:** prioritizes market share and sales volume while penalizing unprofitable decisions.

The project combines business strategy, quantitative modeling, and software development. It does not claim to reproduce Simulare's official algorithm. Instead, it uses available evidence to build a configurable model that can be recalibrated as new data becomes available without modifying the core engine.

## Getting Started

Requires Python 3.10 or later. No third-party dependencies are required.

```bash
python3 main.py
```

Run a complete demonstration without entering inputs manually:

```bash
python3 main.py --demo
```

Run the automated tests:

```bash
python3 -m unittest discover -s tests -v
```

## Input Parameters

### Market Conditions

- Decision period
- Individual demand in period P0
- Number of competing companies
- Economic conditions
- Cumulative growth
- Impact of market news

### Company

- Previous selling price
- Advertising expenditure over the previous two periods
- Customer loyalty advantage or disadvantage
- Special adjustment by the simulation facilitator
- Expected additional demand from competitor stockouts

### Competitors

- Average current and previous selling prices
- Current advertising and its carryover effect
- Average payment terms
- Average customer loyalty

### Operations

- Available inventory
- Unit cost
- Monthly financing cost
- Advertising budget
- Forecast uncertainty
- Price range and step size for evaluation

## Model Configuration

Edit [`config/parametros.json`](config/parametros.json) to recalibrate the model. The current elasticity and advertising impact values are **initial assumptions**, not empirically confirmed findings.

| Parameter | Description |
| --- | --- |
| `seasonality_pct` | Official seasonality indices relative to P0 |
| `advertising_cost` | Official advertising package costs |
| `advertising_lift_pct` | Estimated increase in demand or attractiveness for each package |
| `advertising_memory_weights` | Weights for the current and two preceding periods |
| `price_elasticity_vs_market` | Sensitivity to pricing relative to the market average |
| `price_elasticity_vs_previous` | Sensitivity to changes from the company's previous price |
| `price_cliff_ratio` | Ratio to the market average that triggers a steep penalty |
| `price_cliff_penalty_pct` | Estimated loss when the critical pricing threshold is reached |
| `term_effect_pct_per_15_days` | Estimated effect of each additional 15 days of average payment terms |
| `market_expansion_strength` | Impact of aggregate marketing on total market demand |
| `market_expansion_limit_pct` | Limit on market expansion or contraction |
| `default_uncertainty_pct` | Default forecast uncertainty margin |

## Modeling Approach

Total market demand is estimated as follows:

```text
market_demand = individual_demand_P0
                × number_of_companies
                × seasonality
                × economic_conditions
                × growth
                × news_impact
```

Market share is calculated using relative attractiveness:

```text
attractiveness = pricing × advertising × payment_terms × loyalty
market_share = company_attractiveness / total_attractiveness
```

The model then incorporates facilitator adjustments, demand captured from competitor stockouts, forecast uncertainty, inventory constraints, advertising costs, and the financial value of installment-based receivables.

Pricing sensitivity is evaluated against both the market average and the company's previous selling price. A configurable steep penalty is applied once the price reaches the critical threshold of 120% of the market average.

## Results

For each strategic profile, the tool ranks the three highest-scoring combinations and reports:

- Selling price, advertising package, and payment terms
- Central demand forecast and uncertainty range
- Inventory-constrained sales
- Market share
- Expected profit and adverse-scenario profit
- Profit margin and demand fulfillment rate

The analysis can also be exported to `outputs/ultima_analise.json` for comparison across simulation rounds.

## Limitations

- Competitor stockouts, facilitator interventions, and unreported market news can significantly affect outcomes.
- Actual sales should not be interpreted as equivalent to demand.
- Aggregated competitor data reduces model precision; individual company data could improve future estimates.
- Recommendations depend directly on the configured assumptions. Recalibrate the model using simulation round reports before relying on its recommendations for actual decisions.

## Project Status

This is an independent, evolving project developed to explore the intersection of business administration, financial analysis, and Python-based decision modeling. Its assumptions and predictive accuracy can be refined as additional simulation data becomes available.
