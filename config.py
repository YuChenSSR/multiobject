"""
策略评分系统 - 配置文件
========================
包含：列名映射、权重配置、筛选条件
"""

import os
from pathlib import Path

# =============================================================================
# 列名映射（根据您的数据调整）
# =============================================================================
COL_MAP = {
    'annual_return': 'annual_return',
    'max_drawdown': 'max_drawdown',
    'sharpe': 'sharpe',
    'winning_rate': 'winning_rate_cumulant',
    'excess_return': 'qlib_annual_excess_return',
    'ic': 'Test_IC',
    'ric': 'Test_RIC',
    'icir': 'Test_ICIR',
    'ricir': 'Test_RICIR',
    'turnover': 'annual_turnover',
    'volatility': 'volatility'
}

# =============================================================================
# 指标方向（True=越大越好，False=越小越好）
# =============================================================================
METRIC_DIRECTION = {
    'annual_return': True,
    'max_drawdown': True,   # 负数，越大（接近0）越好
    'sharpe': True,
    'winning_rate': True,
    'ic': True,
    'ric': True,
    'icir': True,
    'ricir': True,
    'volatility': False,    # 越小越好
    'turnover': False       # 越小越好
}

# =============================================================================
# 权重配置（回撤+收益 占 60%）
# =============================================================================
WEIGHT_PROFILES = {
    'defensive': {
        'name': '🛡️ 防守型（回撤优先）',
        'description': '适合震荡市、熊市，优先控制风险',
        'weights': {
            'max_drawdown': 0.35,    # 回撤最重要
            'annual_return': 0.25,   # 收益次之
            'winning_rate': 0.10,
            'sharpe': 0.08,
            'volatility': 0.08,
            'ic': 0.04,
            'ric': 0.04,
            'icir': 0.02,
            'ricir': 0.02,
            'turnover': 0.02
        }
    },
    'aggressive': {
        'name': '🚀 进攻型（收益优先）',
        'description': '适合牛市，追求高收益',
        'weights': {
            'annual_return': 0.35,   # 收益最重要
            'max_drawdown': 0.25,    # 回撤次之
            'sharpe': 0.10,
            'winning_rate': 0.08,
            'volatility': 0.06,
            'ic': 0.04,
            'ric': 0.04,
            'icir': 0.02,
            'ricir': 0.02,
            'turnover': 0.04
        }
    },
    'balanced': {
        'name': '⚖️ 平衡型（全天候）',
        'description': '回撤和收益均衡考虑',
        'weights': {
            'max_drawdown': 0.30,
            'annual_return': 0.30,
            'sharpe': 0.10,
            'winning_rate': 0.08,
            'volatility': 0.06,
            'ic': 0.04,
            'ric': 0.04,
            'icir': 0.02,
            'ricir': 0.02,
            'turnover': 0.04
        }
    }
}

# =============================================================================
# 可选：从 YAML 加载权重配置（用于把 WEIGHT_PROFILES 外置成配置文件）
# =============================================================================
_DEFAULT_WEIGHTS_YAML_PATH = Path(__file__).resolve().parent / 'weights.yaml'
_WEIGHTS_YAML_ENV = 'WEIGHTS_YAML'


def _resolve_weights_yaml_path():
    """
    解析权重 YAML 路径。

    - 若设置了环境变量 WEIGHTS_YAML，则以其为准；
      若为相对路径，则相对 config.py 所在目录解析。
    - 否则默认使用与 config.py 同目录下的 weights.yaml。
    """
    env_path = os.getenv(_WEIGHTS_YAML_ENV)
    if env_path:
        p = Path(env_path)
        if not p.is_absolute():
            p = (Path(__file__).resolve().parent / p).resolve()
        return p, True
    return _DEFAULT_WEIGHTS_YAML_PATH, False


def _load_weight_profiles_from_yaml(yaml_path):
    """
    从 YAML 文件读取权重配置，并返回 WEIGHT_PROFILES 同结构的字典。

    支持两种结构：
    1) 顶层键为 weight_profiles:
    2) 顶层直接就是 profile 映射（为了简单迁移）
    """
    try:
        import yaml  # type: ignore
    except ImportError:
        # 如果用户确实放了 YAML，但环境没装依赖：不硬崩，回退到内置配置并给出提示
        print(
            f"⚠️ 检测到权重配置文件: {yaml_path}，但未安装依赖 PyYAML。\n"
            f"   已回退使用 config.py 内置 WEIGHT_PROFILES。\n"
            f"   如需启用 YAML，请执行: pip install pyyaml"
        )
        return None

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict):
        raise ValueError(f"YAML 解析结果应为 dict，但得到: {type(data).__name__}")

    profiles = data.get('weight_profiles', data)
    if not isinstance(profiles, dict):
        raise ValueError("YAML 中的 weight_profiles 应为字典映射（profile_key -> profile）")

    return profiles


def _maybe_override_weight_profiles(default_profiles):
    """若存在 YAML 配置则覆盖默认 WEIGHT_PROFILES；否则返回默认值。"""
    yaml_path, is_explicit = _resolve_weights_yaml_path()
    if not yaml_path.exists():
        if is_explicit:
            raise FileNotFoundError(f"环境变量 WEIGHTS_YAML 指向的文件不存在: {yaml_path}")
        return default_profiles

    loaded = _load_weight_profiles_from_yaml(yaml_path)
    return default_profiles if loaded is None else loaded

# =============================================================================
# 硬筛选条件
# =============================================================================
FILTER_CONDITIONS = {
    'excess_return_positive': True,  # 超额收益必须为正
    'ic_positive': False,            # IC 必须为正（可选）
    'median_filter': [],             # 需要超过中位数的指标（可选）
}

# =============================================================================
# 输出配置
# =============================================================================
OUTPUT_CONFIG = {
    'input_file': 'Backtest_Results_new1.csv',
    'output_file': 'Scored_Seeds.csv',
    'include_norm_cols': False,  # 是否输出归一化中间列
}

# =============================================================================
# 展示列配置
# =============================================================================
DISPLAY_COLS = [
    'Seed', 'D_model', 'LR', 'Dropout', 'top_k', 'n_drop',
    'annual_return', 'max_drawdown', 'sharpe', 'winning_rate_cumulant',
    'volatility', 'annual_turnover', 'Test_RIC', 'Test_RICIR'
]


# =============================================================================
# 验证函数
# =============================================================================
def validate_weights(verbose=True):
    """验证所有权重配置的合法性"""
    allowed_metrics = set(METRIC_DIRECTION.keys())
    for profile_name, profile in WEIGHT_PROFILES.items():
        if not isinstance(profile, dict):
            raise ValueError(f"权重配置 '{profile_name}' 应为字典，但得到 {type(profile).__name__}")
        if 'weights' not in profile:
            raise ValueError(f"权重配置 '{profile_name}' 缺少 'weights' 字段")
        weights = profile['weights']
        if not isinstance(weights, dict):
            raise ValueError(f"权重配置 '{profile_name}'.weights 应为字典，但得到 {type(weights).__name__}")

        unknown_metrics = set(weights.keys()) - allowed_metrics
        if unknown_metrics:
            unknown_list = ", ".join(sorted(unknown_metrics))
            raise ValueError(
                f"权重配置 '{profile_name}' 包含未知指标: {unknown_list}。\n"
                f"请先在 METRIC_DIRECTION / COL_MAP 中配置这些指标，然后再在 weights 中引用。"
            )

        for metric, w in weights.items():
            if not isinstance(w, (int, float)):
                raise ValueError(f"权重配置 '{profile_name}' 指标 '{metric}' 的权重应为数字，但得到 {type(w).__name__}")
            if w < 0:
                raise ValueError(f"权重配置 '{profile_name}' 指标 '{metric}' 的权重不能为负数: {w}")

        total = sum(weights.values())
        if abs(total - 1.0) > 0.001:
            raise ValueError(f"权重配置 '{profile_name}' 的权重和为 {total}，应为 1.0")
    if verbose:
        print("✅ 所有权重配置验证通过")


# 若存在 YAML 则覆盖默认权重配置（保持 generate_scores.py / analyze_seeds.py 无需改动）
WEIGHT_PROFILES = _maybe_override_weight_profiles(WEIGHT_PROFILES)
# 导入时也做一次校验，尽早暴露配置错误（默认静默，避免 import 时刷屏）
validate_weights(verbose=False)


if __name__ == '__main__':
    validate_weights()
    print("\n当前权重配置：")
    for name, profile in WEIGHT_PROFILES.items():
        print(f"\n{profile['name']}")
        print(f"  回撤权重: {profile['weights']['max_drawdown']:.0%}")
        print(f"  收益权重: {profile['weights']['annual_return']:.0%}")

