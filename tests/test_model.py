from __future__ import annotations

import unittest

from simulare_strategy.config import load_params
from simulare_strategy.model import (
    PAYMENT_OPTIONS,
    Decision,
    RoundInput,
    advertising_factor,
    evaluate_decision,
    generate_evaluations,
    rank_scenarios,
)


def base_input(**changes) -> RoundInput:
    values = dict(
        period=0,
        p0_demand_per_company=10_000,
        company_count=5,
        previous_own_price=100,
        competitor_current_price=100,
        competitor_previous_price=100,
        own_ad_lag1=0,
        own_ad_lag2=0,
        competitor_ad_current=0,
        competitor_ad_lag1=0,
        competitor_ad_lag2=0,
        competitor_term_days=30,
        own_loyalty_pct=0,
        competitor_loyalty_pct=0,
        economy_pct=0,
        natural_growth_pct=0,
        news_pct=0,
        mediator_adjustment_pct=0,
        competitor_stockout_capture_pct=0,
        available_inventory=100_000,
        unit_cost=45,
        monthly_financing_pct=2,
        marketing_budget=2_500,
        uncertainty_pct=12,
        price_min=70,
        price_max=125,
        price_step=1,
    )
    values.update(changes)
    return RoundInput(**values)


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.params = load_params()

    def test_p0_is_neutral_baseline_for_equal_companies(self) -> None:
        decision = Decision(100, 0, PAYMENT_OPTIONS[1])
        result = evaluate_decision(decision, base_input(), self.params)
        self.assertAlmostEqual(result.market_size, 50_000, places=4)
        self.assertAlmostEqual(result.market_share_pct, 20, places=4)
        self.assertAlmostEqual(result.demand, 10_000, places=4)

    def test_lower_relative_price_increases_market_share(self) -> None:
        payment = PAYMENT_OPTIONS[1]
        low = evaluate_decision(Decision(90, 0, payment), base_input(), self.params)
        equal = evaluate_decision(Decision(100, 0, payment), base_input(), self.params)
        self.assertGreater(low.market_share_pct, equal.market_share_pct)

    def test_price_cliff_strongly_penalizes_demand(self) -> None:
        payment = PAYMENT_OPTIONS[1]
        high = evaluate_decision(Decision(130, 0, payment), base_input(), self.params)
        equal = evaluate_decision(Decision(100, 0, payment), base_input(), self.params)
        self.assertLess(high.demand, equal.demand * 0.5)

    def test_advertising_memory_survives_two_periods(self) -> None:
        neutral = advertising_factor(0, 0, 0, self.params)
        one_period = advertising_factor(0, 7, 0, self.params)
        two_periods = advertising_factor(0, 0, 7, self.params)
        self.assertGreater(one_period, neutral)
        self.assertGreater(two_periods, neutral)
        self.assertGreater(one_period, two_periods)

    def test_rankings_return_all_three_scenarios(self) -> None:
        data = base_input(price_min=95, price_max=105, price_step=5)
        evaluations = generate_evaluations(data, self.params)
        ranking = rank_scenarios(evaluations)
        self.assertEqual(
            set(ranking),
            {"Conservador", "Mediano", "Dominação do mercado"},
        )
        self.assertTrue(all(len(items) == 3 for items in ranking.values()))


if __name__ == "__main__":
    unittest.main()

