"""
策略评分系统 - 评分生成脚本
============================
读取回测结果，计算归一化分数和最终得分，输出 Scored_Seeds.csv
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from config import COL_MAP, METRIC_DIRECTION, WEIGHT_PROFILES, FILTER_CONDITIONS, OUTPUT_CONFIG


def load_data(file_path):
    """加载数据"""
    df = pd.read_csv(file_path)
    print(f"📂 加载数据: {len(df)} 条记录")
    return df


def apply_filters(df):
    """应用硬筛选条件"""
    df_filtered = df.copy()
    
    # 1. 超额收益为正
    if FILTER_CONDITIONS.get('excess_return_positive', True):
        col = COL_MAP['excess_return']
        if col in df_filtered.columns:
            before = len(df_filtered)
            df_filtered = df_filtered[df_filtered[col] > 0]
            print(f"🔍 正超额收益筛选: {before} → {len(df_filtered)}")
    
    # 2. IC 为正（可选）
    if FILTER_CONDITIONS.get('ic_positive', False):
        col = COL_MAP['ic']
        if col in df_filtered.columns:
            before = len(df_filtered)
            df_filtered = df_filtered[df_filtered[col] > 0]
            print(f"🔍 正IC筛选: {before} → {len(df_filtered)}")
    
    # 3. 中位数筛选（可选）
    for metric in FILTER_CONDITIONS.get('median_filter', []):
        col = COL_MAP.get(metric)
        if col and col in df_filtered.columns:
            median_val = df[col].median()
            before = len(df_filtered)
            df_filtered = df_filtered[df_filtered[col] >= median_val]
            print(f"🔍 {metric} >= 中位数({median_val:.4f}): {before} → {len(df_filtered)}")
    
    if len(df_filtered) == 0:
        raise ValueError("❌ 筛选后无数据，请放宽筛选条件！")
    
    return df_filtered


def normalize(series, higher_is_better=True):
    """Min-Max 归一化"""
    arr = series.values.reshape(-1, 1)
    if arr.max() == arr.min():
        return np.full(len(series), 0.5)
    norm = MinMaxScaler().fit_transform(arr).flatten()
    return norm if higher_is_better else (1 - norm)


def compute_normalized_scores(df):
    """计算各指标的归一化分数"""
    score_df = df.copy()
    
    for metric, higher_is_better in METRIC_DIRECTION.items():
        col = COL_MAP.get(metric)
        if col and col in score_df.columns:
            score_df[f'{metric}_norm'] = normalize(score_df[col], higher_is_better)
            print(f"  ✓ {metric} 归一化完成")
    
    return score_df


def compute_final_scores(score_df):
    """计算各配置的最终得分"""
    for profile_key, profile in WEIGHT_PROFILES.items():
        weights = profile['weights']
        score = np.zeros(len(score_df))
        
        for metric, weight in weights.items():
            norm_col = f'{metric}_norm'
            if norm_col in score_df.columns:
                score += weight * score_df[norm_col]
        
        score_df[f'score_{profile_key}'] = score
        print(f"  ✓ {profile['name']} 得分计算完成")
    
    return score_df


def save_results(score_df):
    """保存结果"""
    output_file = OUTPUT_CONFIG['output_file']
    
    # 是否包含归一化列
    if OUTPUT_CONFIG.get('include_norm_cols', False):
        output_df = score_df
    else:
        output_df = score_df[[c for c in score_df.columns if not c.endswith('_norm')]]
    
    output_df.to_csv(output_file, index=False)
    print(f"\n💾 结果已保存至: {output_file}")
    print(f"   共 {len(output_df)} 条记录，{len(output_df.columns)} 个字段")


def main():
    """主函数"""
    print("=" * 60)
    print("策略评分系统 - 生成评分")
    print("=" * 60)
    
    # 1. 加载数据
    df = load_data(OUTPUT_CONFIG['input_file'])
    
    # 2. 硬筛选
    print("\n【硬筛选】")
    df_filtered = apply_filters(df)
    
    # 3. 归一化
    print("\n【归一化】")
    score_df = compute_normalized_scores(df_filtered)
    
    # 4. 计算得分
    print("\n【计算得分】")
    score_df = compute_final_scores(score_df)
    
    # 5. 保存结果
    save_results(score_df)
    
    print("\n✅ 完成！")


if __name__ == '__main__':
    main()

