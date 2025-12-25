"""
策略评分系统 - 分析脚本
========================
读取 Scored_Seeds.csv，筛选最优策略，导出配置
"""

import pandas as pd
import json
import argparse
from config import WEIGHT_PROFILES, DISPLAY_COLS, OUTPUT_CONFIG


def load_scored_data(file_path=None):
    """加载评分数据"""
    if file_path is None:
        file_path = OUTPUT_CONFIG['output_file']
    df = pd.read_csv(file_path)
    print(f"📂 加载评分数据: {len(df)} 条记录")
    return df


def get_display_cols(df):
    """获取可用的展示列"""
    return [c for c in DISPLAY_COLS if c in df.columns]


def show_top_strategies(df, profile_key, top_n=5):
    """展示某配置的 Top N 策略"""
    profile = WEIGHT_PROFILES[profile_key]
    score_col = f'score_{profile_key}'
    
    print(f"\n{'='*70}")
    print(f"{profile['name']}")
    print(f"说明: {profile['description']}")
    print(f"核心权重: 回撤={profile['weights']['max_drawdown']:.0%}, "
          f"收益={profile['weights']['annual_return']:.0%}")
    print('='*70)
    
    top = df.nlargest(top_n, score_col).copy()
    top['Score'] = top[score_col].round(4)
    
    display_cols = ['Score'] + get_display_cols(df)
    print(top[display_cols].to_string(index=False))
    
    return top


def find_all_rounders(df, top_n=15):
    """找出全能选手（多个配置中都表现好的）"""
    print(f"\n{'='*70}")
    print("🏆 全能选手（所有配置都在 Top 15）")
    print('='*70)
    
    # 获取每个配置的 Top N
    top_sets = {}
    for profile_key in WEIGHT_PROFILES:
        score_col = f'score_{profile_key}'
        top_sets[profile_key] = set(df.nlargest(top_n, score_col).index)
    
    # 取交集
    all_rounders_idx = set.intersection(*top_sets.values())
    
    if all_rounders_idx:
        ar_df = df.loc[list(all_rounders_idx)].copy()
        
        # 用平均分排序
        score_cols = [f'score_{k}' for k in WEIGHT_PROFILES]
        ar_df['score_avg'] = ar_df[score_cols].mean(axis=1)
        ar_df = ar_df.sort_values('score_avg', ascending=False)
        ar_df['Score'] = ar_df['score_avg'].round(4)
        
        display_cols = ['Score'] + get_display_cols(df)
        print(ar_df[display_cols].head(10).to_string(index=False))
        
        return ar_df
    else:
        print("未找到全能选手，各配置最优策略差异较大")
        print("建议：根据市场判断选择对应配置的 Top 策略")
        return None


def export_best_config(df, profile_key='defensive', rank=1):
    """导出最优配置"""
    score_col = f'score_{profile_key}'
    best = df.nlargest(rank, score_col).iloc[rank-1]
    
    config = {
        'profile': profile_key,
        'rank': rank,
        'score': float(best[score_col]),
        'parameters': {
            'Seed': int(best['Seed']) if 'Seed' in best else None,
            'D_model': int(best['D_model']) if 'D_model' in best else None,
            'LR': float(best['LR']) if 'LR' in best else None,
            'Dropout': float(best['Dropout']) if 'Dropout' in best else None,
            'top_k': int(best['top_k']) if 'top_k' in best else None,
            'n_drop': int(best['n_drop']) if 'n_drop' in best else None,
        },
        'expected_performance': {
            'annual_return': f"{best['annual_return']:.2%}" if 'annual_return' in best else None,
            'max_drawdown': f"{best['max_drawdown']:.2%}" if 'max_drawdown' in best else None,
            'sharpe': float(best['sharpe']) if 'sharpe' in best else None,
        }
    }
    
    # 保存 JSON
    output_file = f'best_config_{profile_key}.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 最优配置已导出: {output_file}")
    print(json.dumps(config, indent=2, ensure_ascii=False))
    
    return config


def compare_strategies(df, indices):
    """对比多个策略"""
    print(f"\n{'='*70}")
    print("📊 策略对比")
    print('='*70)
    
    compare_df = df.loc[indices].copy()
    
    # 添加各配置得分
    for profile_key in WEIGHT_PROFILES:
        compare_df[f'{profile_key}_score'] = compare_df[f'score_{profile_key}'].round(4)
    
    display_cols = get_display_cols(df) + [f'{k}_score' for k in WEIGHT_PROFILES]
    print(compare_df[display_cols].to_string(index=True))


def interactive_analysis(df):
    """交互式分析"""
    print("\n" + "="*70)
    print("📋 分析菜单")
    print("="*70)
    print("1. 查看防守型 Top 5")
    print("2. 查看进攻型 Top 5")
    print("3. 查看平衡型 Top 5")
    print("4. 查看全能选手")
    print("5. 导出最优配置 (JSON)")
    print("6. 自定义筛选")
    print("0. 退出")
    
    while True:
        choice = input("\n请选择 [0-6]: ").strip()
        
        if choice == '1':
            show_top_strategies(df, 'defensive', 5)
        elif choice == '2':
            show_top_strategies(df, 'aggressive', 5)
        elif choice == '3':
            show_top_strategies(df, 'balanced', 5)
        elif choice == '4':
            find_all_rounders(df)
        elif choice == '5':
            profile = input("选择配置 [defensive/aggressive/balanced]: ").strip()
            if profile in WEIGHT_PROFILES:
                export_best_config(df, profile)
            else:
                print("无效配置")
        elif choice == '6':
            custom_filter(df)
        elif choice == '0':
            print("👋 再见！")
            break
        else:
            print("无效选择")


def custom_filter(df):
    """自定义筛选"""
    print("\n【自定义筛选】")
    
    try:
        min_return = float(input("最小年化收益 (如 0.3 表示 30%): ") or 0)
        max_drawdown = float(input("最大回撤 (如 -0.1 表示 -10%): ") or -1)
        min_sharpe = float(input("最小夏普比率 (如 1.5): ") or 0)
        
        filtered = df[
            (df['annual_return'] >= min_return) &
            (df['max_drawdown'] >= max_drawdown) &
            (df['sharpe'] >= min_sharpe)
        ]
        
        print(f"\n符合条件: {len(filtered)} 条")
        
        if len(filtered) > 0:
            filtered = filtered.sort_values('score_defensive', ascending=False)
            display_cols = get_display_cols(df)
            print(filtered[display_cols].head(10).to_string(index=False))
    
    except ValueError:
        print("输入格式错误")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="策略评分系统 - 分析工具（支持通过命令行指定评分表 CSV）"
    )
    parser.add_argument(
        "--input",
        "-i",
        default=OUTPUT_CONFIG["output_file"],
        help="评分表 CSV 路径（默认读取 config.py -> OUTPUT_CONFIG['output_file']）",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=5,
        help="每个画像展示的 Top N（默认 5）",
    )
    parser.add_argument(
        "--export-profile",
        default="defensive",
        choices=list(WEIGHT_PROFILES.keys()),
        help="导出最优配置时使用的画像（默认 defensive）",
    )
    parser.add_argument(
        "--export-rank",
        type=int,
        default=1,
        help="导出第几名的配置（默认 1）",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("策略评分系统 - 分析工具")
    print("=" * 60)
    
    # 加载数据
    df = load_scored_data(args.input)
    
    # 展示各配置 Top 5
    for profile_key in WEIGHT_PROFILES:
        show_top_strategies(df, profile_key, args.top_n)
    
    # 找全能选手
    find_all_rounders(df)
    
    # 导出防守型最优配置
    export_best_config(df, args.export_profile, rank=args.export_rank)
    
    # 可选：进入交互模式
    # interactive_analysis(df)


if __name__ == '__main__':
    main()

