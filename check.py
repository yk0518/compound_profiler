from pymongo import MongoClient

client = MongoClient("localhost", 27017)

# 列出所有数据库
print("所有数据库:", client.list_database_names())

# 检查 compound_db
db = client["compound_db"]
print("所有集合:", db.list_collection_names())

# 检查数据
col = db["molecules"]
count = col.count_documents({})
print(f"数据条数: {count}")

if count > 0:
    doc = col.find_one({}, {"_id": 0})
    print("示例数据:")
    for k, v in list(doc.items())[:10]:
        print(f"  {k}: {v}")
else:
    # 数据确实不在，插入一条测试
    print("\n数据库为空，插入测试数据...")
    test_doc = {
        "smiles": "CCO",
        "name": "ethanol",
        "MolWt": 46.07,
        "test": True
    }
    col.insert_one(test_doc)
    print(f"插入后条数: {col.count_documents({})}")
    print("现在去 DataGrip 刷新看看！")

client.close()