from __future__ import annotations

import argparse
from pathlib import Path

from simulare_strategy.cli import run_interactive
from simulare_strategy.config import DEFAULT_CONFIG, load_params


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Otimizador experimental para o cenário Simulare Chocolate I"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="arquivo JSON com os parâmetros estimados do modelo",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="executa um exemplo completo sem fazer perguntas",
    )
    args = parser.parse_args()
    try:
        params = load_params(args.config)
    except ValueError as exc:
        print(f"Erro de configuração: {exc}")
        return 2
    return run_interactive(params, use_demo=args.demo)


if __name__ == "__main__":
    raise SystemExit(main())

