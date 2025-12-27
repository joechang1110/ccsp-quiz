import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "ccsp")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "root")
    MYSQL_DB = os.getenv("MYSQL_DB", "ccsp_quiz")
    PDF_PATH = os.getenv("PDF_PATH", ".\\(ISC)2 CCSP Certified Cloud Security Professional Official Practice Tests, 2nd Edition.pdf")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret")
