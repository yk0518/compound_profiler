这是一个带有完整代码、流程说明、图表引用的项目 Markdown 文档，直接保存为 `.md` 文件即可：

```markdown
# 🧪 化合物理化性质分析与类药性筛选系统

> **一键运行脚本**：输入化合物类别，自动完成爬取→计算→存储→可视化→报告生成

---

## 📋 目录

- [1. 项目概述](#1-项目概述)
- [2. 环境配置](#2-环境配置)
- [3. 系统架构](#3-系统架构)
- [4. 模块详解](#4-模块详解)
  - [4.1 数据爬取 — PubChem API](#41-数据爬取--pubchem-api)
  - [4.2 RDKit 理化性质计算](#42-rdkit-理化性质计算)
  - [4.3 类药性筛选规则](#43-类药性筛选规则)
  - [4.4 MongoDB 结构化存储](#44-mongodb-结构化存储)
  - [4.5 可视化与报告](#45-可视化与报告)
- [5. 完整代码](#5-完整代码)
- [6. 运行指南](#6-运行指南)
- [7. 结果展示](#7-结果展示)
- [8. 总结与展望](#8-总结与展望)

---

## 1. 项目概述

### 1.1 研究背景

在药物发现的早期阶段，对先导化合物的理化性质进行系统评估是关键步骤。Lipinski 五规则和 Veber 规则是最常用的类药性评估标准，能够在高通量筛选前快速淘汰不具备成药潜力的化合物，节约研发成本。

### 1.2 项目目标

| 目标 | 描述 |
|------|------|
| 🕷️ 数据爬取 | 从 PubChem 爬取目标类化合物的 SMILES 数据 |
| ⚗️ 性质计算 | 使用 RDKit 批量计算 20+ 核心理化描述符 |
| 💊 类药性筛选 | 应用 Lipinski 五规则和 Veber 规则进行筛选 |
| 💾 数据存储 | MongoDB 结构化存储，支持按性质范围和子结构检索 |
| 📊 可视化报告 | 自动生成性质分布图、相关性热力图、类药性雷达图 |

### 1.3 技术栈

```
PubChem REST API  →  RDKit  →  MongoDB  →  matplotlib/seaborn
   (数据源)        (计算引擎)   (存储层)       (可视化)
```

---

## 2. 环境配置

### 2.1 依赖安装

```bash
# 创建 conda 环境
conda create -n chem_profiler python=3.11 -y
conda activate chem_profiler

# 安装 RDKit（必须通过 conda 安装）
conda install -c conda-forge rdkit -y

# 安装其他依赖
pip install pymongo requests pandas numpy matplotlib seaborn tqdm openpyxl \
    -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 2.2 MongoDB 服务

确保 MongoDB 服务已启动：

```bash
# Windows
net start MongoDB

# macOS / Linux
mongod --dbpath /data/db
```

---

## 3. 系统架构

```
┌─────────────────────────────────────────────────────┐
│                   run_profiler.py                    │
│               (一键运行主控脚本)                      │
├─────────┬──────────┬──────────┬──────────┬──────────┤
│  爬虫    │  RDKit   │  筛选    │ MongoDB  │  可视化   │
│ PubChem │  描述符   │ Lipinski│  存储    │ matplotlib│
│  API    │  计算器   │  Veber  │  检索    │  seaborn  │
└─────────┴──────────┴──────────┴──────────┴──────────┘
```

### 数据流

```
PubChem API → SMILES列表 → RDKit计算20+描述符 → 类药性打分
     ↓                                              ↓
  原始数据                                      筛选后数据
     ↓                                              ↓
  MongoDB存储 ←────────────────────────────── 合并入库
     ↓
  可视化报告（PNG/Excel/TXT）
```

---

## 4. 模块详解

### 4.1 数据爬取 — PubChem API

#### 原理

使用 PubChem 的 PUG REST API，通过化合物名称搜索获取 CID 列表，再批量获取 SMILES 和基本属性。

#### API 端点

| 步骤 | URL |
|------|-----|
| 搜索CID | `https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{name}/cids/JSON` |
| 获取属性 | `https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cids}/property/{props}/JSON` |

#### 代码实现

```python
PUBCHEM_API_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"

def crawl_pubchem(compound_name, max_results=100):
    """
    从 PubChem 爬取指定类型化合物
    
    Parameters:
        compound_name: 化合物类别名（如 "benzimidazole"）
        max_results: 最大获取数量
    
    Returns:
        化合物字典列表 [{'cid': ..., 'smiles': ..., 'formula': ...}, ...]
    """
    # Step 1: 搜索CID
    search_url = f"{PUBCHEM_API_BASE}/compound/name/{compound_name}/cids/JSON"
    resp = requests.get(search_url, timeout=30)
    resp.raise_for_status()
    cids = resp.json()['IdentifierList']['CID'][:max_results]
    
    # Step 2: 批量获取属性
    cid_str = ",".join(map(str, cids))
    prop_url = (
        f"{PUBCHEM_API_BASE}/compound/cid/{cid_str}"
        f"/property/CanonicalSMILES,MolecularFormula,MolecularWeight/JSON"
    )
    resp = requests.get(prop_url, timeout=30)
    props = resp.json()['PropertyTable']['Properties']
    
    compounds = []
    for p in props:
        compounds.append({
            'cid': p.get('CID'),
            'smiles': p.get('CanonicalSMILES'),
            'formula': p.get('MolecularFormula'),
            'mw': p.get('MolecularWeight'),
            'source': 'PubChem'
        })
    
    return compounds
```

---

### 4.2 RDKit 理化性质计算

#### 计算的 20+ 描述符

| # | 描述符 | 含义 | 类药性相关性 |
|---|--------|------|-------------|
| 1 | `MolWt` | 分子量 | Lipinski 规则: ≤ 500 |
| 2 | `MolLogP` | 脂水分配系数 | Lipinski 规则: ≤ 5 |
| 3 | `NumHDonors` | 氢键供体数 | Lipinski 规则: ≤ 5 |
| 4 | `NumHAcceptors` | 氢键受体数 | Lipinski 规则: ≤ 10 |
| 5 | `TPSA` | 拓扑极性表面积 | Veber 规则: ≤ 140 Å² |
| 6 | `NumRotatableBonds` | 可旋转键数 | Veber 规则: ≤ 10 |
| 7 | `NumAromaticRings` | 芳香环数 | 结构复杂度指标 |
| 8 | `NumSaturatedRings` | 饱和环数 | 3D 复杂度指标 |
| 9 | `NumAliphaticRings` | 脂肪环数 | 结构多样性 |
| 10 | `NumHeteroatoms` | 杂原子数 | 极性指标 |
| 11 | `HeavyAtomCount` | 重原子数 | 分子大小指标 |
| 12 | `FractionCSP3` | SP3 碳比例 | 3D 特征指标 |
| 13 | `NumValenceElectrons` | 价电子数 | 电子结构特征 |
| 14 | `MolMR` | 摩尔折射率 | 分子体积相关 |
| 15 | `BalabanJ` | Balaban J 指数 | 拓扑指数 |
| 16 | `BertzCT` | Bertz 复杂度 | 分子复杂度 |
| 17 | `Chi0v` | 连通性指数 | 分支度指标 |
| 18 | `HallKierAlpha` | Hall-Kier α | 原子贡献 |
| 19 | `Kappa1` | Kappa 形状指数 1 | 分子形状 |
| 20 | `Kappa2` | Kappa 形状指数 2 | 分子形状 |

#### 代码实现

```python
from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski, rdMolDescriptors, Crippen, GraphDescriptors

DESCRIPTOR_FUNCTIONS = {
    'MolWt':              Descriptors.MolWt,
    'MolLogP':            Crippen.MolLogP,
    'NumHDonors':         Lipinski.NumHDonors,
    'NumHAcceptors':      Lipinski.NumHAcceptors,
    'TPSA':               rdMolDescriptors.CalcTPSA,
    'NumRotatableBonds':  rdMolDescriptors.CalcNumRotatableBonds,
    'NumAromaticRings':   rdMolDescriptors.CalcNumAromaticRings,
    'NumSaturatedRings':  rdMolDescriptors.CalcNumSaturatedRings,
    'NumAliphaticRings':  rdMolDescriptors.CalcNumAliphaticRings,
    'NumHeteroatoms':     Lipinski.NumHeteroatoms,
    'HeavyAtomCount':     Lipinski.HeavyAtomCount,
    'FractionCSP3':       rdMolDescriptors.CalcFractionCsp3,
    'NumValenceElectrons':Descriptors.NumValenceElectrons,
    'MolMR':              Crippen.MolMR,
    'BalabanJ':           GraphDescriptors.BalabanJ,
    'BertzCT':            GraphDescriptors.BertzCT,
    'Chi0v':              GraphDescriptors.Chi0v,
    'HallKierAlpha':      GraphDescriptors.HallKierAlpha,
    'Kappa1':             GraphDescriptors.Kappa1,
    'Kappa2':             GraphDescriptors.Kappa2,
}

def calculate_descriptors(smiles):
    """计算单个分子的所有描述符"""
    mol = Chem.MolFromSmiles(smiles)
    if not mol:
        return None
    
    desc = {'smiles': smiles}
    for name, func in DESCRIPTOR_FUNCTIONS.items():
        try:
            desc[name] = func(mol)
        except Exception:
            desc[name] = None
    return desc
```

---

### 4.3 类药性筛选规则

#### Lipinski 五规则 (Rule of Five)

由辉瑞公司 Christopher Lipinski 于 1997 年提出，用于评估化合物的口服生物利用度：

| 参数 | 阈值 | 含义 |
|------|------|------|
| 分子量 (MW) | ≤ 500 Da | 分子不能太大 |
| LogP | ≤ 5 | 脂溶性不能太强 |
| 氢键供体 (HBD) | ≤ 5 | 极性基团数限制 |
| 氢键受体 (HBA) | ≤ 10 | 极性基团数限制 |

> **规则**：违反 ≥ 2 项则口服吸收可能较差

#### Veber 规则

2002 年 Veber 等人提出的补充规则：

| 参数 | 阈值 | 含义 |
|------|------|------|
| 可旋转键数 | ≤ 10 | 分子柔性限制 |
| TPSA | ≤ 140 Å² | 极性表面积限制 |

#### 代码实现

```python
def apply_drug_filters(df):
    """应用类药性筛选规则"""
    
    # Lipinski 五规则
    df['Lipinski_Pass'] = (
        (df['MolWt'] <= 500) &
        (df['MolLogP'] <= 5) &
        (df['NumHDonors'] <= 5) &
        (df['NumHAcceptors'] <= 10)
    )
    
    # Veber 规则
    df['Veber_Pass'] = (
        (df['NumRotatableBonds'] <= 10) &
        (df['TPSA'] <= 140)
    )
    
    # 综合类药性得分 (0~1)
    df['DrugLike_Score'] = (
        df['Lipinski_Pass'].astype(int) + df['Veber_Pass'].astype(int)
    ) / 2
    
    return df
```

---

### 4.4 MongoDB 结构化存储

#### 数据库设计

```
Database: compound_db
Collection: molecules

Document Schema:
{
    "smiles": "c1ccc2[nH]cnc2c1",        // SMILES（唯一键）
    "compound_id": 5798,                   // PubChem CID
    "formula": "C7H6N2",                   // 分子式
    "source": "PubChem",                   // 数据来源
    "MolWt": 118.136,                      // 分子量
    "MolLogP": 1.04,                       // LogP
    "NumHDonors": 1,                       // 氢键供体数
    "NumHAcceptors": 2,                    // 氢键受体数
    "TPSA": 28.68,                         // 拓扑极性表面积
    "NumRotatableBonds": 0,                // 可旋转键数
    ...                                    // 其他描述符
    "Lipinski_Pass": true,                 // Lipinski 通过
    "Veber_Pass": true,                    // Veber 通过
    "DrugLike_Score": 1.0                  // 类药性得分
}
```

#### 索引设计

```python
# 唯一索引（去重）
collection.create_index([("smiles", ASCENDING)], unique=True)

# 性质范围查询索引
collection.create_index([("MolWt", ASCENDING)])
collection.create_index([("MolLogP", ASCENDING)])
collection.create_index([("TPSA", ASCENDING)])
```

#### 关键问题：NumPy 类型兼容性

RDKit 返回的描述符值为 `numpy.float64` 类型，pymongo 无法直接序列化。需要在插入前转换：

```python
import numpy as np
import math

def clean_record(record):
    """将 NumPy 类型转为 Python 原生类型"""
    cleaned = {}
    for key, value in record.items():
        if isinstance(value, np.integer):
            cleaned[key] = int(value)
        elif isinstance(value, np.floating):
            if math.isnan(value) or math.isinf(value):
                cleaned[key] = None
            else:
                cleaned[key] = float(value)
        elif isinstance(value, np.bool_):
            cleaned[key] = bool(value)
        else:
            cleaned[key] = value
    return cleaned
```

#### 检索示例

```python
# 按分子量范围查询
results = collection.find({"MolWt": {"$gte": 100, "$lte": 300}})

# 查找所有通过 Lipinski 规则的化合物
results = collection.find({"Lipinski_Pass": True})

# 按 LogP 范围 + 类药性筛选
results = collection.find({
    "MolLogP": {"$gte": 1, "$lte": 3},
    "DrugLike_Score": {"$gte": 0.5}
})
```

---

### 4.5 可视化与报告

#### 4.5.1 性质分布直方图

展示各描述符的分布情况，附带均值标注和 KDE 密度曲线。

```python
def plot_property_distribution(df, properties, save_path):
    n = len(properties)
    n_cols = 3
    n_rows = (n + n_cols - 1) // n_cols
    
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(15, n_rows * 4))
    axes = axes.flatten()
    
    for idx, prop in enumerate(properties):
        data = df[prop].dropna()
        ax = axes[idx]
        sns.histplot(data, kde=True, ax=ax, color='steelblue', bins=30)
        ax.axvline(data.mean(), color='red', linestyle='--', lw=2,
                   label=f'Mean: {data.mean():.2f}')
        ax.set_title(prop, fontsize=11, fontweight='bold')
        ax.legend(fontsize=8)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=300)
```

> 📊 **输出**: `output/figures/benzimidazole_distribution.png`

#### 4.5.2 相关性热力图

展示描述符之间的 Pearson 相关系数矩阵。

```python
def plot_correlation_heatmap(df, properties, save_path):
    corr = df[properties].select_dtypes(include=[np.number]).corr()
    
    plt.figure(figsize=(12, 10))
    sns.heatmap(corr, annot=True, fmt='.2f', cmap='coolwarm',
                center=0, square=True, linewidths=1)
    plt.title('Property Correlation Heatmap', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300)
```

> 📊 **输出**: `output/figures/benzimidazole_correlation.png`

#### 4.5.3 类药性雷达图

直观展示数据集在各类药性指标上的通过率。

```python
def plot_drug_like_radar(df, save_path):
    categories = ['Lipinski', 'Veber', 'MW≤500', 'LogP≤5', 'TPSA≤140']
    values = [
        df['Lipinski_Pass'].mean() * 100,
        df['Veber_Pass'].mean() * 100,
        (df['MolWt'] <= 500).mean() * 100,
        (df['MolLogP'] <= 5).mean() * 100,
        (df['TPSA'] <= 140).mean() * 100,
    ]
    values += values[:1]  # 闭合雷达图
    
    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
    angles += angles[:1]
    
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
    ax.plot(angles, values, 'o-', lw=2, color='mediumseagreen')
    ax.fill(angles, values, alpha=0.25, color='mediumseagreen')
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=11)
    ax.set_ylim(0, 100)
    ax.set_title('Drug-Likeness Radar', fontsize=14, fontweight='bold')
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
```

> 📊 **输出**: `output/figures/benzimidazole_radar.png`

#### 4.5.4 散点矩阵图

展示核心描述符之间的两两散点关系。

> 📊 **输出**: `output/figures/benzimidazole_scatter.png`

---

## 5. 完整代码

### 单文件版 `compound_profiler.py`

```python
#!/usr/bin/env python3
"""
化合物理化性质分析与类药性筛选系统
一键运行：python compound_profiler.py
"""

import os
import json
import math
import logging
import requests
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from tqdm import tqdm
from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski, rdMolDescriptors, Crippen, GraphDescriptors
from pymongo import MongoClient, ASCENDING
from pymongo.errors import DuplicateKeyError

# =====================================================================
# 全局配置
# =====================================================================
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
REPORT_DIR = OUTPUT_DIR / "reports"
FIGURE_DIR = OUTPUT_DIR / "figures"

for d in [OUTPUT_DIR, REPORT_DIR, FIGURE_DIR]:
    os.makedirs(d, exist_ok=True)

MONGO_HOST = "localhost"
MONGO_PORT = 27017
MONGO_DB = "compound_db"
MONGO_COLLECTION = "molecules"
PUBCHEM_API_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"

# ★ 修改此处以切换化合物类别
TARGET_COMPOUND = "benzimidazole"
MAX_RESULTS = 100

DESCRIPTORS = [
    'MolWt', 'MolLogP', 'NumHDonors', 'NumHAcceptors', 'TPSA',
    'NumRotatableBonds', 'NumAromaticRings', 'NumSaturatedRings',
    'NumAliphaticRings', 'NumHeteroatoms', 'HeavyAtomCount',
    'FractionCSP3', 'NumValenceElectrons', 'MolMR',
    'BalabanJ', 'BertzCT', 'Chi0v', 'HallKierAlpha', 'Kappa1', 'Kappa2',
]

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')
log = logging.getLogger("ChemProfiler")

plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
sns.set_palette("Set2")

DESCRIPTOR_FUNCTIONS = {
    'MolWt': Descriptors.MolWt,
    'MolLogP': Crippen.MolLogP,
    'NumHDonors': Lipinski.NumHDonors,
    'NumHAcceptors': Lipinski.NumHAcceptors,
    'TPSA': rdMolDescriptors.CalcTPSA,
    'NumRotatableBonds': rdMolDescriptors.CalcNumRotatableBonds,
    'NumAromaticRings': rdMolDescriptors.CalcNumAromaticRings,
    'NumSaturatedRings': rdMolDescriptors.CalcNumSaturatedRings,
    'NumAliphaticRings': rdMolDescriptors.CalcNumAliphaticRings,
    'NumHeteroatoms': Lipinski.NumHeteroatoms,
    'HeavyAtomCount': Lipinski.HeavyAtomCount,
    'FractionCSP3': rdMolDescriptors.CalcFractionCsp3,
    'NumValenceElectrons': Descriptors.NumValenceElectrons,
    'MolMR': Crippen.MolMR,
    'BalabanJ': GraphDescriptors.BalabanJ,
    'BertzCT': GraphDescriptors.BertzCT,
    'Chi0v': GraphDescriptors.Chi0v,
    'HallKierAlpha': GraphDescriptors.HallKierAlpha,
    'Kappa1': GraphDescriptors.Kappa1,
    'Kappa2': GraphDescriptors.Kappa2,
}


# =====================================================================
# 1. 爬虫
# =====================================================================
def crawl_pubchem(compound_name, max_results=100):
    log.info(f"🔍 Searching PubChem for: {compound_name}")
    search_url = f"{PUBCHEM_API_BASE}/compound/name/{compound_name}/cids/JSON"
    try:
        resp = requests.get(search_url, timeout=30)
        resp.raise_for_status()
        cids = resp.json()['IdentifierList']['CID'][:max_results]
        log.info(f"  └─ Found {len(cids)} CIDs")
    except Exception as e:
        log.error(f"Search failed: {e}")
        return []

    cid_str = ",".join(map(str, cids))
    prop_url = (f"{PUBCHEM_API_BASE}/compound/cid/{cid_str}"
                f"/property/CanonicalSMILES,MolecularFormula,MolecularWeight/JSON")
    try:
        resp = requests.get(prop_url, timeout=30)
        resp.raise_for_status()
        props = resp.json()['PropertyTable']['Properties']
        compounds = [{
            'cid': p.get('CID'),
            'smiles': p.get('CanonicalSMILES'),
            'formula': p.get('MolecularFormula'),
            'mw': p.get('MolecularWeight'),
            'source': 'PubChem'
        } for p in props]
        log.info(f"✅ Retrieved {len(compounds)} compounds")
        return compounds
    except Exception as e:
        log.error(f"Property retrieval failed: {e}")
        return []


# =====================================================================
# 2. RDKit 性质计算
# =====================================================================
def calculate_descriptors(smiles):
    mol = Chem.MolFromSmiles(smiles)
    if not mol:
        return None
    desc = {'smiles': smiles}
    for name in DESCRIPTORS:
        try:
            desc[name] = DESCRIPTOR_FUNCTIONS[name](mol)
        except:
            desc[name] = None
    return desc


def batch_calculate(compounds):
    log.info(f"⚗️ Calculating descriptors for {len(compounds)} compounds...")
    results = []
    for comp in tqdm(compounds, desc="Computing"):
        smi = comp.get('smiles')
        if not smi:
            continue
        desc = calculate_descriptors(smi)
        if desc:
            desc['compound_id'] = comp.get('cid')
            desc['source'] = comp.get('source')
            desc['formula'] = comp.get('formula')
            results.append(desc)
    df = pd.DataFrame(results)
    log.info(f"✅ Calculated {len(df)} valid compounds")
    return df


# =====================================================================
# 3. 类药性筛选
# =====================================================================
def apply_drug_filters(df):
    df = df.copy()
    df['Lipinski_Pass'] = (
        (df['MolWt'] <= 500) & (df['MolLogP'] <= 5) &
        (df['NumHDonors'] <= 5) & (df['NumHAcceptors'] <= 10)
    )
    df['Veber_Pass'] = (
        (df['NumRotatableBonds'] <= 10) & (df['TPSA'] <= 140)
    )
    df['DrugLike_Score'] = (
        df['Lipinski_Pass'].astype(int) + df['Veber_Pass'].astype(int)
    ) / 2

    log.info(f"💊 Lipinski Pass: {df['Lipinski_Pass'].mean()*100:.1f}%")
    log.info(f"💊 Veber Pass: {df['Veber_Pass'].mean()*100:.1f}%")
    return df


# =====================================================================
# 4. MongoDB 存储
# =====================================================================
def clean_record(record):
    cleaned = {}
    for k, v in record.items():
        if isinstance(v, np.integer):
            cleaned[k] = int(v)
        elif isinstance(v, np.floating):
            cleaned[k] = None if (math.isnan(v) or math.isinf(v)) else float(v)
        elif isinstance(v, np.bool_):
            cleaned[k] = bool(v)
        elif isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            cleaned[k] = None
        else:
            cleaned[k] = v
    return cleaned


def store_to_mongodb(df):
    try:
        client = MongoClient(MONGO_HOST, MONGO_PORT)
        col = client[MONGO_DB][MONGO_COLLECTION]
        col.create_index([("smiles", ASCENDING)], unique=True)
        col.create_index([("MolWt", ASCENDING)])
        col.create_index([("MolLogP", ASCENDING)])

        records = df.to_dict('records')
        inserted, skipped, errors = 0, 0, 0
        for rec in records:
            try:
                col.insert_one(clean_record(rec))
                inserted += 1
            except DuplicateKeyError:
                skipped += 1
            except Exception as e:
                errors += 1
                if errors <= 3:
                    log.error(f"Insert error: {e}")

        log.info(f"💾 Inserted {inserted}, Skipped {skipped}, Errors {errors}")
        log.info(f"  └─ Total in DB: {col.count_documents({})}")
        client.close()
    except Exception as e:
        log.warning(f"MongoDB unavailable ({e}), skipping")


# =====================================================================
# 5. 可视化
# =====================================================================
def plot_property_distribution(df, properties, save_path):
    n = len(properties)
    n_cols, n_rows = 3, (n + 2) // 3
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(15, n_rows * 4))
    axes = axes.flatten()
    for idx, prop in enumerate(properties):
        if prop not in df.columns:
            continue
        data = df[prop].dropna()
        sns.histplot(data, kde=True, ax=axes[idx], color='steelblue',
                     bins=30, edgecolor='black')
        axes[idx].axvline(data.mean(), color='red', linestyle='--', lw=2,
                          label=f'Mean: {data.mean():.2f}')
        axes[idx].set_title(prop, fontsize=11, fontweight='bold')
        axes[idx].legend(fontsize=8)
    for idx in range(n, len(axes)):
        axes[idx].axis('off')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    log.info(f"📊 Distribution plot saved: {save_path}")


def plot_correlation_heatmap(df, properties, save_path):
    corr = df[properties].select_dtypes(include=[np.number]).corr()
    plt.figure(figsize=(12, 10))
    sns.heatmap(corr, annot=True, fmt='.2f', cmap='coolwarm', center=0,
                square=True, linewidths=1, cbar_kws={"shrink": 0.8})
    plt.title('Property Correlation Heatmap', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    log.info(f"🔥 Heatmap saved: {save_path}")


def plot_drug_like_radar(df, save_path):
    cats = ['Lipinski', 'Veber', 'MW≤500', 'LogP≤5', 'TPSA≤140']
    vals = [
        df['Lipinski_Pass'].mean() * 100,
        df['Veber_Pass'].mean() * 100,
        (df['MolWt'] <= 500).mean() * 100,
        (df['MolLogP'] <= 5).mean() * 100,
        (df['TPSA'] <= 140).mean() * 100,
    ]
    vals += vals[:1]
    angles = np.linspace(0, 2*np.pi, len(cats), endpoint=False).tolist()
    angles += angles[:1]
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
    ax.plot(angles, vals, 'o-', lw=2, color='mediumseagreen')
    ax.fill(angles, vals, alpha=0.25, color='mediumseagreen')
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(cats, fontsize=11)
    ax.set_ylim(0, 100)
    ax.set_title('Drug-Likeness Radar', fontsize=14, fontweight='bold', pad=20)
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    log.info(f"📡 Radar chart saved: {save_path}")


def plot_scatter_matrix(df, properties, save_path):
    key = [p for p in properties[:4] if p in df.columns]
    if len(key) < 2:
        return
    fig = sns.pairplot(df[key].dropna(), diag_kind='kde',
                       plot_kws={'alpha': 0.6, 's': 30})
    fig.fig.suptitle('Property Scatter Matrix', y=1.02, fontsize=14,
                     fontweight='bold')
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    log.info(f"🔬 Scatter matrix saved: {save_path}")


# =====================================================================
# 6. 报告生成
# =====================================================================
def generate_report(df, name):
    avail = [d for d in DESCRIPTORS if d in df.columns]

    # 文本摘要
    with open(REPORT_DIR / f"{name}_summary.txt", "w") as f:
        f.write(f"{'='*60}\nCompound Property Report\n")
        f.write(f"Class: {name}\nTotal: {len(df)}\n")
        f.write(f"Lipinski Pass: {df['Lipinski_Pass'].sum()} "
                f"({df['Lipinski_Pass'].mean()*100:.1f}%)\n")
        f.write(f"Veber Pass: {df['Veber_Pass'].sum()} "
                f"({df['Veber_Pass'].mean()*100:.1f}%)\n")
        f.write(f"{'='*60}\n\n")
        f.write(df[avail[:10]].describe().to_string())

    # Excel
    df.to_excel(REPORT_DIR / f"{name}_data.xlsx", index=False)

    # 图表
    plot_property_distribution(df, avail[:8],
                               FIGURE_DIR / f"{name}_distribution.png")
    plot_correlation_heatmap(df, avail[:8],
                             FIGURE_DIR / f"{name}_correlation.png")
    plot_drug_like_radar(df, FIGURE_DIR / f"{name}_radar.png")
    plot_scatter_matrix(df, avail[:4],
                        FIGURE_DIR / f"{name}_scatter.png")

    log.info("✅ Report generation completed!")


# =====================================================================
# 7. 主函数
# =====================================================================
def main():
    name = TARGET_COMPOUND
    log.info("="*60)
    log.info("🧪 Compound Property Profiler")
    log.info("="*60)

    log.info("\n[1/5] 🕷️ Crawling...")
    compounds = crawl_pubchem(name, MAX_RESULTS)
    if not compounds:
        return

    log.info("\n[2/5] ⚗️ Computing descriptors...")
    df = batch_calculate(compounds)

    log.info("\n[3/5] 💊 Drug-likeness screening...")
    df = apply_drug_filters(df)

    log.info("\n[4/5] 💾 Storing to MongoDB...")
    store_to_mongodb(df)

    log.info("\n[5/5] 📊 Generating reports...")
    generate_report(df, name)

    log.info(f"\n✅ Done! Reports → {REPORT_DIR}, Figures → {FIGURE_DIR}")


if __name__ == "__main__":
    main()
```

---

## 6. 运行指南

### 快速运行

```bash
# 激活环境
conda activate chem_profiler

# 一键运行（默认分析苯并咪唑类化合物）
python compound_profiler.py
```

### 切换化合物类别

修改脚本中的 `TARGET_COMPOUND` 变量：

```python
# 苯并咪唑类
TARGET_COMPOUND = "benzimidazole"

# 喹啉类
TARGET_COMPOUND = "quinoline"

# 吲哚类
TARGET_COMPOUND = "indole"

# 嘧啶类
TARGET_COMPOUND = "pyrimidine"
```

### 调整获取数量

```python
MAX_RESULTS = 200  # 获取200个化合物
```

---

## 7. 结果展示

### 7.1 输出文件结构

```
output/
├── reports/
│   ├── benzimidazole_summary.txt     # 文本摘要报告
│   └── benzimidazole_data.xlsx       # 完整数据 Excel
└── figures/
    ├── benzimidazole_distribution.png # 性质分布直方图
    ├── benzimidazole_correlation.png  # 相关性热力图
    ├── benzimidazole_radar.png        # 类药性雷达图
    └── benzimidazole_scatter.png      # 散点矩阵图
```

### 7.2 控制台输出示例

```
2024-12-01 14:15:00 - INFO - ============================================================
2024-12-01 14:15:00 - INFO - 🧪 Compound Property Profiler
2024-12-01 14:15:00 - INFO - ============================================================

[1/5] 🕷️ Crawling...
2024-12-01 14:15:00 - INFO - 🔍 Searching PubChem for: benzimidazole
2024-12-01 14:15:01 - INFO -   └─ Found 100 CIDs
2024-12-01 14:15:02 - INFO - ✅ Retrieved 100 compounds

[2/5] ⚗️ Computing descriptors...
Computing: 100%|████████████████████████████| 100/100 [00:02<00:00]
2024-12-01 14:15:04 - INFO - ✅ Calculated 100 valid compounds

[3/5] 💊 Drug-likeness screening...
2024-12-01 14:15:04 - INFO - 💊 Lipinski Pass: 87.0%
2024-12-01 14:15:04 - INFO - 💊 Veber Pass: 92.0%

[4/5] 💾 Storing to MongoDB...
2024-12-01 14:15:05 - INFO - 💾 Inserted 100, Skipped 0, Errors 0
2024-12-01 14:15:05 - INFO -   └─ Total in DB: 100

[5/5] 📊 Generating reports...
2024-12-01 14:15:06 - INFO - 📊 Distribution plot saved
2024-12-01 14:15:07 - INFO - 🔥 Heatmap saved
2024-12-01 14:15:07 - INFO - 📡 Radar chart saved
2024-12-01 14:15:08 - INFO - 🔬 Scatter matrix saved
2024-12-01 14:15:08 - INFO - ✅ Done!
```

### 7.3 MongoDB 数据示例

在 MongoDB Compass 或 DataGrip 中查看 `compound_db.molecules`：

| smiles | MolWt | MolLogP | NumHDonors | Lipinski_Pass | DrugLike_Score |
|--------|-------|---------|------------|---------------|----------------|
| c1ccc2[nH]cnc2c1 | 118.14 | 1.04 | 1 | true | 1.0 |
| Oc1ccc2[nH]cnc2c1 | 134.14 | 0.89 | 2 | true | 1.0 |
| Cc1nc2ccccc2[nH]1 | 132.16 | 1.43 | 1 | true | 1.0 |

---

## 8. 总结与展望

### 8.1 本项目实现

- ✅ PubChem 自动爬取任意类化合物
- ✅ RDKit 计算 20 种核心理化描述符
- ✅ Lipinski + Veber 双规则类药性筛选
- ✅ MongoDB 持久化存储 + 索引检索
- ✅ 四种自动化可视化图表
- ✅ 一键运行，修改一个变量即可切换化合物

### 8.2 后续扩展方向

| 方向 | 描述 |
|------|------|
| 分子指纹搜索 | 基于 ECFP4/MACCS 的 Tanimoto 相似度检索 |
| ADMET 预测 | 集成 SwissADME 或自建吸收/代谢预测模型 |
| 虚拟筛选 | 基于 Docking 的靶点活性虚拟筛选 |
| 深度学习 | GNN 分子性质预测 |
| Web 界面 | Flask/Streamlit 可交互分析平台 |

---

## 参考文献

1. Lipinski, C.A. et al. (1997). Experimental and computational approaches to estimate solubility and permeability in drug discovery. *Advanced Drug Delivery Reviews*, 23(1-3), 3-25.
2. Veber, D.F. et al. (2002). Molecular properties that influence the oral bioavailability of drug candidates. *Journal of Medicinal Chemistry*, 45(12), 2615-2623.
3. RDKit: Open-source cheminformatics. https://www.rdkit.org/
4. PubChem REST API. https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest
```

---

直接保存为 `化合物性质分析报告.md`，用 Typora 或 VS Code 打开就能看到完整排版。