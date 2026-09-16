from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite, log
from typing import Iterable


@dataclass(frozen=True)
class PaymentOption:
    code: str
    label: str
    average_days: float
    installment_days: tuple[int, ...]


PAYMENT_OPTIONS: tuple[PaymentOption, ...] = (
    PaymentOption("entrada_1", "Entrada + 1 parcela", 15.0, (0, 30)),
    PaymentOption("uma_sem_entrada", "1 parcela sem entrada", 30.0, (30,)),
    PaymentOption("entrada_2", "Entrada + 2 parcelas", 30.0, (0, 30, 60)),
    PaymentOption("duas_sem_entrada", "2 parcelas sem entrada", 45.0, (30, 60)),
    PaymentOption("entrada_3", "Entrada + 3 parcelas", 45.0, (0, 30, 60, 90)),
    PaymentOption("tres_sem_entrada", "3 parcelas sem entrada", 60.0, (30, 60, 90)),
)


@dataclass(frozen=True)
class ModelParams:
    seasonality_pct: dict[int, float]
    advertising_cost: dict[int, float]
    advertising_lift_pct: dict[int, float]
    advertising_memory_weights: tuple[float, float, float]
    price_elasticity_vs_market: float
    price_elasticity_vs_previous: float
    price_cliff_ratio: float
    price_cliff_penalty_pct: float
    term_effect_pct_per_15_days: float
    market_expansion_strength: float
    market_expansion_limit_pct: float
    minimum_price: float
    default_uncertainty_pct: float

    @classmethod
    def from_dict(cls, raw: dict) -> "ModelParams":
        seasonality = {int(key): float(value) for key, value in raw["seasonality_pct"].items()}
        ad_cost = {int(key): float(value) for key, value in raw["advertising_cost"].items()}
        ad_lift = {int(key): float(value) for key, value in raw["advertising_lift_pct"].items()}
        weights = tuple(float(value) for value in raw["advertising_memory_weights"])
        if len(weights) != 3:
            raise ValueError("advertising_memory_weights precisa ter exatamente 3 valores")
        if set(ad_cost) != set(ad_lift):
            raise ValueError("Os pacotes de custo e efeito de propaganda precisam ser iguais")
        if 0 not in ad_cost:
            raise ValueError("É necessário definir o pacote de 0 inserções")
        return cls(
            seasonality_pct=seasonality,
            advertising_cost=ad_cost,
            advertising_lift_pct=ad_lift,
            advertising_memory_weights=weights,  # type: ignore[arg-type]
            price_elasticity_vs_market=float(raw["price_elasticity_vs_market"]),
            price_elasticity_vs_previous=float(raw["price_elasticity_vs_previous"]),
            price_cliff_ratio=float(raw["price_cliff_ratio"]),
            price_cliff_penalty_pct=float(raw["price_cliff_penalty_pct"]),
            term_effect_pct_per_15_days=float(raw["term_effect_pct_per_15_days"]),
            market_expansion_strength=float(raw["market_expansion_strength"]),
            market_expansion_limit_pct=float(raw["market_expansion_limit_pct"]),
            minimum_price=float(raw["minimum_price"]),
            default_uncertainty_pct=float(raw["default_uncertainty_pct"]),
        )


@dataclass(frozen=True)
class RoundInput:
    period: int
    p0_demand_per_company: float
    company_count: int
    previous_own_price: float
    competitor_current_price: float
    competitor_previous_price: float
    own_ad_lag1: int
    own_ad_lag2: int
    competitor_ad_current: int
    competitor_ad_lag1: int
    competitor_ad_lag2: int
    competitor_term_days: float
    own_loyalty_pct: float
    competitor_loyalty_pct: float
    economy_pct: float
    natural_growth_pct: float
    news_pct: float
    mediator_adjustment_pct: float
    competitor_stockout_capture_pct: float
    available_inventory: float
    unit_cost: float
    monthly_financing_pct: float
    marketing_budget: float
    uncertainty_pct: float
    price_min: float
    price_max: float
    price_step: float

    def validate(self, params: ModelParams) -> None:
        if self.period not in params.seasonality_pct:
            raise ValueError(f"Período P{self.period} não existe na sazonalidade configurada")
        if self.p0_demand_per_company <= 0:
            raise ValueError("A demanda P0 precisa ser maior que zero")
        if self.company_count < 2:
            raise ValueError("O modelo competitivo precisa de pelo menos 2 empresas")
        if self.previous_own_price <= 0 or self.competitor_current_price <= 0:
            raise ValueError("Preços precisam ser maiores que zero")
        if self.price_min < params.minimum_price:
            raise ValueError(f"O preço mínimo do cenário é {params.minimum_price:.2f}")
        if self.price_max < self.price_min or self.price_step <= 0:
            raise ValueError("Faixa de preços inválida")
        if self.available_inventory < 0 or self.unit_cost < 0 or self.marketing_budget < 0:
            raise ValueError("Estoque, custo e orçamento não podem ser negativos")
        known_ads = set(params.advertising_cost)
        used_ads = {
            self.own_ad_lag1,
            self.own_ad_lag2,
            self.competitor_ad_current,
            self.competitor_ad_lag1,
            self.competitor_ad_lag2,
        }
        if not used_ads.issubset(known_ads):
            raise ValueError(f"Pacote de propaganda desconhecido. Use {sorted(known_ads)}")


@dataclass(frozen=True)
class Decision:
    price: float
    advertising: int
    payment: PaymentOption


@dataclass(frozen=True)
class Evaluation:
    decision: Decision
    market_size: float
    market_share_pct: float
    demand: float
    demand_low: float
    demand_high: float
    sales: float
    sales_low: float
    sales_high: float
    expected_profit: float
    profit_low: float
    profit_high: float
    present_value_revenue: float
    margin_pct: float
    service_level_pct: float
    stockout_units: float
    price_factor: float
    advertising_factor: float
    term_factor: float
    marketing_cost: float


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def _pct_factor(percent: float, floor: float = 0.05) -> float:
    return max(floor, 1.0 + percent / 100.0)


def advertising_factor(current: int, lag1: int, lag2: int, params: ModelParams) -> float:
    packages = (current, lag1, lag2)
    total_lift_pct = sum(
        params.advertising_lift_pct[package] * weight
        for package, weight in zip(packages, params.advertising_memory_weights)
    )
    return _pct_factor(total_lift_pct)


def price_factor(
    price: float,
    market_average_price: float,
    previous_price: float,
    params: ModelParams,
) -> float:
    safe_price = max(price, 0.01)
    safe_market = max(market_average_price, 0.01)
    safe_previous = max(previous_price, 0.01)
    exponent = (
        params.price_elasticity_vs_market * log(safe_market / safe_price)
        + params.price_elasticity_vs_previous * log(safe_previous / safe_price)
    )
    factor = _clamp(exp(exponent), 0.05, 5.0)
    if safe_price / safe_market >= params.price_cliff_ratio:
        factor *= _pct_factor(-params.price_cliff_penalty_pct)
    return _clamp(factor, 0.01, 5.0)


def term_factor(average_days: float, params: ModelParams) -> float:
    steps = (average_days - 30.0) / 15.0
    return _pct_factor(steps * params.term_effect_pct_per_15_days)


def present_value_factor(option: PaymentOption, monthly_rate_pct: float) -> float:
    monthly_rate = max(-0.99, monthly_rate_pct / 100.0)
    return sum((1.0 + monthly_rate) ** (-days / 30.0) for days in option.installment_days) / len(
        option.installment_days
    )


def _profit_for_sales(
    sales: float,
    decision: Decision,
    unit_cost: float,
    monthly_rate_pct: float,
    marketing_cost: float,
) -> tuple[float, float]:
    pv_revenue = sales * decision.price * present_value_factor(decision.payment, monthly_rate_pct)
    profit = pv_revenue - sales * unit_cost - marketing_cost
    return profit, pv_revenue


def evaluate_decision(decision: Decision, data: RoundInput, params: ModelParams) -> Evaluation:
    data.validate(params)
    competitor_count = data.company_count - 1
    market_average_price = (
        decision.price + competitor_count * data.competitor_current_price
    ) / data.company_count

    own_price_factor = price_factor(
        decision.price, market_average_price, data.previous_own_price, params
    )
    competitor_price_factor = price_factor(
        data.competitor_current_price,
        market_average_price,
        data.competitor_previous_price,
        params,
    )
    own_ad_factor = advertising_factor(
        decision.advertising, data.own_ad_lag1, data.own_ad_lag2, params
    )
    competitor_ad_factor = advertising_factor(
        data.competitor_ad_current,
        data.competitor_ad_lag1,
        data.competitor_ad_lag2,
        params,
    )
    own_term_factor = term_factor(decision.payment.average_days, params)
    competitor_term_factor = term_factor(data.competitor_term_days, params)

    own_commercial_score = own_price_factor * own_ad_factor * own_term_factor
    competitor_commercial_score = (
        competitor_price_factor * competitor_ad_factor * competitor_term_factor
    )
    own_score = own_commercial_score * _pct_factor(data.own_loyalty_pct)
    competitor_score = competitor_commercial_score * _pct_factor(data.competitor_loyalty_pct)

    score_total = own_score + competitor_count * competitor_score
    own_share = own_score / score_total if score_total > 0 else 1.0 / data.company_count

    seasonality_factor = params.seasonality_pct[data.period] / 100.0
    base_market = (
        data.p0_demand_per_company
        * data.company_count
        * seasonality_factor
        * _pct_factor(data.economy_pct)
        * _pct_factor(data.natural_growth_pct)
        * _pct_factor(data.news_pct)
    )

    average_commercial_score = (
        own_commercial_score + competitor_count * competitor_commercial_score
    ) / data.company_count
    expansion_delta = params.market_expansion_strength * (average_commercial_score - 1.0)
    expansion_limit = params.market_expansion_limit_pct / 100.0
    market_factor = 1.0 + _clamp(expansion_delta, -expansion_limit, expansion_limit)
    market_size = max(0.0, base_market * market_factor)

    demand = (
        market_size
        * own_share
        * _pct_factor(data.mediator_adjustment_pct)
        * _pct_factor(data.competitor_stockout_capture_pct)
    )
    uncertainty = max(0.0, data.uncertainty_pct / 100.0)
    demand_low = max(0.0, demand * (1.0 - uncertainty))
    demand_high = demand * (1.0 + uncertainty)
    sales = min(demand, data.available_inventory)
    sales_low = min(demand_low, data.available_inventory)
    sales_high = min(demand_high, data.available_inventory)

    marketing_cost = params.advertising_cost[decision.advertising]
    expected_profit, pv_revenue = _profit_for_sales(
        sales, decision, data.unit_cost, data.monthly_financing_pct, marketing_cost
    )
    profit_low, _ = _profit_for_sales(
        sales_low, decision, data.unit_cost, data.monthly_financing_pct, marketing_cost
    )
    profit_high, _ = _profit_for_sales(
        sales_high, decision, data.unit_cost, data.monthly_financing_pct, marketing_cost
    )
    margin_pct = 100.0 * expected_profit / pv_revenue if pv_revenue > 0 else -100.0
    service_level_pct = 100.0 if demand_high <= 0 else min(100.0, 100.0 * data.available_inventory / demand_high)

    values = (
        market_size,
        own_share,
        demand,
        expected_profit,
        profit_low,
        profit_high,
    )
    if not all(isfinite(value) for value in values):
        raise ValueError("O modelo produziu um valor inválido; revise os dados informados")

    return Evaluation(
        decision=decision,
        market_size=market_size,
        market_share_pct=100.0 * own_share,
        demand=demand,
        demand_low=demand_low,
        demand_high=demand_high,
        sales=sales,
        sales_low=sales_low,
        sales_high=sales_high,
        expected_profit=expected_profit,
        profit_low=profit_low,
        profit_high=profit_high,
        present_value_revenue=pv_revenue,
        margin_pct=margin_pct,
        service_level_pct=service_level_pct,
        stockout_units=max(0.0, demand_high - data.available_inventory),
        price_factor=own_price_factor,
        advertising_factor=own_ad_factor,
        term_factor=own_term_factor,
        marketing_cost=marketing_cost,
    )


def _price_grid(minimum: float, maximum: float, step: float) -> Iterable[float]:
    count = int((maximum - minimum) / step + 1e-9)
    for index in range(count + 1):
        yield round(minimum + index * step, 2)
    if round(minimum + count * step, 2) < round(maximum, 2):
        yield round(maximum, 2)


def generate_evaluations(data: RoundInput, params: ModelParams) -> list[Evaluation]:
    data.validate(params)
    evaluations: list[Evaluation] = []
    for price in _price_grid(data.price_min, data.price_max, data.price_step):
        for advertising, cost in sorted(params.advertising_cost.items()):
            if cost > data.marketing_budget:
                continue
            for payment in PAYMENT_OPTIONS:
                decision = Decision(price=price, advertising=advertising, payment=payment)
                evaluations.append(evaluate_decision(decision, data, params))
    if not evaluations:
        raise ValueError("Nenhuma combinação cabe no orçamento e na faixa de preços")
    return evaluations


def _normalize(values: list[float]) -> list[float]:
    low, high = min(values), max(values)
    if abs(high - low) < 1e-12:
        return [0.5 for _ in values]
    return [(value - low) / (high - low) for value in values]


def rank_scenarios(
    evaluations: list[Evaluation],
    top_n: int = 3,
) -> dict[str, list[tuple[Evaluation, float]]]:
    if not evaluations:
        raise ValueError("Não há combinações para classificar")

    profit_expected = _normalize([item.expected_profit for item in evaluations])
    profit_low = _normalize([item.profit_low for item in evaluations])
    margin = _normalize([item.margin_pct for item in evaluations])
    share = _normalize([item.market_share_pct for item in evaluations])
    demand = _normalize([item.demand for item in evaluations])
    service = [item.service_level_pct / 100.0 for item in evaluations]
    stockout_penalty = _normalize([item.stockout_units for item in evaluations])

    scored: dict[str, list[tuple[Evaluation, float]]] = {
        "Conservador": [],
        "Mediano": [],
        "Dominação do mercado": [],
    }
    for index, item in enumerate(evaluations):
        conservative = (
            0.52 * profit_low[index]
            + 0.23 * margin[index]
            + 0.20 * service[index]
            - 0.05 * stockout_penalty[index]
        )
        balanced = (
            0.48 * profit_expected[index]
            + 0.22 * share[index]
            + 0.15 * demand[index]
            + 0.15 * service[index]
        )
        domination = (
            0.52 * share[index]
            + 0.28 * demand[index]
            + 0.12 * service[index]
            + 0.08 * profit_expected[index]
        )
        if item.expected_profit < 0:
            domination -= 0.20
        scored["Conservador"].append((item, conservative))
        scored["Mediano"].append((item, balanced))
        scored["Dominação do mercado"].append((item, domination))

    return {
        name: sorted(items, key=lambda pair: pair[1], reverse=True)[:top_n]
        for name, items in scored.items()
    }

