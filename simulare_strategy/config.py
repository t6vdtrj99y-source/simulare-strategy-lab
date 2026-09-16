from __future__ import annotations

import json
from pathlib import Path

from .model import ModelParams


DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config" / "parametros.json"


def load_params(path: Path = DEFAULT_CONFIG) -> ModelParams:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Arquivo de parâmetros não encontrado: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON inválido em {path}: {exc}") from exc
    return ModelParams.from_dict(raw)

