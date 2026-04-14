from pathlib import Path
import os

# ============ 目录配置 ============
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
REPORT_DIR = OUTPUT_DIR / "reports"
FIGURE_DIR = OUTPUT_DIR / "figures"

for d in [OUTPUT_DIR, REPORT_DIR, FIGURE_DIR]:
    os.makedirs(d, exist_ok=True)

# ============ 爬虫配置 ============
# pubchem爬取页面设置
start_page = 1
end_page = 50

# ChEMBL API
CHEMBL_API_BASE = "https://www.ebi.ac.uk/chembl/api/data"
CHEMBL_SEARCH_LIMIT = 1000

# 目标化合物类别（修改为你感兴趣的）
TARGET_COMPOUND_CLASS = "quinoline"  # 苯并咪唑
# 其他选项: "quinoline" (喹啉), "indole" (吲哚), "coumarin" (香豆素)

# ============ MongoDB 配置 ============
MONGO_HOST = "localhost"
MONGO_PORT = 27017
MONGO_DB = "compound_db"
MONGO_COLLECTION = "quinoline_molecules"

# ============ 性质计算配置 ============
DESCRIPTORS = [
    'MolWt',              # 分子量
    'MolLogP',            # logP (亲脂性)
    'NumHDonors',         # 氢键供体
    'NumHAcceptors',      # 氢键受体
    'TPSA',               # 拓扑极性表面积
    'NumRotatableBonds',  # 可旋转键
    'NumAromaticRings',   # 芳香环数量
    'NumSaturatedRings',  # 饱和环数量
    'NumAliphaticRings',  # 脂肪环数量
    'NumHeteroatoms',     # 杂原子数
    'HeavyAtomCount',     # 重原子数
    'FractionCSP3',       # sp3碳占比
    'NumValenceElectrons',# 价电子数
    'MolMR',              # 摩尔折射率
    'BalabanJ',           # Balaban J 指数
    'BertzCT',            # Bertz 复杂度
    'Chi0v',              # 连接性指数
    'HallKierAlpha',      # Hall-Kier alpha
    'Kappa1',             # Kappa 形状指数1
    'Kappa2',             # Kappa 形状指数2
]

# Lipinski 五规则阈值
LIPINSKI_RULES = {
    'MW': (0, 500),
    'LogP': (-5, 5),
    'HBD': (0, 5),
    'HBA': (0, 10)
}

# Veber 规则阈值
VEBER_RULES = {
    'RotBonds': (0, 10),
    'TPSA': (0, 140)
}

# ============ 可视化配置 ============
FIGURE_DPI = 300
FIGURE_FORMAT = 'png'
COLOR_PALETTE = 'Set2'