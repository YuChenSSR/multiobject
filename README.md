# Multiobject：策略评分与种子筛选（多目标/多指标）

这个仓库用于对回测结果（CSV）进行**硬筛选 + 指标归一化 + 加权打分**，输出评分表 `Scored_Seeds.csv`，并进一步筛选 Top 策略、导出最优参数配置（JSON）。

## 快速上手

在项目根目录执行（第一次使用建议新建虚拟环境）：

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 1) 生成评分表（离线、可落盘）

```bash
python generate_scores.py --input Backtest_Results_new1.csv --output Scored_Seeds.csv
```

### 2) 分析并导出最优配置（JSON）

```bash
python analyze_seeds.py --input Scored_Seeds.csv --top-n 5 --export-profile defensive --export-rank 1
```

### 3) 启动交互式可视化（动态调权、实时看 TopN）

```bash
python visualize_dashboard.py --input Backtest_Results_new1.csv --top-n 20 --port 8050
```

浏览器打开：`http://127.0.0.1:8050`

### 可视化怎么用（最重要的 4 件事）

- **调权重**：左侧滑块会实时重算内存中的 `dynamic_score`（不会写 CSV，也不会重新回测）
- **选坐标轴**：上方下拉框切换 X/Y 轴指标观察分布
- **看 TopN**：图上彩色点是当前权重下的 TopN；底部表格同步刷新
- **点选看详情**：点击任意点，下方面板会显示该点对应的**唯一配置**（即使同一个 Seed 有多条组合也能区分）

## 功能概览

- **输入**：一份回测汇总 CSV（列名可通过 `COL_MAP` 适配）
- **处理**：
  - **硬筛选**：例如“超额收益为正”、可选“IC 为正”、可选“高于中位数”等
  - **归一化**：Min-Max 归一化；对“越小越好”的指标自动做 \(1-\text{norm}\) 反转
  - **多套权重配置**：`defensive/aggressive/balanced` 三种画像分别打分
- **输出**：
  - `Scored_Seeds.csv`：包含各画像得分列 `score_<profile>`
  - `best_config_<profile>.json`：导出某画像下排名第 N 的最优参数（由 `analyze_seeds.py` 生成）

## 文件结构

```text
multiobject/
├── config.py                 # 配置（列名映射/指标方向/筛选条件/默认权重；可被 YAML 覆盖）
├── weights.yaml              # （可选）用 YAML 覆盖 WEIGHT_PROFILES（需要 PyYAML）
├── requirements.txt          # 依赖列表（含可视化仪表板依赖）
├── generate_scores.py        # 生成评分文件：Scored_Seeds.csv
├── analyze_seeds.py          # 分析评分文件、导出最优配置 JSON
├── visualize_dashboard.py    # 交互式可视化：动态调权 + TopN 点击查看详情（--top-n）
├── Backtest_Results*.csv     # 输入数据（示例命名）
└── Scored_Seeds.csv          # 输出评分表（由 generate_scores.py 生成）
```

## 环境与依赖

- **Python**：建议 3.9+
- **推荐方式**：使用 `venv` 创建虚拟环境，并通过 `requirements.txt` 安装依赖（包含可视化仪表板所需的 `dash/plotly`）。

```bash
# 在项目根目录（本仓库根目录）执行：
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

说明：

- `venv/` 已在 `.gitignore` 中默认忽略（不会被提交到仓库）

## 快速开始

**步骤 1：激活虚拟环境**（如尚未创建请先按上节创建）：

```bash
source venv/bin/activate
```

**步骤 2：准备输入 CSV**（默认文件名在 `config.py -> OUTPUT_CONFIG['input_file']`，当前默认是 `Backtest_Results_new1.csv`）

**步骤 3：生成评分文件**：

```bash
python generate_scores.py
```

如需用命令行指定输入/输出文件（无需修改 `config.py`）：

```bash
python generate_scores.py --input Backtest_Results_new1.csv --output Scored_Seeds.csv
```

**步骤 4：分析评分结果并导出最优配置**：

```bash
python analyze_seeds.py
```

如需指定评分表路径、TopN 展示数量、以及导出的画像/名次：

```bash
python analyze_seeds.py --input Scored_Seeds.csv --top-n 10 --export-profile aggressive --export-rank 3
```

## 交互式可视化仪表板（动态调权 + TopN 点击查看）

该仪表板支持：

- **滑块动态调权**：例如调整“最大回撤/年化收益”的相对权重（会自动归一化为 100%）
- **散点图可切换坐标轴**：自由选择 X/Y 轴展示不同指标
- **TopN 高亮**：综合得分最高的 N 个策略高亮显示并编号（默认 N=10，可通过 `--top-n` 设置）
- **点击查看详情**：点击图中的点，显示该策略的配置参数与关键结果（同一 Seed 的不同参数组合也可正确区分）

启动方式：

```bash
source venv/bin/activate
python visualize_dashboard.py
```

如需用命令行指定输入 CSV / TopN / 端口：

```bash
python visualize_dashboard.py --input Backtest_Results_new1.csv --top-n 20 --port 8050
```

浏览器访问：`http://127.0.0.1:8050`

数据与打分逻辑：

- 仪表板读取 `config.py -> OUTPUT_CONFIG['input_file']` 对应的输入 CSV（与 `generate_scores.py` 使用同一份输入配置）
- 使用 `config.py` 中的 `COL_MAP` / `METRIC_DIRECTION` 对指标做 Min-Max 归一化，并按滑块权重计算综合得分 `dynamic_score`

## 配置说明（`config.py`）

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

## 使用 YAML 管理权重（推荐）

如果你希望把权重从代码里分离出来，直接编辑 `weights.yaml` 即可（仓库已提供示例，结构与默认 `WEIGHT_PROFILES` 等价）。

- **默认**：若根目录存在 `weights.yaml`，会自动加载并覆盖 `WEIGHT_PROFILES`
- **指定路径**：用环境变量 `WEIGHTS_YAML` 指向任意 YAML 文件

示例：

```bash
pip install pyyaml

# 使用仓库根目录 weights.yaml（默认会自动生效）
python generate_scores.py

# 或指定其他 YAML 路径（支持相对路径：相对于项目根目录/config.py 所在目录解析）
export WEIGHTS_YAML=./path/to/weights.yaml
python generate_scores.py
```

## 输出文件说明

- **`Scored_Seeds.csv`**：评分结果（包含 `score_defensive/score_aggressive/score_balanced` 等列）
- **`best_config_<profile>.json`**：最优参数配置导出（由 `analyze_seeds.py` 生成）

## Git 忽略说明

仓库提供了 `.gitignore`，默认会忽略：

- **虚拟环境**：`venv/`、`.venv/` 等
- **Python 运行产物**：`__pycache__/` 等
- **结果文件/大数据文件**：`Scored_Seeds.csv`、`Backtest_Results*.csv`、`best_config_*.json`

如果你希望把某些 CSV/JSON 纳入版本管理，请在 `.gitignore` 里删除对应规则。
