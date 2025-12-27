# -*- coding: utf-8 -*-
from flask import Flask, render_template, request, redirect, url_for, session, flash
import random
import MySQLdb
from config import Config
import parser_loader  # for /admin/reload

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY
app.config['SESSION_PERMANENT'] = False  # Session 在瀏覽器關閉時過期
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 小時過期

def db():
    return MySQLdb.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        passwd=Config.MYSQL_PASSWORD,
        db=Config.MYSQL_DB,
        charset="utf8mb4",
        use_unicode=True,
    )

@app.route("/")
def index():
    conn = db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT c.id, c.title, COUNT(q.id) AS cnt FROM chapters c LEFT JOIN questions q ON q.chapter_id=c.id GROUP BY c.id ORDER BY c.id")
        chapters = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template("index.html", chapters=chapters)

@app.route("/quiz/<int:chapter_id>", methods=["GET", "POST"])
def quiz(chapter_id: int):
    if request.method == "POST":
        mode = request.form.get("mode")
        conn = db()
        cur = conn.cursor()
        try:
            cur.execute("SELECT id FROM questions WHERE chapter_id=%s ORDER BY id", (chapter_id,))
            all_ids = [r[0] for r in cur.fetchall()]
        finally:
            cur.close()
            conn.close()
        if not all_ids:
            flash("此章節沒有題目，請先 /admin/reload 匯入。", "warning")
            return redirect(url_for("index"))
        
        if mode == "all":
            # 從頭全部考試
            ids = all_ids
        elif mode == "random":
            # 隨機考試，選擇題數
            size = int(request.form.get("size", "10"))
            ids = random.sample(all_ids, min(size, len(all_ids)))
        else:
            flash("無效的考試模式。", "warning")
            return redirect(url_for("index"))
        
        session["quiz_ids"] = ids
        session["quiz_idx"] = 0
        session["quiz_score"] = 0
        session["quiz_answers"] = {}  # 初始化答案記錄字典
        return redirect(url_for("question", qid=ids[0]))
    conn = db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT c.id, c.title, COUNT(q.id) AS cnt FROM chapters c LEFT JOIN questions q ON q.chapter_id=c.id WHERE c.id=%s GROUP BY c.id", (chapter_id,))
        chapter = cur.fetchone()
    finally:
        cur.close()
        conn.close()
    if not chapter:
        flash("找不到此章節。", "warning")
        return redirect(url_for("index"))
    return render_template("quiz.html", chapter=chapter)

@app.route("/question/<int:qid>", methods=["GET", "POST"])
def question(qid: int):
    picked = None
    is_correct = None
    
    if request.method == "POST":
        # 保存用戶選擇的答案
        picked = request.form.get("choice")
        if picked:
            # 初始化答案字典（如果不存在）
            if "quiz_answers" not in session:
                session["quiz_answers"] = {}
            
            session["quiz_answers"][str(qid)] = picked
            session.modified = True  # 標記 session 已修改，確保被保存
            
            print(f"[DEBUG] 題目 {qid} 保存答案: {picked}, 全部答案: {session['quiz_answers']}")
            
            # 檢查答案是否正確
            conn = db()
            cur = conn.cursor()
            try:
                cur.execute("SELECT correct FROM questions WHERE id=%s", (qid,))
                row = cur.fetchone()
            finally:
                cur.close()
                conn.close()
            correct = (row[0] or "").strip() if row else ""
            if picked == correct:
                is_correct = True
            else:
                is_correct = False

    conn = db()
    cur = conn.cursor()
    try:
        cur.execute(
            """            SELECT q.id, c.title, q.q_no, q.stem, q.option_a, q.option_b, q.option_c, q.option_d, q.correct, q.explanation
            FROM questions q JOIN chapters c ON q.chapter_id=c.id WHERE q.id=%s
            """, (qid,))
        row = cur.fetchone()
    finally:
        cur.close()
        conn.close()
    if not row:
        flash("找不到這一題。", "warning")
        return redirect(url_for("index"))
    q = {
        "id": row[0], "chapter": row[1], "q_no": row[2], "stem": row[3],
        "A": row[4], "B": row[5], "C": row[6], "D": row[7],
        "correct": (row[8] or "").strip(), "explanation": row[9] or ""
    }
    
    # 從 session 中取得之前保存的答案
    if "quiz_answers" in session:
        saved_answer = session["quiz_answers"].get(str(qid))
        if saved_answer:
            picked = saved_answer
            print(f"[DEBUG] 題目 {qid} 從 session 恢復答案: {saved_answer}")
            # 如果有保存的答案但還沒有計算 is_correct，就計算一下
            if is_correct is None:
                correct = q["correct"]
                if saved_answer == correct:
                    is_correct = True
                else:
                    is_correct = False
    
    # 計算是否有下一題和上一題
    next_id = None
    prev_id = None
    has_next = False
    has_prev = False
    if "quiz_ids" in session:
        idx = session.get("quiz_idx", 0)
        ids = session["quiz_ids"]
        if idx + 1 < len(ids):
            next_id = ids[idx + 1]
            has_next = True
        if idx > 0:
            prev_id = ids[idx - 1]
            has_prev = True
    
    return render_template("question.html", q=q, picked=picked, is_correct=is_correct, next_id=next_id, has_next=has_next, prev_id=prev_id, has_prev=has_prev)

@app.route("/result")
def result():
    # 計算最終得分
    if "quiz_answers" not in session or "quiz_ids" not in session:
        flash("考試未開始或已結束。", "warning")
        return redirect(url_for("index"))
    
    answers = session["quiz_answers"]
    quiz_ids = session["quiz_ids"]
    score = 0
    
    conn = db()
    cur = conn.cursor()
    try:
        for qid in quiz_ids:
            cur.execute("SELECT correct FROM questions WHERE id=%s", (qid,))
            row = cur.fetchone()
            if row:
                correct_answer = (row[0] or "").strip()
                user_answer = answers.get(str(qid), "").strip()
                if user_answer == correct_answer and user_answer:
                    score += 1
    finally:
        cur.close()
        conn.close()
    
    total = len(quiz_ids)
    return render_template("result.html", score=score, total=total)

@app.route("/next-question")
def next_question():
    if "quiz_ids" not in session:
        flash("考試已結束。", "warning")
        return redirect(url_for("index"))
    
    idx = session.get("quiz_idx", 0)
    ids = session["quiz_ids"]
    
    if idx + 1 < len(ids):
        session["quiz_idx"] = idx + 1
        return redirect(url_for("question", qid=ids[idx + 1]))
    else:
        return redirect(url_for("result"))

@app.route("/prev-question")
def prev_question():
    if "quiz_ids" not in session:
        flash("考試已結束。", "warning")
        return redirect(url_for("index"))
    
    idx = session.get("quiz_idx", 0)
    ids = session["quiz_ids"]
    
    if idx > 0:
        session["quiz_idx"] = idx - 1
        return redirect(url_for("question", qid=ids[idx - 1]))
    else:
        flash("已經是第一題。", "info")
        return redirect(url_for("question", qid=ids[0]))

@app.route("/admin/reload")
def admin_reload():
    parser_loader.load_chapter1()  # WHY: quick dev refresh from PDF -> DB
    flash("已重新解析 Chapter 1 並寫入 DB。", "info")
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
