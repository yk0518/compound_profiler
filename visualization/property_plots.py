import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from pathlib import Path
from config import FIGURE_DIR, FIGURE_DPI, FIGURE_FORMAT, COLOR_PALETTE
from utils.logger import log

# 设置样式
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
sns.set_palette(COLOR_PALETTE)


def plot_property_distribution(df: pd.DataFrame, properties: list, save_path: Path = None):
    """
    性质分布直方图
    """
    n_props = len(properties)
    n_cols = 3
    n_rows = (n_props + n_cols - 1) // n_cols

    fig, axes = plt.subplots(n_rows, n_cols, figsize=(15, n_rows * 4))
    axes = axes.flatten()

    for idx, prop in enumerate(properties):
        if prop not in df.columns:
            continue

        ax = axes[idx]
        data = df[prop].dropna()

        # 绘制直方图 + KDE
        sns.histplot(data, kde=True, ax=ax, color='steelblue', bins=30, edgecolor='black')

        # 添加统计信息
        mean_val = data.mean()
        median_val = data.median()
        ax.axvline(mean_val, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_val:.2f}')
        ax.axvline(median_val, color='green', linestyle='--', linewidth=2, label=f'Median: {median_val:.2f}')

        ax.set_title(f'{prop} Distribution', fontsize=12, fontweight='bold')
        ax.set_xlabel(prop, fontsize=10)
        ax.set_ylabel('Frequency', fontsize=10)
        ax.legend()

    # 隐藏多余子图
    for idx in range(n_props, len(axes)):
        axes[idx].axis('off')

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=FIGURE_DPI, format=FIGURE_FORMAT, bbox_inches='tight')
        log.info(f"📊 Saved distribution plot: {save_path}")

    plt.close()


def plot_correlation_heatmap(df: pd.DataFrame, properties: list, save_path: Path = None):
    """
    性质相关性热力图
    """
    # 只选择数值列
    numeric_df = df[properties].select_dtypes(include=[np.number])

    # 计算相关系数
    corr_matrix = numeric_df.corr()

    # 绘图
    plt.figure(figsize=(12, 10))
    sns.heatmap(
        corr_matrix,
        annot=True,
        fmt='.2f',
        cmap='coolwarm',
        center=0,
        square=True,
        linewidths=1,
        cbar_kws={"shrink": 0.8}
    )
    plt.title('Property Correlation Heatmap', fontsize=16, fontweight='bold', pad=20)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=FIGURE_DPI, format=FIGURE_FORMAT, bbox_inches='tight')
        log.info(f"🔥 Saved correlation heatmap: {save_path}")

    plt.close()


def plot_drug_like_radar(df: pd.DataFrame, save_path: Path = None):
    """
    类药性雷达图（展示通过率）
    """
    # 计算各项通过率
    categories = ['Lipinski', 'Veber', 'MW<500', 'LogP<5', 'TPSA<140']
    values = [
        df['Lipinski_Pass'].mean() * 100,
        df['Veber_Pass'].mean() * 100,
        (df['MolWt'] <= 500).mean() * 100,
        (df['MolLogP'] <= 5).mean() * 100,
        (df['TPSA'] <= 140).mean() * 100,
    ]

    # 闭合雷达图
    values += values[:1]
    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
    ax.plot(angles, values, 'o-', linewidth=2, color='mediumseagreen')
    ax.fill(angles, values, alpha=0.25, color='mediumseagreen')
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=11)
    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(['20%', '40%', '60%', '80%', '100%'], fontsize=9)
    ax.set_title('Drug-Likeness Radar Chart', fontsize=14, fontweight='bold', pad=20)
    ax.grid(True, linestyle='--', alpha=0.7)

    if save_path:
        plt.savefig(save_path, dpi=FIGURE_DPI, format=FIGURE_FORMAT, bbox_inches='tight')
        log.info(f"📡 Saved radar chart: {save_path}")

    plt.close()


def plot_scatter_matrix(df: pd.DataFrame, properties: list, save_path: Path = None):
    """
    关键性质散点矩阵
    """
    # 选择前4个性质
    key_props = properties[:4]
    subset_df = df[key_props].dropna()

    fig = sns.pairplot(
        subset_df,
        diag_kind='kde',
        plot_kws={'alpha': 0.6, 's': 30},
        diag_kws={'color': 'coral'}
    )
    fig.fig.suptitle('Property Scatter Matrix', y=1.02, fontsize=16, fontweight='bold')

    if save_path:
        plt.savefig(save_path, dpi=FIGURE_DPI, format=FIGURE_FORMAT, bbox_inches='tight')
        log.info(f"🔬 Saved scatter matrix: {save_path}")

    plt.close()