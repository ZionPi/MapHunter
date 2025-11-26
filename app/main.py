import json
import os
import hashlib
import re
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from datetime import datetime
import random

from app.database import get_db_connection

# --- 路径配置 ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
HISTORY_FILE = os.path.join(DATA_DIR, "history.json")

os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

app = FastAPI(title="区域猎人")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# --- 辅助函数 ---

def get_stable_color(text: str) -> str:
    if not text: return "#00ff00"
    hash_object = hashlib.md5(text.encode())
    hash_hex = hash_object.hexdigest()
    r = min(255, int(hash_hex[0:2], 16) + 50)
    g = min(255, int(hash_hex[2:4], 16) + 50)
    b = min(255, int(hash_hex[4:6], 16) + 100)
    return "#{:02x}{:02x}{:02x}".format(r, g, b)

def save_history(keyword: str):
    if not keyword or not keyword.strip(): return
    history = []
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f: history = json.load(f)
        except: pass
    
    # 简单的去重逻辑
    history = [h for h in history if h['keyword'] != keyword]
    history.insert(0, {"keyword": keyword, "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[:50], f, ensure_ascii=False, indent=2)

def process_row(row):
    """
    数据清洗核心：增强版
    逻辑：DB列优先 -> 如果为空 -> 尝试从 GeoJSON 内部属性提取 -> 最后默认值
    """
    # 1. 尝试获取数据库列 (兼容大小写，RealDictCursor 有时对大小写敏感)
    # 这里把 row 的 key 全部转小写匹配一下，防止 'Code' vs 'code' 的问题
    row_lower = {k.lower(): v for k, v in row.items()}
    db_code = row_lower.get('code')
    db_name = row_lower.get('name')
    raw_geo = row_lower.get('geojson')
    
    if not raw_geo: return None
    
    geometry = None
    geo_props = {} # 用于存储 GeoJSON 内部自带的属性

    try:
        # 2. 解析 JSON
        geo_data = json.loads(raw_geo) if isinstance(raw_geo, str) else raw_geo
        
        # 3. 提取 Geometry 和 内部 Properties (处理 FeatureCollection 和 Feature)
        if geo_data.get('type') == 'FeatureCollection':
            if geo_data.get('features'):
                first_feature = geo_data['features'][0]
                geometry = first_feature.get('geometry')
                geo_props = first_feature.get('properties', {})
        elif geo_data.get('type') == 'Feature':
            geometry = geo_data.get('geometry')
            geo_props = geo_data.get('properties', {})
        else:
            geometry = geo_data
            # 如果是纯 Geometry，就没有 properties
            
    except Exception as e:
        print(f"GeoJSON解析错误: {e}")
        return None

    if not geometry: return None

    # 4. 智能属性合并 (这是修复的关键！)
    # 优先用数据库的值，如果没有，就用 GeoJSON 里的 'adcode' 或 'name'
    # SQL 里的 JSON 包含: {"adcode": 420323200, "name": "潘口乡"...}
    
    final_code = str(db_code) if db_code else str(geo_props.get('adcode', geo_props.get('code', '')))
    final_name = str(db_name) if db_name else geo_props.get('name', '')
    
    # 如果还是空的，给个默认值，防止前端报错
    if not final_code or final_code == 'None': final_code = f"RND_{random.randint(1000,9999)}"
    if not final_name or final_name == 'None': final_name = "未知区域"

    # print(f"--------------------------------------------------")
    # print(f"[DEBUG] 正在处理区域: {final_name}")
    # print(f"[DEBUG] Code: {final_code} (类型: {type(final_code)})")
    # print(f"[DEBUG] Geometry存在: {'是' if geometry else '否'}")
    
    result_dict = {
        "type": "Feature",
        "properties": {
            "code": str(final_code), # 强制转字符串
            "name": str(final_name), # 强制转字符串
            "ui_color": get_stable_color(final_name or final_code)
        },
        "geometry": geometry
    }
    print(f"[DEBUG] 最终生成 Properties: {result_dict['properties']}")
    return result_dict
# --- API 接口 ---

@app.get("/")
async def read_root():
    index_path = os.path.join(TEMPLATES_DIR, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f: return HTMLResponse(content=f.read())
    return {"message": "Backend running."}

@app.get("/api/history")
async def get_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f: return json.load(f)
        except: pass
    return []

@app.delete("/api/history")
async def clear_history():
    with open(HISTORY_FILE, "w", encoding="utf-8") as f: json.dump([], f)
    return {"status": "cleared"}

@app.get("/api/search")
async def search_area(q: str = Query(..., min_length=1)):
    conn = get_db_connection()
    if not conn: raise HTTPException(status_code=500, detail="DB Error")
    
    try:
        with conn.cursor() as cur:
            sql = ""
            params = ()
            
            # 逻辑 1: 纯数字 -> 搜索 CODE
            if re.match(r'^\d+$', q):
                sql = 'SELECT code, name, geojson FROM "public"."zd_area" WHERE code LIKE %s LIMIT 5'
                params = (f"{q}%",) # 支持 code 前缀搜索
                
            # 逻辑 2: 包含逗号或空格 -> 尝试解析为经纬度 (110.1, 32.2)
            elif re.search(r'[\d\.]+[,\s]+[\d\.]+', q):
                try:
                    # 简单的正则提取两个数字
                    nums = re.findall(r'(\d+\.?\d*)', q)
                    if len(nums) >= 2:
                        lng, lat = float(nums[0]), float(nums[1])
                        # 简单的矩形范围搜索 (容差 0.05度 约5公里)
                        sql = """
                            SELECT code, name, geojson FROM "public"."zd_area" 
                            WHERE x BETWEEN %s AND %s 
                            AND y BETWEEN %s AND %s 
                            LIMIT 5
                        """
                        delta = 0.05
                        params = (lng - delta, lng + delta, lat - delta, lat + delta)
                except: pass # 解析失败回退到名称搜索

            # 逻辑 3: 默认 -> 搜索名称
            if not sql:
                sql = 'SELECT code, name, geojson FROM "public"."zd_area" WHERE name LIKE %s LIMIT 10'
                params = (f"%{q}%",)

            cur.execute(sql, params)
            rows = cur.fetchall()
            
            results = [r for r in [process_row(row) for row in rows] if r]
            
            if results: save_history(q)
            return {"results": results}
            
    except Exception as e:
        print(f"Error: {e}")
        return {"results": []}
    finally: conn.close()

@app.get("/api/list")
async def list_areas():
    conn = get_db_connection()
    if not conn: return {"results": []}
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT code, name, geojson FROM "public"."zd_area" ORDER BY RANDOM() LIMIT 50')
            rows = cur.fetchall()
            return {"results": [r for r in [process_row(row) for row in rows] if r]}
    finally: conn.close()

@app.get("/api/random")
async def random_area():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT code, name, geojson FROM "public"."zd_area" ORDER BY RANDOM() LIMIT 1')
            row = cur.fetchone()
            if row: return process_row(row)
            raise HTTPException(status_code=404)
    finally: conn.close()