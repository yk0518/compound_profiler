import pandas as pd
from config import LIPINSKI_RULES, VEBER_RULES
from utils.logger import log


def lipinski_filter(df: pd.DataFrame) -> pd.DataFrame:
    """
    Lipinski 五规则筛选
    """
    df = df.copy()

    conditions = (
            (df['MolWt'] >= LIPINSKI_RULES['MW'][0]) & (df['MolWt'] <= LIPINSKI_RULES['MW'][1]) &
            (df['MolLogP'] >= LIPINSKI_RULES['LogP'][0]) & (df['MolLogP'] <= LIPINSKI_RULES['LogP'][1]) &
            (df['NumHDonors'] >= LIPINSKI_RULES['HBD'][0]) & (df['NumHDonors'] <= LIPINSKI_RULES['HBD'][1]) &
            (df['NumHAcceptors'] >= LIPINSKI_RULES['HBA'][0]) & (df['NumHAcceptors'] <= LIPINSKI_RULES['HBA'][1])
    )

    df['Lipinski_Pass'] = conditions
    pass_rate = df['Lipinski_Pass'].sum() / len(df) * 100
    log.info(f"💊 Lipinski Pass Rate: {pass_rate:.1f}% ({df['Lipinski_Pass'].sum()}/{len(df)})")

    return df


def veber_filter(df: pd.DataFrame) -> pd.DataFrame:
    """
    Veber 规则筛选（口服生物利用度）
    """
    df = df.copy()

    conditions = (
            (df['NumRotatableBonds'] >= VEBER_RULES['RotBonds'][0]) &
            (df['NumRotatableBonds'] <= VEBER_RULES['RotBonds'][1]) &
            (df['TPSA'] >= VEBER_RULES['TPSA'][0]) &
            (df['TPSA'] <= VEBER_RULES['TPSA'][1])
    )

    df['Veber_Pass'] = conditions
    pass_rate = df['Veber_Pass'].sum() / len(df) * 100
    log.info(f"💊 Veber Pass Rate: {pass_rate:.1f}% ({df['Veber_Pass'].sum()}/{len(df)})")

    return df


def apply_drug_like_filters(df: pd.DataFrame) -> pd.DataFrame:
    """应用所有类药性规则"""
    df = lipinski_filter(df)
    df = veber_filter(df)

    # 综合类药性评分（两个规则都通过）
    df['DrugLike_Score'] = (df['Lipinski_Pass'].astype(int) + df['Veber_Pass'].astype(int)) / 2

    return df