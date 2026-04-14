import requests
import time
from typing import List, Dict
from config import CHEMBL_API_BASE, CHEMBL_SEARCH_LIMIT, TARGET_COMPOUND_CLASS
from utils.logger import log


def search_chembl_by_substructure(smarts: str, limit: int = 100) -> List[Dict]:
    """
    通过子结构搜索 ChEMBL
    """
    log.info(f"🔍 Searching ChEMBL with substructure: {smarts}")

    # ChEMBL 子结构搜索端点
    search_url = f"{CHEMBL_API_BASE}/substructure/{smarts}.json"
    params = {'limit': limit}

    try:
        response = requests.get(search_url, params=params, timeout=30)
        response.raise_for_status()
        molecules = response.json().get('molecules', [])

        compounds = []
        for mol in molecules:
            compounds.append({
                'chembl_id': mol.get('molecule_chembl_id'),
                'smiles': mol.get('molecule_structures', {}).get('canonical_smiles'),
                'formula': mol.get('molecule_properties', {}).get('full_molformula'),
                'mw': mol.get('molecule_properties', {}).get('full_mwt'),
                'source': 'ChEMBL'
            })

        # 过滤无 SMILES 的
        compounds = [c for c in compounds if c['smiles']]
        log.info(f"✅ Retrieved {len(compounds)} SMILES from ChEMBL")
        return compounds

    except Exception as e:
        log.error(f"ChEMBL search failed: {e}")
        return []


def crawl_chembl(smarts: str = "c1nc2ccccc2[nH]1", limit: int = 100):
    """
    主爬虫接口
    默认 SMARTS: 苯并咪唑骨架
    """
    return search_chembl_by_substructure(smarts, limit)


# 常见骨架 SMARTS
COMMON_SCAFFOLDS = {
    'benzimidazole': 'c1nc2ccccc2[nH]1',  # 苯并咪唑
    'quinoline': 'c1ccc2ncccc2c1',  # 喹啉
    'indole': 'c1ccc2c(c1)[nH]cc2',  # 吲哚
    'coumarin': 'O=C1Oc2ccccc2C=C1',  # 香豆素
}

if __name__ == "__main__":
    smarts = COMMON_SCAFFOLDS['benzimidazole']
    data = crawl_chembl(smarts, limit=50)
    print(f"Crawled {len(data)} compounds")
    if data:
        print(data[0])