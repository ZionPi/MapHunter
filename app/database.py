import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# 加载 .env 文件 (本地开发时需要，Docker会自动注入环境变量)
load_dotenv()

def get_db_connection():
    """获取数据库连接"""
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            dbname=os.getenv("DB_NAME"),
            cursor_factory=RealDictCursor # 让查询结果以字典形式返回，方便前端使用
        )
        return conn
    except Exception as e:
        print(f"数据库连接失败: {e}")
        return None