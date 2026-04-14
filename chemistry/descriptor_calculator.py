from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski, rdMolDescriptors, Crippen, GraphDescriptors
from typing import Dict, List
import pandas as pd
from config import DESCRIPTORS
from utils.logger import log


class DescriptorCalculator:
    """RDKit 描述符计算器"""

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
        'FractionCSP3': rdMolDescriptors.CalcFractionCSP3,
        'NumValenceElectrons': Descriptors.NumValenceElectrons,
        'MolMR': Crippen.MolMR,
        'BalabanJ': GraphDescriptors.BalabanJ,
        'BertzCT': GraphDescriptors.BertzCT,
        'Chi0v': GraphDescriptors.Chi0v,
        'HallKierAlpha': GraphDescriptors.HallKierAlpha,
        'Kappa1': GraphDescriptors.Kappa1,
        'Kappa2': GraphDescriptors.Kappa2,
    }

    def calculate(self, smiles: str) -> Dict:
        """计算单个分子的所有描述符"""
        mol = Chem.MolFromSmiles(smiles)
        if not mol:
            return None

        descriptors = {'smiles': smiles}
        for name in DESCRIPTORS:
            try:
                func = self.DESCRIPTOR_FUNCTIONS.get(name)
                if func:
                    descriptors[name] = func(mol)
            except Exception as e:
                log.warning(f"Failed to calculate {name} for {smiles[:30]}: {e}")
                descriptors[name] = None

        return descriptors

    def batch_calculate(self, compounds: List[Dict]) -> pd.DataFrame:
        """批量计算"""
        log.info(f"⚗️ Calculating descriptors for {len(compounds)} compounds...")

        results = []
        for compound in compounds:
            smiles = compound.get('smiles')
            if not smiles:
                continue

            descriptors = self.calculate(smiles)
            if descriptors:
                # 合并原始数据
                descriptors.update({
                    'compound_id': compound.get('cid') or compound.get('chembl_id'),
                    'source': compound.get('source'),
                    'formula': compound.get('formula')
                })
                results.append(descriptors)

        df = pd.DataFrame(results)
        log.info(f"✅ Calculated {len(df)} valid compounds")
        return df


if __name__ == "__main__":
    calc = DescriptorCalculator()
    test_smiles = "c1ccc2c(c1)ncn2C"  # N-甲基苯并咪唑
    result = calc.calculate(test_smiles)
    print(result)