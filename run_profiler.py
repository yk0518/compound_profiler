#!/usr/bin/env python3
"""
一键运行化合物性质分析系统
"""
import argparse
from crawler.pubchem_crawler import crawl_pubchem
from crawler.chembl_crawler import crawl_chembl, COMMON_SCAFFOLDS
from chemistry.descriptor_calculator import DescriptorCalculator
from chemistry.drug_like_filter import apply_drug_like_filters
from database.mongo_repository import MongoRepository
from visualization.report_generator import generate_full_report
from config import TARGET_COMPOUND_CLASS,start_page,end_page
from utils.logger import log



def main(compound_class: str = None, max_results: int = 100, data_source: str = 'both'):
    """
    主流程

    Args:
        compound_class: 化合物类别 (benzimidazole, quinoline, indole, coumarin)
        max_results: 最大爬取数量
        data_source: 数据源 ('pubchem', 'chembl', 'both')
    """
    if compound_class is None:
        compound_class = TARGET_COMPOUND_CLASS

    log.info("=" * 70)
    log.info("🧪 Compound Property Profiler")
    log.info(f"   Target: {compound_class}")
    log.info(f"   Source: {data_source}")
    log.info("=" * 70)

    # Step 1: 爬取数据
    log.info("\n[1/5] 🕷️ Crawling compounds...")
    all_compounds = []

    pubchem_data = crawl_pubchem(start_page,end_page)
    all_compounds.extend(pubchem_data)

    if data_source in ['chembl', 'both']:
        smarts = COMMON_SCAFFOLDS.get(compound_class)
        if smarts:
            chembl_data = crawl_chembl(smarts, max_results)
            all_compounds.extend(chembl_data)
        else:
            log.warning(f"No SMARTS defined for {compound_class}, skipping ChEMBL")

    if not all_compounds:
        log.error("❌ No compounds found! Exiting.")
        return

    log.info(f"  └─ Total crawled: {len(all_compounds)} compounds")

    # Step 2: 计算性质
    log.info("\n[2/5] ⚗️ Calculating descriptors...")
    calculator = DescriptorCalculator()
    df = calculator.batch_calculate(all_compounds)

    # Step 3: 类药性筛选
    log.info("\n[3/5] 💊 Applying drug-likeness filters...")
    df = apply_drug_like_filters(df)

    # Step 4: 存入 MongoDB
    log.info("\n[4/5] 💾 Storing in MongoDB...")
    repo = MongoRepository()
    repo.insert_dataframe(df)
    total_in_db = repo.count()
    log.info(f"  └─ Total in database: {total_in_db}")

    # Step 5: 生成报告
    log.info("\n[5/5] 📊 Generating reports...")
    generate_full_report(df, compound_class)

    # 完成
    log.info("\n" + "=" * 70)
    log.info("✅ Analysis completed successfully!")
    log.info("=" * 70)

    repo.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compound Property Profiler")
    parser.add_argument(
        '--compound',
        type=str,
        default=TARGET_COMPOUND_CLASS,
        choices=['benzimidazole', 'quinoline', 'indole', 'coumarin'],
        help='Compound class to analyze'
    )
    parser.add_argument(
        '--max',
        type=int,
        default=100,
        help='Maximum number of compounds to crawl'
    )
    parser.add_argument(
        '--source',
        type=str,
        default='both',
        choices=['pubchem', 'chembl', 'both'],
        help='Data source'
    )

    args = parser.parse_args()
    main(args.compound, args.max, args.source)