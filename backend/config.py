"""APS 排产系统配置模块"""
import os

# 项目根目录：backend 目录的上一级
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR, exist_ok=True)

# SQLite 数据库路径：项目根目录的 data/aps.db
DATABASE_URL = "sqlite:///" + os.path.join(DATA_DIR, "aps.db")

HOST = "127.0.0.1"
PORT = 58089
