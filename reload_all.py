# -*- coding: utf-8 -*-
"""Clear database and reload all chapters from PDF."""
import MySQLdb
from config import Config
import parser_loader
import load_all_chapters

def clear_database():
    """Clear all questions and chapters from database."""
    print("Connecting to database...")
    conn = MySQLdb.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        passwd=Config.MYSQL_PASSWORD,
        db=Config.MYSQL_DB,
        charset="utf8mb4",
        use_unicode=True,
    )
    cur = conn.cursor()
    
    try:
        print("Clearing questions table...")
        cur.execute("DELETE FROM questions")
        print("Clearing chapters table...")
        cur.execute("DELETE FROM chapters")
        conn.commit()
        print("✓ Database cleared successfully")
    except Exception as e:
        print(f"ERROR clearing database: {e}")
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

def reload_all():
    """Clear database and reload all chapters."""
    print("="*60)
    print("CCSP Quiz - Database Reload")
    print("="*60)
    print()
    
    # Clear database
    clear_database()
    print()
    
    # Load all chapters (1-6)
    print("="*60)
    print("Loading all chapters (1-6)...")
    print("="*60)
    load_all_chapters.load_all_chapters()
    
    print()
    print("="*60)
    print("✓ All chapters reloaded successfully!")
    print("="*60)

if __name__ == "__main__":
    reload_all()
