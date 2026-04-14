from pymongo import MongoClient, ASCENDING
from pymongo.errors import DuplicateKeyError
from typing import List, Dict
import pandas as pd
import numpy as np
import math
from config import MONGO_HOST, MONGO_PORT, MONGO_DB, MONGO_COLLECTION
from utils.logger import log


class MongoRepository:
    def __init__(self):
        self.client = MongoClient(MONGO_HOST, MONGO_PORT)
        self.db = self.client[MONGO_DB]
        self.collection = self.db[MONGO_COLLECTION]
        self._init_indexes()

    def _init_indexes(self):
        """创建索引"""
        try:
            self.collection.create_index([("smiles", ASCENDING)], unique=True)
            self.collection.create_index([("MolWt", ASCENDING)])
            self.collection.create_index([("MolLogP", ASCENDING)])
            self.collection.create_index([("TPSA", ASCENDING)])
        except Exception as e:
            log.warning(f"Index creation: {e}")

    @staticmethod
    def _clean_record(record: Dict) -> Dict:
        """
        ★ 关键修复：把 numpy 类型转成 Python 原生类型
        MongoDB 不认识 numpy.float64 / numpy.int64 / numpy.bool_
        """
        cleaned = {}
        for key, value in record.items():
            if isinstance(value, (np.integer,)):
                cleaned[key] = int(value)
            elif isinstance(value, (np.floating,)):
                # NaN 和 Inf 也不能存 MongoDB
                if math.isnan(value) or math.isinf(value):
                    cleaned[key] = None
                else:
                    cleaned[key] = float(value)
            elif isinstance(value, np.bool_):
                cleaned[key] = bool(value)
            elif isinstance(value, np.ndarray):
                cleaned[key] = value.tolist()
            elif isinstance(value, float):
                if math.isnan(value) or math.isinf(value):
                    cleaned[key] = None
                else:
                    cleaned[key] = value
            else:
                cleaned[key] = value
        return cleaned

    def insert_many(self, records: List[Dict]):
        """批量插入（自动去重）"""
        inserted = 0
        skipped = 0
        errors = 0
        for record in records:
            try:
                clean = self._clean_record(record)  # ★ 清洗数据
                self.collection.insert_one(clean)
                inserted += 1
            except DuplicateKeyError:
                skipped += 1
            except Exception as e:
                errors += 1
                if errors <= 3:  # 只打印前3条错误，避免刷屏
                    log.error(f"Insert error: {e}")

        log.info(f"💾 Inserted {inserted}, Skipped {skipped} duplicates, Errors {errors}")

    def insert_dataframe(self, df: pd.DataFrame):
        """从 DataFrame 插入"""
        records = df.to_dict('records')
        self.insert_many(records)

    def find_by_property_range(self, prop_name: str, min_val: float, max_val: float) -> List[Dict]:
        """按性质范围查询"""
        query = {prop_name: {"$gte": min_val, "$lte": max_val}}
        return list(self.collection.find(query, {"_id": 0}))

    def substructure_search(self, smarts: str) -> List[Dict]:
        """子结构搜索（简化版）"""
        query = {"smiles": {"$regex": smarts, "$options": "i"}}
        return list(self.collection.find(query, {"_id": 0}))

    def get_all(self) -> pd.DataFrame:
        """获取所有数据"""
        cursor = self.collection.find({}, {"_id": 0})
        return pd.DataFrame(list(cursor))

    def count(self) -> int:
        return self.collection.count_documents({})

    def drop_collection(self):
        """清空集合"""
        self.collection.drop()
        log.warning("🗑️ Collection dropped")

    def close(self):
        self.client.close()


if __name__ == "__main__":
    repo = MongoRepository()
    print(f"Total documents: {repo.count()}")