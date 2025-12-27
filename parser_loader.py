# -*- coding: utf-8 -*-
"""Parse CCSP PDF Chapter 1 questions & explanations, then load into MySQL."""
import re
import sys
import os
from typing import Dict, Tuple
from PyPDF2 import PdfReader
import MySQLdb
from config import Config

# WHY: PDF line breaks are inconsistent; regex are tolerant on whitespace.
Q_BLOCK_RE = re.compile(
    r"(?P<qno>^\s*(\d+))\.\s*(?P<stem>.+?)(?=(?:\n\s*\d+\.\s*)|\Z)",
    flags=re.S | re.M
)
CHOICE_RE = re.compile(r"^\s*([A-D])\.\s*(.+)", flags=re.M)

ANS_BLOCK_RE = re.compile(
    r"^\s*(?P<qno>\d+)\.\s*(?P<ans>[A-D])\.\s*(?P<exp>.+?)(?=(?:^\s*\d+\.\s*[A-D]\.)|\Z)",
    flags=re.S | re.M
)

def _clean_text(text: str) -> str:
    """Clean extracted PDF text by fixing broken words."""
    if not text:
        return text
    
    # 修复特定的常见断词（扩大词典）
    replacements = {
        # Common tech terms
        r'\bap plication\b': 'application',
        r'\bap plications\b': 'applications',
        r'\bim plementation\b': 'implementation',
        r'\bim plementing\b': 'implementation',
        r'\bim plement\b': 'implement',
        r'\ben vironment\b': 'environment',
        r'\ben vironments\b': 'environments',
        r'\bor ganization\b': 'organization',
        r'\bor ganizations\b': 'organizations',
        r'\bor ganizational\b': 'organizational',
        r'\bin formation\b': 'information',
        r'\bcon figuration\b': 'configuration',
        r'\bcon figurations\b': 'configurations',
        r'\bse curity\b': 'security',
        r'\bse curit y\b': 'security',
        r'\bsecurit y\b': 'security',
        r'\bmanage ment\b': 'management',
        r'\bmana gement\b': 'management',
        r'\bperfor mance\b': 'performance',
        r'\bavail ability\b': 'availability',
        r'\bconfiden tiality\b': 'confidentiality',
        r'\bconfidenti ality\b': 'confidentiality',
        r'\bauthenti cation\b': 'authentication',
        r'\bauthori zation\b': 'authorization',
        r'\bauthoriz ation\b': 'authorization',
        r'\bencr yption\b': 'encryption',
        r'\bencr ypt\b': 'encrypt',
        r'\bencr ypted\b': 'encrypted',
        r'\binfrastru cture\b': 'infrastructure',
        r'\bvirtuali zation\b': 'virtualization',
        r'\bcom pany\b': 'company',
        r'\bcom panies\b': 'companies',
        r'\bstan dard\b': 'standard',
        r'\bstan dards\b': 'standards',
        r'\bdevelo pment\b': 'development',
        r'\bdevelo per\b': 'developer',
        r'\bdevelo pers\b': 'developers',
        r'\binte grity\b': 'integrity',
        r'\binte gration\b': 'integration',
        r'\binte grate\b': 'integrate',
        r'\binte grated\b': 'integrated',
        r'\bemp loyee\b': 'employee',
        r'\bemp loyees\b': 'employees',
        r'\bdistr ust\b': 'distrust',
        r'\bdist rust\b': 'distrust',
        r'\bco llusion\b': 'collusion',
        r'\bcol lusion\b': 'collusion',
        r'\bunaut horize\b': 'unauthorize',
        r'\bunauth orize\b': 'unauthorize',
        r'\bunau thorized\b': 'unauthorized',
        r'\bena bles\b': 'enables',
        r'\bena ble\b': 'enable',
        r'\bthie ves\b': 'thieves',
        r'\bfaci lity\b': 'facility',
        r'\bfacili ty\b': 'facility',
        r'\bfacil ity\b': 'facility',
        r'\bmatr ices\b': 'matrices',
        r'\bmatri ces\b': 'matrices',
        r'\brequi res\b': 'requires',
        r'\brequ ires\b': 'requires',
        r'\bdiffe rent\b': 'different',
        r'\bdif ferent\b': 'different',
        r'\bident ity\b': 'identity',
        r'\bidentit y\b': 'identity',
        r'\bacce ss\b': 'access',
        r'\bac cess\b': 'access',
        r'\bdacc ess\b': 'daccess',  # 可能是"data access"
        r'\bfollo wing\b': 'following',
        r'\bfollow ing\b': 'following',
        r'\bResilienc y\b': 'Resiliency',
        r'\bresilienc y\b': 'resiliency',
        r'\bRegulator y\b': 'Regulatory',
        r'\bregulator y\b': 'regulatory',
        r'\bcontractu al\b': 'contractual',
        r'\bcontract ual\b': 'contractual',
        r'\blegislati ve\b': 'legislative',
        r'\blegislat ive\b': 'legislative',
        r'\btransiti on\b': 'transition',
        r'\btransit ion\b': 'transition',
        r'\btraditiona l\b': 'traditional',
        r'\btradit ional\b': 'traditional',
        r'\benter prise\b': 'enterprise',
        r'\benterpr ise\b': 'enterprise',
        r'\bconside ring\b': 'considering',
        r'\bconsider ing\b': 'considering',
        r'\bchallen ges\b': 'challenges',
        r'\bchalleng es\b': 'challenges',
        r'\bchallen ge\b': 'challenge',
        r'\bchalleng e\b': 'challenge',
        r'\bprovi der\b': 'provider',
        r'\bprovid er\b': 'provider',
        r'\bexisti ng\b': 'existing',
        r'\bexist ing\b': 'existing',
        r'\bframewor ks\b': 'frameworks',
        r'\bframework s\b': 'frameworks',
        r'\bframewor k\b': 'framework',
        r'\bsubje ct\b': 'subject',
        r'\bsubj ect\b': 'subject',
        r'\bmatt er\b': 'matter',
        r'\bmat ter\b': 'matter',
        r'\bexpe rt\b': 'expert',
        r'\bexp ert\b': 'expert',
        r'\bcompl y\b': 'comply',
        r'\bcom ply\b': 'comply',
        r'\brequir ed\b': 'required',
        r'\brequ ired\b': 'required',
    }
    
    for pattern, replacement in replacements.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    
    # 移除多余的空格
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()

def _read_pdf_text(path: str, start_page: int = None, end_page: int = None) -> str:
    """Read PDF text from specific page range or all pages."""
    reader = PdfReader(path)
    chunks = []
    
    if start_page is None:
        start_page = 0
    if end_page is None:
        end_page = len(reader.pages)
    
    for page_idx in range(start_page, end_page):
        txt = reader.pages[page_idx].extract_text() or ""
        chunks.append(txt)
    return "\n".join(chunks)

def _slice_by_headers(full: str, start_header: str, end_header: str) -> str:
    start = full.find(start_header)
    end = full.find(end_header, start + 1) if start >= 0 else -1
    return full[start:end] if (start >= 0 and end > start) else ""

def _parse_questions(block: str) -> Dict[int, Dict]:
    out = {}
    for m in Q_BLOCK_RE.finditer(block):
        qno = int(m.group("qno"))
        raw = m.group(0).strip()
        stem = m.group("stem").strip()
        choices = dict(A="", B="", C="", D="")
        for cm in CHOICE_RE.finditer(raw):
            choices[cm.group(1)] = cm.group(2).strip()
        stem_only = re.split(r"\n\s*A\.\s*", stem, maxsplit=1)[0].strip()
        
        # 清理文本，修复断词问题
        stem_only = _clean_text(stem_only)
        for key in choices:
            choices[key] = _clean_text(choices[key])
        
        out[qno] = {
            "q_no": qno,
            "stem": stem_only,
            "option_a": choices["A"],
            "option_b": choices["B"],
            "option_c": choices["C"],
            "option_d": choices["D"],
            "raw_block": raw
        }
    return out

def _parse_answers(block: str) -> Dict[int, Tuple[str, str]]:
    ans = {}
    for m in ANS_BLOCK_RE.finditer(block):
        qno = int(m.group("qno"))
        ans_letter = m.group("ans").strip()
        exp = m.group("exp").strip()
        # 清理解释文本
        exp = _clean_text(exp)
        ans[qno] = (ans_letter, exp)
    return ans

def _mysql_conn():
    return MySQLdb.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        passwd=Config.MYSQL_PASSWORD,
        db=Config.MYSQL_DB,
        charset="utf8mb4",
        use_unicode=True,
    )

def _upsert_chapter(cur, title: str) -> int:
    cur.execute("INSERT IGNORE INTO chapters(title) VALUES(%s)", (title,))
    cur.execute("SELECT id FROM chapters WHERE title=%s", (title,))
    return int(cur.fetchone()[0])

def _save_questions(questions, answers, chapter_title: str):
    conn = _mysql_conn()
    cur = conn.cursor()
    try:
        ch_id = _upsert_chapter(cur, chapter_title)
        for qno, q in questions.items():
            correct, exp = answers.get(qno, (None, None))
            cur.execute(
                """
                INSERT INTO questions(chapter_id,q_no,stem,option_a,option_b,option_c,option_d,correct,explanation,raw_block)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON DUPLICATE KEY UPDATE
                  stem=VALUES(stem),
                  option_a=VALUES(option_a),
                  option_b=VALUES(option_b),
                  option_c=VALUES(option_c),
                  option_d=VALUES(option_d),
                  correct=VALUES(correct),
                  explanation=VALUES(explanation),
                  raw_block=VALUES(raw_block)
                """,
                (ch_id, qno, q["stem"], q["option_a"], q["option_b"], q["option_c"], q["option_d"],
                 correct, exp, q["raw_block"]
                )
            )
        conn.commit()
    finally:
        cur.close()
        conn.close()

def load_chapter1():
    """Load Chapter 1 questions and answers from PDF into database."""
    # 获取程式所在目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    pdf_path = os.path.join(current_dir, "(ISC)2 CCSP Certified Cloud Security Professional Official Practice Tests, 2nd Edition.pdf")
    
    # 检查文件是否存在
    if not os.path.exists(pdf_path):
        print(f"ERROR: PDF file not found at: {pdf_path}")
        print(f"Current directory: {current_dir}")
        sys.exit(1)
    
    print(f"Reading PDF: {pdf_path}")
    
    # 第一章题目: 页面 30-60 (索引 29-59)
    chap1_q_start = 29
    chap1_q_end = 59
    
    # 第一章答案: 页面 228-251 (索引 227-250) 
    chap1_a_start = 227
    chap1_a_end = 250
    
    print(f"Extracting Chapter 1 questions from pages {chap1_q_start+1}-{chap1_q_end}...")
    q_block = _read_pdf_text(pdf_path, chap1_q_start, chap1_q_end)
    
    print(f"Extracting Chapter 1 answers from pages {chap1_a_start+1}-{chap1_a_end}...")
    ans_block = _read_pdf_text(pdf_path, chap1_a_start, chap1_a_end)
    
    print("Parsing questions and answers...")
    questions = _parse_questions(q_block)
    answers = _parse_answers(ans_block)
    
    if len(questions) == 0:
        print("ERROR: No questions found!")
        sys.exit(2)
    
    print(f"Saving {len(questions)} questions to database...")
    _save_questions(questions, answers, "Chapter 1: Cloud Concepts, Architecture and Design")
    
    print(f"\n✓ Successfully loaded {len(questions)} questions")
    print(f"✓ Matched {len([k for k in questions if k in answers])}/{len(questions)} answers")

if __name__ == "__main__":
    load_chapter1()