from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .model import Evaluation, ModelParams, RoundInput, generate_evaluations, rank_scenarios


def _format_number(value: float, decimals: int = 0) -> str:
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def _money(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}R$ {_format_number(abs(value), 2)}"


def _parse_number(raw: str) -> float:
    cleaned = raw.strip().replace(" ", "")
    if not cleaned:
        raise ValueError
    if "," in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    return float(cleaned)


def _number(
    label: str,
    default: float,
    minimum: float | None = None,
    maximum: float | None = None,
) -> float:
    while True:
        raw = input(f"{label} [{_format_number(default, 2)}]: ").strip()
        try:
            value = default if not raw else _parse_number(raw)
        except ValueError:
            print("  Valor inválido. Use, por exemplo, 1250 ou 1.250,50.")
            continue
        if minimum is not None and value < minimum:
            print(f"  O valor mínimo é {_format_number(minimum, 2)}.")
            continue
        if maximum is not None and value > maximum:
            print(f"  O valor máximo é {_format_number(maximum, 2)}.")
            continue
        return value


def _integer(label: str, default: int, minimum: int | None = None, maximum: int | None = None) -> int:
    while True:
        value = _number(label, float(default), None if minimum is None else float(minimum), None if maximum is None else float(maximum))
        if value.is_integer():
            return int(value)
        print("  Informe um número inteiro.")


def _ad_package(label: str, default: int, params: ModelParams) -> int:
    allowed = sorted(params.advertising_cost)
    while True:
        value = _integer(f"{label} — opções {allowed}", default, 0)
        if value in allowed:
            return value
        print(f"  Pacote inválido. Escolha um destes: {allowed}.")


def _yes_no(label: str, default: bool = True) -> bool:
    hint = "S/n" if default else "s/N"
    while True:
        raw = input(f"{label} [{hint}]: ").strip().lower()
        if not raw:
            return default
        if raw in {"s", "sim", "y", "yes"}:
            return True
        if raw in {"n", "nao", "não", "no"}:
            return False
        print("  Responda com sim ou não.")


def _section(title: str) -> None:
    print(f"\n--- {title} ---")


def collect_round_input(params: ModelParams) -> RoundInput:
    print(
        "\nResponda às perguntas abaixo. Pressione Enter para aceitar o valor sugerido.\n"
        "Percentuais positivos aumentam o fator; negativos reduzem."
    )

    _section("Base do mercado")
    period = _integer("Período que será decidido (0 a 12)", 1, 0, 12)
    p0_demand = _number("Demanda de UMA empresa no P0", 10_000, 0.01)
    company_count = _integer("Número total de empresas", 5, 2)
    economy_pct = _number("Efeito da conjuntura econômica sobre a demanda (%)", 0.0, -95.0)
    growth_pct = _number("Crescimento natural acumulado desde P0 (%)", 0.0, -95.0)
    news_pct = _number("Efeito global de notícias/outros fatores (%)", 0.0, -95.0)

    _section("Sua empresa e memória")
    previous_own_price = _number("Seu preço no período anterior", 100.0, 0.01)
    own_ad_lag1 = _ad_package("Sua propaganda no período anterior", 0, params)
    own_ad_lag2 = _ad_package("Sua propaganda há dois períodos", 0, params)
    own_loyalty_pct = _number("Vantagem ou perda estimada de fidelidade da sua empresa (%)", 0.0, -95.0)
    mediator_pct = _number("Ajuste especial do mediador para sua empresa (%)", 0.0, -95.0)
    capture_pct = _number("Demanda extra esperada por ruptura dos concorrentes (%)", 0.0, -95.0)

    _section("Concorrentes — use a média esperada")
    competitor_price = _number("Preço médio atual esperado dos concorrentes", 100.0, 0.01)
    competitor_previous_price = _number("Preço médio dos concorrentes no período anterior", competitor_price, 0.01)
    competitor_ad_current = _ad_package("Propaganda média esperada dos concorrentes agora", 0, params)
    competitor_ad_lag1 = _ad_package("Propaganda média dos concorrentes no período anterior", 0, params)
    competitor_ad_lag2 = _ad_package("Propaganda média dos concorrentes há dois períodos", 0, params)
    competitor_term_days = _number("Prazo médio esperado dos concorrentes, em dias", 30.0, 0.0)
    competitor_loyalty_pct = _number("Fidelidade média estimada dos concorrentes (%)", 0.0, -95.0)

    _section("Operação e dinheiro")
    inventory = _number("Estoque máximo disponível para vender", p0_demand, 0.0)
    unit_cost = _number("Custo por caixa", 45.0, 0.0)
    monthly_financing = _number("Custo financeiro mensal do prazo concedido (%)", 2.0, -95.0)
    marketing_budget = _number("Orçamento máximo para propaganda", 2_500.0, 0.0)
    uncertainty_pct = _number(
        "Margem de incerteza da previsão, para mais ou para menos (%)",
        params.default_uncertainty_pct,
        0.0,
        95.0,
    )

    _section("Faixa de preços que o programa deverá testar")
    suggested_min = max(params.minimum_price, unit_cost * 1.05)
    price_min = _number("Menor preço candidato", suggested_min, params.minimum_price)
    price_max = _number("Maior preço candidato", max(price_min, competitor_price * 1.25), price_min)
    price_step = _number("Intervalo entre preços testados", 1.0, 0.01)

    data = RoundInput(
        period=period,
        p0_demand_per_company=p0_demand,
        company_count=company_count,
        previous_own_price=previous_own_price,
        competitor_current_price=competitor_price,
        competitor_previous_price=competitor_previous_price,
        own_ad_lag1=own_ad_lag1,
        own_ad_lag2=own_ad_lag2,
        competitor_ad_current=competitor_ad_current,
        competitor_ad_lag1=competitor_ad_lag1,
        competitor_ad_lag2=competitor_ad_lag2,
        competitor_term_days=competitor_term_days,
        own_loyalty_pct=own_loyalty_pct,
        competitor_loyalty_pct=competitor_loyalty_pct,
        economy_pct=economy_pct,
        natural_growth_pct=growth_pct,
        news_pct=news_pct,
        mediator_adjustment_pct=mediator_pct,
        competitor_stockout_capture_pct=capture_pct,
        available_inventory=inventory,
        unit_cost=unit_cost,
        monthly_financing_pct=monthly_financing,
        marketing_budget=marketing_budget,
        uncertainty_pct=uncertainty_pct,
        price_min=price_min,
        price_max=price_max,
        price_step=price_step,
    )
    data.validate(params)
    return data


def demo_input(params: ModelParams) -> RoundInput:
    return RoundInput(
        period=1,
        p0_demand_per_company=10_000,
        company_count=5,
        previous_own_price=100,
        competitor_current_price=100,
        competitor_previous_price=100,
        own_ad_lag1=0,
        own_ad_lag2=0,
        competitor_ad_current=3,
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
        available_inventory=7_000,
        unit_cost=45,
        monthly_financing_pct=2,
        marketing_budget=2_500,
        uncertainty_pct=params.default_uncertainty_pct,
        price_min=max(params.minimum_price, 70),
        price_max=125,
        price_step=1,
    )


def _one_line(item: Evaluation, position: int) -> str:
    decision = item.decision
    return (
        f"{position}. Preço {_money(decision.price)} | propaganda {decision.advertising} "
        f"| {decision.payment.label} ({_format_number(decision.payment.average_days)} dias)\n"
        f"   Demanda {_format_number(item.demand)} "
        f"({_format_number(item.demand_low)}–{_format_number(item.demand_high)}) "
        f"| vendas {_format_number(item.sales)} | parcela {item.market_share_pct:.1f}%\n"
        f"   Lucro esperado {_money(item.expected_profit)} "
        f"| lucro adverso {_money(item.profit_low)} | margem {item.margin_pct:.1f}% "
        f"| atendimento {item.service_level_pct:.1f}%"
    )


def print_results(
    data: RoundInput,
    evaluations: list[Evaluation],
    ranking: dict[str, list[tuple[Evaluation, float]]],
) -> None:
    print("\n" + "=" * 76)
    print(f"RESULTADO — P{data.period} | {len(evaluations)} combinações testadas")
    print("=" * 76)
    print(
        "Conservador prioriza lucro no caso adverso e margem.\n"
        "Mediano equilibra lucro, demanda, parcela e risco de ruptura.\n"
        "Dominação prioriza participação e volume, mas penaliza prejuízo."
    )
    for scenario, items in ranking.items():
        print(f"\n### {scenario.upper()}")
        for position, (item, _) in enumerate(items, start=1):
            print(_one_line(item, position))

    best = {scenario: items[0][0] for scenario, items in ranking.items()}
    if all(item.stockout_units > 0 for item in best.values()):
        print("\nALERTA: até as melhores escolhas apresentam risco de falta de estoque.")
    if all(item.expected_profit < 0 for item in best.values()):
        print("\nALERTA: todas as melhores escolhas estimadas dão prejuízo. Revise custo e preço.")
    print("\nIsto é um modelo de apoio à decisão, não a fórmula oficial do Simulare.")


def save_results(
    path: Path,
    data: RoundInput,
    ranking: dict[str, list[tuple[Evaluation, float]]],
) -> None:
    payload = {
        "inputs": asdict(data),
        "recommendations": {
            scenario: [
                {"score": score, **asdict(evaluation)}
                for evaluation, score in items
            ]
            for scenario, items in ranking.items()
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def run_interactive(params: ModelParams, use_demo: bool = False) -> int:
    print("=" * 76)
    print("SIMULARE STRATEGY LAB — Chocolate I")
    print("=" * 76)
    print("Otimizador experimental de preço, propaganda e prazo de pagamento.")
    try:
        data = demo_input(params) if use_demo else collect_round_input(params)
        evaluations = generate_evaluations(data, params)
        ranking = rank_scenarios(evaluations, top_n=3)
        print_results(data, evaluations, ranking)
        if use_demo or _yes_no("Salvar esta análise em outputs/ultima_analise.json?", True):
            output_path = Path(__file__).resolve().parents[1] / "outputs" / "ultima_analise.json"
            save_results(output_path, data, ranking)
            print(f"\nAnálise salva em: {output_path}")
        return 0
    except (KeyboardInterrupt, EOFError):
        print("\nAnálise cancelada.")
        return 130
    except ValueError as exc:
        print(f"\nErro nos dados: {exc}")
        return 2

