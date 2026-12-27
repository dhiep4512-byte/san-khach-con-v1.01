# -*- coding: utf-8 -*-
"""
PropHunter v1.01 — Thorium Cloud Edition (Google Cloud / Microsoft Azure)
- Đo tốc độ phản hồi (SLA) + bộ lọc tự học từ thao tác của bạn
- Tổng hợp nhu cầu thị trường (khu vực, tầm giá, số tầng, xu hướng theo tuần, đối chiếu kho)
- Flask + SQLite (không còn hỏng file JSON khi nhiều bài đến cùng lúc)
- Phục vụ luôn giao diện tại http://127.0.0.1:5050 (không cần CORS)
- Lọc không dấu, tách mua/thuê, đọc khoảng giá, nhận diện môi giới, ghép căn theo giá
- Telegram: cảnh báo kèm nút bấm, nhắc follow-up, báo cáo cuối ngày
"""
import csv
import hashlib
import html
import io
import json
import math
import os
import random
import re
import shutil
import sqlite3
import statistics
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
import uuid
from contextlib import contextmanager
from datetime import datetime

from flask import Flask, Response, abort, jsonify, request, send_from_directory

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "prophunter.db")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
HOST = os.environ.get("PROPHUNTER_HOST", "127.0.0.1")
PORT = int(os.environ.get("PROPHUNTER_PORT", "5050"))
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
ALLOWED_ORIGINS = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}
for _extra in os.environ.get("PROPHUNTER_ALLOWED_HOSTS", "").split(","):
    _h = _extra.strip()
    if _h:
        _hp = _h if ":" in _h else f"{_h}:{PORT}"
        ALLOWED_HOSTS.add(_hp)
        ALLOWED_HOSTS.add(_h)
        ALLOWED_ORIGINS.add(f"http://{_hp}")
        ALLOWED_ORIGINS.add(f"https://{_h}")

STAGES = ["Mới bắt", "Đã nhắn/gọi", "Đã hẹn xem nhà", "Đã chốt", "Không hợp"]
CONTACTED_STAGES = ("Đã nhắn/gọi", "Đã hẹn xem nhà", "Đã chốt")
GENERIC_AUTHORS = {"thanh vien fb", "khach an danh", "user threads", "user instagram", "khach hang", "khach test"}

DEFAULT_CONFIG = {
    "telegram_token": os.environ.get("PROPHUNTER_TELEGRAM_TOKEN", "9005310961:AAE4aKwRfiTLHRcgj_EmgD1_ccYFMBT9HSE"),
    "gsheet_webhook_url": "",
    "fb_groups_may1": ["https://www.facebook.com/groups/feed/", "https://www.threads.net/"],
    "fb_groups_may1_edge2": [],
    "fb_auto_chrono": True,
    "telegram_chat_id": os.environ.get("PROPHUNTER_TELEGRAM_CHAT_ID", "9099511523"),
    "telegram_alert_leads": False,
    "telegram_min_score": 8,
    "report_hour": 21,
    "min_save_score": 4,
    "max_age_hours": 168,
    "sla_minutes": 15,
    "sla_min_score": 8,
    "ml_enabled": True,
    "auto_comment": True,
    "auto_comment_min_score": 1,
    "auto_comment_templates": [],
    "schedule_enabled": True,
    "schedule_start": "08:00",
    "schedule_end": "22:00",
    "schedule_manage_browser": True,
    "group_names": {},
    "price_buy_edges": [3, 5, 7, 10],      # mốc giá mua, đơn vị tỷ
    "price_rent_edges": [5, 10, 20],       # mốc giá thuê, đơn vị triệu/tháng
    "districts": [
        "Ba Đình", "Hoàn Kiếm", "Hai Bà Trưng", "Đống Đa", "Tây Hồ", "Cầu Giấy", "Thanh Xuân",
        "Hoàng Mai", "Long Biên", "Hà Đông", "Nam Từ Liêm", "Bắc Từ Liêm",
    ],
    "priority_districts": ["Ba Đình", "Đống Đa", "Cầu Giấy", "Thanh Xuân", "Tây Hồ", "Nam Từ Liêm", "Bắc Từ Liêm", "Hoàng Mai", "Hà Đông", "Hai Bà Trưng"],
    "must_have_intent": [
        "tìm mua", "cần mua", "muốn mua", "tìm nhà", "tìm đất", "tìm chung cư", "tìm căn", "cần tìm",
        "cần thuê", "tìm thuê", "muốn thuê", "tìm phòng", "thuê phòng", "tìm phòng trọ",
        "tìm trọ", "thuê trọ", "cần trọ", "cần phòng", "tìm studio", "tìm 1n1k", "tìm 2n1k", "tìm ccmn",
        "cần thuê phòng", "muốn thuê phòng", "tìm nhà thuê", "thuê chung cư", "tìm chung cư mini",
    "ai có phòng", "bác nào có phòng", "ai còn phòng", "còn phòng nào", "ai có nhà", "bác nào có nhà", "ai còn nhà",
        "tài chính quanh", "tài chính tầm", "tài chính khoảng", "ngân sách",
        "nhờ anh chị tìm", "nhờ ae tìm", "nhờ mọi người tìm", "ai có căn", "bác nào có căn",
        "còn căn nào",
    ],
    "strict_exclude": [
        "hoa hồng", "ae đẩy", "anh em đẩy", "chính chủ gửi", "cắt lỗ",
        "kết nối ae", "nhận ký gửi", "tuyển cộng tác viên", "tuyển sale",
        "sổ đỏ cất két", "sổ đỏ chính chủ", "nhà mới kính coong", "full nội thất",
        "thiết kế 5 tầng", "thiết kế 4 tầng", "mặt tiền rộng", "chào bán",
        "bán gấp căn", "cho thuê căn", "giá chỉ", "liên hệ xem nhà",
        "ở ghép", "tìm bạn ở ghép", "tìm nữ ở ghép", "tìm nam ở ghép", "tìm người ở ghép",
        "nhượng phòng", "pass phòng", "sang nhượng phòng",
    ],
    "agent_phrases": [
        "cho khách", "khách của mình", "bên mình có khách", "đang có khách", "khách hàng của mình",
    ],
    "templates": {
        "comment": [
            "Chào {ten}, mình đang có {can} đúng tiêu chí bạn quan tâm. Mình gửi thông tin chi tiết qua tin nhắn nhé!",
            "Chào {ten}, bên mình vừa có {can}, khá sát nhu cầu của bạn. Mình nhắn riêng để bạn xem thử nhé.",
            "Mình có {can} hợp với yêu cầu của {ten}. Mình inbox chi tiết và ảnh thực tế nhé!",
        ],
        "dm": [
            "Chào {ten}, mình thấy bạn đang tìm {loai} khu {khu}, tài chính {taichinh}. Bên mình có sẵn {can}. Bạn tiện khung giờ nào để mình gửi ảnh và thông tin pháp lý?",
            "Chào {ten}, mình là môi giới khu {khu}. Mình đang có {can}, đúng tầm {taichinh} bạn nhắc. Bạn cho mình xin vài phút để trao đổi nhé?",
            "Chào {ten}, mình đọc bài của bạn về nhu cầu {loai} khu {khu}. Mình có {can}, bạn muốn mình gửi chi tiết qua Zalo hay tại đây ạ?",
        ],
    },
}

app = Flask(__name__, static_folder=None)
DB_LOCK = threading.RLock()
LAST_SCAN_TS = time.time()
HEARTBEAT_ALERTED = False
AUTH_ALERT_LOCK = threading.Lock()
AUTH_ALERT_TS = {}
AUTH_ALERT_COOLDOWN = 1800
COMMENT_PICK_LOCK = threading.Lock()
COMMENT_DECK = []
COMMENT_DECK_SOURCE = ()
LAST_COMMENT_TEXT = ""


# ───────────────────────── Tiện ích chung ─────────────────────────
def fold(text):
    """Chữ thường, bỏ dấu tiếng Việt, gộp khoảng trắng."""
    t = unicodedata.normalize("NFKD", (text or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.replace("đ", "d")
    return re.sub(r"\s+", " ", t).strip()


_KW_RE_CACHE = {}


def _kw_re(kw):
    k = fold(kw)
    if not k:
        return None
    pat = _KW_RE_CACHE.get(k)
    if pat is None:
        pat = re.compile(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])")
        _KW_RE_CACHE[k] = pat
    return pat


def has_any(text, keywords):
    """Trả về từ khóa đầu tiên có trong text (text đã fold), khớp theo ranh giới từ."""
    for kw in keywords:
        pat = _kw_re(kw)
        if pat and pat.search(text):
            return kw
    return None


def count_hits(text, keywords):
    n = 0
    for kw in keywords:
        pat = _kw_re(kw)
        if pat and pat.search(text):
            n += 1
    return n


def now_ts():
    return int(time.time())


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


# ───────────────────────── Cơ sở dữ liệu ─────────────────────────
@contextmanager
def db():
    with DB_LOCK:
        conn = sqlite3.connect(DB_PATH, timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def ensure_columns(c, table, cols):
    have = {r["name"] for r in c.execute(f"PRAGMA table_info({table})")}
    for name, decl in cols.items():
        if name not in have:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")


def init_db():
    with db() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=NORMAL")
        c.execute("PRAGMA temp_store=MEMORY")
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id TEXT PRIMARY KEY, hash TEXT UNIQUE, created_ts INTEGER, post_ts INTEGER,
                platform TEXT, source_type TEXT, author TEXT, author_url TEXT, phone TEXT,
                group_name TEXT, content TEXT, url TEXT, deal TEXT, districts TEXT,
                bmin REAL, bmax REAL, floors INTEGER, score INTEGER, is_agent INTEGER DEFAULT 0,
                stage TEXT DEFAULT 'Mới bắt', followup_ts INTEGER, due_notified INTEGER DEFAULT 0,
                notes TEXT DEFAULT '[]', rev INTEGER DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_leads_rev ON leads(rev);
            CREATE INDEX IF NOT EXISTS idx_leads_phone ON leads(phone);
            CREATE INDEX IF NOT EXISTS idx_leads_url ON leads(author_url);
            CREATE INDEX IF NOT EXISTS idx_leads_stage_ts ON leads(stage, created_ts);
            CREATE TABLE IF NOT EXISTS inventory (
                id TEXT PRIMARY KEY, title TEXT, deal_type TEXT, district TEXT, price REAL,
                area REAL, floors INTEGER, status TEXT DEFAULT 'Còn hàng', link TEXT, created_ts INTEGER
            );
            CREATE TABLE IF NOT EXISTS blocked (key TEXT PRIMARY KEY, label TEXT, ts INTEGER);
            CREATE TABLE IF NOT EXISTS stats (
                day TEXT PRIMARY KEY, scanned INTEGER DEFAULT 0, candidates INTEGER DEFAULT 0,
                saved INTEGER DEFAULT 0, merged INTEGER DEFAULT 0, dup INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT);
            CREATE TABLE IF NOT EXISTS commented_posts (
                post_key TEXT PRIMARY KEY, lead_id TEXT, ts INTEGER
            );
            CREATE TABLE IF NOT EXISTS comment_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts INTEGER, lead_id TEXT, author TEXT, url TEXT,
                post_key TEXT, ok INTEGER, text TEXT, error TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_comment_logs_ts ON comment_logs(ts DESC);
            """
        )
        ensure_columns(c, "leads", {"contacted_ts": "INTEGER", "sla_notified": "INTEGER DEFAULT 0", "ml_adj": "INTEGER DEFAULT 0", "gsheet_pushed_ts": "INTEGER"})
        ensure_columns(c, "stats", {"ml_dropped": "INTEGER DEFAULT 0"})
        ensure_columns(c, "inventory", {"code": "TEXT DEFAULT ''"})


def kv_get(c, key, default=None):
    row = c.execute("SELECT v FROM kv WHERE k=?", (key,)).fetchone()
    return json.loads(row["v"]) if row else default


def kv_set(c, key, value):
    c.execute("INSERT INTO kv(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (key, json.dumps(value, ensure_ascii=False)))


def is_paused(c=None):
    if c is not None:
        return bool(kv_get(c, "paused", False))
    with db() as conn:
        return bool(kv_get(conn, "paused", False))


def parse_hhmm(val, default_str="08:00"):
    s = str(val or "").strip()
    m = re.match(r"^(\d{1,2}):(\d{2})$", s)
    if not m:
        s = default_str
        m = re.match(r"^(\d{1,2}):(\d{2})$", s)
    hh, mm = int(m.group(1)), int(m.group(2))
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        hh, mm = map(int, default_str.split(":"))
    return hh * 60 + mm, f"{hh:02d}:{mm:02d}"


def is_schedule_active(cfg, now=None):
    now = now or datetime.now()
    cur_min = now.hour * 60 + now.minute
    start_min, _ = parse_hhmm(cfg.get("schedule_start"), "08:00")
    end_min, _ = parse_hhmm(cfg.get("schedule_end"), "22:00")
    if start_min == end_min:
        return True
    if start_min < end_min:
        return start_min <= cur_min < end_min
    return cur_min >= start_min or cur_min < end_min


MANAGED_BROWSER_PROCS = []
MANAGED_BROWSER_LOCK = threading.Lock()


def close_managed_browsers():
    closed = 0
    with MANAGED_BROWSER_LOCK:
        alive = []
        for proc in MANAGED_BROWSER_PROCS:
            if proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=4)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                closed += 1
        MANAGED_BROWSER_PROCS.clear()
        MANAGED_BROWSER_PROCS.extend(alive)
    if closed:
        log(f"[Lịch tự động] Đã đóng {closed} cửa sổ Thorium.")


def normalize_launch_urls(urls, auto_chrono=True):
    out, seen = [], set()
    for raw in (urls or []):
        u = str(raw or "").strip()
        if not u:
            continue
        if not u.lower().startswith(("http://", "https://")):
            if u.startswith(("www.facebook.com/", "facebook.com/", "web.facebook.com/", "threads.net/", "www.threads.net/", "instagram.com/", "www.instagram.com/")):
                u = "https://" + u
            else:
                continue
        if auto_chrono:
            try:
                p = urllib.parse.urlsplit(u)
                host = p.netloc.lower()
                path = p.path.rstrip("/")
                parts = [x for x in path.split("/") if x]
                if "facebook.com" in host and len(parts) == 2 and parts[0] == "groups" and parts[1].lower() not in ("feed", "discover", "joins", "create"):
                    qs = urllib.parse.parse_qs(p.query, keep_blank_values=True)
                    qs["sorting_setting"] = ["CHRONOLOGICAL"]
                    new_q = urllib.parse.urlencode(qs, doseq=True)
                    u = urllib.parse.urlunsplit((p.scheme, p.netloc, path + "/", new_q, ""))
            except Exception:
                pass
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out[:50]


LAUNCH_LINK_SLOTS = (
    ("may1", "fb_groups_may1", "links_may1.txt", "thorium_profile_may1"),
    ("may1_edge2", "fb_groups_may1_edge2", "links_may1_edge2.txt", "thorium_profile_may1_edge2"),
)


def resolve_launch_slot(worker_q):
    w = (worker_q or "may1").strip().lower()
    if w in ("may1_edge2", "may_1_edge2", "1_2"):
        return LAUNCH_LINK_SLOTS[1]
    return LAUNCH_LINK_SLOTS[0]


def sync_launch_files(cfg):
    auto_c = bool(cfg.get("fb_auto_chrono", True))
    for _, key, fname, _ in LAUNCH_LINK_SLOTS:
        urls = normalize_launch_urls(cfg.get(key) or [], auto_chrono=auto_c)
        try:
            with open(os.path.join(BASE_DIR, fname), "w", encoding="utf-8") as f:
                f.write("\n".join(urls) + ("\n" if urls else ""))
        except OSError:
            pass


def get_config(c=None):
    def _load(conn):
        stored = kv_get(conn, "config", {}) or {}
        cfg = json.loads(json.dumps(DEFAULT_CONFIG))
        for k, v in stored.items():
            if k == "templates" and isinstance(v, dict):
                cfg["templates"].update({kk: vv for kk, vv in v.items() if isinstance(vv, list) and vv})
            elif k in cfg:
                cfg[k] = v
        return cfg

    if c is not None:
        return _load(c)
    with db() as conn:
        return _load(conn)


def touch(c, lead_id):
    c.execute("UPDATE leads SET rev=(SELECT COALESCE(MAX(rev),0)+1 FROM leads) WHERE id=?", (lead_id,))


def bump_stat(c, field, n=1):
    day = datetime.now().strftime("%Y-%m-%d")
    c.execute("INSERT OR IGNORE INTO stats(day) VALUES(?)", (day,))
    c.execute(f"UPDATE stats SET {field}={field}+? WHERE day=?", (n, day))


def row_to_lead(r):
    d = dict(r)
    d["districts"] = [x for x in (d.get("districts") or "").split(",") if x]
    try:
        d["notes"] = json.loads(d.get("notes") or "[]")
    except Exception:
        d["notes"] = []
    d["is_agent"] = bool(d.get("is_agent"))
    return d


# ───────────────────────── Phân tích nội dung ─────────────────────────
PHONE_RE = re.compile(r"(?<!\d)(?:\+?84|[0oO])(?:[\s.\-]?[0-9oO]){9,10}(?!\d)")


def extract_phone(text):
    for m in PHONE_RE.finditer(text or ""):
        raw = m.group(0)
        # Chỉ chuyển O/o -> 0 nếu chuỗi chứa phần lớn là chữ số (tránh khớp từ tiếng Anh)
        if sum(ch.isdigit() for ch in raw) < 7:
            continue
        d = re.sub(r"\D", "", raw.replace("O", "0").replace("o", "0"))
        if d.startswith("84"):
            d = "0" + d[2:]
        if re.match(r"^0[35789]\d{8}$", d):
            return d
    return ""


NUM = r"(\d+(?:[.,]\d+)?)"
UNIT = r"(ty|ti|trieu|tr|cu)"


def _n(s):
    return float(s.replace(",", "."))


def _m(v, unit):
    return v * 1000 if unit in ("ty", "ti") else v


def parse_budget(t, deal=""):
    """t đã fold. Trả về (min, max) theo đơn vị triệu đồng, hoặc (None, None)."""
    t_unit = "trieu" if deal == "thue" else "ty"
    # Chuẩn hóa giá triệu viết tắt: "4tr950", "2tr5", "5 củ 5", "3 tr 5", "3tr rưỡi", "3m5"
    t = re.sub(r"(?<![\d.,])(\d+)\s*(?:tr|trieu|cu)\s*ruoi\b", r"\1.5 trieu", t)
    t = re.sub(r"(?<![\d.,])(\d+)(?:tr|trieu)(\d{1,3})(?!\d)",
               lambda m: f"{int(m.group(1)) + int(m.group(2)) / (10 ** len(m.group(2))):g} trieu", t)
    t = re.sub(r"(?<![\d.,])(\d+)\s*(?:tr|trieu|cu)\s+([1-9])(?!(?:\d|[.,]\d))(?!\s*(?:ty|ti|trieu|tr|cu|tang|t\b|ngu|pn|phong|m\b|m2|nguoi|can|lau|met))",
               r"\1.\2 trieu", t)
    t = re.sub(r"(?<!\d)([1-9])m([13456789])(?!(?:\d|[.,]\d))", r"\1.\2 trieu", t)
    # Chuẩn hóa tiếng lóng: "3t5" -> "3.5 ty" (hoặc "3.5 trieu" nếu là bài thuê), "duoi 4t" -> "duoi 4 ty/trieu"
    t = re.sub(r"(?<!\d)(\d+)t([1-9])(?!\d)", rf"\1.\2 {t_unit}", t)
    t = re.sub(r"\b(duoi|tam|quanh|khoang|tai chinh)\s+(\d+(?:[.,]\d+)?)t\b", rf"\1 \2 {t_unit}", t)
    # "3 ty 5" -> "3.5 ty", nhưng giữ nguyên "3 ty 5 tang", "3 ty 2 ngu"
    t = re.sub(r"(?<![\d.,])(\d+)\s*(?:ty|ti)\s+([1-9])(?!(?:\d|[.,]\d))(?!\s*(?:ty|ti|trieu|tr|cu|tang|t\b|ngu|pn|phong|m\b|m2|nguoi|can|lau|met))",
               r"\1.\2 ty", t)
    m = re.search(r"(\d+)\s*(ty|ti)\s*ruoi", t)
    if m:
        v = _m(int(m.group(1)) + 0.5, m.group(2))
        return v, v
    m = re.search(r"(?<!\d)(\d+)(ty|ti)(\d{1,3})(?!\d)", t)
    if m:
        frac = int(m.group(3)) / (10 ** len(m.group(3)))
        v = _m(int(m.group(1)) + frac, m.group(2))
        return v, v
    m = re.search(r"(?<!\d)(\d+)\s*(ty|ti)\s*(\d{3})(?!\d)", t)
    if m:
        v = _m(int(m.group(1)) + int(m.group(3)) / 1000.0, m.group(2))
        return v, v
    m = re.search(NUM + r"\s*" + UNIT + r"?\s*(?:[-~–—]|den|toi)\s*" + NUM + r"\s*" + UNIT + r"\b", t)
    if m:
        u2 = m.group(4)
        u1 = m.group(2) or u2
        a, b = _m(_n(m.group(1)), u1), _m(_n(m.group(3)), u2)
        return min(a, b), max(a, b)
    m = re.search(NUM + r"\s*" + UNIT + r"\b", t)
    if m:
        v = _m(_n(m.group(1)), m.group(2))
        return v, v
    # Nhận diện tiền VND viết đủ (ví dụ 2.500.000đ/tháng, 3.800.000/ tháng, 4.800.000)
    m = re.search(r"(?<![\d.])([1-9]\d{0,2}(?:[.,]\d{3}){2})(?!\d)", t)
    if m:
        val = int(re.sub(r"\D", "", m.group(1)))
        if 500_000 <= val <= 500_000_000:
            v = round(val / 1_000_000.0, 2)
            return v, v
    return None, None


BUY_EXPLICIT_KW = ["tim mua", "can mua", "muon mua", "mua nha", "mua dat", "mua chung cu", "mua can", "tim dat"]
BUY_KW = BUY_EXPLICIT_KW + ["tim nha", "tim chung cu", "tim can"]
RENT_KW = [
    "can thue", "tim thue", "muon thue", "thue phong", "tim phong", "thue nha", "thue can",
    "thue mat bang", "phong tro", "tim tro", "thue tro", "can tro", "can phong", "tim phong tro",
    "tim studio", "tim 1n1k", "tim 2n1k", "tim ccmn", "chung cu mini", "thue chung cu",
    "1n1k", "2n1k", "ccmn", "studio", "vskk",
]
RENT_PRICE_CUES_RE = re.compile(r"(?:/\s*(?:thang|th\b)|\b(?:trieu|tr|cu)\s*/\s*th)")


def detect_deal(t):
    has_buy_explicit = count_hits(t, BUY_EXPLICIT_KW)
    buy, rent = count_hits(t, BUY_KW), count_hits(t, RENT_KW)
    has_rent_price_cue = bool(RENT_PRICE_CUES_RE.search(t))
    if has_rent_price_cue and not has_buy_explicit:
        return "thue"
    if rent > buy:
        return "thue"
    if buy > rent:
        # Nếu chỉ khớp cụm mơ hồ ("tìm nhà", "tìm căn") nhưng ghi giá tầm tiền thuê (<= 50 triệu) -> Thuê
        if not has_buy_explicit:
            lo, hi = parse_budget(t, "")
            if lo is not None and hi is not None and hi <= 50:
                return "thue"
        return "mua"
    if buy == 0:
        lo, hi = parse_budget(t, "")
        if lo is not None and hi is not None:
            if hi <= 50:
                return "thue"
            if lo >= 500:
                return "mua"
        return ""
    pb = min([t.find(k) for k in BUY_KW if t.find(k) >= 0] or [10 ** 6])
    pr = min([t.find(k) for k in RENT_KW if t.find(k) >= 0] or [10 ** 6])
    return "mua" if pb <= pr else "thue"


PARENT_BUY_KW = BUY_KW + ["ban nha", "ban dat", "ban chung cu", "ban can", "chao ban", "ban gap", "so do", "mat tien"]
PARENT_RENT_KW = RENT_KW + ["cho thue", "cho thue phong", "phong trong", "con phong", "tr/thang", "trieu/thang", "/thang", "vskk", "dien nuoc"]


def detect_parent_deal(pt):
    d = detect_deal(pt)
    if d:
        return d
    buy, rent = count_hits(pt, PARENT_BUY_KW), count_hits(pt, PARENT_RENT_KW)
    if buy > rent:
        return "mua"
    if rent > buy:
        return "thue"
    return ""


def find_districts(t, cfg):
    out = []
    for d in cfg.get("districts", []):
        if has_any(t, [d]):
            out.append(d)
    for alias, d in AREA_ALIASES.items():
        if d not in out and has_any(t, [alias]):
            out.append(d)
    return out


def blocked_keys(author, author_url):
    keys = set()
    if author_url:
        keys.add(author_url.strip().lower())
    f = fold(author)
    if f and f not in GENERIC_AUTHORS:
        keys.add("name:" + f)
    return keys


# ───────────────────────── Bộ lọc thông minh 3 tầng (v4.18) ─────────────────────────
# Tầng 1: Gọt bỏ slogan / chữ ký môi giới / cụm "cho thuê" / "tìm khách" trước khi xét ý định.
# Tầng 2: Chấm điểm 2 chiều (sale_score đối trọng buyer_score) + chặn cứng dịch vụ/ở ghép/ngoại tỉnh.
# Tầng 3: Công thức điểm 1-10 ưu tiên khách thật (không cộng điểm SĐT khi có dấu hiệu sale).

SOFT_EXCLUDE = {fold_k for fold_k in ("full noi that", "mat tien rong", "so do chinh chu", "so do cat ket",
                                      "thiet ke 5 tang", "thiet ke 4 tang", "nha moi kinh coong", "gia chi", "cat lo")}
EXTRA_INTENT = [
    "đang kiếm", "kiếm nhà", "kiếm phòng", "kiếm căn", "kiếm trọ", "cần kiếm",
    "tìm trọ", "thuê trọ", "cần trọ", "cần phòng", "tìm phòng trọ",
    "tìm studio", "tìm 1n1k", "tìm 2n1k", "tìm ccmn", "cần thuê phòng",
    "muốn thuê phòng", "tìm nhà thuê", "thuê chung cư", "tìm chung cư mini",
    "ai có phòng", "bác nào có phòng", "ai còn phòng", "còn phòng nào",
    "ai có nhà", "bác nào có nhà", "ai còn nhà",
]
POST_ONLY_BLOCK_INTENT = {"ib minh", "xin gia", "tu van can"}
ROOMMATE_EXCLUDE = [
    "ở ghép", "tìm bạn ở ghép", "tìm nữ ở ghép", "tìm nam ở ghép", "tìm người ở ghép",
    "tìm bạn ghép", "tìm bạn cùng phòng", "ghép nữ", "ghép nam",
    "nhượng phòng", "nhượng lại phòng", "pass phòng", "pass lại phòng", "pass trọ",
    "sang nhượng phòng", "cần tìm 1 bạn", "cần tìm bạn nữ", "cần tìm bạn nam",
]
NON_BDS_SERVICE_EXCLUDE = [
    "dịch vụ dọn nhà", "vận chuyển rác", "dọn rác gia đình", "dọn đồ cũ",
    "chuyển nhà trọn gói", "chuyển trọ giá rẻ", "chở đồ chuyển trọ",
    "rác đi nhà sạch", "hút bể phốt", "thông tắc cống", "vệ sinh điều hòa", "sửa điều hòa",
]
OUT_OF_HANOI_KW = [
    "bình thạnh", "tân bình", "gò vấp", "thủ đức", "phú nhuận", "bình tân", "tân phú",
    "quận 1-2-3", "quận 1", "quận 2", "quận 3", "quận 4", "quận 7", "quận 10",
    "sài gòn", "tp.hcm", "tphcm", "hồ chí minh", "đà nẵng",
]
SPAM_CLOAK_RE = re.compile(r"-{2,}[a-z]{1,4}-{2,}")
TRAILING_FB_UI_RE = re.compile(r"(?:\s*(?:-\s*\[\s*\][a-zA-Z0-9\s]{0,6})?(?:Ẩn bớt|An bot|See less|Xem thêm|See more)\s*)+$", re.I)

# Tầng 1: Các cụm mồi nhử / chữ ký / lời rao cần gọt bỏ trước khi kiểm tra ý định khách thật
BAIT_STRIP_PATTERNS = [
    # Chữ ký dịch vụ hỗ trợ tìm phòng (không gọt nếu đứng sau "ai/nào/cần/nhờ" như "có ai hỗ trợ tìm phòng không")
    re.compile(r"(?<!ai )(?<!nao )(?<!can )(?<!nho )\b(?:ho\s+tro|tu\s+van|nhan|chuyen|giup)\s+(?:xem\s+(?:phong|nha)\s*[,/&\-]?\s*)?(?:tim|kiem|thue)\s+(?:cac\s+)?(?:phong|tro|nha|can|ccmn|studio|mat\s+bang|nguyen\s+can)[^\n.!?;]{0,65}"),
    # Slogan quảng cáo
    re.compile(r"\bkhong\s+can\s+tim\s+dau\s+xa\b"),
    re.compile(r"\btim\s+(?:phong|tro|nha|can)\s+(?:kho|nhanh|thong\s+minh|dung\s+nhu\s+cau|chua\s+bao\s+gio|mien\s+phi)[^\n.!?;]{0,60}"),
    # Gọi khách hàng ("cho bạn nào đang cần phòng", "nếu bạn đang... muốn tìm phòng", "anh chị nào... cần phòng")
    re.compile(r"\b(?:cho\s+(?:cac\s+)?ban|danh\s+cho|ban\s+nao|cac\s+ban|neu\s+ban\s+dang|(?<!co )anh\s+chi\s+nao|ace|mn|moi\s+nguoi)\b[^\n.!?;]{0,55}\b(?:dang\s+|nghiem\s+tuc\s+|co\s+nhu\s+cau\s+)?(?:muon\s+)?(?:can|tim|thue)\s+(?:phong|tro|nha|can|studio|ccmn)\b"),
    re.compile(r"\bai\s+co\s+nhu\s+cau\s+(?:thue|tim|mua)\b[^\n.!?;]{0,35}"),
    re.compile(r"\b(?:can\s+)?tim\s+(?:khach|nguoi)\s+(?:thue|o)\b"),
    # Cụm cho thuê (kể cả gõ thiếu chữ: "ho thuê", "cho thê", "cho nữ thuê", dính chữ "ĐaChính chủ cho thuê")
    re.compile(r"(?<![a-z0-9])(?:cho|ho)\s+(?:nu\s+|nam\s+|sv\s+|sinh\s+vien\s+|khach\s+)?(?:thue|the)(?![a-z0-9])"),
    re.compile(r"\b(?:moi\s+khach|nhan)\s+thue\s+(?:phong|nha|can)\b"),
    re.compile(r"\b(?:voi|theo)\s+ngan\s+sach[^\n.!?;]{0,35}(?:nhu\s+cau|deu\s+co)\b"),
    # Pass phòng / tìm bạn cùng phòng
    re.compile(r"\b(?:pass|nhuong|sang\s+nhuong)\s+(?:lai\s+|gap\s+|nhanh\s+)?(?:phong|tro|can)\b"),
    re.compile(r"\b(?:can\s+)?tim\s+(?:\d+\s+)?(?:ban|nu|nam|nguoi)\s+(?:o\s+ghep|cung\s+phong|ghep)\b"),
]

# Tầng 2 — Trục A: Dấu hiệu Sale / Chủ trọ (sale_score)
SALE_HARD_PHRASES = [
    "tincity", "10 phut la co phong", "90land", "anh don house", "anhdon house",
    "quet qr", "tham gia nhom de nhan phong", "nhan phong moi moi ngay",
    "khong thu phi nguoi thue", "tim phong nhanh - khong mat phi", "tim phong nhanh khong mat phi",
    "tim phong nhanh - mien phi", "tong hop phong nhieu khu vuc", "danh sach phong",
    "quan ly nha tro", "quan li nha tro", "quan ly tro", "quan li tro",
    "xem phong mien phi", "hoan toan mien phi", "khong mat phi moi gioi", "mien phi moi gioi",
    "full map ha noi", "full map hnoi", "full map hn", "xach vali den o",
    "nguoi that viec that", "dung anh - dung gia", "dung anh dung gia",
    "can tim khach thue", "moi khach thue phong", "dang ho co chu", "minh dang ho",
    "lien he truc tiep voi chu nha", "ban nao co khach tim phong", "tim phong kho",
    "khong can tim dau xa", "thoi diem vang", "san phong gia tot", "lap phong",
    "chot som keo lo", "1000+ phong", "hang loat chu nha", "uu dai ngap tran",
    "uu dai dac biet", "dai giam gia", "li xi thang dau", "ho tro thang dau",
    "0d coc", "khong can coc", "nhieu muc gia khac", "phong o nhieu noi",
    "dap ung cac nhu cau", "nha em co duy nhat", "truc thu nhat", "truc thu hai",
    "tim phong thong minh", "tim phong dung nhu cau", "tim phong chua bao gio",
    "ben minh co cac slot", "homestay", "inbox page", "ib page",
    "hoa hong", "ae day", "anh em day", "chinh chu gui", "ket noi ae",
    "nhan ky gui", "tuyen cong tac vien", "tuyen sale", "chao ban",
    "la lua chon dang tham khao", "inbox em giu lich", "inbox ngay de nhan thong tin",
    "khong nhan nguoi nuoc ngoai", "nhan khach nuoc ngoai", "khong nhan xe dien", "khong xe dien",
    "phi mem", "tham gia ngay nhom", "tham gia nhom zl", "tham gia nhom zalo", "vao nhom zl", "vao nhom zalo",
]

SALE_BUZZ_PHRASES = [
    "gia chi tu", "gia tot", "gia thue cuc tot", "full do nhu anh", "nhu anh", "nhu hinh",
    "phong moi tinh", "nha moi tinh", "nha moi xay", "toa moi", "toa nha moi",
    "can ho sieu vip", "brand new", "cuc chill", "thiet ke hien dai", "full tien nghi",
    "o to do cua", "oto do cua", "oto tan cua", "bai gui canh nha",
    "pccc", "phong chay chua chay", "bao ve truc 24", "camera an ninh",
    "chinh chu", "phong vao o ngay", "nha vao o ngay", "vao o luon", "o duoc ngay", "o duoc luon",
    "don vao ngay", "nhan phong", "mot so phong co", "nhan pet", "cho nuoi pet",
    "khong han che nguoi o", "nha nay gia chu", "vi tri trung tam", "vi tri thuan tien",
    "thuan tien di lai", "thuan tien di chuyen", "gan cac truong", "gan cac tuyen duong",
    "phong dang san", "phong dang trong", "phong trong", "trong phong", "con phong trong",
    "hien con phong", "trong san", "ben minh co phong", "ben em co phong",
    "phu hop sinh vien va nguoi di lam", "phu hop cho cac ban", "phu hop khach thich",
    "phu hop o nhom", "phu hop o lau dai", "khach thien chi", "cuoi nam gia dang tot",
    "deu co", "gia ca phu hop", "phong nao cung xinh", "chot som",
    "full do", "may giat rieng", "thuan tien cho nguoi di lam", "thuan tien cho sinh vien",
]

LANDLORD_OFFER_RE = re.compile(
    r"(?<![a-z0-9])(?:"
    r"(?:cho|ho)\s+(?:nu\s+|nam\s+|sv\s+|sinh\s+vien\s+|khach\s+)?(?:thue|the)\s+(?:phong|nha|tro|can|chung\s+cu|studio|ccmn|mat\s+bang|chdv|1n1k|2n1k|toa|nguyen\s+can)|"
    r"chinh\s+chu\s+(?:truc\s+tiep\s+)?(?:cho\s+thue|ban)|"
    r"(?:can\s+)?ban\s+(?:nha|dat|chung\s+cu|can\s+ho|gap)"
    r")(?![a-z0-9])"
)
SEEKER_BEFORE_OFFER_RE = re.compile(
    r"(?<![a-z0-9])(?:ai\s+co|bac\s+nao\s+co|ai\s+biet|cho\s+nao|nha\s+nao|phong\s+nao|tim\s+cho|tim\s+noi|can\s+tim|dang\s+tim|muon\s+tim)\b"
)
SELF_INVENTORY_RE = re.compile(
    r"(?<![a-z0-9])(?:minh|ben\s+minh|em|ben\s+em|nha\s+em|tui)\s+(?:dang\s+|hien\s+)?(?:co|con)\s+(?:duy\s+nhat\s+|kha\s+nhieu\s+|cac\s+)?(?:\d+\s+)?(?:phong|tro|slot|toa|can)(?!\s*(?:k\b|ko\b|khong\b|nao\b|\?))"
)
EMPTY_OR_OPENING_RE = re.compile(
    r"(?<![a-z0-9])(?:con\s+trong\s+\d*\s*(?:phong|phoh|phònh)?|ben\s+em\s+con\s+trong|phong\s+dep\s+vua\s+trong|"
    r"thang\s+\d+\s+trong\s+phong|khai\s+truong\s+(?:ccmn|nha|toa|can\s+ho|phong)|"
    r"con\s+\d+\s+phong(?!\s*(?:k\b|ko\b|khong\b|nao\b|\?)))"
)
BROKER_SERVICE_RE = re.compile(
    r"(?<!ai )(?<!nao )(?<!can )(?<!nho )\b(?:ho\s+tro|tu\s+van|nhan|chuyen)\s+(?:xem\s+(?:phong|nha)\s*[,/&\-]?\s*)?(?:tim|kiem)\s+(?:cac\s+)?(?:phong|tro|nha|can|ccmn|studio|mat\s+bang|nguyen\s+can)\b"
)
AUDIENCE_CALLOUT_RE = re.compile(
    r"(?<![a-z0-9])(?:cho\s+ban\s+nao|danh\s+cho\s+ban|neu\s+ban\s+dang|cho\s+ai\s+dang|(?<!co )anh\s+chi\s+nao|cac\s+ban\s+sinh\s+vien\s+oi|"
    r"ai\s+co\s+nhu\s+cau\s+(?:thue|ib)|ace\s+co\s+nhu\s+cau|quan\s+tam\s+ib|qtam\s+ib|ai\s+quan\s+tam\s+ib|"
    r"mn\s+lien\s+he\s+truc\s+tiep|mn\s+vui\s+long\s+ib)"
)
SELLER_CTA_RE = re.compile(
    r"(?<![a-z0-9])(?:ibzalo|inbox\s+(?:ngay|page|em\s+(?:gui|giu|ngay)|minh\s+(?:de|gui|ngay))|"
    r"ib\s+(?:em|minh)\s+(?:gui|ngay|qua\s+zalo|de\s+lay|de\s+xem|truc\s+tiep)|"
    r"ib\s+zalo\s+(?:minh|em)|mess\s+cho\s+(?:minh|em)|alo\s+cho\s+chung\s+toi|"
    r"lien\s+he\s+(?:truc\s+tiep|em|anh|chi|co|chu|nhanh|de\s+(?:duoc\s+)?xem)|"
    r"vui\s+long\s+(?:lien\s+he|ib)|nhan\s+(?:em|minh)\s+(?:lun|ngay|nha))"
)
SELLER_CONTACT_LABEL_RE = re.compile(
    r"(?<![a-z0-9])(?:z[\W_]+a[\W_]+l[\W_]+o|z[\W_]+alo|za[\W_]+lo|z@lo|"
    r"(?:l\.?\s*h|lien\s+he|goi\s*/\s*zalo|zalo\s*/\s*hotline|zalo|zl|hotline|call\s*/\s*zl)\s*[/:\-.|\s]*(?:em|minh|anh|chi|co|chu|nhanh|zalo|zl|ib\s+truc\s+tiep|[a-z]{2,12}\s*:)?\s*(?:[0o]\d|\d{8})|"
    r"[0o]\d[\d.\s\-oO]{7,13}\s*(?:\(\s*(?:zalo|zl|call|chinh\s+chu|[a-z]{2,15})|/\s*(?:mess|zalo|zl)|[:\-–—]\s*[a-z]{2,15})|"
    r"(?:^|\n)\s*:\s*0\d[\d.\s\-]{7,13})"
)
EXACT_ADDR_RE = re.compile(
    r"(?:\b(?:so\s+nha|sn|so)\s+\d+[a-z]?\b|"
    r"\b(?:dau\s+)?ngo\s+\d+(?:/\d+)?|"
    r"\bngach\s+\d+(?:/\d+)?|"
    r"(?:^|\n)\s*\d{2,4}[a-z]?\s+(?!nguoi\b|phong\b|tang\b|m2?\b|trieu\b|tr\b|ty\b|ti\b|cu\b|xe\b|thang\b|phut\b|ngay\b|ban\b)[a-z]{2,})"
)
LISTING_HEADING_RE = re.compile(
    r"(?:^|\n)\s*[-*•]?\s*(?:dia\s+chi|noi\s+that|vi\s+tri(?:\s+thuan\s+tien)?|luu\s+y|tien\s+ich(?:\s+noi\s+bat)?|"
    r"dich\s+vu|gia\s+(?:thue|cho\s+thue|phong|chi\s+tu)|dien\s+tich|thiet\s+ke|"
    r"trang\s+bi\s+san|price|lien\s+he(?:\s*/\s*zalo)?|zalo(?:\s*/\s*hotline)?|hotline|lh)\s*:"
)
UTILITY_SPEC_RE = re.compile(
    r"(?:\bdien\s*[:.\s]*\d+(?:[.,]\d+)?\s*(?:k|000)|"
    r"\bnuoc\s*[:.\s]*\d+(?:[.,]\d+)?\s*(?:k|000)|"
    r"\bve\s+sinh\s*[:.\s]*\d+\s*k|"
    r"\bdich\s+vu\s*[:.\s]*\d+\s*k|"
    r"\b(?:coc\s*1\s*dong\s*1|dong\s*1\s*coc\s*1|thanh\s+toan\s+1\s*coc\s*1)\b)"
)
MAX_OCCUPANTS_RE = re.compile(r"\btoi\s+da\s+\d+\s*(?:nguoi|xe|ban)\b")
HASHTAG_RE = re.compile(r"(?:^|\s)#[a-z0-9_]{2,}")
PRICE_TAG_OR_CHAIN_RE = re.compile(r"(?:#\d+(?:[.,]\d+)?tr\d*|#1n1k|#2n1k|\d+tr\d?\s*[-–]\s*\d+tr\d?\s*[-–]\s*\d+tr)")
BULLET_SPEC_LINE_RE = re.compile(r"(?:^|\n)\s*[-*•]\s*[^\n]{4,}")
BRAND_AUTHOR_RE = re.compile(
    r"(?<![a-z0-9])(?:house|home|homes|land|tincity|goc\s+tro|ccmn|bds|bat\s+dong\s+san|homestay|cho\s+thue|phong\s+tro|studio|realty)(?![a-z0-9])"
)

# Tầng 2 — Trục B: Tín hiệu Khách hàng thật (buyer_score — khiên chống lọc nhầm)
BUYER_FIRST_PERSON_RE = re.compile(
    r"(?<![a-z0-9])(?:em|e|minh|mk|toi|tui|nhom\s+em|nhom\s+minh|bon\s+em|2\s+(?:dua|ban|chi\s+em|ae|vc)|vo\s+chong|vc\s+(?:em|minh))\s+"
    r"(?:dang\s+|muon\s+|can\s+|tim\s+)?(?:can\s+|muon\s+|dang\s+)?(?:tim|thue|mua|kiem)\s+"
    r"(?:mua\s+|thue\s+|tim\s+)?(?:phong|tro|nha|dat|can|chung\s+cu|studio|1n1k|2n1k|ccmn|mat\s+bang)"
)
BUYER_DIRECT_START_RE = re.compile(
    r"^[\W_]*(?:can\s+tim|tim\s+(?:phong|tro|nha|dat|can|mua|thue|studio|1n1k|2n1k|ccmn)|"
    r"can\s+(?:mua|thue|phong|tro)|muon\s+(?:mua|thue)|dang\s+(?:tim|kiem)\s+(?:phong|tro|nha|mua|thue)|"
    r"ai\s+(?:co|con)\s+(?:phong|nha|can)|bac\s+nao\s+(?:co|con)\s+(?:phong|nha|can)|"
    r"con\s+(?:phong|can)\s+nao|nho\s+(?:ae|anh\s+chi|moi\s+nguoi|mn)\s+tim)"
)
BUYER_BUDGET_CUE_RE = re.compile(
    r"(?:\b(?:tai\s+chinh|tc|ngan\s+sach)\s*[:~<>=]?\s*(?:duoi|tam|quanh|khoang|tu|<=?|\d)|"
    r"(?:duoi|<|tam|quanh|khoang)\s*\d+(?:[.,]\d+)?\s*(?:tr|trieu|m\d?|cu|ty|ti))"
)
BUYER_REQ_CUE_RE = re.compile(
    r"(?:\b(?:yeu\s+cau|uu\s+tien|mong\s+muon)\s*[:\s]|"
    r"\bo\s+(?:1\s+minh|mot\s+minh|2\s+nguoi|hai\s+nguoi|gia\s+dinh)\b|"
    r"\b(?:khong|ko|k|kg)\s+o\s+ghep\b|"
    r"\b(?:chuyen\s+vao|don\s+vao|can\s+o)\s+(?:dau|cuoi|giua|tuan|thang)|"
    r"\b(?:khong|ko|k)\s+a\b|\b(?:voi|nhe)\s+a\b)"
)
BUYER_QUESTION_RE = re.compile(
    r"(?:\b(?:ai\s+(?:co|biet|con)|bac\s+nao\s+(?:co|con)|co\s+(?:anh\s+chi|ai|bac)\s+nao|cho\s+(?:em|minh)\s+hoi|nho\s+(?:mn|moi\s+nguoi|ae|anh\s+chi))\b)"
)

COMMENT_PITCH_KW = [
    "điện 3k", "điện 3.5k", "điện 3,5k", "điện 4k", "nước 30k", "nước 35k", "nước 100k",
    "dọn vào ngay", "chủ trọ", "miễn phí wifi", "bao gồm điện nước",
    "bên mình có phòng", "bên em có phòng", "ib mình gửi ảnh", "nhắn zalo",
    "hỗ trợ tìm phòng", "tincity", "90land", "còn trống", "đang sale", "giá học sinh",
]
BDS_CONTEXT_RE = re.compile(
    r"(?<![a-z0-9])(?:nha|dat|phong|tro|can\s+ho|chung\s+cu|ccmn|studio|1n1k|2n1k|mat\s+bang|bds|bat\s+dong\s+san|tang|m2|so\s+do|chdv|nguyen\s+can)(?![a-z0-9])"
)
NEG_OGHEP_RE = re.compile(r"\b(?:khong|ko|k|kg)\s+o\s+ghep\b")
HOT_COMMENT_INTENT = [
    "xin giá", "còn k", "còn ko", "còn không", "còn phòng", "còn căn",
    "quan tâm", "xin ảnh", "cho xin ảnh", "xin địa chỉ", "địa chỉ", "giá sao", "giá bn",
    "giá bao nhiêu", "bao nhiêu", "ở đâu", "chỗ nào", "xem phòng", "xem nhà",
    "nhắn mình", "tư vấn", "gửi ảnh", "gửi thông tin", "gửi chi tiết",
    "xin tt", "xin thông tin",
]
BARE_IB_COMMENT_RE = re.compile(
    r"^(?:ib|id|inbox|inb)(?:\s+(?:minh|m|em|e|nhe|nha|a|voi|giup\s+(?:minh|em)|nao|di))?\W*$"
)
SELLER_REPLY_RE = re.compile(
    r"(?<![a-z0-9])(?:da ib|da inbox|da nhan|check ib|check tin nhan|check tn|check mess|"
    r"em ib roi|minh ib roi|ib roi|gui roi|da gui|ban check|b check|check inb|rep ib)(?![a-z0-9])"
)
CLEAR_INTENT = ["cần mua", "cần thuê", "tìm mua", "tìm thuê", "muốn mua", "muốn thuê", "cần tìm", "tìm nhà",
                "tìm căn", "tìm phòng", "nhờ ae tìm", "nhờ anh chị tìm", "nhờ mọi người tìm"] + EXTRA_INTENT
AREA_ALIASES = {
    "Mỹ Đình": "Nam Từ Liêm", "Tây Mỗ": "Nam Từ Liêm", "Đại Mỗ": "Nam Từ Liêm", "Smart City": "Nam Từ Liêm",
    "Mễ Trì": "Nam Từ Liêm", "Trung Văn": "Nam Từ Liêm", "Phương Canh": "Nam Từ Liêm", "Phú Mỹ": "Nam Từ Liêm",
    "Cổ Nhuế": "Bắc Từ Liêm", "Xuân Đỉnh": "Bắc Từ Liêm", "Ngoại Giao Đoàn": "Bắc Từ Liêm", "Phạm Văn Đồng": "Bắc Từ Liêm",
    "Văn Tiến Dũng": "Bắc Từ Liêm",
    "Linh Đàm": "Hoàng Mai", "Lĩnh Nam": "Hoàng Mai", "Vĩnh Hưng": "Hoàng Mai", "Giải Phóng": "Hoàng Mai", "Tam Trinh": "Hoàng Mai", "Định Công": "Hoàng Mai",
    "Tân Mai": "Hoàng Mai", "Trương Định": "Hoàng Mai", "Giáp Bát": "Hoàng Mai", "Yên Sở": "Hoàng Mai",
    "Bằng Liệt": "Hoàng Mai", "Ngọc Hồi": "Hoàng Mai",
    "Văn Quán": "Hà Đông", "Xa La": "Hà Đông", "Dương Nội": "Hà Đông", "Mộ Lao": "Hà Đông",
    "La Khê": "Hà Đông", "Kiến Hưng": "Hà Đông", "Văn Phú": "Hà Đông", "Yên Nghĩa": "Hà Đông",
    "Ngô Thì Nhậm": "Hà Đông", "Yên Xá": "Hà Đông",
    "Royal City": "Thanh Xuân", "Ngã Tư Sở": "Thanh Xuân", "Nguyễn Trãi": "Thanh Xuân", "Khương Trung": "Thanh Xuân",
    "Khương Đình": "Thanh Xuân", "Nhân Chính": "Thanh Xuân", "Nguyễn Xiển": "Thanh Xuân", "Kim Giang": "Thanh Xuân",
    "Lê Văn Lương": "Thanh Xuân", "Khuất Duy Tiến": "Thanh Xuân", "Ngụy Như Kon Tum": "Thanh Xuân",
    "Times City": "Hai Bà Trưng", "Minh Khai": "Hai Bà Trưng", "Bạch Mai": "Hai Bà Trưng", "Phố Huế": "Hai Bà Trưng",
    "Tạ Quang Bửu": "Hai Bà Trưng", "Liên Phái": "Hai Bà Trưng",
    "Xuân Thủy": "Cầu Giấy", "Dịch Vọng": "Cầu Giấy", "Trung Hòa": "Cầu Giấy", "Hoàng Quốc Việt": "Cầu Giấy",
    "Hồ Tùng Mậu": "Cầu Giấy", "Nghĩa Tân": "Cầu Giấy", "Yên Hòa": "Cầu Giấy", "Trần Duy Hưng": "Cầu Giấy",
    "Thái Hà": "Đống Đa", "Chùa Bộc": "Đống Đa", "Xã Đàn": "Đống Đa", "Láng Hạ": "Đống Đa", "Ô Chợ Dừa": "Đống Đa",
    "Đông Tác": "Đống Đa", "Trần Quý Cáp": "Đống Đa", "Trần Qúy Cáp": "Đống Đa", "Hoàng Cầu": "Đống Đa",
    "Linh Quang": "Đống Đa", "Trường Chinh": "Đống Đa", "Thổ Quan": "Đống Đa",
    "Kim Mã": "Ba Đình", "Đội Cấn": "Ba Đình", "Liễu Giai": "Ba Đình", "Giảng Võ": "Ba Đình",
    "Ciputra": "Tây Hồ", "Lạc Long Quân": "Tây Hồ", "Võ Chí Công": "Tây Hồ", "Xuân La": "Tây Hồ",
    "Ngọc Thụy": "Long Biên", "Bồ Đề": "Long Biên", "Việt Hưng": "Long Biên", "Sài Đồng": "Long Biên",
    "Chùa Láng": "Đống Đa", "Đường Láng": "Đống Đa", "Huỳnh Thúc Kháng": "Đống Đa", "Trúc Khê": "Đống Đa",
    "Trúc Khuê": "Đống Đa", "Nguyễn Chí Thanh": "Đống Đa", "Chí Thanh": "Đống Đa", "La Thành": "Đống Đa",
    "Nguyên Hồng": "Đống Đa", "Yên Lãng": "Đống Đa", "Khâm Thiên": "Đống Đa", "Tây Sơn": "Đống Đa",
    "Tôn Đức Thắng": "Đống Đa", "Nguyễn Lương Bằng": "Đống Đa", "Hồ Đắc Di": "Đống Đa",
    "Quan Hoa": "Cầu Giấy", "Nguyễn Khang": "Cầu Giấy", "Trung Kính": "Cầu Giấy", "Mai Dịch": "Cầu Giấy",
    "Doãn Kế Thiện": "Cầu Giấy", "Nguyễn Bá Khoản": "Cầu Giấy", "Đỗ Đức Dục": "Nam Từ Liêm", "Miếu Đầm": "Nam Từ Liêm",
    "Đình Thôn": "Nam Từ Liêm", "Nhân Mỹ": "Nam Từ Liêm", "Cầu Diễn": "Nam Từ Liêm",
    "Phú Diễn": "Bắc Từ Liêm", "Tân Xuân": "Bắc Từ Liêm", "Ngọa Long": "Bắc Từ Liêm",
    "Đức Diễn": "Bắc Từ Liêm", "Đông Ngạc": "Bắc Từ Liêm", "Thụy Phương": "Bắc Từ Liêm",
    "Quan Nhân": "Thanh Xuân", "Nguyễn Lân": "Thanh Xuân", "Bùi Xương Trạch": "Thanh Xuân",
    "Triều Khúc": "Thanh Xuân", "Phùng Khoang": "Nam Từ Liêm", "Mậu Lương": "Hà Đông",
    "Âu Cơ": "Tây Hồ", "Thụy Khuê": "Tây Hồ", "Đào Tấn": "Ba Đình",
    "Lạc Trung": "Hai Bà Trưng", "Thanh Nhàn": "Hai Bà Trưng", "Kim Ngưu": "Hai Bà Trưng", "Vĩnh Tuy": "Hai Bà Trưng",
    # Trường đại học, học viện, bến xe & cụm văn phòng lớn tại Hà Nội
    "ĐH Quốc Gia": "Cầu Giấy", "Đại học Quốc Gia": "Cầu Giấy", "VNU": "Cầu Giấy", "DHQG": "Cầu Giấy",
    "ĐH Sư Phạm": "Cầu Giấy", "Sư Phạm": "Cầu Giấy", "HNUE": "Cầu Giấy", "ĐH Thương Mại": "Cầu Giấy", "TMU": "Cầu Giấy",
    "Học viện Báo Chí": "Cầu Giấy", "HV Báo Chí": "Cầu Giấy", "ĐH Giao Thông Vận Tải": "Cầu Giấy", "GTVT": "Cầu Giấy",
    "ĐH Thủ Đô": "Cầu Giấy", "ĐH Phương Đông": "Cầu Giấy", "ĐH Điện Lực": "Cầu Giấy", "Duy Tân": "Cầu Giấy",
    "ĐH Ngoại Thương": "Đống Đa", "Ngoại Thương": "Đống Đa", "FTU": "Đống Đa",
    "Học viện Ngoại Giao": "Đống Đa", "HV Ngoại Giao": "Đống Đa", "ĐH Luật": "Đống Đa",
    "ĐH Thủy Lợi": "Đống Đa", "Thủy Lợi": "Đống Đa", "ĐH Công Đoàn": "Đống Đa",
    "Học viện Ngân Hàng": "Đống Đa", "HV Ngân Hàng": "Đống Đa", "ĐH Y Hà Nội": "Đống Đa", "Bệnh viện Da liễu": "Đống Đa", "BV Da liễu": "Đống Đa",
    "ĐH Văn Hóa": "Đống Đa", "ĐH Mỹ Thuật Công Nghiệp": "Đống Đa",
    "ĐH Bách Khoa": "Hai Bà Trưng", "Bách Khoa": "Hai Bà Trưng", "BKHN": "Hai Bà Trưng",
    "ĐH Kinh Tế Quốc Dân": "Hai Bà Trưng", "Kinh Tế Quốc Dân": "Hai Bà Trưng", "NEU": "Hai Bà Trưng",
    "ĐH Xây Dựng": "Hai Bà Trưng", "Bách Kinh Xây": "Hai Bà Trưng", "HUBT": "Hai Bà Trưng",
    "ĐH Kinh Doanh Công Nghệ": "Hai Bà Trưng", "Bệnh viện Bạch Mai": "Hai Bà Trưng", "BV Bạch Mai": "Hai Bà Trưng",
    "ĐH Khoa Học Tự Nhiên": "Thanh Xuân", "ĐH Tự Nhiên": "Thanh Xuân", "ĐH Nhân Văn": "Thanh Xuân",
    "ĐH Hà Nội": "Thanh Xuân", "HANU": "Thanh Xuân", "ĐH Công Nghệ GTVT": "Thanh Xuân",
    "ĐH Kiến Trúc": "Hà Đông", "Học viện Bưu Chính": "Hà Đông", "HV Bưu Chính": "Hà Đông",
    "Bưu Chính": "Hà Đông", "PTIT": "Hà Đông", "Học viện An Ninh": "Hà Đông", "HV An Ninh": "Hà Đông",
    "ĐH Phenikaa": "Hà Đông", "Phenikaa": "Hà Đông", "ĐH Đại Nam": "Hà Đông",
    "Aeon Hà Đông": "Hà Đông", "Aeon Mall Hà Đông": "Hà Đông", "Bến xe Yên Nghĩa": "Hà Đông", "BX Yên Nghĩa": "Hà Đông",
    "ĐH Công Nghiệp": "Bắc Từ Liêm", "HAUI": "Bắc Từ Liêm", "ĐH Mỏ Địa Chất": "Bắc Từ Liêm",
    "ĐH Mỏ": "Bắc Từ Liêm", "Mỏ Địa Chất": "Bắc Từ Liêm", "Học viện Tài Chính": "Bắc Từ Liêm",
    "HV Tài Chính": "Bắc Từ Liêm", "AOF": "Bắc Từ Liêm", "ĐH Tài Nguyên Môi Trường": "Bắc Từ Liêm",
    "Tài Nguyên Môi Trường": "Bắc Từ Liêm", "Học viện Cảnh Sát": "Bắc Từ Liêm", "HV Cảnh Sát": "Bắc Từ Liêm",
    "Bến xe Mỹ Đình": "Nam Từ Liêm", "BX Mỹ Đình": "Nam Từ Liêm", "SVĐ Mỹ Đình": "Nam Từ Liêm",
    "Keangnam": "Nam Từ Liêm", "Kangnam": "Nam Từ Liêm", "FPT Polytechnic": "Nam Từ Liêm",
    "Xuân Phương": "Nam Từ Liêm", "Phạm Hùng": "Nam Từ Liêm", "Lê Đức Thọ": "Nam Từ Liêm",
    "Hàm Nghi": "Nam Từ Liêm", "Nguyễn Hoàng": "Nam Từ Liêm", "Trần Bình": "Nam Từ Liêm", "Do Nha": "Nam Từ Liêm",
    "Bến xe Giáp Bát": "Hoàng Mai", "BX Giáp Bát": "Hoàng Mai", "Bến xe Nước Ngầm": "Hoàng Mai",
    "BX Nước Ngầm": "Hoàng Mai", "ĐH Thăng Long": "Hoàng Mai", "Gamuda": "Hoàng Mai",
    "Kim Văn Kim Lũ": "Hoàng Mai", "Đại Kim": "Hoàng Mai",
    "Aeon Long Biên": "Long Biên", "Aeon Mall Long Biên": "Long Biên", "Nguyễn Văn Cừ": "Long Biên",
    "Cổ Linh": "Long Biên", "Thạch Bàn": "Long Biên",
    "Lotte Tây Hồ": "Tây Hồ", "Lotte Mall Tây Hồ": "Tây Hồ", "Phú Thượng": "Tây Hồ", "Nghi Tàm": "Tây Hồ",
    "Lotte Liễu Giai": "Ba Đình", "Văn Cao": "Ba Đình", "Hoàng Hoa Thám": "Ba Đình", "Ngọc Khánh": "Ba Đình",
}
SELLER_RE = re.compile(
    r"^[\W_]*(?:(?:chính chủ\s+)?(?:cần\s+)?(?:bán|(?:cho|ho)\s+(?:nữ\s+|nam\s+)?(?:thuê|thê))(?!\w)|"
    r"can ban nha|ban nha|(?:cho|ho)\s+(?:nu\s+|nam\s+)?(?:thue|the)\b|"
    r"chia sẻ(?:\s+thêm)?\s+danh sách|trống phòng|khai trương\b|"
    r"còn phòng(?:\s+trống)?(?!\s*(?:k\b|ko\b|khong\b|không\b|nao\b|nào\b|\?))|"
    r"ccmn\s+full\s+đồ|ưu đãi đặc biệt|homestay\b|lì xì\b)"
)


def clean_post_text(text):
    t = (text or "").replace("\ufffc", "").strip()
    t = TRAILING_FB_UI_RE.sub("", t).strip()
    return t


def fold_keep_lines(text):
    t = unicodedata.normalize("NFKD", (text or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.replace("đ", "d")
    return "\n".join(re.sub(r"[ \t]+", " ", ln).strip() for ln in t.splitlines())


def strip_sale_bait(t_lines):
    """Tầng 1: Gọt bỏ chữ ký dịch vụ, slogan và cụm mồi nhử chỉ có ở bài sale trước khi xét ý định khách."""
    out = t_lines
    for pat in BAIT_STRIP_PATTERNS:
        out = pat.sub(" ", out)
    return re.sub(r"\s+", " ", out).strip()


def score_sale_vs_buyer(content, author, t, t_lines, t_clean):
    """Tầng 2: Chấm điểm 2 chiều (sale_score vs buyer_score) kèm danh sách lý do."""
    sale_score = 0
    buyer_score = 0
    sale_reasons = []

    # --- Trục A: Tín hiệu Sale / Chủ trọ ---
    if LANDLORD_OFFER_RE.search(t) and not SEEKER_BEFORE_OFFER_RE.search(t):
        sale_score += 5
        sale_reasons.append("cụm rao cho thuê/bán")
    if SELF_INVENTORY_RE.search(t):
        sale_score += 5
        sale_reasons.append("tự xưng đang có/còn phòng")
    if EMPTY_OR_OPENING_RE.search(t):
        sale_score += 5
        sale_reasons.append("báo trống phòng / khai trương")
    if BROKER_SERVICE_RE.search(t):
        sale_score += 5
        sale_reasons.append("chữ ký dịch vụ hỗ trợ tìm phòng")
    if AUDIENCE_CALLOUT_RE.search(t):
        sale_score += 4
        sale_reasons.append("kêu gọi khách quan tâm")

    hard_hits = 0
    for kw in SALE_HARD_PHRASES:
        if has_any(t, [kw]):
            hard_hits += 1
            if hard_hits == 1:
                sale_reasons.append(f"từ khóa sale: {kw}")
    if hard_hits >= 1:
        sale_score += min(8, hard_hits * 4)

    if SELLER_CTA_RE.search(t):
        sale_score += 3
        sale_reasons.append("kêu gọi inbox/liên hệ xem phòng")
    if SELLER_CONTACT_LABEL_RE.search(t_lines):
        sale_score += 3
        sale_reasons.append("nhãn Zalo/LH/SĐT kiểu bài rao")

    if EXACT_ADDR_RE.search(t_lines):
        sale_score += 2
        sale_reasons.append("địa chỉ số nhà/ngõ cụ thể")

    headings = LISTING_HEADING_RE.findall(t_lines)
    if headings:
        sale_score += min(4, len(headings) * 2)
        sale_reasons.append("đầu mục mô tả phòng")

    if UTILITY_SPEC_RE.search(t):
        sale_score += 3
        sale_reasons.append("đơn giá điện/nước/cọc")

    if MAX_OCCUPANTS_RE.search(t):
        sale_score += 2
        sale_reasons.append("quy định tối đa người/xe")

    buzz_hits = count_hits(t, SALE_BUZZ_PHRASES)
    if buzz_hits >= 1:
        sale_score += min(5, buzz_hits * 2 if buzz_hits <= 2 else buzz_hits + 2)
        if buzz_hits >= 2:
            sale_reasons.append("nhiều mô tả rao phòng")

    if len(HASHTAG_RE.findall(t)) >= 2 or PRICE_TAG_OR_CHAIN_RE.search(t):
        sale_score += 3
        sale_reasons.append("hashtag / chuỗi giá")

    if len(BULLET_SPEC_LINE_RE.findall(t_lines)) >= 3:
        sale_score += 2
        sale_reasons.append("liệt kê gạch đầu dòng tiện ích")

    if BRAND_AUTHOR_RE.search(fold(author)):
        sale_score += 2
        sale_reasons.append("tên Page/thương hiệu môi giới")

    # --- Trục B: Tín hiệu Khách hàng thật (tính trên t_clean sau khi đã gọt mồi Tầng 1) ---
    if BUYER_FIRST_PERSON_RE.search(t_clean):
        buyer_score += 5
    if BUYER_DIRECT_START_RE.search(t_clean):
        buyer_score += 4
    if BUYER_BUDGET_CUE_RE.search(t_clean):
        buyer_score += 2
    if BUYER_REQ_CUE_RE.search(t_clean):
        buyer_score += 2
    if BUYER_QUESTION_RE.search(t_clean):
        buyer_score += 2

    return sale_score, buyer_score, sale_reasons


def evaluate(c, cfg, content, author, author_url, age_hours, force=False, ctx=None):
    content = clean_post_text(content)
    res = {"ok": False, "reason": "", "score": 0, "deal": "", "districts": [], "bmin": None, "bmax": None,
           "floors": None, "phone": extract_phone(content), "is_agent": False, "base_score": 0, "ml_adj": 0}
    t = fold(content)
    t_lines = fold_keep_lines(content)
    keys = blocked_keys(author, author_url)
    if keys:
        q = ",".join("?" * len(keys))
        if c.execute(f"SELECT 1 FROM blocked WHERE key IN ({q})", list(keys)).fetchone():
            res["reason"] = "Tác giả nằm trong danh sách chặn"
            if not force:
                return res
    ctx = ctx or {}
    source_type = ctx.get("source_type", "post")
    parent_content = clean_post_text(ctx.get("parent_content") or "")
    pt = fold(parent_content) if parent_content else ""
    is_hot_comment = (source_type == "comment") and (2 <= len(t) <= 180) and bool(has_any(t, HOT_COMMENT_INTENT))

    sale_score, buyer_score, sale_reasons = 0, 0, []
    t_for_intent = strip_sale_bait(t_lines)

    if not force:
        min_len = 2 if is_hot_comment else 12
        if len(t) < min_len or len(t) > 2500:
            res["reason"] = "Độ dài không phù hợp"
            return res
        if source_type == "comment" and SELLER_REPLY_RE.search(t):
            res["reason"] = "Phản hồi của chủ bài / môi giới"
            return res
        if source_type == "comment" and BARE_IB_COMMENT_RE.match(t):
            res["reason"] = "Bình luận ib/id thường là sale"
            return res
        if SPAM_CLOAK_RE.search(t):
            res["reason"] = "Tin spam/chèn link rác"
            return res
        bad_svc = has_any(t, NON_BDS_SERVICE_EXCLUDE)
        if bad_svc:
            res["reason"] = f"Quảng cáo dịch vụ ngoài BĐS: {bad_svc}"
            return res
        if not is_hot_comment and SELLER_RE.match(unicodedata.normalize("NFC", content.lower())):
            res["reason"] = "Bài rao bán/cho thuê"
            return res
        t_clean_ghep = NEG_OGHEP_RE.sub("", t)
        bad_rm = has_any(t_clean_ghep, ROOMMATE_EXCLUDE)
        if bad_rm:
            res["reason"] = f"Tin ở ghép / nhượng phòng: {bad_rm}"
            return res

        # Kiểm tra ngoại tỉnh (TP.HCM / Đà Nẵng) khi bài không nhắc tới quận nào ở Hà Nội
        if source_type == "post" and has_any(t, OUT_OF_HANOI_KW) and not find_districts(t, cfg):
            res["reason"] = "Bài ngoài khu vực Hà Nội"
            return res

        # Tầng 2: Chấm điểm 2 chiều Sale vs Khách cho bài đăng chính
        if source_type == "post":
            sale_score, buyer_score, sale_reasons = score_sale_vs_buyer(content, author, t, t_lines, t_for_intent)
            if (sale_score >= 4 and buyer_score < 4) or (sale_score >= 6 and sale_score >= buyer_score) or (sale_score >= 4 and sale_score > buyer_score + 1):
                why = ", ".join(sale_reasons[:2]) or f"điểm sale {sale_score} > khách {buyer_score}"
                res["reason"] = f"Bài sale / cho thuê ({why})"
                return res

        bad = has_any(t_clean_ghep, [k for k in cfg.get("strict_exclude", []) if fold(k) not in SOFT_EXCLUDE])
        if bad:
            res["reason"] = f"Loại trừ từ khóa: {bad}"
            return res
        if source_type == "comment":
            if has_any(t, COMMENT_PITCH_KW) or LANDLORD_OFFER_RE.search(t) or SELF_INVENTORY_RE.search(t) or EMPTY_OR_OPENING_RE.search(t) or SELLER_CONTACT_LABEL_RE.search(t_lines):
                if not has_any(t_for_intent, ["mình cần thuê", "mình tìm phòng", "mình cần mua", "em cần tìm", "cần tìm mua", "cần tìm thuê"]):
                    res["reason"] = "Bình luận chào phòng / môi giới"
                    return res

        post_intent_kws = [k for k in (cfg.get("must_have_intent", []) + EXTRA_INTENT) if source_type == "comment" or fold(k) not in POST_ONLY_BLOCK_INTENT]
        has_full_intent = bool(has_any(t_for_intent, post_intent_kws))
        if not has_full_intent and not is_hot_comment:
            res["reason"] = "Không rõ ý định tìm mua/thuê"
            return res
        if source_type == "post" and not BDS_CONTEXT_RE.search(t) and not find_districts(t, cfg):
            res["reason"] = "Không phải nhu cầu BĐS"
            return res
        # Nếu bài chỉ dính từ trung tính "ngân sách" nhưng không có dấu hiệu khách thật và có dấu hiệu sale -> loại
        if source_type == "post" and buyer_score == 0 and sale_score >= 2:
            res["reason"] = f"Nghi bài sale ({', '.join(sale_reasons[:2])})"
            return res
        # Nếu bình luận hỏi ngắn ("xin giá", "quan tâm", "tư vấn") dưới một bài rủ ở ghép hoặc bài khách tìm phòng -> bỏ qua
        if is_hot_comment and pt and not has_any(t_for_intent, CLEAR_INTENT):
            pt_clean_ghep = NEG_OGHEP_RE.sub("", pt)
            if has_any(pt_clean_ghep, ROOMMATE_EXCLUDE):
                res["reason"] = "Bình luận dưới bài rủ ở ghép"
                return res
            if has_any(strip_sale_bait(pt), CLEAR_INTENT) and not SELLER_RE.match(unicodedata.normalize("NFC", parent_content.lower())) and not LANDLORD_OFFER_RE.search(pt):
                res["reason"] = "Bình luận dưới bài khách tìm phòng"
                return res
        if age_hours is not None and age_hours > cfg.get("max_age_hours", 168):
            res["reason"] = "Bài đăng quá cũ"
            return res

    res["deal"] = detect_deal(t)
    res["districts"] = find_districts(t, cfg)
    res["bmin"], res["bmax"] = parse_budget(t, res["deal"])
    fm = re.search(r"(\d+)\s*tang(?!\s*(?:thuong|ham|tret|mai))", t)
    res["floors"] = int(fm.group(1)) if fm else None

    # Bình luận ngắn thừa kế khu vực, tầm giá, nhu cầu, số tầng từ bài đăng gốc
    if source_type == "comment" and pt:
        if not res["deal"]:
            res["deal"] = detect_parent_deal(pt)
        if not res["districts"]:
            res["districts"] = find_districts(pt, cfg)
        if res["bmin"] is None:
            res["bmin"], res["bmax"] = parse_budget(pt, res["deal"])
        if res["floors"] is None:
            pfm = re.search(r"(\d+)\s*tang(?!\s*(?:thuong|ham|tret|mai))", pt)
            res["floors"] = int(pfm.group(1)) if pfm else None

    borderline_sale = (source_type == "post" and sale_score >= 3 and buyer_score < 6)
    res["is_agent"] = bool(has_any(t, cfg.get("agent_phrases", []))) or borderline_sale

    # Tầng 3: Chấm điểm 1-10 ưu tiên khách thật, không cộng điểm SĐT nếu có dấu hiệu sale
    score = 5
    if set(res["districts"]) & set(cfg.get("priority_districts", [])):
        score += 2
    if res["bmin"] is not None:
        score += 2
    if res["phone"] and sale_score < 2:
        score += 1
    elif source_type == "post" and buyer_score >= 4 and sale_score == 0:
        score += 1
    if res["is_agent"]:
        score -= 3
    elif sale_score >= 2:
        score -= 2
    if has_any(t, list(SOFT_EXCLUDE)) and not has_any(t_for_intent, CLEAR_INTENT):
        score -= 3
    if age_hours is not None:
        if age_hours <= 6:
            score += 1
        elif age_hours > 72:
            score -= 2
    base = max(1, min(10, score))
    adj = 0
    if not force and cfg.get("ml_enabled", True):
        ctx = ctx or {}
        feats = ml_features(content, ctx.get("group", ""), ctx.get("platform", ""), ctx.get("source_type", "post"),
                            res["deal"], res["is_agent"], res["phone"], res["bmin"])
        adj, _ = ml_adjust(ML_MODEL, feats)
    res["base_score"] = base
    res["ml_adj"] = adj
    res["score"] = max(1, min(10, base + adj))
    res["ok"] = True
    res["reason"] = "Hợp lệ"
    return res


# ───────────────────────── Ghép căn ↔ khách ─────────────────────────
def item_price_m(item):
    return (item["price"] or 0) * (1000 if item["deal_type"] == "ban" else 1)


def match_score(lead, item):
    """Điểm 0-100 giữa khách và một căn trong kho; None nếu không cùng loại nhu cầu."""
    if lead["deal"] == "mua" and item["deal_type"] != "ban":
        return None, []
    if lead["deal"] == "thue" and item["deal_type"] != "thue":
        return None, []
    score, why = 0, []
    ld = [fold(x) for x in lead["districts"]]
    if ld:
        if fold(item["district"]) not in ld:
            return None, []  # khách nêu khu vực cụ thể mà căn nằm ngoài thì không gợi ý
        score += 40
        why.append("đúng khu vực")
    else:
        score += 20
    price = item_price_m(item)
    lo, hi = lead.get("bmin"), lead.get("bmax")
    if lo is not None and price:
        if lo * 0.85 <= price <= hi * 1.15:
            score += 40
            why.append("đúng tầm giá")
        elif lo * 0.7 <= price <= hi * 1.3:
            score += 15
            why.append("lệch giá nhẹ")
        else:
            return None, []  # giá lệch quá 30% so với ngân sách thì không gợi ý
    elif lo is None:
        score += 15
    fl = lead.get("floors")
    if fl:
        if item["floors"] == fl:
            score += 20
            why.append("đúng số tầng")
        elif item["floors"] and abs(item["floors"] - fl) == 1:
            score += 10
    else:
        score += 10
    return score, why


def matches_for_lead(c, lead, limit=3, min_score=50):
    out = []
    for r in c.execute("SELECT * FROM inventory WHERE status='Còn hàng'").fetchall():
        item = dict(r)
        s, why = match_score(lead, item)
        if s is not None and s >= min_score:
            out.append({**item, "match": s, "why": why})
    out.sort(key=lambda x: -x["match"])
    return out[:limit]


def leads_for_item(c, item, min_score=50):
    out = []
    for r in c.execute("SELECT * FROM leads WHERE stage IN ('Mới bắt','Đã nhắn/gọi','Đã hẹn xem nhà') ORDER BY created_ts DESC LIMIT 400").fetchall():
        lead = row_to_lead(r)
        s, why = match_score(lead, item)
        if s is not None and s >= min_score:
            out.append({"id": lead["id"], "author": lead["author"], "score": lead["score"], "stage": lead["stage"],
                        "match": s, "why": why, "phone": lead["phone"]})
    out.sort(key=lambda x: -x["match"])
    return out[:15]


# ───────────────────────── Telegram ─────────────────────────
def tg_call(token, method, payload, timeout=10):
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def tg_ready(cfg):
    return bool((cfg.get("telegram_token") or "").strip() and str(cfg.get("telegram_chat_id") or "").strip())


def tg_send(cfg, text, buttons=None):
    if not tg_ready(cfg):
        return False
    payload = {"chat_id": str(cfg["telegram_chat_id"]).strip(), "text": text, "parse_mode": "HTML",
               "disable_web_page_preview": True}
    if buttons:
        payload["reply_markup"] = {"inline_keyboard": buttons}
    try:
        tg_call(cfg["telegram_token"].strip(), "sendMessage", payload)
        return True
    except Exception as e:
        log(f"[Telegram] Không gửi được: {e}")
        return False


def alert_lead(cfg, lead, matches=None):
    if not cfg.get("telegram_alert_leads", False):
        return
    if not tg_ready(cfg) or lead["score"] < int(cfg.get("telegram_min_score", 8)):
        return
    e = html.escape
    label = "BÌNH LUẬN" if lead["source_type"] == "comment" else "BÀI ĐĂNG"
    deal = {"mua": "Mua", "thue": "Thuê"}.get(lead["deal"], "?")
    lines = [
        f"<b>KHÁCH NÉT {lead['score']}/10</b> [{label}] {'⚠️ nghi môi giới' if lead['is_agent'] else ''}",
        f"<b>Khách:</b> {e(lead['author'])}",
        f"<b>Nhu cầu:</b> {deal} | {e(', '.join(lead['districts']) or 'chưa rõ khu')} | {e(fmt_budget(lead['bmin'], lead['bmax']))}",
        f"<b>Nguồn:</b> {e(lead['group_name'])}",
    ]
    if lead["phone"]:
        lines.append(f"<b>SĐT:</b> <code>{lead['phone']}</code>")
    lines.append(f"<b>Nội dung:</b> {e(lead['content'][:320])}")
    if matches:
        m_lines = [f"• {e(m['title'])} ({e(m['district'])}, {m['price']:g} {'tỷ' if m['deal_type']=='ban' else 'tr'}) — khớp {m['match']}%" for m in matches[:2]]
        lines.append("<b>🏠 Căn khớp trong kho:</b>\n" + "\n".join(m_lines))
    row1, row2 = [], []
    def _view_u(u):
        return u + ("&ph_view=1" if "#" in u else "#ph_view=1") if u.startswith("http") else u
    if lead["author_url"].startswith("http"):
        row1.append({"text": "Trang cá nhân", "url": _view_u(lead["author_url"])})
    if lead["phone"]:
        row1.append({"text": "Zalo", "url": f"https://zalo.me/{lead['phone']}"})
    if lead["url"].startswith("http"):
        row1.append({"text": "Bài gốc", "url": _view_u(lead["url"])})
    row2 = [{"text": "✅ Đã liên hệ", "callback_data": "c:" + lead["id"]},
            {"text": "🗑 Rác", "callback_data": "s:" + lead["id"]}]
    buttons = [r for r in (row1, row2) if r]
    threading.Thread(target=tg_send, args=(cfg, "\n".join(lines), buttons), daemon=True).start()


def fmt_m(v):
    if v is None:
        return ""
    if v >= 1000:
        return f"{round(v / 1000.0, 2):g} tỷ"
    return f"{v:g} triệu"


def fmt_budget(lo, hi):
    if lo is None:
        return "chưa rõ tài chính"
    return fmt_m(lo) if lo == hi else f"{fmt_m(lo)} – {fmt_m(hi)}"


def handle_callback(cfg, upd):
    cq = upd.get("callback_query")
    if not cq:
        return
    token = cfg["telegram_token"].strip()
    chat = str(((cq.get("message") or {}).get("chat") or {}).get("id", ""))
    answer = "Không có quyền"
    if chat == str(cfg["telegram_chat_id"]).strip():
        action, _, lead_id = (cq.get("data") or "").partition(":")
        with db() as c:
            row = c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
            if row and action == "c":
                set_stage(c, lead_id, "Đã nhắn/gọi", note="Đánh dấu qua Telegram")
                answer = "Đã chuyển sang Đã nhắn/gọi, nhắc lại sau 24h"
            elif row and action == "s":
                mark_spam(c, lead_id)
                answer = "Đã loại và chặn"
            else:
                answer = "Không tìm thấy khách"
    try:
        tg_call(token, "answerCallbackQuery", {"callback_query_id": cq["id"], "text": answer})
    except Exception:
        pass


# ───────────────────────── Thao tác khách ─────────────────────────
def add_note(c, lead_id, text):
    row = c.execute("SELECT notes FROM leads WHERE id=?", (lead_id,)).fetchone()
    if not row:
        return
    try:
        notes = json.loads(row["notes"] or "[]")
    except Exception:
        notes = []
    notes.append({"t": now_ts(), "text": text[:600]})
    c.execute("UPDATE leads SET notes=? WHERE id=?", (json.dumps(notes[-60:], ensure_ascii=False), lead_id))


def set_stage(c, lead_id, stage, followup_hours="keep", note=None):
    row = c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
    if not row:
        return False
    follow = row["followup_ts"]
    if followup_hours != "keep":
        follow = None if followup_hours in (None, 0) else now_ts() + int(float(followup_hours) * 3600)
    elif stage == "Đã nhắn/gọi" and follow is None:
        follow = now_ts() + 24 * 3600
    if stage in ("Đã chốt", "Không hợp"):
        follow = None
    contacted = row["contacted_ts"]
    if stage in CONTACTED_STAGES and not contacted:
        contacted = now_ts()
    c.execute("UPDATE leads SET stage=?, followup_ts=?, due_notified=0, contacted_ts=? WHERE id=?", (stage, follow, contacted, lead_id))
    if note:
        add_note(c, lead_id, note)
    elif stage != row["stage"]:
        add_note(c, lead_id, f"Chuyển trạng thái: {row['stage']} → {stage}")
    touch(c, lead_id)
    return True


def mark_spam(c, lead_id):
    row = c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
    if not row:
        return
    for key in blocked_keys(row["author"], row["author_url"]):
        c.execute("INSERT OR REPLACE INTO blocked(key,label,ts) VALUES(?,?,?)", (key, row["author"], now_ts()))
    c.execute("UPDATE leads SET stage='Rác' WHERE id=?", (lead_id,))
    touch(c, lead_id)
    for r in c.execute("SELECT id FROM leads WHERE stage='Mới bắt' AND id!=? AND ((author_url!='' AND author_url=?) OR (author=? AND author!=''))",
                       (lead_id, row["author_url"], row["author"])).fetchall():
        if fold(row["author"]) in GENERIC_AUTHORS and not row["author_url"]:
            break
        c.execute("UPDATE leads SET stage='Rác' WHERE id=?", (r["id"],))
        touch(c, r["id"])
    log(f"[Học ngược] Đã chặn: {row['author']}")


def make_hash(text, author):
    clean = fold(text)
    return hashlib.md5(f"{fold(author)}|{clean[:180]}".encode("utf-8")).hexdigest()


def process_item(c, cfg, p, force=False):
    content = clean_post_text(p.get("content") or "")
    author = (p.get("author") or "Khách ẩn danh").strip()[:120]
    author_url = (p.get("author_url") or "").strip()
    if not author_url.lower().startswith(("http://", "https://")):
        author_url = ""
    url = (p.get("url") or "").strip()
    if not url.lower().startswith(("http://", "https://")):
        url = ""
    group = (p.get("group") or "Hội nhóm BĐS").strip()[:160]
    platform = (p.get("platform") or "khác").strip()[:20]
    source_type = "comment" if p.get("source_type") == "comment" else "post"
    parent_content = clean_post_text(p.get("parent_content") or "")[:800]
    age = p.get("age_hours")
    age = float(age) if isinstance(age, (int, float)) else None

    if not content:
        return "filtered", {"reason": "Rỗng"}
    ev = evaluate(c, cfg, content, author, author_url, age, force=force,
                  ctx={"group": group, "platform": platform, "source_type": source_type, "parent_content": parent_content})
    if not ev["ok"]:
        return "filtered", {"reason": ev["reason"]}
    min_save = int(cfg.get("min_save_score", 4))
    if not force and ev["score"] < min_save:
        if ev["ml_adj"] < 0 and ev["base_score"] >= min_save:
            ml_quarantine(c, {"author": author, "author_url": author_url, "group": group, "platform": platform,
                              "source_type": source_type, "content": content, "parent_content": parent_content,
                              "url": url, "age_hours": age}, ev["ml_adj"])
            bump_stat(c, "ml_dropped")
            return "filtered", {"reason": "Bộ lọc tự học: giống bài từng bị loại"}
        return "filtered", {"reason": "Điểm thấp"}

    display_content = content
    if source_type == "comment" and parent_content:
        snippet = re.sub(r"\s+", " ", parent_content).strip()[:260]
        if len(parent_content) > 260:
            snippet += "…"
        display_content = f"{content}\n[Bình luận dưới bài: {snippet}]"

    lead_hash = make_hash(f"{content}|{parent_content[:80]}" if source_type == "comment" and parent_content else content, author)
    if force:
        lead_hash = hashlib.md5((lead_hash + str(time.time())).encode()).hexdigest()
    dup_row = c.execute("SELECT id, score, author FROM leads WHERE hash=?", (lead_hash,)).fetchone()
    if dup_row:
        bump_stat(c, "dup")
        return "duplicate", {
            "id": dup_row["id"],
            "score": dup_row["score"],
            "author": author,
            "content": content,
            "url": url,
            "post_hash": lead_hash,
        }

    since_active = now_ts() - 14 * 86400
    same_active = c.execute(
        "SELECT id, deal, districts, bmin, phone FROM leads "
        "WHERE stage IN ('Mới bắt','Đã nhắn/gọi','Đã hẹn xem nhà') AND created_ts>? "
        "AND ((?!='' AND author_url=?) OR (?!='' AND phone=?)) ORDER BY created_ts DESC LIMIT 1",
        (since_active, author_url, author_url, ev["phone"], ev["phone"]),
    ).fetchone()
    if same_active and not force:
        add_note(c, same_active["id"], f"Đăng lại ở «{group}»: {display_content[:240]}")
        if ev["phone"] and not same_active["phone"]:
            c.execute("UPDATE leads SET phone=? WHERE id=?", (ev["phone"], same_active["id"]))
        if ev["deal"] and not same_active["deal"]:
            c.execute("UPDATE leads SET deal=? WHERE id=?", (ev["deal"], same_active["id"]))
        if ev["districts"] and not same_active["districts"]:
            c.execute("UPDATE leads SET districts=? WHERE id=?", (",".join(ev["districts"]), same_active["id"]))
        if ev["bmin"] is not None and same_active["bmin"] is None:
            c.execute("UPDATE leads SET bmin=?, bmax=? WHERE id=?", (ev["bmin"], ev["bmax"], same_active["id"]))
        touch(c, same_active["id"])
        bump_stat(c, "merged")
        return "merged", {
            "id": same_active["id"],
            "score": ev["score"],
            "author": author,
            "content": content,
            "url": url,
            "post_hash": lead_hash,
        }

    prev_closed = c.execute(
        "SELECT stage FROM leads WHERE stage IN ('Đã chốt','Không hợp') "
        "AND ((?!='' AND author_url=?) OR (?!='' AND phone=?)) ORDER BY created_ts DESC LIMIT 1",
        (author_url, author_url, ev["phone"], ev["phone"]),
    ).fetchone()

    lead_id = lead_hash[:10]
    ts = now_ts()
    c.execute(
        """INSERT INTO leads(id,hash,created_ts,post_ts,platform,source_type,author,author_url,phone,group_name,content,url,
           deal,districts,bmin,bmax,floors,score,is_agent,ml_adj,stage,notes)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'Mới bắt','[]')""",
        (lead_id, lead_hash, ts, int(ts - age * 3600) if age is not None else None, platform, source_type, author,
         author_url, ev["phone"], group, display_content[:2000], url, ev["deal"], ",".join(ev["districts"]), ev["bmin"],
         ev["bmax"], ev["floors"], ev["score"], int(ev["is_agent"]), ev["ml_adj"]),
    )
    if prev_closed:
        add_note(c, lead_id, f"Khách cũ quay lại đăng nhu cầu mới (hồ sơ trước: {prev_closed['stage']})")
    touch(c, lead_id)
    bump_stat(c, "saved")
    lead = row_to_lead(c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone())
    log(f"+1 [{source_type.upper()}] ({ev['score']}/10) {author} | SĐT: {ev['phone'] or 'không'} | {platform}")
    matches = matches_for_lead(c, lead, limit=2)
    alert_lead(cfg, lead, matches)
    return "ok", {"id": lead_id, "score": ev["score"], "lead": lead, "matches": matches, "post_hash": lead_hash}



# ───────────────────────── Tốc độ phản hồi ─────────────────────────
def response_stats(c, cfg):
    sla = int(cfg.get("sla_minutes", 15))
    sla_score = int(cfg.get("sla_min_score", 8))
    rows = c.execute("SELECT created_ts, post_ts, contacted_ts, stage, score FROM leads "
                     "WHERE contacted_ts IS NOT NULL AND stage!='Rác'").fetchall()
    mins = [max(0.0, (r["contacted_ts"] - r["created_ts"]) / 60.0) for r in rows]
    from_post = [max(0.0, (r["contacted_ts"] - r["post_ts"]) / 60.0) for r in rows if r["post_ts"]]
    hi = [m for r, m in zip(rows, mins) if r["score"] >= sla_score]

    def med(a):
        return round(statistics.median(a), 1) if a else None

    def pct(a, lim):
        return round(100.0 * sum(1 for x in a if x <= lim) / len(a)) if a else None

    buckets = []
    for label, lo, hi_ in (("≤ 15 phút", -1, 15), ("16–60 phút", 15, 60), ("1–4 giờ", 60, 240), ("Trên 4 giờ", 240, 10 ** 9)):
        sel = [r for r, m in zip(rows, mins) if lo < m <= hi_]
        buckets.append({"label": label, "n": len(sel),
                        "viewing": sum(1 for r in sel if r["stage"] in ("Đã hẹn xem nhà", "Đã chốt"))})
    per_day = {}
    for r, m in zip(rows, mins):
        per_day.setdefault(datetime.fromtimestamp(r["contacted_ts"]).strftime("%Y-%m-%d"), []).append(m)
    daily = [[d, med(v), len(v)] for d, v in sorted(per_day.items())[-7:]]
    overdue = 0
    if sla > 0:
        overdue = c.execute("SELECT COUNT(*) n FROM leads WHERE stage='Mới bắt' AND score>=? AND created_ts<=?",
                            (sla_score, now_ts() - sla * 60)).fetchone()["n"]
    return {"count": len(rows), "median": med(mins), "median_post": med(from_post), "median_hi": med(hi),
            "within_sla": pct(mins, sla) if sla > 0 else None, "within_60": pct(mins, 60), "sla_minutes": sla,
            "sla_min_score": sla_score, "buckets": buckets, "daily": daily, "overdue": overdue}


def run_sla_check(cfg):
    sla = int(cfg.get("sla_minutes", 15))
    if sla <= 0:
        return
    now = now_ts()
    msgs = []
    with db() as c:
        rows = c.execute("SELECT * FROM leads WHERE stage='Mới bắt' AND sla_notified=0 AND score>=? AND created_ts<=?",
                         (int(cfg.get("sla_min_score", 8)), now - sla * 60)).fetchall()
        for r in rows:
            c.execute("UPDATE leads SET sla_notified=1 WHERE id=?", (r["id"],))
            if now - r["created_ts"] <= 12 * 3600:  # khách tồn từ lâu thì không nhắn dồn
                e = html.escape
                text = (f"⚠️ <b>Chưa liên hệ sau {sla} phút</b>\n{e(r['author'])} ({r['score']}/10)"
                        + (f" | <code>{r['phone']}</code>" if r["phone"] else "") + f"\n{e(r['content'][:160])}")
                msgs.append((text, [[{"text": "✅ Đã liên hệ", "callback_data": "c:" + r["id"]}]]))
    for text, buttons in msgs:
        tg_send(cfg, text, buttons)


# ───────────────────────── Bộ lọc tự học (Naive Bayes thuần Python) ─────────────────────────
# Nhãn lấy từ chính thao tác của bạn: liên hệ/hẹn xem/chốt = đáng liên hệ; Rác/Không hợp = không đáng.
ML_LABELS = {"Đã nhắn/gọi": (1, 1.0), "Đã hẹn xem nhà": (1, 2.0), "Đã chốt": (1, 3.0), "Rác": (0, 1.0), "Không hợp": (0, 1.0)}
ML_STAGE_SQL = ",".join("'" + k + "'" for k in ML_LABELS)
ML_MIN_EACH = 15
ML_MIN_BAL_ACC = 0.65
ML_MODEL = None
_PHONE_TOKEN_RE = re.compile(r"(?<!\d)(?:\+?84|0)[\s.\-]?\d{2,3}[\s.\-]?\d{3}[\s.\-]?\d{3,4}(?!\d)")
_WORD_RE = re.compile(r"[a-z#]+")


def ml_features(content, group="", platform="", source_type="post", deal="", is_agent=False, phone="", bmin=None):
    t = fold(content)
    t = _PHONE_TOKEN_RE.sub(" phonetok ", t)
    t = re.sub(r"\d+(?:[.,]\d+)?", "#", t)
    words = _WORD_RE.findall(t)[:400]
    feats = set(words)
    feats.update(a + "_" + b for a, b in zip(words, words[1:]))
    g = fold(group)[:60]
    if g:
        feats.add("grp:" + g)
    if platform:
        feats.add("plat:" + platform)
    feats.add("src:" + (source_type or "post"))
    if deal:
        feats.add("deal:" + deal)
    # Không thêm cờ môi giới/SĐT/giá vì điểm gốc đã tính các yếu tố này, tránh trừ hai lần.
    return feats


def ml_fit(samples):
    cp, cn, df = {}, {}, {}
    wp = wn = 0.0
    for feats, y, w in samples:
        d = cp if y else cn
        for f in feats:
            d[f] = d.get(f, 0.0) + w
            df[f] = df.get(f, 0) + 1
        if y:
            wp += w
        else:
            wn += w
    keep = {f for f, n in df.items() if n >= 2}  # bỏ đặc trưng chỉ xuất hiện một lần
    return {"cp": {f: round(v, 3) for f, v in cp.items() if f in keep},
            "cn": {f: round(v, 3) for f, v in cn.items() if f in keep}, "wp": wp, "wn": wn}


def ml_z(model, feats):
    a = 0.5
    wp, wn, cp, cn = model["wp"], model["wn"], model["cp"], model["cn"]
    tot, n = 0.0, 0
    for f in feats:
        p, q = cp.get(f), cn.get(f)
        if p is None and q is None:
            continue
        tot += math.log(((p or 0.0) + a) / (wp + 2 * a)) - math.log(((q or 0.0) + a) / (wn + 2 * a))
        n += 1
    return (tot / math.sqrt(n), n) if n >= 3 else (0.0, n)


def ml_cross_val(samples, k=5):
    order = sorted(range(len(samples)), key=lambda i: hashlib.md5(str(i).encode()).hexdigest())
    zs = [0.0] * len(samples)
    for fi in range(k):
        test = set(order[fi::k])
        train = [samples[i] for i in range(len(samples)) if i not in test]
        if not train:
            continue
        m = ml_fit(train)
        for i in test:
            zs[i] = ml_z(m, samples[i][0])[0]
    tp = sum(1 for z, s_ in zip(zs, samples) if s_[1] and z > 0)
    tn = sum(1 for z, s_ in zip(zs, samples) if not s_[1] and z <= 0)
    pos = sum(1 for s_ in samples if s_[1]) or 1
    neg = sum(1 for s_ in samples if not s_[1]) or 1
    return zs, (tp / pos + tn / neg) / 2.0


def ml_train(c):
    global ML_MODEL
    rows = c.execute(f"SELECT content, group_name, platform, source_type, deal, is_agent, phone, bmin, stage FROM leads "
                     f"WHERE stage IN ({ML_STAGE_SQL}) AND platform!='nhập tay'").fetchall()
    samples = []
    for r in rows:
        y, w = ML_LABELS[r["stage"]]
        samples.append((ml_features(r["content"], r["group_name"], r["platform"], r["source_type"], r["deal"],
                                    bool(r["is_agent"]), r["phone"], r["bmin"]), y, w))
    n_pos = sum(1 for x in samples if x[1])
    n_neg = len(samples) - n_pos
    status = {"trained_at": now_ts(), "trained_n": len(samples), "n_pos": n_pos, "n_neg": n_neg,
              "active": False, "bal_acc": None, "reason": ""}
    model = {"status": status}
    if n_pos < ML_MIN_EACH or n_neg < ML_MIN_EACH:
        status["reason"] = f"Cần ít nhất {ML_MIN_EACH} khách đáng liên hệ và {ML_MIN_EACH} khách rác/không hợp để bắt đầu học"
    else:
        zs, bal = ml_cross_val(samples)
        status["bal_acc"] = round(bal, 3)
        if bal < ML_MIN_BAL_ACC:
            status["reason"] = f"Độ chính xác ước tính mới {round(bal * 100)}%, chưa đủ tin cậy nên chưa áp dụng"
        else:
            model.update(ml_fit(samples))
            model["s"] = max(1e-6, statistics.pstdev(zs))
            status["active"] = True
            a = 0.5
            scored = []
            for f in set(model["cp"]) | set(model["cn"]):
                p, q = model["cp"].get(f, 0.0), model["cn"].get(f, 0.0)
                if p + q < 3 or f.startswith(("src:", "plat:")):
                    continue
                r_ = math.log((p + a) / (model["wp"] + 2 * a)) - math.log((q + a) / (model["wn"] + 2 * a))
                scored.append((r_, f))
            scored.sort()
            nice = lambda f: f.replace("_", " ").replace("grp:", "nhóm ")
            model["top_neg"] = [nice(f) for r_, f in scored[:8] if r_ < 0]
            model["top_pos"] = [nice(f) for r_, f in scored[::-1][:8] if r_ > 0]
    kv_set(c, "ml_model", model)
    ML_MODEL = model
    log(f"[Tự học] {len(samples)} mẫu ({n_pos}+/{n_neg}-), áp dụng: {status['active']} {status['reason']}")
    return status


def ml_adjust(model, feats):
    if not model or not (model.get("status") or {}).get("active"):
        return 0, 0.0
    z, n = ml_z(model, feats)
    if n < 3:
        return 0, 0.0
    zs = z / model.get("s", 1.0)
    if zs >= 1.0:
        return 2, zs
    if zs >= 0.4:
        return 1, zs
    if zs <= -1.0:
        return -3, zs
    if zs <= -0.5:
        return -2, zs
    if zs <= -0.2:
        return -1, zs
    return 0, zs


def ml_quarantine(c, payload, adj):
    items = kv_get(c, "ml_dropped", []) or []
    rid = hashlib.md5((fold(payload.get("content", ""))[:200] + str(payload.get("author", ""))).encode()).hexdigest()[:10]
    if any(i["id"] == rid for i in items):
        return
    payload = dict(payload)
    payload["content"] = payload.get("content", "")[:1500]
    items.insert(0, {"id": rid, "t": now_ts(), "adj": adj, "payload": payload})
    kv_set(c, "ml_dropped", items[:60])


def ml_load():
    global ML_MODEL
    with db() as c:
        ML_MODEL = kv_get(c, "ml_model")
        n = c.execute(f"SELECT COUNT(*) n FROM leads WHERE stage IN ({ML_STAGE_SQL})").fetchone()["n"]
        if ML_MODEL is None and n:
            ml_train(c)


def ml_maybe_retrain():
    with db() as c:
        n = c.execute(f"SELECT COUNT(*) n FROM leads WHERE stage IN ({ML_STAGE_SQL}) AND platform!='nhập tay'").fetchone()["n"]
        trained = ((ML_MODEL or {}).get("status") or {}).get("trained_n", 0)
        if n >= trained + 10:
            ml_train(c)


# ───────────────────────── Bảo vệ API cục bộ ─────────────────────────
@app.before_request
def guard():
    if request.host not in ALLOWED_HOSTS:
        abort(403)
    origin = request.headers.get("Origin")
    if origin and origin not in ALLOWED_ORIGINS and not origin.startswith(("chrome-extension://", "moz-extension://", "extension://")):
        abort(403)
    if request.method in ("POST", "PATCH", "PUT", "DELETE") and request.mimetype != "application/json":
        abort(415)


@app.after_request
def no_cache(resp):
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


# ───────────────────────── Routes ─────────────────────────
@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/api/pause", methods=["GET", "POST"])
def api_pause():
    with db() as c:
        if request.method == "POST":
            p = request.get_json(silent=True) or {}
            paused = bool(p.get("paused"))
            kv_set(c, "paused", paused)
            if not paused:
                global LAST_SCAN_TS, HEARTBEAT_ALERTED
                LAST_SCAN_TS = time.time()
                HEARTBEAT_ALERTED = False
            log(f"[Hệ thống] {'TẠM DỪNG QUÉT' if paused else 'TIẾP TỤC QUÉT'}")
        return jsonify({"paused": is_paused(c)})


def build_comment_text(cfg):
    """Chọn ngẫu nhiên mẫu bình luận theo kiểu shuffle-bag, tránh trùng 2 lần liên tiếp."""
    global COMMENT_DECK, COMMENT_DECK_SOURCE, LAST_COMMENT_TEXT
    seen = set()
    tpls = []
    for x in (cfg.get("auto_comment_templates") or []):
        s = str(x).strip()
        if s and s not in seen:
            seen.add(s)
            tpls.append(s)
    if not tpls:
        return ""
    if len(tpls) == 1:
        with COMMENT_PICK_LOCK:
            LAST_COMMENT_TEXT = tpls[0]
        return tpls[0]

    src_key = tuple(tpls)
    with COMMENT_PICK_LOCK:
        if COMMENT_DECK_SOURCE != src_key or not COMMENT_DECK:
            COMMENT_DECK_SOURCE = src_key
            COMMENT_DECK = list(tpls)
            random.shuffle(COMMENT_DECK)
            if COMMENT_DECK[-1] == LAST_COMMENT_TEXT:
                swap_idx = random.randrange(len(COMMENT_DECK) - 1)
                COMMENT_DECK[-1], COMMENT_DECK[swap_idx] = COMMENT_DECK[swap_idx], COMMENT_DECK[-1]
        picked = COMMENT_DECK.pop()
        LAST_COMMENT_TEXT = picked
        return picked


def remember_group_name(c, cfg, raw_url, raw_name):
    g_url = extract_group_url(raw_url)
    g_name = re.sub(r"\s*\(Bình luận\)\s*$", "", (raw_name or "").strip()).strip()
    if not g_url or not g_name or g_name in ("FB Group", "FB Search", "FB: Nhóm", "FB: Thông báo"):
        return
    gmap = dict(cfg.get("group_names") or {})
    if gmap.get(g_url) == g_name:
        return
    gmap[g_url] = g_name
    cfg["group_names"] = gmap
    stored = kv_get(c, "config", {}) or {}
    stored["group_names"] = gmap
    kv_set(c, "config", stored)


def is_real_fb_post_url(url):
    u = (url or "").strip()
    if not u:
        return False
    return bool(re.search(r"/(?:posts|permalink)/|pfbid[a-z0-9]+|[?&](?:multi_permalinks|story_fbid)=", u, re.I))


def comment_post_key(url, post_hash):
    u = (url or "").strip()
    if is_real_fb_post_url(u):
        return "url:" + u.rstrip("/")
    return "hash:" + (post_hash or "")


@app.route("/webhook/batch", methods=["POST"])
def webhook_batch():
    global LAST_SCAN_TS, HEARTBEAT_ALERTED
    LAST_SCAN_TS = time.time()
    HEARTBEAT_ALERTED = False
    body = request.get_json(silent=True) or {}
    items = body.get("items") or []
    scanned = int(body.get("scanned") or 0)
    if scanned > 0 or items:
        with AUTH_ALERT_LOCK:
            AUTH_ALERT_TS.clear()
    counts = {"ok": 0, "filtered": 0, "duplicate": 0, "merged": 0}
    comment_tasks = []
    with db() as c:
        if is_paused(c):
            return jsonify({"status": "paused", "ok": 0, "filtered": 0, "duplicate": 0, "merged": 0, "comment_tasks": []})
        cfg = get_config(c)
        remember_group_name(c, cfg, body.get("group_url"), body.get("group_name"))
        auto_cmt = bool(cfg.get("auto_comment", True))
        min_cmt_score = int(cfg.get("auto_comment_min_score", 1))
        bump_stat(c, "scanned", max(scanned, len(items)))
        bump_stat(c, "candidates", len(items))
        for p in items[:60]:
            if isinstance(p, dict):
                status, extra = process_item(c, cfg, p)
                counts[status] = counts.get(status, 0) + 1
                if auto_cmt and p.get("source_type") != "comment" and p.get("platform") == "facebook":
                    lead = extra.get("lead")
                    lead_id = (lead["id"] if lead else extra.get("id")) or ""
                    lead_score = int((lead["score"] if lead else extra.get("score")) or 0)
                    lead_author = (lead["author"] if lead else extra.get("author")) or ""
                    lead_content = (lead["content"] if lead else extra.get("content")) or ""
                    lead_url = (lead["url"] if lead else extra.get("url")) or ""
                    post_hash = extra.get("post_hash") or ""
                    can_comment = (
                        status in ("ok", "merged")
                        or (status == "duplicate" and is_real_fb_post_url(lead_url))
                    )
                    if can_comment and lead_id and lead_score >= min_cmt_score:
                        post_key = comment_post_key(lead_url, post_hash)
                        already_commented = bool(
                            post_key and c.execute("SELECT 1 FROM commented_posts WHERE post_key=?", (post_key,)).fetchone()
                        )
                        if not already_commented:
                            cmt_text = build_comment_text(cfg)
                            if cmt_text:
                                comment_tasks.append({
                                    "task_id": post_key or lead_id,
                                    "post_key": post_key,
                                    "lead_id": lead_id,
                                    "author": lead_author,
                                    "content_hint": lead_content[:80],
                                    "url": lead_url,
                                    "text": cmt_text,
                                })
                            else:
                                log(f"[Tự bình luận] Bỏ qua lead {lead_id} ({lead_author}) vì chưa có mẫu bình luận trong Cài đặt!")
    if scanned > 0 or items:
        cmt_info = f" | lệnh comment: {len(comment_tasks)}" if comment_tasks else ""
        log(f"[Quét] +{max(scanned, len(items))} bài | ứng viên: {len(items)} | lưu: {counts['ok']} | lọc: {counts['filtered']} | trùng: {counts['duplicate']}{cmt_info}")
    return jsonify({"status": "ok", **counts, "comment_tasks": comment_tasks})


@app.route("/api/auto-comment/done", methods=["POST"])
def api_auto_comment_done():
    p = request.get_json(silent=True) or {}
    lead_id = (p.get("lead_id") or "").strip()
    post_key = (p.get("post_key") or "").strip()
    text = (p.get("text") or "").strip()
    ok = bool(p.get("ok", True))
    error = (p.get("error") or "").strip()
    url = (p.get("url") or "").strip()
    author = (p.get("author") or "").strip()
    if not lead_id:
        abort(400)
    with db() as c:
        row = c.execute("SELECT author, url FROM leads WHERE id=?", (lead_id,)).fetchone()
        if row:
            if not author:
                author = row["author"] or ""
            if not url:
                url = row["url"] or ""
        ts = now_ts()
        c.execute(
            "INSERT INTO comment_logs(ts, lead_id, author, url, post_key, ok, text, error) VALUES(?,?,?,?,?,?,?,?)",
            (ts, lead_id, author[:120], url[:600], post_key[:300], 1 if ok else 0, text[:500], error[:300]),
        )
        if ok and post_key:
            c.execute(
                "INSERT OR REPLACE INTO commented_posts(post_key, lead_id, ts) VALUES(?,?,?)",
                (post_key, lead_id, ts),
            )
        if row:
            link_part = f" | {url}" if url else ""
            if ok:
                add_note(c, lead_id, f"Đã tự động bình luận: {text[:260]}{link_part}")
                log(f"[Tự bình luận] Thành công cho lead {lead_id}{link_part}")
            else:
                reason = error or "Không rõ nguyên nhân"
                add_note(c, lead_id, f"Tự động bình luận thất bại: {reason[:200]}{link_part}")
                log(f"[Tự bình luận] Thất bại cho lead {lead_id}: {reason}{link_part}")
            touch(c, lead_id)
    return jsonify({"ok": True})


@app.route("/api/auto-comment/logs", methods=["GET"])
def api_auto_comment_logs():
    status_f = (request.args.get("status") or "all").strip().lower()
    try:
        limit = max(1, min(500, int(request.args.get("limit", 200) or 200)))
    except ValueError:
        limit = 200
    with db() as c:
        ok_cnt = c.execute("SELECT COUNT(*) n FROM comment_logs WHERE ok=1").fetchone()["n"]
        fail_cnt = c.execute("SELECT COUNT(*) n FROM comment_logs WHERE ok=0").fetchone()["n"]
        if status_f == "ok":
            rows = c.execute("SELECT * FROM comment_logs WHERE ok=1 ORDER BY ts DESC, id DESC LIMIT ?", (limit,)).fetchall()
        elif status_f == "failed":
            rows = c.execute("SELECT * FROM comment_logs WHERE ok=0 ORDER BY ts DESC, id DESC LIMIT ?", (limit,)).fetchall()
        else:
            rows = c.execute("SELECT * FROM comment_logs ORDER BY ts DESC, id DESC LIMIT ?", (limit,)).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["ok"] = bool(d["ok"])
            items.append(d)
    return jsonify({"counts": {"total": ok_cnt + fail_cnt, "ok": ok_cnt, "failed": fail_cnt}, "logs": items})


@app.route("/api/auth-alert", methods=["POST"])
def api_auth_alert():
    p = request.get_json(silent=True) or {}
    platform = str(p.get("platform") or "facebook").strip().lower()[:30]
    reason = str(p.get("reason") or "Mất phiên đăng nhập / Checkpoint").strip()[:200]
    url = str(p.get("url") or "").strip()[:400]
    worker_id = str(request.headers.get("X-Worker-Id") or p.get("worker") or "May_1").strip()[:40]
    now = time.time()
    key = (platform, reason)
    with AUTH_ALERT_LOCK:
        last_ts = AUTH_ALERT_TS.get(key, 0.0)
        if now - last_ts < AUTH_ALERT_COOLDOWN:
            return jsonify({"ok": True, "throttled": True})
        AUTH_ALERT_TS[key] = now

    cfg = get_config()
    e = html.escape
    log(f"[Cảnh báo tài khoản] {platform} ({worker_id}): {reason} | {url}")
    if tg_ready(cfg):
        msg = (
            f"🚨 <b>Cảnh báo tài khoản {e(platform.upper())} ({e(worker_id)})</b>\n"
            f"Lý do: <b>{e(reason)}</b>\n"
            + (f"Trang hiện tại: <code>{e(url)}</code>\n" if url else "")
            + "👉 Hãy vào máy chủ (RDP/VNC) để đăng nhập lại hoặc xác minh tài khoản."
        )
        threading.Thread(target=tg_send, args=(cfg, msg), daemon=True).start()
        return jsonify({"ok": True, "sent": True})
    return jsonify({"ok": True, "sent": False, "note": "Chưa cấu hình Telegram"})


@app.route("/api/leads", methods=["GET"])
def api_leads():
    after = int(request.args.get("after", 0) or 0)
    with db() as c:
        if after == 0:
            rows = c.execute("SELECT * FROM leads WHERE stage!='Rác' ORDER BY rev DESC LIMIT 1000").fetchall()[::-1]
        else:
            rows = c.execute("SELECT * FROM leads WHERE rev>? ORDER BY rev ASC LIMIT 1000", (after,)).fetchall()
        today = datetime.now().strftime("%Y-%m-%d")
        st = c.execute("SELECT * FROM stats WHERE day=?", (today,)).fetchone()
        stats = dict(st) if st else {"day": today, "scanned": 0, "candidates": 0, "saved": 0, "merged": 0, "dup": 0, "ml_dropped": 0}
        unpushed = c.execute("SELECT COUNT(*) n FROM leads WHERE stage!='Rác' AND gsheet_pushed_ts IS NULL").fetchone()["n"]
        cmt_ok = c.execute("SELECT COUNT(*) n FROM comment_logs WHERE ok=1").fetchone()["n"]
        cmt_fail = c.execute("SELECT COUNT(*) n FROM comment_logs WHERE ok=0").fetchone()["n"]
        return jsonify({
            "leads": [row_to_lead(r) for r in rows],
            "stats": stats,
            "server_ts": now_ts(),
            "paused": is_paused(c),
            "unpushed_gsheet": unpushed,
            "last_gsheet_push": kv_get(c, "last_gsheet_push"),
            "comment_counts": {"total": cmt_ok + cmt_fail, "ok": cmt_ok, "failed": cmt_fail},
        })


@app.route("/api/leads/manual", methods=["POST"])
def api_manual():
    p = request.get_json(silent=True) or {}
    p["group"] = p.get("group") or "Nhập tay / Test"
    p["platform"] = "nhập tay"
    with db() as c:
        status, extra = process_item(c, get_config(c), p, force=True)
    return jsonify({"status": status, **extra})


@app.route("/api/leads/<lead_id>", methods=["PATCH"])
def api_lead_patch(lead_id):
    p = request.get_json(silent=True) or {}
    with db() as c:
        if not c.execute("SELECT 1 FROM leads WHERE id=?", (lead_id,)).fetchone():
            abort(404)
        if "stage" in p and p["stage"] in STAGES:
            set_stage(c, lead_id, p["stage"], p.get("followup_hours", "keep"))
        elif "followup_hours" in p:
            h = p["followup_hours"]
            c.execute("UPDATE leads SET followup_ts=?, due_notified=0 WHERE id=?",
                      (None if not h else now_ts() + int(float(h) * 3600), lead_id))
        if isinstance(p.get("note"), str) and p["note"].strip():
            add_note(c, lead_id, p["note"].strip())
        if isinstance(p.get("phone"), str):
            c.execute("UPDATE leads SET phone=? WHERE id=?", (extract_phone(p["phone"]), lead_id))
        touch(c, lead_id)
        return jsonify(row_to_lead(c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()))


@app.route("/api/leads/<lead_id>/spam", methods=["POST"])
def api_spam(lead_id):
    with db() as c:
        mark_spam(c, lead_id)
    return jsonify({"status": "blocked"})


@app.route("/api/leads/<lead_id>/matches")
def api_lead_matches(lead_id):
    with db() as c:
        row = c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
        if not row:
            abort(404)
        return jsonify({"matches": matches_for_lead(c, row_to_lead(row))})


@app.route("/api/inventory", methods=["GET", "POST"])
def api_inventory():
    with db() as c:
        if request.method == "POST":
            p = request.get_json(silent=True) or {}
            title, district = (p.get("title") or "").strip(), (p.get("district") or "").strip()
            if not title or not district:
                abort(400)
            deal = "thue" if p.get("deal_type") == "thue" else "ban"
            item_id = uuid.uuid4().hex[:10]
            link = (p.get("link") or "").strip()
            if not link.lower().startswith(("http://", "https://")):
                link = ""
            c.execute("INSERT INTO inventory(id,title,deal_type,district,price,area,floors,status,link,created_ts) VALUES(?,?,?,?,?,?,?,?,?,?)",
                      (item_id, title[:120], deal, district[:60], float(p.get("price") or 0), float(p.get("area") or 0),
                       int(p.get("floors") or 0), p.get("status") if p.get("status") in ("Còn hàng", "Đang giữ chỗ", "Đã chốt") else "Còn hàng",
                       link, now_ts()))
            item = dict(c.execute("SELECT * FROM inventory WHERE id=?", (item_id,)).fetchone())
            return jsonify({"item": item, "matching_leads": leads_for_item(c, item)})
        rows = c.execute("SELECT * FROM inventory ORDER BY created_ts DESC").fetchall()
        return jsonify({"items": [dict(r) for r in rows]})


@app.route("/api/inventory/<item_id>", methods=["PATCH", "DELETE"])
def api_inventory_item(item_id):
    with db() as c:
        if request.method == "DELETE":
            c.execute("DELETE FROM inventory WHERE id=?", (item_id,))
            return jsonify({"status": "deleted"})
        p = request.get_json(silent=True) or {}
        if p.get("status") in ("Còn hàng", "Đang giữ chỗ", "Đã chốt"):
            c.execute("UPDATE inventory SET status=? WHERE id=?", (p["status"], item_id))
        return jsonify({"status": "saved"})


@app.route("/api/inventory/<item_id>/leads")
def api_inventory_leads(item_id):
    with db() as c:
        row = c.execute("SELECT * FROM inventory WHERE id=?", (item_id,)).fetchone()
        if not row:
            abort(404)
        return jsonify({"leads": leads_for_item(c, dict(row))})


def _parse_float(val):
    s = str(val or "").strip().replace(",", ".")
    m = re.search(r"\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else 0.0


def _parse_int(val):
    s = str(val or "").strip()
    m = re.search(r"\d+", s)
    return int(m.group(0)) if m else 0


@app.route("/api/inventory/bulk", methods=["POST"])
def api_inventory_bulk():
    p = request.get_json(silent=True) or {}
    deal = "thue" if p.get("deal_type") == "thue" else "ban"
    raw = (p.get("raw") or "").strip()
    sync_sold = bool(p.get("sync_sold"))
    if not raw:
        return jsonify({"ok": False, "error": "Chưa dán dữ liệu."}), 200

    rows = list(csv.reader(io.StringIO(raw), delimiter="\t"))
    parsed = []
    with db() as c:
        cfg = get_config(c)
        for cols in rows:
            cols = [re.sub(r"\s+", " ", (x or "").strip()) for x in cols]
            if not any(cols):
                continue
            head0 = fold(cols[0])
            if deal == "ban":
                # Ngay | Ma | Duong | Dien tich | Tang | Mat tien | Gia | Quan
                if head0 in ("ngay", "ma", "stt") or (len(cols) > 1 and fold(cols[1]) == "ma"):
                    continue
                if len(cols) >= 8:
                    code, street, dt_str, tang_str, mt_str, gia_str, quan = cols[1], cols[2], cols[3], cols[4], cols[5], cols[6], cols[7]
                elif len(cols) == 7:
                    code, street, dt_str, tang_str, mt_str, gia_str, quan = cols[0], cols[1], cols[2], cols[3], cols[4], cols[5], cols[6]
                else:
                    continue
                if not street and not code:
                    continue
                extra = []
                if dt_str:
                    extra.append(dt_str)
                if mt_str:
                    extra.append(f"MT {mt_str}")
                title = f"{code} - {street}" if code else street
                if extra:
                    title += f" ({', '.join(extra)})"
                district = quan or (find_districts(fold(street), cfg)[0] if find_districts(fold(street), cfg) else "Chưa rõ")
                parsed.append({
                    "code": code[:60],
                    "title": title[:120],
                    "district": district[:60],
                    "price": _parse_float(gia_str),
                    "area": _parse_float(dt_str),
                    "floors": _parse_int(tang_str),
                })
            else:
                # ID | Thoi Gian | Nhom Zalo | Ma tin | Dia Chi | Ngo | Dia chi chu | Quan/Huyen | Loai phong | Gia | Dien Tich
                if head0 in ("id", "thoi gian", "stt") or (len(cols) > 3 and fold(cols[3]) == "ma tin"):
                    continue
                if len(cols) < 10:
                    continue
                row_id = cols[0]
                ma_tin = cols[3]
                dia_chi = cols[4]
                dia_chi_chu = cols[6] if len(cols) > 6 else ""
                quan = cols[7] if len(cols) > 7 else ""
                loai_phong = cols[8] if len(cols) > 8 else ""
                gia_str = cols[9] if len(cols) > 9 else ""
                dt_str = cols[10] if len(cols) > 10 else ""
                code = ma_tin or row_id
                addr = dia_chi or dia_chi_chu
                if not addr and not code:
                    continue
                title = f"{code} - {addr}" if code else addr
                if loai_phong:
                    title += f" ({loai_phong})"
                if not quan:
                    found_d = find_districts(fold(f"{dia_chi} {dia_chi_chu}"), cfg)
                    quan = found_d[0] if found_d else "Chưa rõ"
                parsed.append({
                    "code": code[:60],
                    "title": title[:120],
                    "district": quan[:60],
                    "price": _parse_float(gia_str),
                    "area": _parse_float(dt_str),
                    "floors": 0,
                })

        if not parsed:
            return jsonify({"ok": False, "error": "Không đọc được dòng dữ liệu hợp lệ nào. Hãy copy nguyên các cột từ bảng Excel/Sheets rồi dán vào."}), 200

        existing_rows = [dict(r) for r in c.execute("SELECT * FROM inventory WHERE deal_type=?", (deal,)).fetchall()]
        by_code = {fold(r.get("code")): r for r in existing_rows if (r.get("code") or "").strip()}
        by_title = {fold(r.get("title")): r for r in existing_rows}

        added = 0
        updated = 0
        kept_closed = 0
        seen_ids = set()

        for it in parsed:
            ck = fold(it["code"])
            tk = fold(it["title"])
            ex = by_code.get(ck) if ck else None
            if not ex:
                ex = by_title.get(tk)
            if ex:
                seen_ids.add(ex["id"])
                if ex["status"] == "Đã chốt":
                    kept_closed += 1
                    continue
                c.execute(
                    "UPDATE inventory SET title=?, district=?, price=?, area=?, floors=?, code=? WHERE id=?",
                    (it["title"], it["district"], it["price"], it["area"], it["floors"], it["code"], ex["id"]),
                )
                updated += 1
            else:
                item_id = uuid.uuid4().hex[:10]
                seen_ids.add(item_id)
                c.execute(
                    "INSERT INTO inventory(id,title,deal_type,district,price,area,floors,status,link,created_ts,code) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (item_id, it["title"], deal, it["district"], it["price"], it["area"], it["floors"], "Còn hàng", "", now_ts(), it["code"]),
                )
                added += 1

        auto_closed = 0
        if sync_sold:
            for ex in existing_rows:
                if ex["status"] == "Còn hàng" and ex["id"] not in seen_ids:
                    c.execute("UPDATE inventory SET status='Đã chốt' WHERE id=?", (ex["id"],))
                    auto_closed += 1

    return jsonify({
        "ok": True,
        "added": added,
        "updated": updated,
        "kept_closed": kept_closed,
        "auto_closed": auto_closed,
    })


LIST_FIELDS = ["must_have_intent", "strict_exclude", "agent_phrases", "priority_districts", "districts"]


@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    with db() as c:
        cfg = get_config(c)
        if request.method == "POST":
            p = request.get_json(silent=True) or {}
            stored = kv_get(c, "config", {}) or {}
            for k in LIST_FIELDS:
                if isinstance(p.get(k), list):
                    stored[k] = [str(x).strip() for x in p[k] if str(x).strip()][:400]
            for k, lo, hi in (("telegram_min_score", 1, 10), ("min_save_score", 1, 10), ("report_hour", 0, 23), ("max_age_hours", 1, 24 * 60),
                              ("sla_minutes", 0, 1440), ("sla_min_score", 1, 10), ("auto_comment_min_score", 1, 10)):
                if k in p:
                    try:
                        stored[k] = max(lo, min(hi, int(p[k])))
                    except Exception:
                        pass
            if "ml_enabled" in p:
                stored["ml_enabled"] = bool(p["ml_enabled"])
            if "telegram_alert_leads" in p:
                stored["telegram_alert_leads"] = bool(p["telegram_alert_leads"])
            if "auto_comment" in p:
                stored["auto_comment"] = bool(p["auto_comment"])
            if "schedule_enabled" in p:
                stored["schedule_enabled"] = bool(p["schedule_enabled"])
            if "schedule_manage_browser" in p:
                stored["schedule_manage_browser"] = bool(p["schedule_manage_browser"])
            if "schedule_start" in p:
                _, stored["schedule_start"] = parse_hhmm(p["schedule_start"], "08:00")
            if "schedule_end" in p:
                _, stored["schedule_end"] = parse_hhmm(p["schedule_end"], "22:00")
            if isinstance(p.get("auto_comment_templates"), list):
                stored["auto_comment_templates"] = [str(x).strip() for x in p["auto_comment_templates"] if str(x).strip()][:30]
            for k in ("price_buy_edges", "price_rent_edges"):
                edges = clean_edges(p.get(k))
                if edges:
                    stored[k] = edges
            if isinstance(p.get("telegram_chat_id"), str):
                stored["telegram_chat_id"] = p["telegram_chat_id"].strip()
            if isinstance(p.get("telegram_token"), str) and p["telegram_token"].strip():
                stored["telegram_token"] = p["telegram_token"].strip()
            if p.get("clear_token"):
                stored["telegram_token"] = ""
            if isinstance(p.get("gsheet_webhook_url"), str):
                gurl = p["gsheet_webhook_url"].strip()
                if not gurl or gurl.startswith("https://script.google.com/"):
                    stored["gsheet_webhook_url"] = gurl
            if isinstance(p.get("templates"), dict):
                tpl = {}
                for k in ("comment", "dm"):
                    arr = p["templates"].get(k)
                    if isinstance(arr, list):
                        arr = [str(x).strip() for x in arr if str(x).strip()]
                        if arr:
                            tpl[k] = arr[:10]
                if tpl:
                    stored["templates"] = tpl
            kv_set(c, "config", stored)
            cfg = get_config(c)
            if not cfg.get("schedule_enabled"):
                kv_set(c, "schedule_last_state", None)
        out = dict(cfg)
        out["telegram_token_set"] = bool(cfg.get("telegram_token"))
        out["telegram_token"] = ""
        out["last_gsheet_push"] = kv_get(c, "last_gsheet_push")
        out["schedule_active_now"] = is_schedule_active(cfg) if cfg.get("schedule_enabled") else None
    if request.method == "POST" and cfg.get("schedule_enabled"):
        sync_schedule_state(cfg, force=True)
    return jsonify(out)


@app.route("/api/launch-links", methods=["GET", "POST"])
def api_launch_links():
    with db() as c:
        cfg = get_config(c)
        if request.method == "POST":
            p = request.get_json(silent=True) or {}
            stored = kv_get(c, "config", {}) or {}
            auto_c = bool(p.get("auto_chrono", cfg.get("fb_auto_chrono", True)))
            stored["fb_auto_chrono"] = auto_c
            for slot_name, key, _, _ in LAUNCH_LINK_SLOTS:
                if isinstance(p.get(slot_name), list):
                    stored[key] = normalize_launch_urls(p[slot_name], auto_chrono=auto_c)
            kv_set(c, "config", stored)
            cfg = get_config(c)
            sync_launch_files(cfg)
            log(
                f"[Link nhóm] Đã lưu Máy 1 (E1:{len(cfg['fb_groups_may1'])}, E2:{len(cfg['fb_groups_may1_edge2'])})"
            )
        worker_q = (request.args.get("worker") or "may1").strip().lower()
        auto_c = bool(cfg.get("fb_auto_chrono", True))
        slots_data = {
            slot_name: normalize_launch_urls(cfg.get(key) or [], auto_chrono=auto_c)
            for slot_name, key, _, _ in LAUNCH_LINK_SLOTS
        }
        slot_name, _, _, _ = resolve_launch_slot(worker_q)
        urls = slots_data[slot_name]
        return jsonify({"ok": True, "worker": worker_q, "urls": urls, "auto_chrono": auto_c, **slots_data})


def launch_thorium_slot(worker_q, include_dashboard=False, track_managed=False):
    _, key, _, profile_name = resolve_launch_slot(worker_q)
    with db() as c:
        cfg = get_config(c)
        auto_c = bool(cfg.get("fb_auto_chrono", True))
        urls = normalize_launch_urls(cfg.get(key) or [], auto_chrono=auto_c)
    if not urls:
        return False, 0, "Danh sách link đang trống, hãy dán link và bấm Lưu trước."
    if include_dashboard:
        dash = f"http://127.0.0.1:{PORT}"
        if dash not in urls:
            urls = [dash, *urls]
    profile_dir = os.path.join(BASE_DIR, profile_name)
    try:
        thorium_flags = [
            f"--user-data-dir={profile_dir}",
            "--disable-background-timer-throttling",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        if os.name == "nt":
            cands = [
                os.environ.get("THORIUM_PATH", ""),
                os.path.expandvars(r"%LOCALAPPDATA%\Thorium\Application\thorium.exe"),
                r"C:\Program Files\Thorium\Application\thorium.exe",
                r"C:\Program Files (x86)\Thorium\Application\thorium.exe",
                shutil.which("thorium") or "",
            ]
            thorium_exe = next((x for x in cands if x and os.path.exists(x)), None)
            if not thorium_exe:
                return False, 0, "Không tìm thấy trình duyệt Thorium. Hãy cài Thorium hoặc đặt biến THORIUM_PATH."
            proc = subprocess.Popen([thorium_exe, *thorium_flags, *urls], shell=False)
        else:
            cands = [
                os.environ.get("THORIUM_PATH", ""),
                shutil.which("thorium-browser") or "",
                shutil.which("thorium") or "",
                "/usr/bin/thorium-browser",
                "/usr/bin/thorium",
            ]
            thorium_exe = next((x for x in cands if x and os.path.exists(x)), "thorium-browser")
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                thorium_flags.append("--no-sandbox")
            proc = subprocess.Popen([thorium_exe, *thorium_flags, *urls], shell=False)
        if track_managed:
            with MANAGED_BROWSER_LOCK:
                MANAGED_BROWSER_PROCS.append(proc)
        log(f"[Link nhóm] Đã mở {len(urls)} link bằng Thorium ({key})")
        return True, len(urls), None
    except Exception as e:
        return False, 0, f"Không mở được Thorium: {e}"


@app.route("/api/launch-links/open", methods=["POST"])
def api_launch_links_open():
    p = request.get_json(silent=True) or {}
    worker_q = (p.get("worker") or "may1").strip().lower()
    ok, opened, err = launch_thorium_slot(worker_q)
    if not ok:
        return jsonify({"ok": False, "error": err}), 200
    return jsonify({"ok": True, "opened": opened}), 200


@app.route("/api/gsheet/push", methods=["POST"])
def api_gsheet_push():
    p = request.get_json(silent=True) or {}
    mode = "all" if p.get("mode") == "all" else "new"
    push_ts = now_ts()
    push_time = datetime.now().strftime("%d/%m/%Y - %H:%M")
    with db() as c:
        cfg = get_config(c)
        url = (cfg.get("gsheet_webhook_url") or "").strip()
        if not url.startswith("https://script.google.com/"):
            return jsonify({"ok": False, "error": "Chưa dán link Google Apps Script hợp lệ trong tab Cài đặt."}), 200
        if mode == "all":
            rows = [row_to_lead(r) for r in c.execute("SELECT * FROM leads WHERE stage!='Rác' ORDER BY created_ts ASC").fetchall()]
        else:
            rows = [row_to_lead(r) for r in c.execute("SELECT * FROM leads WHERE stage!='Rác' AND gsheet_pushed_ts IS NULL ORDER BY created_ts ASC").fetchall()]
    if not rows:
        return jsonify({"ok": True, "pushed": 0, "added": 0, "skipped": 0, "push_time": push_time, "message": "Không có khách mới nào chưa đẩy."}), 200

    headers = [
        "Lần đẩy", "ID", "Thời gian bắt", "Khách", "SĐT", "Link tài khoản",
        "Nhu cầu", "Khu vực", "Tài chính", "Số tầng", "Điểm", "Trạng thái",
        "Nguồn", "Nội dung", "Bài gốc", "Ghi chú"
    ]
    data_rows = []
    for l in rows:
        notes_str = " | ".join((n.get("text") or "").strip() for n in (l.get("notes") or []) if (n.get("text") or "").strip())
        data_rows.append([
            push_time,
            l["id"],
            datetime.fromtimestamp(l["created_ts"]).strftime("%d/%m/%Y %H:%M"),
            l["author"],
            l["phone"],
            l["author_url"],
            {"mua": "Mua", "thue": "Thuê"}.get(l["deal"], ""),
            ", ".join(l["districts"]),
            fmt_budget(l["bmin"], l["bmax"]),
            str(l["floors"]) if l["floors"] else "",
            l["score"],
            l["stage"],
            l["group_name"],
            l["content"],
            l["url"],
            notes_str,
        ])

    payload = json.dumps({"push_time": push_time, "headers": headers, "rows": data_rows}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        res = json.loads(raw)
    except Exception as e:
        log(f"[Google Sheets] Lỗi đẩy dữ liệu: {e}")
        return jsonify({"ok": False, "error": f"Không đẩy được sang Google Sheets ({e}). Kiểm tra lại link Web App và quyền truy cập Anyone."}), 200

    if not res.get("ok"):
        return jsonify({"ok": False, "error": res.get("error") or "Google Apps Script trả về lỗi."}), 200

    ids = [l["id"] for l in rows]
    added = int(res.get("added", len(rows)))
    skipped = int(res.get("skipped", 0))
    with db() as c:
        c.executemany("UPDATE leads SET gsheet_pushed_ts=? WHERE id=?", [(push_ts, lid) for lid in ids])
        kv_set(c, "last_gsheet_push", {"time": push_time, "added": added, "skipped": skipped, "mode": mode})
    log(f"[Google Sheets] Đã đẩy {added} khách (bỏ qua trùng {skipped}) lúc {push_time}")
    return jsonify({"ok": True, "pushed": len(rows), "added": added, "skipped": skipped, "push_time": push_time}), 200


@app.route("/api/telegram/test", methods=["POST"])
def api_tg_test():
    cfg = get_config()
    if not tg_ready(cfg):
        return jsonify({"ok": False, "error": "Chưa nhập Token hoặc Chat ID"}), 200
    ok = tg_send(cfg, "✅ PropHunter đã kết nối Telegram thành công.")
    return jsonify({"ok": ok, "error": "" if ok else "Gửi thất bại, kiểm tra Token/Chat ID và mạng"}), 200


@app.route("/api/blocked", methods=["GET", "DELETE"])
def api_blocked():
    with db() as c:
        if request.method == "DELETE":
            c.execute("DELETE FROM blocked WHERE key=?", ((request.get_json(silent=True) or {}).get("key", ""),))
        rows = c.execute("SELECT * FROM blocked ORDER BY ts DESC LIMIT 300").fetchall()
        return jsonify({"blocked": [dict(r) for r in rows]})


_FB_GROUP_URL_RE = re.compile(r"^https?://(?:[\w-]+\.)?facebook\.com/groups/([^/?#]+)", re.I)


def extract_group_url(url):
    """Rút trích link nhóm Facebook từ URL bài đăng/nhóm."""
    u = (url or "").strip()
    if not u:
        return ""
    m = _FB_GROUP_URL_RE.match(u)
    if m:
        slug = m.group(1)
        if slug.lower() in ("feed", "discover", "joins"):
            return ""
        return f"https://www.facebook.com/groups/{slug}/"
    return ""


@app.route("/api/report")
def api_report():
    with db() as c:
        cfg = get_config(c)
        days = [dict(r) for r in c.execute("SELECT * FROM stats ORDER BY day DESC LIMIT 7").fetchall()][::-1]
        leads = [row_to_lead(r) for r in c.execute("SELECT * FROM leads WHERE stage!='Rác'").fetchall()]
        resp = response_stats(c, cfg)
    by_stage = {s: 0 for s in STAGES}
    groups, districts, platforms, hours = {}, {}, {}, [0] * 24
    for l in leads:
        by_stage[l["stage"]] = by_stage.get(l["stage"], 0) + 1
        g = groups.setdefault(l["group_name"], {"group": l["group_name"], "url": "", "count": 0, "viewing": 0, "closed": 0, "score_sum": 0})
        if not g["url"]:
            g["url"] = extract_group_url(l.get("url"))
        g["count"] += 1
        g["score_sum"] += l["score"]
        g["viewing"] += l["stage"] in ("Đã hẹn xem nhà", "Đã chốt")
        g["closed"] += l["stage"] == "Đã chốt"
        for d in l["districts"] or ["Chưa nêu"]:
            districts[d] = districts.get(d, 0) + 1
        platforms[l["platform"] or "khác"] = platforms.get(l["platform"] or "khác", 0) + 1
        hours[datetime.fromtimestamp(l["created_ts"]).hour] += 1
    seen_urls = {g["url"].lower() for g in groups.values() if g.get("url")}
    all_cfg_urls = []
    for _, key, _, _ in LAUNCH_LINK_SLOTS:
        all_cfg_urls.extend(cfg.get(key) or [])
    for raw_u in all_cfg_urls:
        g_url = extract_group_url(raw_u)
        if not g_url or g_url.lower() in seen_urls:
            continue
        seen_urls.add(g_url.lower())
        slug = g_url.rstrip("/").rsplit("/", 1)[-1]
        g_name = (cfg.get("group_names") or {}).get(g_url) or f"Nhóm FB ({slug})"
        groups[g_url] = {
            "group": g_name, "url": g_url,
            "count": 0, "viewing": 0, "closed": 0, "score_sum": 0,
        }
    glist = sorted(groups.values(), key=lambda x: (-x["count"], -x["viewing"], -(x["score_sum"] / x["count"]) if x["count"] else 0))
    for g in glist:
        g["avg_score"] = round(g.pop("score_sum") / g["count"], 1) if g["count"] else 0
    contacted = sum(by_stage[s] for s in CONTACTED_STAGES)
    return jsonify({
        "days": days, "response": resp, "by_stage": by_stage, "groups": glist,
        "districts": sorted(districts.items(), key=lambda x: -x[1])[:12],
        "platforms": platforms, "hours": hours,
        "funnel": {"total": len(leads), "contacted": contacted,
                   "viewing": by_stage["Đã hẹn xem nhà"] + by_stage["Đã chốt"], "closed": by_stage["Đã chốt"]},
    })



# ───────────────────────── Nhu cầu thị trường ─────────────────────────
def clean_edges(v):
    """Chuẩn hóa danh sách mốc giá: số dương, tăng dần, không trùng, tối đa 8 mốc. Sai thì trả None."""
    if not isinstance(v, list):
        return None
    out = []
    for x in v:
        try:
            f = float(x)
        except Exception:
            return None
        if not (0 < f < 1e6) or f != f:
            return None
        out.append(round(f, 3))
    out = sorted(set(out))
    return out[:8] if out else None


def build_bands(deal, edges):
    """Từ các mốc tạo danh sách (nhãn, từ, đến). Mua: mốc tính bằng tỷ, đổi sang triệu. Thuê: triệu/tháng."""
    unit, k = ("tỷ", 1000) if deal == "mua" else ("triệu", 1)
    n = lambda x: f"{x:g}"
    bands = [(f"Dưới {n(edges[0])} {unit}", 0, edges[0] * k)]
    for a, b in zip(edges, edges[1:]):
        bands.append((f"{n(a)}–{n(b)} {unit}", a * k, b * k))
    bands.append((f"Trên {n(edges[-1])} {unit}", edges[-1] * k, 10 ** 12))
    return bands


def get_bands(cfg):
    buy = clean_edges(cfg.get("price_buy_edges")) or DEFAULT_CONFIG["price_buy_edges"]
    rent = clean_edges(cfg.get("price_rent_edges")) or DEFAULT_CONFIG["price_rent_edges"]
    return {"mua": build_bands("mua", buy), "thue": build_bands("thue", rent)}


FLOOR_BUCKETS = [("1–2 tầng", 1, 2), ("3 tầng", 3, 3), ("4 tầng", 4, 4), ("5 tầng", 5, 5), ("6 tầng trở lên", 6, 99)]
ACTIVE_STAGES = ("Mới bắt", "Đã nhắn/gọi", "Đã hẹn xem nhà")


def budget_mid(l):
    return None if l["bmin"] is None else (l["bmin"] + l["bmax"]) / 2.0


def market_deal(l, mid):
    if l["deal"] in ("mua", "thue"):
        return l["deal"]
    if mid is None:
        return ""
    return "mua" if mid >= 300 else "thue"  # chưa rõ nhu cầu: từ 300 triệu trở lên coi là mua


def price_bucket(deal, mid, bands):
    for label, lo, hi in bands["mua" if deal == "mua" else "thue"]:
        if lo <= mid < hi:
            return label
    return None


def floor_bucket(n):
    for label, lo, hi in FLOOR_BUCKETS:
        if lo <= n <= hi:
            return label
    return None


def trend_status(cur, prev):
    if max(cur, prev) < 3:
        return "ít dữ liệu"
    if prev == 0:
        return "mới nổi"
    if cur - prev >= 2 and cur / float(prev) >= 1.25:
        return "tăng"
    if cur - prev <= -2 and cur / float(prev) <= 0.8:
        return "giảm"
    return "ổn định"


def market_report(c, days):
    bands = get_bands(get_config(c))
    now = now_ts()
    gran = 1 if days == 7 else 7  # 7 ngày: chia theo ngày; còn lại chia theo tuần
    L = int(math.ceil(days / float(gran)))
    rows = [row_to_lead(r) for r in c.execute("SELECT * FROM leads WHERE stage!='Rác' AND created_ts>=?",
                                              (now - (days + 7) * 86400,)).fetchall()]
    oldest = c.execute("SELECT MIN(created_ts) m FROM leads WHERE stage!='Rác'").fetchone()["m"]
    data_days = int((now - oldest) / 86400) if oldest else 0

    dims = {"district": {}, "buy_price": {}, "rent_price": {}, "floors": {}}
    cov = {"total": 0, "district": 0, "budget": 0, "floors": 0, "deal": 0}
    deals = {"mua": 0, "thue": 0, "chua_ro": 0}
    mids = {"mua": [], "thue": []}
    heat = {"mua": {}, "thue": {}}
    demand = {}
    totals_series = [0] * L

    def add(dim, key, age, in_win):
        d = dims[dim].setdefault(key, {"series": [0] * L, "cur": 0, "prev": 0, "total": 0})
        if in_win:
            d["series"][min(L - 1, int(age // gran))] += 1
            d["total"] += 1
        if age < 7:
            d["cur"] += 1
        elif age < 14:
            d["prev"] += 1

    for l in rows:
        age = (now - l["created_ts"]) / 86400.0
        in_win = age < days
        mid = budget_mid(l)
        deal = market_deal(l, mid)
        label = price_bucket(deal, mid, bands) if (mid is not None and deal) else None
        if in_win:
            cov["total"] += 1
            totals_series[min(L - 1, int(age // gran))] += 1
            cov["district"] += 1 if l["districts"] else 0
            cov["budget"] += 1 if mid is not None else 0
            cov["floors"] += 1 if l["floors"] else 0
            if l["deal"] in ("mua", "thue"):
                deals[l["deal"]] += 1
                cov["deal"] += 1
            else:
                deals["chua_ro"] += 1
            if mid is not None and deal:
                mids[deal].append(mid)
        for d in l["districts"]:
            add("district", d, age, in_win)
        if label:
            add("buy_price" if deal == "mua" else "rent_price", label, age, in_win)
        fb = floor_bucket(l["floors"]) if l["floors"] else None
        if fb:
            add("floors", fb, age, in_win)
        if in_win and label:
            for d in l["districts"]:
                heat[deal].setdefault(d, {})
                heat[deal][d][label] = heat[deal][d].get(label, 0) + 1
                if l["stage"] in ACTIVE_STAGES:
                    demand.setdefault((deal, d, label), []).append(
                        {"id": l["id"], "author": l["author"], "score": l["score"], "stage": l["stage"], "phone": l["phone"]})

    def finish(dmap, order=None):
        out = []
        for key, d in dmap.items():
            if not (d["total"] or d["cur"] or d["prev"]):
                continue
            cur, prev = d["cur"], d["prev"]
            out.append({"key": key, "total": d["total"], "cur": cur, "prev": prev, "delta": cur - prev,
                        "pct": round(100.0 * (cur - prev) / prev) if prev else None,
                        "status": trend_status(cur, prev), "series": d["series"][::-1]})
        if order:
            out.sort(key=lambda r: order.index(r["key"]) if r["key"] in order else 99)
        else:
            out.sort(key=lambda r: -r["total"])
        return out

    tables = {
        "district": finish(dims["district"]),
        "buy_price": finish(dims["buy_price"], [x[0] for x in bands["mua"]]),
        "rent_price": finish(dims["rent_price"], [x[0] for x in bands["thue"]]),
        "floors": finish(dims["floors"], [x[0] for x in FLOOR_BUCKETS]),
    }
    names = {"district": "Khu vực", "buy_price": "Tầm giá mua", "rent_price": "Tầm giá thuê", "floors": "Số tầng"}
    ups, downs = [], []
    for dim, trs in tables.items():
        for r in trs:
            item = {"dim": names[dim], "key": r["key"], "cur": r["cur"], "prev": r["prev"], "delta": r["delta"], "pct": r["pct"]}
            if r["status"] in ("tăng", "mới nổi"):
                ups.append(item)
            elif r["status"] == "giảm":
                downs.append(item)
    ups.sort(key=lambda x: -x["delta"])
    downs.sort(key=lambda x: x["delta"])

    def quart(a):
        if not a:
            return None
        q = statistics.quantiles(a, n=4) if len(a) >= 4 else None
        return {"median": round(statistics.median(a), 1), "q1": round(q[0], 1) if q else None, "q3": round(q[2], 1) if q else None, "n": len(a)}

    heat_out = {}
    for deal, cols in (("mua", [x[0] for x in bands["mua"]]), ("thue", [x[0] for x in bands["thue"]])):
        totals = sorted(((sum(v.values()), d) for d, v in heat[deal].items()), reverse=True)[:8]
        heat_out[deal] = {"cols": cols, "rows": [{"key": d, "total": t, "cells": [heat[deal][d].get(cl, 0) for cl in cols]} for t, d in totals]}

    # đối chiếu với kho hàng
    supply, demand_count = {}, {}
    inv = [dict(r) for r in c.execute("SELECT * FROM inventory WHERE status='Còn hàng'").fetchall()]
    inv_cells = []
    for it in inv:
        deal = "mua" if it["deal_type"] == "ban" else "thue"
        label = price_bucket(deal, item_price_m(it), bands) if it["price"] else None
        key = (deal, fold(it["district"]), label)
        if label:
            supply[key] = supply.get(key, 0) + 1
        inv_cells.append((it, key))
    for (deal, d, label), lst in demand.items():
        demand_count[(deal, fold(d), label)] = len(lst)
    gaps = []
    for (deal, d, label), lst in demand.items():
        if len(lst) < 2:
            continue
        sup = supply.get((deal, fold(d), label), 0)
        status = "chưa có hàng" if sup == 0 else ("thiếu hàng" if len(lst) >= 3 * sup else "đủ hàng")
        gaps.append({"deal": deal, "district": d, "price": label, "demand": len(lst), "supply": sup, "status": status,
                     "leads": sorted(lst, key=lambda x: -x["score"])[:6]})
    order = {"chưa có hàng": 0, "thiếu hàng": 1, "đủ hàng": 2}
    gaps.sort(key=lambda g: (order[g["status"]], -g["demand"]))
    idle = [{"title": it["title"], "district": it["district"], "deal": key[0], "price": label_text(it)}
            for it, key in inv_cells if key[2] and demand_count.get(key, 0) == 0][:10]

    return {"days": days, "granularity": "ngày" if gran == 1 else "tuần", "data_days": data_days,
            "total": cov["total"], "coverage": cov, "deals": deals, "price_stats": {"mua": quart(mids["mua"]), "thue": quart(mids["thue"])},
            "totals_series": totals_series[::-1], "tables": tables, "movers": {"up": ups[:6], "down": downs[:6]},
            "heat": heat_out, "gaps": gaps[:30], "idle_supply": idle}


def label_text(it):
    return f"{it['price']:g} tỷ" if it["deal_type"] == "ban" else f"{it['price']:g} triệu/tháng"


@app.route("/api/market")
def api_market():
    try:
        days = int(request.args.get("days", 30))
    except (TypeError, ValueError):
        days = 30
    if days not in (7, 30, 90, 180):
        days = 30
    with db() as c:
        return jsonify(market_report(c, days))


@app.route("/api/export.csv")
def api_export():
    with db() as c:
        rows = [row_to_lead(r) for r in c.execute("SELECT * FROM leads WHERE stage!='Rác' ORDER BY created_ts DESC").fetchall()]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Thời gian", "Khách", "Link tài khoản", "SĐT", "Nhu cầu", "Khu vực", "Tài chính", "Số tầng", "Điểm", "Trạng thái", "Nguồn", "Nội dung", "Bài gốc", "Liên hệ sau (phút)"])
    for l in rows:
        w.writerow([datetime.fromtimestamp(l["created_ts"]).strftime("%d/%m/%Y %H:%M"), l["author"], l["author_url"], l["phone"],
                    {"mua": "Mua", "thue": "Thuê"}.get(l["deal"], ""), ", ".join(l["districts"]), fmt_budget(l["bmin"], l["bmax"]),
                    l["floors"] or "", l["score"], l["stage"], l["group_name"], l["content"], l["url"],
                    (round(max(0, l["contacted_ts"] - l["created_ts"]) / 60.0, 1) if l.get("contacted_ts") else "")])
    data = "\ufeff" + buf.getvalue()  # BOM để Excel đọc đúng tiếng Việt
    return Response(data, mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=prophunter_khach.csv"})


@app.route("/api/backup", methods=["POST"])
def api_backup():
    return jsonify({"file": backup_db(force=True)})


@app.route("/api/ml/status")
def api_ml_status():
    with db() as c:
        dropped = kv_get(c, "ml_dropped", []) or []
    m = ML_MODEL or {}
    status = m.get("status") or {"active": False, "reason": "Chưa huấn luyện lần nào", "n_pos": 0, "n_neg": 0,
                                 "trained_n": 0, "bal_acc": None}
    return jsonify({"status": status, "top_pos": m.get("top_pos", []), "top_neg": m.get("top_neg", []),
                    "dropped": dropped, "min_each": ML_MIN_EACH})


@app.route("/api/ml/train", methods=["POST"])
def api_ml_train():
    with db() as c:
        st = ml_train(c)
    return jsonify(st)


@app.route("/api/ml/restore", methods=["POST"])
def api_ml_restore():
    rid = (request.get_json(silent=True) or {}).get("id")
    with db() as c:
        items = kv_get(c, "ml_dropped", []) or []
        it = next((i for i in items if i["id"] == rid), None)
        if not it:
            abort(404)
        kv_set(c, "ml_dropped", [i for i in items if i["id"] != rid])
        status, extra = process_item(c, get_config(c), dict(it["payload"]), force=True)
        if extra.get("id"):
            add_note(c, extra["id"], "Khôi phục từ danh sách bài bị bộ lọc tự học loại")
            touch(c, extra["id"])
    return jsonify({"status": status, **extra})


@app.route("/api/keywords")
def api_keywords():
    return jsonify({"keywords": get_config()["must_have_intent"] + EXTRA_INTENT})


@app.route("/api/health")
def api_health():
    return jsonify({"status": "ok", "version": "4.19"})


# ───────────────────────── Nền: sao lưu, nhắc lịch, báo cáo, nút Telegram ─────────────────────────
def backup_db(force=False):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    name = os.path.join(BACKUP_DIR, f"prophunter_{datetime.now().strftime('%Y-%m-%d')}.db")
    if os.path.exists(name) and not force:
        return name
    with DB_LOCK:
        src = sqlite3.connect(DB_PATH)
        dst = sqlite3.connect(name)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
    files = sorted(f for f in os.listdir(BACKUP_DIR) if f.startswith("prophunter_") and f.endswith(".db"))
    for old in files[:-14]:
        try:
            os.remove(os.path.join(BACKUP_DIR, old))
        except OSError:
            pass
    return name


def run_due_check(cfg):
    with db() as c:
        rows = c.execute("SELECT * FROM leads WHERE stage='Đã nhắn/gọi' AND followup_ts IS NOT NULL AND followup_ts<=? AND due_notified=0",
                         (now_ts(),)).fetchall()
        for r in rows:
            c.execute("UPDATE leads SET due_notified=1 WHERE id=?", (r["id"],))
            if tg_ready(cfg):
                e = html.escape
                tg_send(cfg, f"⏰ <b>Đến hạn chăm lại:</b> {e(r['author'])}" + (f" | <code>{r['phone']}</code>" if r["phone"] else "") +
                        f"\n{e(r['content'][:160])}")


def send_daily_report(cfg, now=None):
    if not tg_ready(cfg):
        return
    now = now or datetime.now()
    today = now.strftime("%Y-%m-%d")
    with db() as c:
        if kv_get(c, "last_report") == today:
            return
        kv_set(c, "last_report", today)
        st = c.execute("SELECT * FROM stats WHERE day=?", (today,)).fetchone()
        top = c.execute("SELECT * FROM leads WHERE stage='Mới bắt' ORDER BY score DESC, created_ts DESC LIMIT 5").fetchall()
        new_cnt = c.execute("SELECT COUNT(*) n FROM leads WHERE stage='Mới bắt'").fetchone()["n"]
    st = dict(st) if st else {"scanned": 0, "candidates": 0, "saved": 0, "merged": 0, "dup": 0}
    e = html.escape
    text = (
        f"📊 <b>Báo cáo kết thúc phiên ngày {now.strftime('%d/%m/%Y')}</b> (gửi lúc {now.strftime('%H:%M')})\n"
        f"Đã quét: {st['scanned']} | Qua sơ lọc: {st['candidates']} | Khách mới lưu: {st['saved']}\n"
        f"Còn <b>{new_cnt}</b> khách chưa liên hệ.\n"
    )
    if top:
        text += "\n<b>Nên gọi trước:</b>\n" + "\n".join(f"• {r['score']}/10 {e(r['author'])}" + (f" - {r['phone']}" if r["phone"] else "") for r in top)
    tg_send(cfg, text)
    log(f"[Báo cáo] Đã gửi báo cáo ngày {now.strftime('%d/%m/%Y')} lúc {now.strftime('%H:%M')} về Telegram.")


def run_daily_report(cfg):
    if not tg_ready(cfg):
        return
    now = datetime.now()
    if cfg.get("schedule_enabled"):
        start_min, _ = parse_hhmm(cfg.get("schedule_start"), "08:00")
        end_min, _ = parse_hhmm(cfg.get("schedule_end"), "22:00")
        cur_min = now.hour * 60 + now.minute
        if start_min < end_min and cur_min < end_min:
            return
        if start_min >= end_min:
            return
    else:
        if now.hour < int(cfg.get("report_hour", 21)):
            return
    send_daily_report(cfg, now=now)


def sync_schedule_state(cfg, force=False):
    if not cfg.get("schedule_enabled"):
        return
    active = is_schedule_active(cfg)
    with db() as c:
        last_state = kv_get(c, "schedule_last_state")
        if not force and last_state is not None and bool(last_state) == active:
            return
        kv_set(c, "schedule_last_state", active)
        kv_set(c, "paused", not active)
    if active:
        global LAST_SCAN_TS, HEARTBEAT_ALERTED
        LAST_SCAN_TS = time.time()
        HEARTBEAT_ALERTED = False
        log(f"[Lịch tự động] Trong khung giờ {cfg.get('schedule_start')}–{cfg.get('schedule_end')} -> BẬT quét.")
        if cfg.get("schedule_manage_browser"):
            with MANAGED_BROWSER_LOCK:
                has_alive = any(p.poll() is None for p in MANAGED_BROWSER_PROCS)
            if not has_alive:
                launch_thorium_slot("may1", include_dashboard=True, track_managed=True)
                if cfg.get("fb_groups_may1_edge2"):
                    launch_thorium_slot("may1_edge2", include_dashboard=False, track_managed=True)
    else:
        log(f"[Lịch tự động] Ngoài khung giờ {cfg.get('schedule_start')}–{cfg.get('schedule_end')} -> TẠM TẮT quét.")
        if cfg.get("schedule_manage_browser"):
            close_managed_browsers()
        if last_state is True:
            send_daily_report(cfg)


def worker():
    offset = None
    last_backup_day = ""
    last_ml = 0.0
    while True:
        try:
            cfg = get_config()
            sync_schedule_state(cfg)
            today = datetime.now().strftime("%Y-%m-%d")
            if today != last_backup_day:
                backup_db()
                last_backup_day = today
            run_due_check(cfg)
            run_sla_check(cfg)
            run_daily_report(cfg)
            global HEARTBEAT_ALERTED
            h_now = datetime.now().hour
            if not is_paused() and 8 <= h_now <= 22 and (time.time() - LAST_SCAN_TS > 7200) and not HEARTBEAT_ALERTED:
                HEARTBEAT_ALERTED = True
                tg_send(cfg, "⚠️ <b>Cảnh báo Extension:</b> Quá 2 tiếng chưa có dữ liệu quét mới. Kiểm tra lại tab Facebook/Threads hoặc tài khoản phụ.")
            if time.time() - last_ml > 300:
                last_ml = time.time()
                ml_maybe_retrain()
            if tg_ready(cfg):
                payload = {"timeout": 20, "allowed_updates": ["callback_query"]}
                if offset is not None:
                    payload["offset"] = offset
                res = tg_call(cfg["telegram_token"].strip(), "getUpdates", payload, timeout=30)
                for u in res.get("result", []):
                    offset = u["update_id"] + 1
                    handle_callback(cfg, u)
            else:
                time.sleep(15)
        except Exception as e:
            log(f"[Worker] {e}")
            time.sleep(15)


def create_app():
    init_db()
    return app


if __name__ == "__main__":
    init_db()
    ml_load()
    with db() as _c:
        if kv_get(_c, "config") is None:
            init_cfg = {}
            for _, key, fname, _ in LAUNCH_LINK_SLOTS:
                fpath = os.path.join(BASE_DIR, fname)
                if os.path.exists(fpath):
                    try:
                        with open(fpath, "r", encoding="utf-8") as _f:
                            lines = [ln.strip() for ln in _f if ln.strip()]
                        if lines:
                            init_cfg[key] = normalize_launch_urls(lines, auto_chrono=True)
                    except OSError:
                        pass
            kv_set(_c, "config", init_cfg)
        _startup_cfg = get_config(_c)
        sync_launch_files(_startup_cfg)
    sync_schedule_state(_startup_cfg, force=True)
    threading.Thread(target=worker, daemon=True).start()
    try:
        from waitress import serve
        log(f"PropHunter v1.01 (Waitress / Thorium) đang chạy tại http://{HOST}:{PORT}")
        serve(app, host=HOST, port=PORT, threads=8)
    except ImportError:
        log(f"PropHunter v1.01 (Thorium) đang chạy tại http://{HOST}:{PORT}")
        app.run(host=HOST, port=PORT, threaded=True)
