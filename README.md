## Multiobject：策略评分与种子筛选（多目标/多指标）

这个仓库用于对回测结果（CSV）进行**硬筛选 + 指标归一化 + 加权打分**，输出评分表 `Scored_Seeds.csv`，并进一步筛选 Top 策略、导出最优参数配置（JSON）。

### 功能概览

- **输入**：一份回测汇总 CSV（列名可通过 `COL_MAP` 适配）
- **处理**：
  - **硬筛选**：例如“超额收益为正”、可选“IC 为正”、可选“高于中位数”等
  - **归一化**：Min-Max 归一化；对“越小越好”的指标自动做 \(1-\text{norm}\) 反转
  - **多套权重配置**：`defensive/aggressive/balanced` 三种画像分别打分
- **输出**：
  - `Scored_Seeds.csv`：包含各画像得分列 `score_<profile>`
  - `best_config_<profile>.json`：导出某画像下排名第 N 的最优参数（由 `analyze_seeds.py` 生成）

### 文件结构

```
multiobject/
├── config.py              # 配置（含默认权重；可被 YAML 覆盖）
├── weights.yaml           # （可选）用 YAML 覆盖 WEIGHT_PROFILES（需要 pyyaml）
├── generate_scores.py     # 生成评分文件：Scored_Seeds.csv
├── analyze_seeds.py       # 分析评分文件、导出最优配置 JSON
├── Backtest_Results*.csv  # 输入数据（示例命名）
└── project.md             # 过程文档/说明（历史记录）
```

### 环境与依赖

- **Python**：建议 3.9+（3.8+ 一般也可）
- **依赖**：
  - 必需：`pandas`、`numpy`、`scikit-learn`
  - 可选（启用 YAML 配置）：`pyyaml`

安装示例：

```bash
pip install pandas numpy scikit-learn
# 如需使用 weights.yaml 覆盖权重配置，再安装：
pip install pyyaml
```

### 快速开始

1) 准备输入 CSV（默认文件名在 `config.py -> OUTPUT_CONFIG['input_file']`）

2) 生成评分文件：

```bash
python generate_scores.py
```

3) 分析评分结果并导出最优配置：

```bash
python analyze_seeds.py
```

### 配置说明（`config.py`）

- **`COL_MAP`**：将“标准指标名”映射到输入 CSV 的实际列名（例如把 `annual_return` 映射到你的列名）
- **`METRIC_DIRECTION`**：指标方向（`True=越大越好`，`False=越小越好`）
- **`WEIGHT_PROFILES`**：多套画像权重（每套权重和需为 1.0）
- **`FILTER_CONDITIONS`**：硬筛选开关/条件
- **`OUTPUT_CONFIG`**：输入/输出文件名、是否输出归一化中间列
- **`DISPLAY_COLS`**：分析脚本展示列

你可以直接运行下面命令快速检查权重合法性：

```bash
python config.py
```

### 使用 YAML 管理权重（推荐）

如果你希望把权重从代码里分离出来，直接编辑 `weights.yaml` 即可（仓库已提供示例，结构与默认 `WEIGHT_PROFILES` 等价）。

- **默认**：若根目录存在 `weights.yaml`，会自动加载并覆盖 `WEIGHT_PROFILES`
- **指定路径**：用环境变量 `WEIGHTS_YAML` 指向任意 YAML 文件

示例：

```bash
pip install pyyaml

# 使用仓库根目录 weights.yaml（默认会自动生效）
python generate_scores.py

# 或指定其他 YAML 路径（建议用绝对路径）
export WEIGHTS_YAML=/abs/path/to/weights.yaml
python generate_scores.py
```

### 输出文件说明

- **`Scored_Seeds.csv`**：评分结果（包含 `score_defensive/score_aggressive/score_balanced` 等列）
- **`best_config_<profile>.json`**：最优参数配置导出（由 `analyze_seeds.py` 生成）

### Git 忽略说明

仓库提供了 `.gitignore`，默认会忽略：

- **Python 运行产物**：`__pycache__/` 等
- **结果文件/大数据文件**：`Scored_Seeds.csv`、`Backtest_Results*.csv`、`best_config_*.json`

如果你希望把某些 CSV/JSON 纳入版本管理，请在 `.gitignore` 里删除对应规则。


