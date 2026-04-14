import pandas as pd
from pathlib import Path
from visualization.property_plots import (
    plot_property_distribution,
    plot_correlation_heatmap,
    plot_drug_like_radar,
    plot_scatter_matrix
)
from config import FIGURE_DIR, REPORT_DIR, DESCRIPTORS
from utils.logger import log

from compound_profiler.config import FIGURE_FORMAT


def generate_full_report(df: pd.DataFrame, compound_class: str):
    """
    生成完整性质报告
    """
    log.info("📋 Generating comprehensive property report...")

    # 1. 统计摘要
    summary_file = REPORT_DIR / f"{compound_class}_summary.txt"
    with summary_file.open("w", encoding="utf-8") as f:
        f.write(f"{'=' * 60}\n")
        f.write(f"Compound Property Analysis Report\n")
        f.write(f"Compound Class: {compound_class}\n")
        f.write(f"{'=' * 60}\n\n")

        f.write(f"Total Compounds: {len(df)}\n")
        f.write(f"Lipinski Pass: {df['Lipinski_Pass'].sum()} ({df['Lipinski_Pass'].mean() * 100:.1f}%)\n")
        f.write(f"Veber Pass: {df['Veber_Pass'].sum()} ({df['Veber_Pass'].mean() * 100:.1f}%)\n\n")

        f.write("Property Statistics:\n")
        f.write("-" * 60 + "\n")
        f.write(df[DESCRIPTORS[:10]].describe().to_string())

    log.info(f"  └─ Summary saved: {summary_file}")

    # 2. Excel 详细数据
    excel_file = REPORT_DIR / f"{compound_class}_data.xlsx"
    df.to_excel(excel_file, index=False, sheet_name='Compounds')
    log.info(f"  └─ Excel saved: {excel_file}")

    # 3. 生成所有图表
    figures = {
        'distribution': plot_property_distribution,
        'correlation': plot_correlation_heatmap,
        'radar': plot_drug_like_radar,
        'scatter': plot_scatter_matrix
    }

    for name, plot_func in figures.items():
        save_path = FIGURE_DIR / f"{compound_class}_{name}.{FIGURE_FORMAT}"

        if name in ['distribution', 'correlation', 'scatter']:
            plot_func(df, DESCRIPTORS[:8], save_path)
        else:
            plot_func(df, save_path)

    log.info("✅ Report generation completed!")
    log.info(f"  └─ Reports: {REPORT_DIR}")
    log.info(f"  └─ Figures: {FIGURE_DIR}")