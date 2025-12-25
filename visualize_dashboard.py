"""
策略评分系统 - 交互式可视化仪表板
==================================
通过滑块动态调整权重，实时查看 TopN 策略，点击查看详细配置
"""

import pandas as pd
import numpy as np
import argparse
from dash import Dash, html, dcc, Input, Output, State, callback
import plotly.express as px
import plotly.graph_objects as go
from sklearn.preprocessing import MinMaxScaler
from config import COL_MAP, METRIC_DIRECTION, DISPLAY_COLS, OUTPUT_CONFIG

# =============================================================================
# 全局配置
# =============================================================================
# 可调整的核心权重指标
ADJUSTABLE_WEIGHTS = {
    'max_drawdown': {'name': '最大回撤', 'default': 0.30, 'color': '#e74c3c'},
    'annual_return': {'name': '年化收益', 'default': 0.30, 'color': '#27ae60'},
    'sharpe': {'name': '夏普比率', 'default': 0.10, 'color': '#3498db'},
    'winning_rate': {'name': '胜率', 'default': 0.08, 'color': '#9b59b6'},
    'volatility': {'name': '波动率', 'default': 0.06, 'color': '#f39c12'},
    'ic': {'name': 'IC', 'default': 0.04, 'color': '#1abc9c'},
    'ric': {'name': 'RIC', 'default': 0.04, 'color': '#e67e22'},
    'icir': {'name': 'ICIR', 'default': 0.02, 'color': '#95a5a6'},
    'ricir': {'name': 'RICIR', 'default': 0.02, 'color': '#7f8c8d'},
    'turnover': {'name': '换手率', 'default': 0.04, 'color': '#34495e'},
}

# 散点图坐标轴选项
AXIS_OPTIONS = [
    {'label': '年化收益 (annual_return)', 'value': 'annual_return'},
    {'label': '最大回撤 (max_drawdown)', 'value': 'max_drawdown'},
    {'label': '夏普比率 (sharpe)', 'value': 'sharpe'},
    {'label': '胜率 (winning_rate)', 'value': 'winning_rate_cumulant'},
    {'label': '波动率 (volatility)', 'value': 'volatility'},
    {'label': 'IC', 'value': 'Test_IC'},
    {'label': 'RIC', 'value': 'Test_RIC'},
    {'label': 'ICIR', 'value': 'Test_ICIR'},
    {'label': 'RICIR', 'value': 'Test_RICIR'},
    {'label': '换手率 (turnover)', 'value': 'annual_turnover'},
]


# =============================================================================
# 数据处理函数
# =============================================================================
def load_data(file_path=None):
    """加载回测数据"""
    if file_path is None:
        file_path = OUTPUT_CONFIG['input_file']
    df = pd.read_csv(file_path)
    # 筛选超额收益为正
    col = COL_MAP['excess_return']
    if col in df.columns:
        df = df[df[col] > 0].copy()
    return df


def normalize(series, higher_is_better=True):
    """Min-Max 归一化"""
    arr = series.values.reshape(-1, 1)
    if arr.max() == arr.min():
        return np.full(len(series), 0.5)
    norm = MinMaxScaler().fit_transform(arr).flatten()
    return norm if higher_is_better else (1 - norm)


def compute_scores(df, weights):
    """根据权重计算综合得分"""
    score_df = df.copy()
    
    # 归一化各指标
    for metric, higher_is_better in METRIC_DIRECTION.items():
        col = COL_MAP.get(metric)
        if col and col in score_df.columns:
            score_df[f'{metric}_norm'] = normalize(score_df[col], higher_is_better)
    
    # 计算加权得分
    score = np.zeros(len(score_df))
    for metric, weight in weights.items():
        norm_col = f'{metric}_norm'
        if norm_col in score_df.columns:
            score += weight * score_df[norm_col]
    
    score_df['dynamic_score'] = score
    return score_df


def get_top_n(df, n=10):
    """获取得分最高的 N 个策略"""
    return df.nlargest(n, 'dynamic_score')


# =============================================================================
# Dash 应用
# =============================================================================
app = Dash(__name__)
app.title = "策略评分可视化"

# 注意：避免在 import 时读取 CSV（例如 debug/reloader 或被其他模块 import 时会导致重复加载/重复打印）
# 在 __main__ 中解析命令行参数后再初始化。
df_raw = None
# 高亮显示 / 表格展示的 Top N（可通过命令行 --top-n 修改）
TOP_N = 10

# =============================================================================
# 布局
# =============================================================================
app.layout = html.Div([
    # 标题
    html.Div([
        html.H1("🎯 策略评分交互式仪表板", 
                style={'textAlign': 'center', 'color': '#2c3e50', 'marginBottom': '5px'}),
        html.P("动态调整权重，实时查看 Top 策略表现",
               style={'textAlign': 'center', 'color': '#7f8c8d', 'marginTop': '0'}),
    ], style={'backgroundColor': '#ecf0f1', 'padding': '20px', 'borderRadius': '10px', 'marginBottom': '20px'}),
    
    # 主体布局：左侧控制面板 + 右侧图表
    html.Div([
        # 左侧：权重控制面板
        html.Div([
            html.H3("⚙️ 权重调节", style={'color': '#2c3e50', 'marginBottom': '15px'}),
            html.P("调整各指标权重（自动归一化为 100%）", 
                   style={'color': '#7f8c8d', 'fontSize': '12px', 'marginBottom': '20px'}),
            
            # 快捷预设按钮
            html.Div([
                html.Button("🛡️ 防守型", id='preset-defensive', n_clicks=0,
                           style={'marginRight': '10px', 'padding': '8px 15px', 
                                  'backgroundColor': '#e74c3c', 'color': 'white', 
                                  'border': 'none', 'borderRadius': '5px', 'cursor': 'pointer'}),
                html.Button("⚖️ 平衡型", id='preset-balanced', n_clicks=0,
                           style={'marginRight': '10px', 'padding': '8px 15px',
                                  'backgroundColor': '#3498db', 'color': 'white',
                                  'border': 'none', 'borderRadius': '5px', 'cursor': 'pointer'}),
                html.Button("🚀 进攻型", id='preset-aggressive', n_clicks=0,
                           style={'padding': '8px 15px',
                                  'backgroundColor': '#27ae60', 'color': 'white',
                                  'border': 'none', 'borderRadius': '5px', 'cursor': 'pointer'}),
            ], style={'marginBottom': '25px', 'textAlign': 'center'}),
            
            # 权重滑块
            html.Div([
                html.Div([
                    html.Label(f"{info['name']}", 
                              style={'color': info['color'], 'fontWeight': 'bold', 'fontSize': '13px'}),
                    dcc.Slider(
                        id=f'weight-{metric}',
                        min=0, max=50, step=1,
                        value=int(info['default'] * 100),
                        marks={0: '0%', 25: '25%', 50: '50%'},
                        tooltip={"placement": "right", "always_visible": False},
                    ),
                ], style={'marginBottom': '15px'})
                for metric, info in ADJUSTABLE_WEIGHTS.items()
            ]),
            
            # 当前权重显示
            html.Div(id='weight-display', 
                    style={'marginTop': '20px', 'padding': '15px', 
                           'backgroundColor': '#f8f9fa', 'borderRadius': '8px',
                           'fontSize': '12px'}),
            
        ], style={'width': '280px', 'padding': '20px', 'backgroundColor': 'white',
                  'borderRadius': '10px', 'boxShadow': '0 2px 10px rgba(0,0,0,0.1)',
                  'marginRight': '20px', 'height': 'fit-content'}),
        
        # 右侧：图表区域
        html.Div([
            # 坐标轴选择
            html.Div([
                html.Div([
                    html.Label("X 轴:", style={'fontWeight': 'bold', 'marginRight': '10px'}),
                    dcc.Dropdown(
                        id='x-axis-select',
                        options=AXIS_OPTIONS,
                        value='annual_return',
                        clearable=False,
                        style={'width': '200px'}
                    ),
                ], style={'display': 'flex', 'alignItems': 'center', 'marginRight': '30px'}),
                html.Div([
                    html.Label("Y 轴:", style={'fontWeight': 'bold', 'marginRight': '10px'}),
                    dcc.Dropdown(
                        id='y-axis-select',
                        options=AXIS_OPTIONS,
                        value='max_drawdown',
                        clearable=False,
                        style={'width': '200px'}
                    ),
                ], style={'display': 'flex', 'alignItems': 'center'}),
            ], style={'display': 'flex', 'marginBottom': '20px', 'padding': '15px',
                      'backgroundColor': 'white', 'borderRadius': '10px',
                      'boxShadow': '0 2px 10px rgba(0,0,0,0.1)'}),
            
            # 散点图
            html.Div([
                dcc.Graph(id='scatter-plot', style={'height': '500px'}),
            ], style={'backgroundColor': 'white', 'borderRadius': '10px',
                      'boxShadow': '0 2px 10px rgba(0,0,0,0.1)', 'padding': '10px',
                      'marginBottom': '20px'}),
            
            # 策略详情面板
            html.Div([
                html.H4("📋 策略详情（点击图中的点查看）", 
                       style={'color': '#2c3e50', 'marginBottom': '15px'}),
                html.Div(id='strategy-detail',
                        style={'padding': '15px', 'backgroundColor': '#f8f9fa',
                               'borderRadius': '8px', 'minHeight': '150px'}),
            ], style={'backgroundColor': 'white', 'borderRadius': '10px',
                      'boxShadow': '0 2px 10px rgba(0,0,0,0.1)', 'padding': '20px'}),
            
        ], style={'flex': '1'}),
        
    ], style={'display': 'flex', 'alignItems': 'flex-start'}),
    
    # 底部：TopN 排行榜
    html.Div([
        html.H3("🏆 Top 策略排行榜", style={'color': '#2c3e50', 'marginBottom': '15px'}),
        html.Div(id='top10-table'),
    ], style={'marginTop': '20px', 'backgroundColor': 'white', 'borderRadius': '10px',
              'boxShadow': '0 2px 10px rgba(0,0,0,0.1)', 'padding': '20px'}),
    
], style={'padding': '30px', 'backgroundColor': '#f5f6fa', 'minHeight': '100vh',
          'fontFamily': '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial'})


# =============================================================================
# 回调函数
# =============================================================================
@callback(
    [Output(f'weight-{metric}', 'value') for metric in ADJUSTABLE_WEIGHTS.keys()],
    [Input('preset-defensive', 'n_clicks'),
     Input('preset-balanced', 'n_clicks'),
     Input('preset-aggressive', 'n_clicks')],
    prevent_initial_call=True
)
def apply_preset(n_def, n_bal, n_agg):
    """应用预设权重"""
    from dash import ctx
    
    presets = {
        'preset-defensive': {
            'max_drawdown': 35, 'annual_return': 25, 'sharpe': 8, 'winning_rate': 10,
            'volatility': 8, 'ic': 4, 'ric': 4, 'icir': 2, 'ricir': 2, 'turnover': 2
        },
        'preset-balanced': {
            'max_drawdown': 30, 'annual_return': 30, 'sharpe': 10, 'winning_rate': 8,
            'volatility': 6, 'ic': 4, 'ric': 4, 'icir': 2, 'ricir': 2, 'turnover': 4
        },
        'preset-aggressive': {
            'max_drawdown': 25, 'annual_return': 35, 'sharpe': 10, 'winning_rate': 8,
            'volatility': 6, 'ic': 4, 'ric': 4, 'icir': 2, 'ricir': 2, 'turnover': 4
        },
    }
    
    triggered_id = ctx.triggered_id
    if triggered_id in presets:
        preset = presets[triggered_id]
        return [preset[metric] for metric in ADJUSTABLE_WEIGHTS.keys()]
    
    return [ADJUSTABLE_WEIGHTS[m]['default'] * 100 for m in ADJUSTABLE_WEIGHTS.keys()]


@callback(
    [Output('scatter-plot', 'figure'),
     Output('weight-display', 'children'),
     Output('top10-table', 'children')],
    [Input(f'weight-{metric}', 'value') for metric in ADJUSTABLE_WEIGHTS.keys()] +
    [Input('x-axis-select', 'value'),
     Input('y-axis-select', 'value')]
)
def update_visualization(*args):
    """更新可视化"""
    if df_raw is None or len(df_raw) == 0:
        fig = go.Figure()
        fig.update_layout(
            title=dict(text="未加载到可用数据，请检查输入 CSV", x=0.5),
            template='plotly_white'
        )
        weight_display = html.Div([
            html.Strong("当前权重配置:", style={'display': 'block', 'marginBottom': '10px'}),
            html.P("未加载数据，无法计算得分。", style={'color': '#7f8c8d', 'margin': 0}),
        ])
        table = html.Div("未加载数据，无法展示 Top 策略。", style={'color': '#7f8c8d'})
        return fig, weight_display, table

    # TopN（默认 10，可通过命令行参数设置）
    try:
        top_n = int(TOP_N)
    except Exception:
        top_n = 10
    top_n = max(1, top_n)

    # 解析参数
    weight_values = args[:len(ADJUSTABLE_WEIGHTS)]
    x_col, y_col = args[-2], args[-1]
    
    # 构建权重字典（归一化）
    raw_weights = {metric: val for metric, val in zip(ADJUSTABLE_WEIGHTS.keys(), weight_values)}
    total = sum(raw_weights.values())
    if total == 0:
        total = 1
    weights = {k: v / total for k, v in raw_weights.items()}
    
    # 计算得分
    df_scored = compute_scores(df_raw, weights)
    top_strategies = get_top_n(df_scored, top_n)
    
    # 创建散点图
    fig = go.Figure()
    
    # 所有点（灰色）
    fig.add_trace(go.Scatter(
        x=df_scored[x_col],
        y=df_scored[y_col],
        mode='markers',
        marker=dict(size=6, color='#bdc3c7', opacity=0.5),
        name='其他策略',
        customdata=df_scored.index.to_list(),
        hoverinfo='skip',
        showlegend=True
    ))
    
    # Top N 点（彩色，大小根据排名）
    # 说明：px.colors.qualitative.Set1 只有 9 种颜色，直接用 colors[i] 会在 Top10 时越界。
    # 这里改成使用颜色数量更充足的 Set3，并用取模确保永不越界。
    palette = px.colors.qualitative.Set3
    if not palette:
        palette = px.colors.qualitative.Plotly
    if not palette:
        palette = ['#3498db']
    show_rank_legend = top_n <= 15
    for i, (idx, row) in enumerate(top_strategies.iterrows()):
        rank_color = palette[i % len(palette)]
        seed_val = None
        if 'Seed' in row and pd.notna(row['Seed']):
            try:
                seed_val = int(row['Seed'])
            except Exception:
                seed_val = row['Seed']

        # 图例里加入唯一 id，避免同一 Seed 多行导致显示/点击时看不出差异
        legend_name = f"#{i+1} id={int(idx)}"
        if seed_val is not None:
            legend_name += f" Seed={seed_val}"

        fig.add_trace(go.Scatter(
            x=[row[x_col]],
            y=[row[y_col]],
            mode='markers+text',
            marker=dict(size=max(8, 18 - i), color=rank_color,
                       line=dict(width=2, color='white')),
            text=[str(i + 1)],
            textposition='middle center',
            textfont=dict(size=9, color='white', family='Arial Black'),
            name=legend_name,
            customdata=[[
                int(idx),  # 唯一行索引（用于点击定位）
                seed_val,
                float(row.get('dynamic_score', np.nan)),
                row.get('D_model', None),
                row.get('LR', None),
                row.get('Dropout', None),
                row.get('top_k', None),
                row.get('n_drop', None),
                row.get('hold_p', None),
            ]],
            hovertemplate=(
                "<b>排名 #%{text}</b><br>"
                "id: %{customdata[0]}<br>"
                "Seed: %{customdata[1]}<br>"
                f"<b>{x_col}</b>: %{{x:.4f}}<br>"
                f"<b>{y_col}</b>: %{{y:.4f}}<br>"
                "<b>综合得分</b>: %{customdata[2]:.4f}<br>"
                "<extra></extra>"
            ),
            showlegend=show_rank_legend
        ))
    
    # 获取坐标轴标签
    x_label = next((opt['label'] for opt in AXIS_OPTIONS if opt['value'] == x_col), x_col)
    y_label = next((opt['label'] for opt in AXIS_OPTIONS if opt['value'] == y_col), y_col)
    
    fig.update_layout(
        title=dict(text=f"策略分布（Top {top_n} 高亮显示）", x=0.5, font=dict(size=16)),
        xaxis_title=x_label,
        yaxis_title=y_label,
        template='plotly_white',
        legend=dict(
            orientation='v',
            yanchor='top',
            y=0.99,
            xanchor='left',
            x=1.02,
            font=dict(size=10)
        ),
        margin=dict(r=180),
        hovermode='closest'
    )
    
    # 权重显示
    weight_display = html.Div([
        html.Strong("当前权重配置:", style={'display': 'block', 'marginBottom': '10px'}),
        html.Div([
            html.Span(f"{ADJUSTABLE_WEIGHTS[m]['name']}: {weights[m]:.1%}", 
                     style={'display': 'inline-block', 'marginRight': '15px', 'marginBottom': '5px',
                            'backgroundColor': ADJUSTABLE_WEIGHTS[m]['color'], 'color': 'white',
                            'padding': '2px 8px', 'borderRadius': '3px', 'fontSize': '11px'})
            for m in ADJUSTABLE_WEIGHTS.keys()
        ])
    ])
    
    # Top N 表格
    table_header = html.Tr([
        html.Th("排名", style={'padding': '10px', 'backgroundColor': '#3498db', 'color': 'white'}),
        html.Th("Seed", style={'padding': '10px', 'backgroundColor': '#3498db', 'color': 'white'}),
        html.Th("D_model", style={'padding': '10px', 'backgroundColor': '#3498db', 'color': 'white'}),
        html.Th("LR", style={'padding': '10px', 'backgroundColor': '#3498db', 'color': 'white'}),
        html.Th("年化收益", style={'padding': '10px', 'backgroundColor': '#3498db', 'color': 'white'}),
        html.Th("最大回撤", style={'padding': '10px', 'backgroundColor': '#3498db', 'color': 'white'}),
        html.Th("夏普", style={'padding': '10px', 'backgroundColor': '#3498db', 'color': 'white'}),
        html.Th("胜率", style={'padding': '10px', 'backgroundColor': '#3498db', 'color': 'white'}),
        html.Th("综合得分", style={'padding': '10px', 'backgroundColor': '#3498db', 'color': 'white'}),
    ])
    
    table_rows = []
    for i, (idx, row) in enumerate(top_strategies.iterrows()):
        rank_color = palette[i % len(palette)]
        bg_color = '#f8f9fa' if i % 2 == 0 else 'white'
        table_rows.append(html.Tr([
            html.Td(f"#{i+1}", style={'padding': '10px', 'fontWeight': 'bold', 'color': rank_color}),
            html.Td(int(row['Seed']), style={'padding': '10px'}),
            html.Td(row.get('D_model', 'N/A'), style={'padding': '10px'}),
            html.Td(f"{row.get('LR', 'N/A')}", style={'padding': '10px'}),
            html.Td(f"{row['annual_return']:.2%}", style={'padding': '10px', 'color': '#27ae60' if row['annual_return'] > 0 else '#e74c3c'}),
            html.Td(f"{row['max_drawdown']:.2%}", style={'padding': '10px', 'color': '#e74c3c'}),
            html.Td(f"{row['sharpe']:.3f}", style={'padding': '10px'}),
            html.Td(f"{row['winning_rate_cumulant']:.2%}", style={'padding': '10px'}),
            html.Td(f"{row['dynamic_score']:.4f}", style={'padding': '10px', 'fontWeight': 'bold', 'color': '#3498db'}),
        ], style={'backgroundColor': bg_color}))
    
    table = html.Table(
        [html.Thead(table_header), html.Tbody(table_rows)],
        style={'width': '100%', 'borderCollapse': 'collapse', 'textAlign': 'center'}
    )
    
    return fig, weight_display, table


@callback(
    Output('strategy-detail', 'children'),
    Input('scatter-plot', 'clickData'),
    [State(f'weight-{metric}', 'value') for metric in ADJUSTABLE_WEIGHTS.keys()]
)
def display_strategy_detail(clickData, *weight_values):
    """点击显示策略详情"""
    if df_raw is None or len(df_raw) == 0:
        return html.P("未加载到可用数据，请检查输入 CSV。", style={'color': '#7f8c8d'})
    if clickData is None:
        return html.P("👆 点击图中的点查看该策略的详细信息", 
                     style={'color': '#7f8c8d', 'textAlign': 'center', 'marginTop': '50px'})
    
    # 获取点击的点信息
    point = clickData['points'][0]

    # 从 customdata 中提取唯一行索引（灰点：customdata 是标量；Top10：customdata 是列表，首位为行索引）
    if 'customdata' not in point or point['customdata'] is None:
        return html.P("未读取到点的标识信息，请点击图中的点重试。", style={'color': '#7f8c8d'})

    cd = point['customdata']
    row_idx = cd[0] if isinstance(cd, (list, tuple)) and len(cd) > 0 else cd
    try:
        row_idx = int(row_idx)
    except Exception:
        return html.P("点的标识信息解析失败，请点击图中的点重试。", style={'color': '#7f8c8d'})

    # 重新计算得分以获取完整数据
    raw_weights = {metric: val for metric, val in zip(ADJUSTABLE_WEIGHTS.keys(), weight_values)}
    total = sum(raw_weights.values())
    if total == 0:
        total = 1
    weights = {k: v / total for k, v in raw_weights.items()}
    df_scored = compute_scores(df_raw, weights)

    if row_idx not in df_scored.index:
        return html.P("未找到该点对应的数据行（可能是数据已刷新），请重新点击。", style={'color': '#7f8c8d'})

    strategy = df_scored.loc[row_idx]
    seed_val = strategy.get('Seed', None)

    return html.Div([
            html.Div([
                html.H4(
                    f"🎯 id = {row_idx}" + (f" | Seed = {int(seed_val)}" if pd.notna(seed_val) else ""),
                    style={'color': '#2c3e50', 'marginBottom': '15px'}
                ),
            ]),
            html.Div([
                # 配置参数
                html.Div([
                    html.H5("📐 模型配置", style={'color': '#3498db', 'marginBottom': '10px'}),
                    html.P(f"D_model: {strategy.get('D_model', 'N/A')}"),
                    html.P(f"Learning Rate: {strategy.get('LR', 'N/A')}"),
                    html.P(f"Dropout: {strategy.get('Dropout', 'N/A')}"),
                    html.P(f"top_k: {strategy.get('top_k', 'N/A')}"),
                    html.P(f"n_drop: {strategy.get('n_drop', 'N/A')}"),
                    html.P(f"hold_p: {strategy.get('hold_p', 'N/A')}"),
                ], style={'flex': '1', 'marginRight': '30px'}),
                
                # 收益指标
                html.Div([
                    html.H5("💰 收益指标", style={'color': '#27ae60', 'marginBottom': '10px'}),
                    html.P(f"年化收益: {strategy['annual_return']:.2%}"),
                    html.P(f"总收益: {strategy.get('total_return', 0):.2%}"),
                    html.P(f"超额收益: {strategy.get('qlib_annual_excess_return', 0):.2%}"),
                    html.P(f"Alpha: {strategy.get('alpha', 0):.4f}"),
                ], style={'flex': '1', 'marginRight': '30px'}),
                
                # 风险指标
                html.Div([
                    html.H5("⚠️ 风险指标", style={'color': '#e74c3c', 'marginBottom': '10px'}),
                    html.P(f"最大回撤: {strategy['max_drawdown']:.2%}"),
                    html.P(f"波动率: {strategy['volatility']:.2%}"),
                    html.P(f"夏普比率: {strategy['sharpe']:.3f}"),
                    html.P(f"换手率: {strategy.get('annual_turnover', 0):.1f}"),
                ], style={'flex': '1', 'marginRight': '30px'}),
                
                # 预测指标
                html.Div([
                    html.H5("📊 预测能力", style={'color': '#9b59b6', 'marginBottom': '10px'}),
                    html.P(f"IC: {strategy.get('Test_IC', 0):.4f}"),
                    html.P(f"ICIR: {strategy.get('Test_ICIR', 0):.4f}"),
                    html.P(f"RIC: {strategy.get('Test_RIC', 0):.4f}"),
                    html.P(f"RICIR: {strategy.get('Test_RICIR', 0):.4f}"),
                ], style={'flex': '1'}),
            ], style={'display': 'flex', 'flexWrap': 'wrap'}),
            
            html.Div([
                html.Hr(style={'margin': '20px 0'}),
                html.P(f"🏆 综合得分: {strategy['dynamic_score']:.4f}", 
                      style={'fontSize': '18px', 'fontWeight': 'bold', 'color': '#3498db'}),
            ])
        ])


# =============================================================================
# 运行服务器
# =============================================================================
if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description="策略评分系统 - 交互式可视化仪表板（支持通过命令行指定输入 CSV）"
    )
    parser.add_argument(
        "--input",
        "-i",
        default=OUTPUT_CONFIG["input_file"],
        help="回测汇总 CSV 路径（默认读取 config.py -> OUTPUT_CONFIG['input_file']）",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="服务监听地址（默认 127.0.0.1）",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8050,
        help="服务端口（默认 8050）",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        default=False,
        help="是否开启 Dash debug（默认关闭，避免热重载导致脚本执行两次）",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=10,
        help="高亮显示与排行榜展示的 Top N（默认 10）",
    )
    args = parser.parse_args()

    # 初始化数据（避免在 import 时读取文件）
    df_raw = load_data(args.input)
    if args.top_n <= 0:
        raise ValueError("--top-n 必须为正整数")
    TOP_N = args.top_n

    print("=" * 60)
    print("🚀 启动策略评分可视化仪表板")
    print("=" * 60)
    print(f"📂 数据文件: {args.input}")
    print(f"📊 共加载 {len(df_raw)} 条策略记录")
    print(f"🏆 Top N: {TOP_N}")
    print(f"\n🌐 请在浏览器中访问: http://{args.host}:{args.port}")
    print("   按 Ctrl+C 停止服务器\n")
    
    # Dash debug 模式默认会启用热重载，导致脚本执行两次；这里显式关闭 reloader，避免重复加载与重复打印
    try:
        app.run(debug=args.debug, host=args.host, port=args.port, use_reloader=False)
    except TypeError:
        # 兼容少数版本不支持 use_reloader 参数的情况
        app.run(debug=args.debug, host=args.host, port=args.port)

