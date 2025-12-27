# CCSP Quiz (Flask + MySQL)

## PDF 解析工具

### 1. parser_loader.py - 加载第一章
专门用于加载第一章的题目和答案。

**使用方法：**
```bash
python parser_loader.py
```

**功能：**
- 从 PDF 第 30-59 页提取第一章题目
- 从 PDF 第 228-250 页提取第一章答案
- 将 143 个题目和 142 个答案存入数据库

---

### 2. load_all_chapters.py - 加载所有章节
用于批量加载多个章节的题目和答案。

**使用方法：**

1. **加载第 2-6 章（默认）：**
```bash
python load_all_chapters.py
```

2. **加载指定章节：**
```bash
python load_all_chapters.py 2 3 4
```

**章节统计：**
- Chapter 1: 143 题 (142 答案匹配)
- Chapter 2: 150 题 (100% 匹配)
- Chapter 3: 143 题 (100% 匹配)
- Chapter 4: 110 题 (94.5% 匹配)
- Chapter 5: 112 题 (100% 匹配)
- Chapter 6: 84 题 (100% 匹配)

**总计：742 题**

---

## 配置要求

### PDF 文件
将以下 PDF 文件放在与程式相同的目录下：
```
(ISC)2 CCSP Certified Cloud Security Professional Official Practice Tests, 2nd Edition.pdf
```

### 数据库配置
在 `config.py` 中配置 MySQL 连接信息

---

## 快速開始
1. 安裝依賴
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```
2. 建資料庫
```bash
mysql -uroot -p < schema.sql
```
3. 設定環境
```bash
cp .env.example .env
# 如使用本環境中的檔案，PDF_PATH可指向 /mnt/data/...pdf
```
4. 解析 PDF → 匯入 MySQL
```bash
python parser_loader.py
```
5. 啟動網站
```bash
python app.py  # http://localhost:8000
```

> 預設解析 Chapter 2 題目與附錄解答。若正則不完全吻合，可微調 `parser_loader.py` 內的正則。
