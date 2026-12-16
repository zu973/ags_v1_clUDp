# -*- coding: utf-8 -*-
"""
AGS CRAFTLAND UDP - Unified High-Concurrency Engine & Web Dashboard
Organization : AGS COMMUNITY
Developer    : @ags_atif
"""

import sys
import os
import asyncio

# NOTE: uvloop breaks asyncio loop.sock_sendto/sock_recvfrom on Railway containers
# (raises NotImplementedError). Force standard asyncio selector loop instead.
if sys.platform != "win32":
    try:
        # Do NOT install uvloop — keep default SelectorEventLoop
        pass
    except Exception:
        pass
else:
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import collections
import hashlib
import hmac
import itertools
import json
import math
import random
import secrets
import socket
import struct
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx
from aiohttp import web
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from google_play_scraper import app as play_scraper
import thunderFF_pb2
from protobuf_decoder.protobuf_decoder import Parser

# ==================== BRANDING & CORE CONFIGURATION ====================
APP_TITLE = "AGS CRAFTLAND UDP"
ORG_NAME = "AGS COMMUNITY"
DEV_CREDIT = "Dev: @ags_atif"

WEB_HOST = "0.0.0.0"
WEB_PORT = int(os.environ.get("PORT", 8080))

DATA_DIR = os.environ.get("RAILWAY_VOLUME_MOUNT_PATH") or os.environ.get("AGS_DATA_DIR") or "."
if DATA_DIR and DATA_DIR != ".":
    os.makedirs(DATA_DIR, exist_ok=True)

def _data_path(filename: str) -> str:
    return os.path.join(DATA_DIR, filename) if DATA_DIR else filename

SETTINGS_FILE = _data_path("settings.json")
ACCOUNTS_FILE = _data_path("accounts.json")
USERS_FILE = _data_path("users.json")
TOKEN_CACHE_FILE = _data_path("token_cache.json")
DEVICES_FILE = _data_path("devices.json")
TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

TOKEN_CACHE_TTL = 1200
MASTER_PASSWORD = os.environ.get("AGS_ADMIN_PASSWORD", "ags0960@1234")
SESSION_COOKIE_NAME = "ags_session"
SESSION_TTL_SECONDS = 7 * 86400
LOGIN_RATE_LIMIT_MAX = 5
LOGIN_RATE_LIMIT_WINDOW = 60.0

# Turbo login concurrency + Login-First Priority Gate
LOGIN_SEMAPHORE = asyncio.Semaphore(30)
LOGIN_STAGGER_DELAY = 0.04
MAX_MAP_SLOTS = 10
_PENDING_LOGINS = 0
_ALL_LOGINS_READY = asyncio.Event()
_ALL_LOGINS_READY.set()
_VERSION_CACHE: Optional[Tuple[str, str, str, float]] = None
_VERSION_CACHE_TTL = 600.0

CRAFTLAND_MODE_ENABLED = True
DEFAULT_CRAFTLAND_MAPS = [
    "#FREEFIRECFDBE9C7F2CA668E3905097863B288C2K000",
    "#FREEFIREDC1FF14C6D599ED0E92C0056DB11123AK000",
    "#FREEFIRE7CDC27E5DBE52C15FF4B6E5267C08BF2K000",
    "#FREEFIREA95D7E0E86400D2C6F6B436B337B0014K000",
    "#FREEFIRE85DC17D66BB1CCE489B323DC025F5884K000",
    "#FREEFIRE5AD6F74AE9B46B843A7D99E6CCC74D61K000",
]
CRAFTLAND_MAPS: List[str] = list(DEFAULT_CRAFTLAND_MAPS)

CRAFTLAND_AUTH_OPCODE = "83"
CRAFTLAND_CLIENT_VERSION = "1.132.9"
CRAFTLAND_DEVICE_ID = "2019121229"
CRAFTLAND_HEARTBEAT_SEC = 0.5
CRAFTLAND_START_RETRY = 45.0
CRAFTLAND_MAX_MATCH_DURATION = 700
CRAFTLAND_MATCH_IDLE_TIMEOUT = 25.0

START_MATCH_INTERVAL = 1.5
NEW_MATCH_DELAY = 1.5
MAX_PARALLEL_PER_ACCOUNT = 3
MAX_MATCH_DURATION = 700
MATCH_IDLE_TIMEOUT = 8.0
PRIORITY_REGIONS = ["BD", "IND", "SG", "TH", "PH", "VN", "MY", "ID", "HK", "TW"]
MAX_CONSECUTIVE_PARSE_FAILURES = 5
NON_MATCH_RECONNECT_DELAY = 1.0

# ==================== MOVEMENT & GLORY CONFIG ====================
AUTO_MOVE_ENABLED = True
AUTO_MOVE_START_DELAY = 2.0
AUTO_MOVE_SPAWN_TIMEOUT = 3.5
AUTO_MOVE_LAND_TIMEOUT = 2.0
AUTO_MOVE_TICK_INTERVAL = 0.1
AUTO_MOVE_RUN_SPEED = 546
AUTO_MOVE_RADIUS = 6000
AUTO_MOVE_TURN_PER_TICK = 25.0
AUTO_MOVE_RESYNC_DISTANCE = 2500
AUTO_MOVE_PIGGYBACK_ACK = True
AUTO_MOVE_MSG_KEYS = list(range(0x64, 0x6E))
AUTO_MOVE_DEFAULT_RTT = 120

GLORY_BOOST_ENABLED = True
GLORY_TICK_INTERVAL = 0.05
GLORY_ACTION_EVERY = 0.5
GLORY_PING_EVERY = 0.5
GLORY_MSG_KEYS = list(range(0x64, 0x6E))

TARGET_ARRIVAL_RADIUS = 280.0
TARGET_TIMEOUT = 22.0
ENEMY_TTL = 7.0
STUCK_THRESHOLD = 6.0
STUCK_LOG_COOLDOWN = 3.0

ANTI_AFK_DECISION_SEC = 2.5
ANTI_AFK_IDLE_CHANCE = 0.08
ANTI_AFK_JUMP_EVERY = 20.0

ENABLE_SPEED_MOVEMENT = True
MOVEMENT_SPEED_MIN = 1.0
MOVEMENT_SPEED_MAX = 1.4
MOVEMENT_PATTERN = "circle"
MOVEMENT_TICK_MS = 240
MOVEMENT_RADIUS = 180
MOVEMENT_UPDATE_SPEED_EVERY = 4.0

MOVEMENT_STATE_IDLE_CHANCE = 0.10
MOVEMENT_STATE_WALK_CHANCE = 0.28
MOVEMENT_STATE_RUN_CHANCE = 0.32
MOVEMENT_STATE_SPRINT_CHANCE = 0.10
MOVEMENT_STATE_JUMP_CHANCE = 0.08
MOVEMENT_STATE_CROUCH_CHANCE = 0.06
MOVEMENT_STATE_PRONE_CHANCE = 0.06

PLAYER_STATE_MAP = {"idle": 0, "walk": 1, "run": 1, "sprint": 1, "jump": 2, "crouch": 3, "prone": 4}
MOVE_STATE_MAP = {"idle": 0, "walk": 1, "run": 2, "sprint": 3, "jump": 4, "crouch": 1, "prone": 1}
STATE_SPEED = {"idle": 0, "walk": 45, "run": 70, "sprint": 95, "jump": 55, "crouch": 25, "prone": 15}


# ==================== MESSAGE IDS (EMBEDDED) ====================
MESSAGE_ID_TO_NAME = {
    0: "INVALID_MESSAGE_ID",
    1: "UDP_HELLO",
    2: "UDP_ACK",
    3: "UDP_PING",
    4: "UDP_BYEBYE",
    5: "UDP_LONGTIMENOSEE",
    6: "MUDP_CONNECT_ACK",
    99: "RUDP_SPLITTED_DATAGRAM",
    100: "RUDP_JOIN_MATCH",
    101: "RUDP_PLAYER_JOIN",
    102: "RUDP_PLAYER_QUIT",
    103: "RUDP_MATCH_END",
    104: "RUDP_START_FIRE",
    105: "RUDP_STOP_FIRE",
    106: "RUDP_TAKE_DAMAGE",
    107: "RUDP_DEAD",
    110: "RUDP_BATTLE_START",
    130: "RUDP_JOIN_MATCH_FINISHED",
    448: "RUDP_AUTH_448",
    2001: "UDP_PLAYER_STATE_SYNC",
    2002: "UDP_ACTION_BEACON",
    2003: "UDP_POSITION_HEARTBEAT",
    3043: "RUDP_CRAFTLAND_JOIN",
    3045: "RUDP_CRAFTLAND_JOIN_ACK",
}
MSG_PLAYER_STATE_SYNC = 2001


# ==================== ANSI TERMINAL UI & BOT STATE ====================
class Colors:
    CYAN = "\033[96m"
    MAGENTA = "\033[95m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    BRIGHT_WHITE = "\033[97m"
    GREEN = "\033[92m"
    FAIL = "\033[91m"
    WARNING = "\033[93m"
    DIM = "\033[90m"
    BOLD = "\033[1m"
    ENDC = "\033[0m"


_COLOR_CYCLE = itertools.cycle([
    Colors.CYAN,
    Colors.MAGENTA,
    Colors.YELLOW,
    Colors.BLUE,
    Colors.BRIGHT_WHITE,
])


class BotState:
    def __init__(self):
        self.accounts: Dict[str, Dict[str, Any]] = {}
        self.logs: List[Dict[str, Any]] = []
        self.max_logs = 500
        self.total_matches = 0
        self.total_gained_exp = 0
        self.total_likes = 0
        self.start_time = time.time()
        self.account_workers: Dict[str, asyncio.Task] = {}
        self.refresh_callbacks: Dict[str, Any] = {}
        self.account_credentials: Dict[str, Dict[str, Any]] = {}
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.login_failures: Dict[str, List[float]] = {}

    def log(self, message: str, level: str = "info", uid: Optional[str] = None, tag: str = ""):
        ts_str = time.strftime("%H:%M:%S")
        entry = {
            "time": ts_str,
            "ts": time.time(),
            "level": level,
            "message": message,
            "msg": message,
            "uid": uid,
            "tag": tag,
        }
        self.logs.append(entry)
        if len(self.logs) > self.max_logs:
            self.logs = self.logs[-self.max_logs:]

    def register_account(self, uid, nickname, region, level=1, exp=0, likes=0):
        uid_str = str(uid)
        if uid_str not in self.accounts:
            self.accounts[uid_str] = {
                "uid": uid_str,
                "nickname": nickname or f"Player_{uid_str[:6]}",
                "region": region or "BD",
                "level": level or 1,
                "initial_exp": exp,
                "current_exp": exp,
                "gained_exp": 0,
                "likes": likes or 0,
                "status": "ONLINE",
                "matches_played": 0,
                "active_matches": 0,
                "current_map_index": 1,
                "current_map_code": "",
                "map_history": {},
                "last_error": "",
                "last_match_time": None,
                "last_updated": time.strftime("%H:%M:%S"),
            }
        else:
            acc = self.accounts[uid_str]
            if nickname:
                acc["nickname"] = nickname
            if region:
                acc["region"] = region
            if level:
                acc["level"] = level
            acc["current_exp"] = exp
            acc["gained_exp"] = max(0, exp - acc["initial_exp"])
            acc["likes"] = likes
            acc["status"] = "ONLINE"
            acc["last_error"] = ""
            acc["last_updated"] = time.strftime("%H:%M:%S")
        self.recalc_totals()

    def ensure_account_stub(self, uid: str, status: str = "CONNECTING"):
        uid_str = str(uid)
        if uid_str not in self.accounts:
            self.accounts[uid_str] = {
                "uid": uid_str,
                "nickname": f"Player_{uid_str[:6]}",
                "region": "BD",
                "level": 1,
                "initial_exp": 0,
                "current_exp": 0,
                "gained_exp": 0,
                "likes": 0,
                "status": status,
                "matches_played": 0,
                "active_matches": 0,
                "current_map_index": 1,
                "current_map_code": "",
                "map_history": {},
                "last_error": "",
                "last_match_time": None,
                "last_updated": time.strftime("%H:%M:%S"),
            }
        else:
            self.accounts[uid_str]["status"] = status
            self.accounts[uid_str]["last_updated"] = time.strftime("%H:%M:%S")

    def update_exp(self, uid, current_exp, level=None):
        uid_str = str(uid)
        if uid_str in self.accounts:
            acc = self.accounts[uid_str]
            old = acc["current_exp"]
            acc["current_exp"] = current_exp
            if level is not None and level > 0:
                acc["level"] = level
            acc["gained_exp"] = max(0, current_exp - acc["initial_exp"])
            acc["last_updated"] = time.strftime("%H:%M:%S")
            diff = current_exp - old
            if diff > 0:
                print_success(f"[EXP] {acc['nickname']} ({uid_str}) gained +{diff} EXP (Total: +{acc['gained_exp']})", uid=uid_str)
            self.recalc_totals()

    def update_status(self, uid, status, active_matches=None, error_msg: str = ""):
        uid_str = str(uid)
        if uid_str not in self.accounts:
            self.ensure_account_stub(uid_str, status)
        acc = self.accounts[uid_str]
        acc["status"] = status
        if active_matches is not None:
            acc["active_matches"] = active_matches
        if error_msg:
            acc["last_error"] = error_msg
        elif status in ("ONLINE", "SEARCHING", "IN_MATCH"):
            acc["last_error"] = ""
        acc["last_updated"] = time.strftime("%H:%M:%S")

    def update_map_progress(self, uid: str, map_index: int, map_code: str):
        uid_str = str(uid)
        if uid_str in self.accounts:
            self.accounts[uid_str]["current_map_index"] = map_index
            self.accounts[uid_str]["current_map_code"] = map_code
            self.accounts[uid_str]["last_updated"] = time.strftime("%H:%M:%S")

    def increment_match(self, uid, map_slot: int = 1, map_code: str = ""):
        uid_str = str(uid)
        self.total_matches += 1
        # Persist immediately so Railway container restart/crash e count হারাবে না
        try:
            _atomic_write_json(_data_path("stats.json"), {
                "total_matches": self.total_matches,
                "total_gained_exp": self.total_gained_exp,
                "total_likes": self.total_likes,
                "updated_at": time.strftime("%H:%M:%S"),
            })
        except Exception:
            pass
        try:
            cb = self.refresh_callbacks.get("stats")
            if cb:
                asyncio.create_task(cb())
        except Exception:
            pass
        if uid_str in self.accounts:
            acc = self.accounts[uid_str]
            acc["matches_played"] += 1
            slot_key = str(map_slot)
            hist = acc.setdefault("map_history", {})
            hist[slot_key] = hist.get(slot_key, 0) + 1
            acc["last_match_time"] = time.strftime("%H:%M:%S")
            acc["last_updated"] = time.strftime("%H:%M:%S")
            print_success(
                f"[MATCH] {acc['nickname']} ({uid_str}) finished Match #{acc['matches_played']} on Map {slot_key} ({map_code[:18]}...)",
                uid=uid_str,
            )

    def recalc_totals(self):
        self.total_gained_exp = sum(a.get("gained_exp", 0) for a in self.accounts.values())

    # ---------- sessions ----------
    def create_session(self, user: Dict[str, Any]) -> str:
        tok = secrets.token_urlsafe(32)
        self.sessions[tok] = {"user": user, "expires": time.time() + SESSION_TTL_SECONDS}
        return tok

    def get_session(self, tok: str) -> Optional[Dict[str, Any]]:
        if not tok:
            return None
        s = self.sessions.get(tok)
        if not s:
            return None
        if s["expires"] < time.time():
            self.sessions.pop(tok, None)
            return None
        return s

    def drop_session(self, tok: str):
        self.sessions.pop(tok, None)

    def is_rate_limited(self, ip: str) -> bool:
        now = time.time()
        attempts = [t for t in self.login_failures.get(ip, []) if now - t < LOGIN_RATE_LIMIT_WINDOW]
        self.login_failures[ip] = attempts
        return len(attempts) >= LOGIN_RATE_LIMIT_MAX

    def record_login_failure(self, ip: str):
        now = time.time()
        attempts = [t for t in self.login_failures.get(ip, []) if now - t < LOGIN_RATE_LIMIT_WINDOW]
        attempts.append(now)
        self.login_failures[ip] = attempts

    def clear_login_failures(self, ip: str):
        self.login_failures.pop(ip, None)


bot_state = BotState()
try:
    _stats = _safe_read_json(_data_path("stats.json"), {}) or {}
    bot_state.total_matches = int(_stats.get("total_matches", 0) or 0)
    bot_state.total_likes = int(_stats.get("total_likes", 0) or 0)
except Exception:
    pass


def _safe_stdout(text: str):
    try:
        print(text, flush=True)
    except Exception:
        try:
            print(text.encode("ascii", errors="replace").decode("ascii"), flush=True)
        except Exception:
            pass


def print_colored(text: str, color: str = Colors.BRIGHT_WHITE):
    _safe_stdout(f"{color}{text}{Colors.ENDC}")


def print_info(text: str, uid: Optional[str] = None):
    ts = time.strftime("%H:%M:%S")
    c = next(_COLOR_CYCLE)
    _safe_stdout(f"{Colors.DIM}{ts}{Colors.ENDC}  {c}╭─◈  INFO  ▸ {text}{Colors.ENDC}")
    bot_state.log(text, "info", uid=uid)


def print_success(text: str, uid: Optional[str] = None):
    ts = time.strftime("%H:%M:%S")
    _safe_stdout(f"{Colors.DIM}{ts}{Colors.ENDC}  {Colors.GREEN}╰─◈  OK    ▸ {text}{Colors.ENDC}")
    bot_state.log(text, "success", uid=uid)


def print_warning(text: str, uid: Optional[str] = None):
    ts = time.strftime("%H:%M:%S")
    _safe_stdout(f"{Colors.DIM}{ts}{Colors.ENDC}  {Colors.WARNING}╰─⚠  WARN  ▸ {text}{Colors.ENDC}")
    bot_state.log(text, "warning", uid=uid)


def print_error(text: str, uid: Optional[str] = None):
    ts = time.strftime("%H:%M:%S")
    _safe_stdout(f"{Colors.DIM}{ts}{Colors.ENDC}  {Colors.FAIL}╰─✖  ERR   ▸ {text}{Colors.ENDC}")
    bot_state.log(text, "error", uid=uid)


def print_match_found(uid: str, server_ip_port: str, match_code: str, section_idx: int, map_code: str):
    ts = time.strftime("%H:%M:%S")
    banner = (
        f"╔══════════════════════════════════════════════════════════════╗\n"
        f"║  CRAFTLAND MATCH FOUND! [SECTION {section_idx}] UID: {uid:<16} ║\n"
        f"║  Server: {server_ip_port:<22} | Mask: {match_code:<8}      ║\n"
        f"║  Map: {map_code[:52]:<52} ║\n"
        f"╚══════════════════════════════════════════════════════════════╝"
    )
    _safe_stdout(f"{Colors.GREEN}{Colors.BOLD}{banner}{Colors.ENDC}")
    bot_state.log(
        f"CRAFTLAND MATCH FOUND! [SECTION {section_idx}] UID: {uid} | Server: {server_ip_port} | Mask: {match_code} | Map: {map_code}",
        "match",
        uid=uid,
    )
    _safe_stdout(f"{Colors.DIM}{ts}{Colors.ENDC}  {Colors.GREEN}╰─◈  MATCH ▸ {uid} -> {server_ip_port} ({match_code}){Colors.ENDC}")


def print_status_box(nickname: str, status: str, uid: str = ""):
    ts = time.strftime("%H:%M:%S")
    c = next(_COLOR_CYCLE)
    label = f"{nickname} ({uid})" if uid else nickname
    line = f" ✅ [{label[:24]}] Online   [{status}]"
    width = max(41, len(line) + 3)
    top = f"╭─[ AGS CRAFTLAND • {ts} ]" + "─" * max(2, width - 25) + "╮"
    mid = f"│{line:<{width - 1}}│"
    bot = "╰" + "─" * (width - 1) + "╯"
    _safe_stdout(f"{c}{top}\n{mid}\n{bot}{Colors.ENDC}")


# ==================== ATOMIC FILE HELPERS ====================
def _atomic_write_json(path: str, data: Any, indent: int = 2):
    tmp = f"{path}.tmp.{os.getpid()}"
    try:
        with open(tmp, "w", encoding="utf-8", errors="replace") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception as e:
        print_error(f"[IO] Failed atomic write to {path}: {e}")
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except Exception:
            pass


def _safe_read_json(path: str, default: Any = None) -> Any:
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return json.load(f)
    except Exception as e:
        print_error(f"[IO] Failed to read {path}: {e}")
        return default


# ==================== MULTI-MAP ROTATION SETTINGS ====================
def normalize_map_code(code: str) -> str:
    c = str(code or "").strip()
    if not c:
        return ""
    c = c.split("/")[0].strip()
    if not c:
        return ""
    if not c.upper().startswith("#FREEFIRE"):
        c = "#FREEFIRE" + c.lstrip("#")
    return c


def load_settings():
    global CRAFTLAND_MAPS
    data = _safe_read_json(SETTINGS_FILE, None)
    if isinstance(data, dict):
        raw_maps = data.get("maps")
        if isinstance(raw_maps, list):
            cleaned = [normalize_map_code(m) for m in raw_maps if normalize_map_code(m)]
            if cleaned:
                CRAFTLAND_MAPS = cleaned[:MAX_MAP_SLOTS]
                print_info(f"[SETTINGS] Loaded {len(CRAFTLAND_MAPS)} map(s) into rotation queue")
                return
        single = normalize_map_code(data.get("craftland_map_code", ""))
        if single:
            CRAFTLAND_MAPS = [single]
            save_settings()
            print_info(f"[SETTINGS] Migrated legacy map code: {single[:40]}...")
            return
    CRAFTLAND_MAPS = list(DEFAULT_CRAFTLAND_MAPS)
    save_settings()
    print_info(f"[SETTINGS] Initialized {len(CRAFTLAND_MAPS)} default maps")


def save_settings():
    _atomic_write_json(SETTINGS_FILE, {"maps": CRAFTLAND_MAPS[:MAX_MAP_SLOTS]})


def get_maps() -> List[str]:
    return list(CRAFTLAND_MAPS[:MAX_MAP_SLOTS])


def set_maps(new_maps: List[str]) -> List[str]:
    global CRAFTLAND_MAPS
    cleaned: List[str] = []
    for item in new_maps[:MAX_MAP_SLOTS]:
        norm = normalize_map_code(item)
        if norm:
            cleaned.append(norm)
    if not cleaned:
        raise ValueError("At least 1 valid Craftland map code is required")
    CRAFTLAND_MAPS = cleaned
    save_settings()
    print_success(f"[SETTINGS] Rotation queue updated ({len(CRAFTLAND_MAPS)} maps active)")
    return list(CRAFTLAND_MAPS)


def set_map_code(new_code: str) -> str:
    norm = normalize_map_code(new_code)
    if not norm:
        raise ValueError("Map code cannot be empty")
    current = get_maps()
    if current:
        current[0] = norm
    else:
        current = [norm]
    set_maps(current)
    return norm


# ==================== USER MANAGEMENT (WEB AUTH) ====================
def _load_users() -> List[Dict[str, Any]]:
    data = _safe_read_json(USERS_FILE, [])
    return data if isinstance(data, list) else []


def _save_users(users: List[Dict[str, Any]]):
    _atomic_write_json(USERS_FILE, users)


def verify_login_credentials(username: str, password: str) -> Optional[Dict[str, Any]]:
    uname = (username or "").strip().lower()
    pwd = str(password or "")
    if not pwd:
        return None

    # Allow direct master password or admin + master password
    if (not uname or uname == "admin") and hmac.compare_digest(pwd, MASTER_PASSWORD):
        return {"username": "admin", "name": "AGS ADMIN", "role": "admin"}

    for u in _load_users():
        u_name = str(u.get("username", "")).strip().lower()
        u_email = str(u.get("email", "")).strip().lower()
        u_pass = str(u.get("password", ""))
        if (uname == u_name or (u_email and uname == u_email)) and hmac.compare_digest(pwd, u_pass):
            return {"username": u_name or "admin", "name": u.get("name", "AGS ADMIN"), "role": "admin"}
    return None


def change_user_password(username: str, old_password: str, new_password: str) -> Tuple[bool, str]:
    users = _load_users()
    key = (username or "").strip().lower()
    for u in users:
        u_name = str(u.get("username", "")).strip().lower()
        u_email = str(u.get("email", "")).strip().lower()
        u_pass = str(u.get("password", ""))
        if (u_name == key or u_email == key) and hmac.compare_digest(str(old_password or ""), u_pass):
            if len(new_password) < 4:
                return False, "New password must be at least 4 characters"
            u["password"] = new_password
            _save_users(users)
            print_success(f"[AUTH] Password updated for {key}")
            return True, "Password updated"
    return False, "Invalid current password"


# ==================== DEVICE PROFILES ====================
def get_device_for_account(account_identifier: str) -> dict:
    devices = _safe_read_json(DEVICES_FILE, {})
    if not isinstance(devices, dict):
        devices = {}
    acc_key = str(account_identifier)
    if acc_key in devices:
        return devices[acc_key]

    device_list = [
        ("Samsung", "SM-G998B", "Adreno (TM) 660", "Android OS 12 / API-31"),
        ("Xiaomi", "2201122G", "Adreno (TM) 730", "Android OS 13 / API-33"),
        ("Realme", "RMX3700", "Mali-G710", "Android OS 14 / API-34"),
        ("OnePlus", "CPH2451", "Adreno (TM) 740", "Android OS 13 / API-33"),
        ("OPPO", "CPH2611", "Adreno (TM) 720", "Android OS 14 / API-34"),
        ("Vivo", "V2203", "Mali-G710", "Android OS 12 / API-31"),
        ("Poco", "M2102J20SG", "Adreno (TM) 660", "Android OS 13 / API-33"),
    ]
    brand, model, gpu, os_ver = random.choice(device_list)
    new_device = {
        "unique_device_id": f"Google|{str(uuid.uuid4())}",
        "brand": brand,
        "model": model,
        "gpu_renderer": gpu,
        "system_software": os_ver,
        "screen_width": random.choice([1080, 1440, 720, 1280]),
        "screen_height": random.choice([2400, 3200, 1600, 2400]),
        "screen_dpi": str(random.randint(300, 420)),
        "memory": random.randint(2800, 6500),
        "processor_details": f"ARM64 FP ASIMD AES VMH | {random.randint(2200, 3200)} | {random.randint(6, 12)}",
        "client_ip": f"{random.randint(103, 223)}.{random.randint(10, 250)}.{random.randint(10, 250)}.{random.randint(10, 250)}",
    }
    devices[acc_key] = new_device
    _atomic_write_json(DEVICES_FILE, devices, indent=4)
    return new_device


# ==================== CLOUDFLARE DNS RESOLVER & SOCKET OPTIMIZERS ====================
CLOUDFLARE_PRIMARY_DNS = "1.1.1.1"
CLOUDFLARE_SECONDARY_DNS = "1.0.0.1"
_DNS_CACHE: Dict[str, Tuple[str, float]] = {}
_DNS_CACHE_TTL = 300.0


async def resolve_host_cloudflare(hostname: str) -> str:
    if not hostname:
        return hostname
    parts = hostname.split(".")
    if len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
        return hostname

    now = time.time()
    if hostname in _DNS_CACHE:
        ip, exp = _DNS_CACHE[hostname]
        if now < exp:
            return ip

    def _query_cloudflare(server_ip: str) -> Optional[str]:
        s = None
        try:
            tx_id = random.randint(1000, 65535)
            header = struct.pack(">HHHHHH", tx_id, 0x0100, 1, 0, 0, 0)
            qname = b"".join(bytes([len(part)]) + part.encode("ascii") for part in hostname.split(".")) + b"\x00"
            query_pkt = header + qname + struct.pack(">HH", 1, 1)

            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(1.2)
            s.sendto(query_pkt, (server_ip, 53))
            resp, _ = s.recvfrom(1024)

            if len(resp) >= 12:
                ancount = struct.unpack(">H", resp[6:8])[0]
                if ancount > 0:
                    offset = 12 + len(qname) + 4
                    for _ in range(ancount):
                        if offset >= len(resp):
                            break
                        if (resp[offset] & 0xC0) == 0xC0:
                            offset += 2
                        else:
                            while offset < len(resp) and resp[offset] != 0:
                                offset += 1 + resp[offset]
                            offset += 1
                        if offset + 10 > len(resp):
                            break
                        rtype, _, _, rdlen = struct.unpack(">HHIH", resp[offset:offset + 10])
                        offset += 10
                        if rtype == 1 and rdlen == 4 and offset + 4 <= len(resp):
                            return socket.inet_ntoa(resp[offset:offset + 4])
                        offset += rdlen
        except Exception:
            pass
        finally:
            if s:
                try:
                    s.close()
                except Exception:
                    pass
        return None

    loop = asyncio.get_running_loop()
    ip = await loop.run_in_executor(None, _query_cloudflare, CLOUDFLARE_PRIMARY_DNS)
    if not ip:
        ip = await loop.run_in_executor(None, _query_cloudflare, CLOUDFLARE_SECONDARY_DNS)
    if not ip:
        try:
            ip_info = await loop.getaddrinfo(hostname, None, family=socket.AF_INET)
            if ip_info:
                ip = ip_info[0][4][0]
        except Exception:
            ip = hostname

    if ip:
        _DNS_CACHE[hostname] = (ip, now + _DNS_CACHE_TTL)
    return ip or hostname


def optimize_tcp_socket(sock: socket.socket):
    try:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
    except Exception:
        pass


def optimize_udp_socket(sock: socket.socket):
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 131072)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 131072)
        if hasattr(socket, "SIO_UDP_CONNRESET") and os.name == "nt":
            try:
                sock.ioctl(socket.SIO_UDP_CONNRESET, False)
            except Exception:
                pass
    except Exception:
        pass


# ==================== NETWORK & CRYPTO ====================
client = httpx.AsyncClient(
    verify=False,
    timeout=25.0,
    limits=httpx.Limits(max_connections=200, max_keepalive_connections=50),
)

headers = {
    "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
    "Accept-Encoding": "identity",
    "Content-Type": "application/x-www-form-urlencoded",
    "Authorization": "Bearer",
    "X-Unity-Version": "2018.4.12f1",
    "X-GA-SV": "1789535859",
    "X-GA": "v1 1",
    "ReleaseVersion": "OB55",
}

AES_KEY = b"Yg&tc%DEuh6%Zc^8"
AES_IV = b"6oyZDr22E3ychjM%"

CRC7_TABLE = bytes([
    0, 9, 18, 27, 36, 45, 54, 63, 72, 65, 90, 83, 108, 101, 126, 119,
    25, 16, 11, 2, 61, 52, 47, 38, 81, 88, 67, 74, 117, 124, 103, 110,
    50, 59, 32, 41, 22, 31, 4, 13, 122, 115, 104, 97, 94, 87, 76, 69,
    43, 34, 57, 48, 15, 6, 29, 20, 99, 106, 113, 120, 71, 78, 85, 92,
    100, 109, 118, 127, 64, 73, 82, 91, 44, 37, 62, 55, 8, 1, 26, 19,
    125, 116, 111, 102, 89, 80, 75, 66, 53, 60, 39, 46, 17, 24, 3, 10,
    86, 95, 68, 77, 114, 123, 96, 105, 30, 23, 12, 5, 58, 51, 40, 33,
    79, 70, 93, 84, 107, 98, 121, 112, 7, 14, 21, 28, 35, 42, 49, 56,
    65, 72, 83, 90, 101, 108, 119, 126, 9, 0, 27, 18, 45, 36, 63, 54,
    88, 81, 74, 67, 124, 117, 110, 103, 16, 25, 2, 11, 52, 61, 38, 47,
    115, 122, 97, 104, 87, 94, 69, 76, 59, 50, 41, 32, 31, 22, 13, 4,
    106, 99, 120, 113, 78, 71, 92, 85, 34, 43, 48, 57, 6, 15, 20, 29,
    37, 44, 55, 62, 1, 8, 19, 26, 109, 100, 127, 118, 73, 64, 91, 82,
    60, 53, 46, 39, 24, 17, 10, 3, 116, 125, 102, 111, 80, 89, 66, 75,
    23, 30, 5, 12, 51, 58, 33, 40, 95, 86, 77, 68, 123, 114, 105, 96,
    14, 7, 28, 21, 42, 35, 56, 49, 70, 79, 84, 93, 98, 107, 112, 121,
])

_DELTA = 0x9E3779B9
_ROUNDS = 16
_FIELD_SIZES = {0: 1, 1: 2, 2: 2, 3: 1, 4: 2}
_FIELD_NAMES = {0: "sendOption", 1: "cmd", 2: "orderId", 3: "flags", 4: "length"}


def get_proto_field(d, key, default=None):
    if not d or not isinstance(d, dict):
        return default
    if key in d:
        val = d[key].get("data")
        return val if val is not None else default
    if str(key) in d:
        val = d[str(key)].get("data")
        return val if val is not None else default
    return default


# ==================== MATCH COUNTER ====================
_active_udp_sessions: Dict[str, int] = {}
_match_counters: Dict[str, int] = {}
_match_counter_lock = asyncio.Lock()
_COUNTED_MATCH_KEYS: set = set()
_GLOBAL_STOP_EVENT = asyncio.Event()  # OFF LINE ALL / REMOVE ALL / STOP control


async def _inc_match(uid: str) -> int:
    uid_key = str(uid)
    async with _match_counter_lock:
        _active_udp_sessions[uid_key] = _active_udp_sessions.get(uid_key, 0) + 1
        _match_counters[uid_key] = _match_counters.get(uid_key, 0) + 1
        return _match_counters[uid_key]


async def _dec_match(uid: str) -> int:
    uid_key = str(uid)
    async with _match_counter_lock:
        if _active_udp_sessions.get(uid_key, 0) > 0:
            _active_udp_sessions[uid_key] -= 1
        return _active_udp_sessions.get(uid_key, 0)


async def _get_match_count(uid: str) -> int:
    async with _match_counter_lock:
        return _active_udp_sessions.get(str(uid), 0)


async def _get_total_match_count() -> int:
    async with _match_counter_lock:
        return sum(_active_udp_sessions.values())


# ==================== TOKEN CACHE ====================
_token_cache_memo: Dict[str, Any] = {}
_token_cache_memo_time: float = 0.0
_TOKEN_CACHE_MEMO_TTL = 5.0


def _json_serializer(obj):
    if isinstance(obj, (bytes, bytearray)):
        return {"__bytes__": obj.hex()}
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def _json_deserializer(obj):
    if isinstance(obj, dict) and "__bytes__" in obj:
        return bytes.fromhex(obj["__bytes__"])
    return obj


def _load_token_cache() -> Dict[str, Any]:
    global _token_cache_memo, _token_cache_memo_time
    now = time.time()
    if _token_cache_memo and (now - _token_cache_memo_time) < _TOKEN_CACHE_MEMO_TTL:
        return _token_cache_memo
    if not os.path.exists(TOKEN_CACHE_FILE):
        return {}
    try:
        with open(TOKEN_CACHE_FILE, "r", encoding="utf-8", errors="replace") as f:
            data = json.load(f, object_hook=_json_deserializer)
        if isinstance(data, dict):
            _token_cache_memo = data
            _token_cache_memo_time = now
            return data
    except Exception as e:
        print_warning(f"[CACHE] Load failed: {e}")
    return {}


def _save_token_cache(cache: Dict[str, Any]):
    global _token_cache_memo, _token_cache_memo_time
    tmp = TOKEN_CACHE_FILE + f".tmp.{os.getpid()}"
    try:
        with open(tmp, "w", encoding="utf-8", errors="replace") as f:
            json.dump(cache, f, indent=2, default=_json_serializer)
        os.replace(tmp, TOKEN_CACHE_FILE)
        _token_cache_memo = cache
        _token_cache_memo_time = time.time()
    except Exception as e:
        print_error(f"[CACHE] Save failed: {e}")


def cache_get(uid: str) -> Optional[Dict[str, Any]]:
    cache = _load_token_cache()
    entry = cache.get(str(uid))
    if not entry:
        return None
    cached_at = entry.get("cached_at", 0)
    if time.time() - cached_at > TOKEN_CACHE_TTL:
        print_warning(f"[CACHE] Expired for UID {uid} (age={int(time.time() - cached_at)}s)")
        return None
    data = entry.get("data")
    if not data or not isinstance(data, dict):
        return None
    required = ["account_id", "token", "server_time", "aes_ak", "iv_i"]
    if any(k not in data or data[k] is None for k in required):
        return None
    return data


def cache_set(uid: str, account_data: Dict[str, Any]):
    cache = _load_token_cache()
    cache[str(uid)] = {
        "cached_at": time.time(),
        "data": account_data,
    }
    _save_token_cache(cache)
    print_success(f"[CACHE] Saved credentials for UID {uid} (TTL {TOKEN_CACHE_TTL}s)", uid=str(uid))


def cache_invalidate(uid: str):
    cache = _load_token_cache()
    key = str(uid)
    if key in cache:
        del cache[key]
        _save_token_cache(cache)
        print_warning(f"[CACHE] Invalidated: {key}", uid=key)


# ==================== PROTOBUF & LOGIN DATACLASSES ====================
@dataclass
class MajorLoginRes:
    account_id: int = 0
    region: str = ""
    token: str = ""
    url: str = ""
    server_time: int = 0
    aes_ak: bytes = b""
    iv_i: bytes = b""

    def ParseFromString(self, raw: bytes):
        rf = extract_raw_fields(raw)
        if isinstance(rf.get(1), int):
            self.account_id = rf[1]
        if isinstance(rf.get(2), (bytes, bytearray)):
            self.region = rf[2].decode("utf-8", errors="replace")
        if isinstance(rf.get(8), (bytes, bytearray)):
            self.token = rf[8].decode("utf-8", errors="replace")
        if isinstance(rf.get(10), (bytes, bytearray)):
            self.url = rf[10].decode("utf-8", errors="replace")
        if isinstance(rf.get(21), int):
            self.server_time = rf[21]
        if isinstance(rf.get(22), (bytes, bytearray)):
            self.aes_ak = bytes(rf[22])
        if isinstance(rf.get(23), (bytes, bytearray)):
            self.iv_i = bytes(rf[23])


@dataclass
class GetLoginDataRes:
    nickname: str = ""
    functional_addrs: str = ""
    informational_addrs: str = ""

    def ParseFromString(self, raw: bytes):
        rf = extract_raw_fields(raw)
        if isinstance(rf.get(4), (bytes, bytearray)):
            self.nickname = rf[4].decode("utf-8", errors="replace")
        if isinstance(rf.get(14), (bytes, bytearray)):
            self.functional_addrs = rf[14].decode("utf-8", errors="replace")
        if isinstance(rf.get(32), (bytes, bytearray)):
            self.informational_addrs = rf[32].decode("utf-8", errors="replace")


async def aes_encrypt(payload: bytes, key: bytes, iv: bytes) -> bytes:
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return cipher.encrypt(pad(payload, AES.block_size))


async def get_playstore_version() -> str:
    loop = asyncio.get_running_loop()
    try:
        result = await loop.run_in_executor(
            None,
            lambda: play_scraper("com.dts.freefireth", lang="hi", country="id"),
        )
        return result.get("version") or "1.132.8"
    except Exception:
        return "1.132.8"


_VER_CONFIG_LOCK = asyncio.Lock()


async def version_config():
    return ("OB55", "1.132.9", "https://loginbp.ppmainecoonghj.com")


async def get_access_token(uid: str, password: str):
    endpoints = [
        ("https://100067.connect.garena.com/oauth/guest/token/grant", "100067.connect.garena.com"),
        ("https://ffmconnect.live.gop.garenanow.com/oauth/guest/token/grant", "ffmconnect.live.gop.garenanow.com"),
    ]
    clean_uid = str(uid).strip()
    clean_pass = str(password).strip()
    data = {
        "uid": clean_uid,
        "password": clean_pass,
        "response_type": "token",
        "client_type": "2",
        "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
        "client_id": "100067",
    }
    for attempt in range(4):
        url, host_hdr = endpoints[attempt % len(endpoints)]
        hdrs = {
            "Host": host_hdr,
            "User-Agent": "GarenaMSDK/4.0.19P9(Android 12;SM-G998B;en;US;)",
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
            "Accept": "application/json, text/plain, */*",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }
        try:
            response = await client.post(url, headers=hdrs, data=data, timeout=20.0)
            if response.status_code == 200:
                response_data = response.json()
                open_id = response_data.get("open_id")
                access_token = response_data.get("access_token")
                platform = response_data.get("platform", 4)
                if open_id and access_token:
                    return open_id, access_token, platform
                err_msg = response_data.get("error", "")
                if err_msg in ("error_auth", "invalid_grant", "error_params"):
                    print_warning(f"[OAUTH] UID {clean_uid} rejected: {err_msg}", uid=clean_uid)
                    return None
            if response.status_code in (429, 502, 503):
                await asyncio.sleep(1.0 + attempt * 0.5)
                continue
        except Exception as e:
            if attempt == 3:
                print_error(f"[OAUTH] UID {clean_uid} network error: {e}", uid=clean_uid)
        await asyncio.sleep(0.20 + attempt * 0.12)
    return None


async def parse_results(parsed_results):
    result_dict = {}
    for result in parsed_results:
        field_data = {"wire_type": result.wire_type}
        if result.wire_type in ("varint", "string", "bytes"):
            field_data["data"] = result.data
        elif result.wire_type == "length_delimited":
            if hasattr(result.data, "results"):
                field_data["data"] = await parse_results(result.data.results)
            elif isinstance(result.data, list):
                field_data["data"] = await parse_results(result.data)
            else:
                field_data["data"] = str(result.data)
        result_dict[str(result.field)] = field_data
    return result_dict


def encode_varint_sync(n: int) -> bytes:
    out = bytearray()
    if n < 0:
        n &= 0xFFFFFFFFFFFFFFFF
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


def _pb_varint_fn(fn: int, val: int) -> bytes:
    return encode_varint_sync((fn << 3) | 0) + encode_varint_sync(val)


def _pb_length_fn(fn: int, val) -> bytes:
    enc = val.encode("utf-8", errors="replace") if isinstance(val, str) else bytes(val)
    return encode_varint_sync((fn << 3) | 2) + encode_varint_sync(len(enc)) + enc


def create_proto(fields: dict) -> bytes:
    packet = bytearray()
    for field, value in fields.items():
        if isinstance(field, str):
            field = int(field)
        if isinstance(value, dict):
            packet.extend(_pb_length_fn(field, bytes(create_proto(value))))
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    packet.extend(_pb_length_fn(field, bytes(create_proto(item))))
                elif isinstance(item, str):
                    packet.extend(_pb_length_fn(field, item))
                elif isinstance(item, (bytes, bytearray)):
                    packet.extend(_pb_length_fn(field, bytes(item)))
                elif isinstance(item, bool):
                    packet.extend(_pb_varint_fn(field, 1 if item else 0))
                elif isinstance(item, int):
                    packet.extend(_pb_varint_fn(field, item))
        elif isinstance(value, bool):
            packet.extend(_pb_varint_fn(field, 1 if value else 0))
        elif isinstance(value, int):
            packet.extend(_pb_varint_fn(field, value))
        elif isinstance(value, str):
            packet.extend(_pb_length_fn(field, value))
        elif isinstance(value, (bytes, bytearray)):
            packet.extend(_pb_length_fn(field, bytes(value)))
    return bytes(packet)


def create_packet(Pk: str, N: str, K, V) -> bytes:
    if isinstance(K, str):
        K = bytes.fromhex(K) if len(K) == 32 else K.encode()
    if isinstance(V, str):
        V = bytes.fromhex(V) if len(V) == 32 else V.encode()
    PkEnc = AES.new(K, AES.MODE_CBC, V).encrypt(pad(bytes.fromhex(Pk), 16)).hex()
    L = len(PkEnc) // 2
    hexlen = hex(L)[2:]
    if len(hexlen) % 2 != 0:
        hexlen = "0" + hexlen
    total_pad = max(0, 12 - len(N) - len(hexlen))
    return bytes.fromhex(N + ("0" * total_pad) + hexlen + PkEnc)


def decode_varint(data: bytes, offset: int) -> Tuple[Optional[int], int]:
    result = 0
    shift = 0
    while offset < len(data):
        byte = data[offset]
        result |= (byte & 0x7F) << shift
        offset += 1
        if not (byte & 0x80):
            return result, offset
        shift += 7
    return None, offset


def extract_raw_fields(data: bytes) -> dict:
    result = {}
    offset = 0
    data_len = len(data)
    while offset < data_len:
        header, offset = decode_varint(data, offset)
        if header is None:
            break
        fn = header >> 3
        wt = header & 0x7
        if wt == 0:
            v, offset = decode_varint(data, offset)
            if v is not None:
                result[fn] = v
        elif wt == 2:
            length, offset = decode_varint(data, offset)
            if length is None or offset + length > data_len:
                break
            result[fn] = bytes(data[offset:offset + length])
            offset += length
        elif wt == 1:
            offset += 8
        elif wt == 5:
            offset += 4
        else:
            break
    return result


async def EncRypTMajoRLoGin(
    open_id: str,
    access_token: str,
    version: str,
    platform: str = "8",
    lang_code: str = "bn",
    region: str = "BD",
    device_info: Optional[dict] = None,
) -> bytes:
    fields = {
        3: time.strftime("%Y-%m-%d %H:%M:%S"),
        4: "free fire",
        5: 1,
        7: "1.132.9",
        8: "Android OS 14 / API-34 (UP1A.231005.007/V816.0.15.0.UNQMIXM)",
        9: "Handheld",
        10: "WIFI",
        11: "CarrierDataNetwork",
        12: 1666,
        13: 750,
        14: "352",
        15: "ARM64 FP ASIMD AES | 2400 | 8",
        16: 5563,
        17: "Mali-G57 MC2",
        18: "OpenGL ES 3.2",
        19: f"Google|{uuid.uuid4()}",
        20: "14.242.36.36",
        21: str(lang_code),
        22: str(open_id),
        23: "8",
        24: "Handheld",
        25: "Xiaomi 2312DRAABI",
        26: str(region).upper(),
        29: str(access_token),
        30: 1,
        41: "WIFI",
        42: "Cellular",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 109685,
        61: 58294,
        62: 797,
        63: 18000,
        64: 58818,
        65: 109685,
        66: 58818,
        67: 109685,
        73: 2,
        74: "/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth-G6e5yOt1dtuXG5Ambhj18g==/lib/arm64",
        76: 1,
        77: "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth-G6e5yOt1dtuXG5Ambhj18g==/base.apk",
        78: 3,
        79: 2,
        81: "64",
        83: "2019121229",
        85: 3,
        86: "OpenGLES2",
        87: 4095,
        88: 8,
        89: b"FwQVTgUPX1UaUllDDwcWCRBpWAUOUgsvA1snWlBaO1kFYg==",
        90: "City",
        91: "C",
        92: 8043,
        93: "android",
        94: "KqsHT4XbSZhqerDNUhjbS3DxG/4+I62zQU2tZFJN91kBUICAlZ5yujshLKvjlk/KiShfKfis8EeB1PMhFHIodWPncZC4fCHYF3TcTwNj95aWY/S3",
        95: 111207,
        96: '{"cur_rate":[60,90,120],"support_etc2":false}',
        97: 1,
        98: 1,
        99: "4",
        100: "4",
        102: "GQ]        e",
        103: 1,
        104: 45174,
        105: 1,
        106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|a4332cb1c1a84e51dd77441e4856ed5a",
        107: "1.9393e7b8e53e8aeb",
    }
    raw_proto = create_proto(fields)
    return await aes_encrypt(raw_proto, AES_KEY, AES_IV)


async def build_majorlogin_payload(open_id, access_token, platform, client_version, device_info, verr=None):
    try:
        return await EncRypTMajoRLoGin(
            open_id=open_id,
            access_token=access_token,
            version="1.132.9",
            platform="8",
            lang_code="bn",
            region="BD",
            device_info=device_info,
        )
    except Exception as e:
        print_error(f"[AUTH] build_majorlogin_payload error: {e}")
        return None


async def send_majorlogin(data: bytes, release_version: str, server_url: str):
    try:
        url = f"{server_url}MajorLogin" if server_url.endswith("/") else f"{server_url}/MajorLogin"
        req_headers = headers.copy()
        req_headers["X-GA-SV"] = str(int(time.time()))
        req_headers["ReleaseVersion"] = str(release_version)
        req_headers["Host"] = server_url.replace("https://", "").replace("http://", "").split("/")[0]
        response = await client.post(url, headers=req_headers, data=data)
        if response.status_code != 200:
            err_preview = response.content[:120].decode("utf-8", errors="replace")
            print_error(f"[AUTH] MajorLogin HTTP {response.status_code} ({url}) -> {err_preview}")
            return None
        response_content = response.content
        if len(response_content) < 10:
            print_error(f"[AUTH] MajorLogin empty response (len={len(response_content)})")
            return None

        # Decrypt AES-CBC response if server returned an encrypted payload
        candidates_buf = [response_content]
        if len(response_content) % 16 == 0:
            try:
                dec_buf = unpad(AES.new(AES_KEY, AES.MODE_CBC, AES_IV).decrypt(response_content), 16)
                if dec_buf:
                    candidates_buf.insert(0, dec_buf)
            except Exception:
                pass

        res_proto = thunderFF_pb2.MajorLoginRes()
        for buf in candidates_buf:
            try:
                res_proto.ParseFromString(buf)
                if res_proto.account_id and res_proto.account_id > 0:
                    response_content = buf
                    break
            except Exception:
                pass

        if not res_proto.account_id or not res_proto.token or not res_proto.url:
            for offset in [64, 0, 48, 32, 80, 16, 128, 8, 96, 60, 56, 40, 24, 20, 12, 4]:
                if offset >= len(response_content):
                    continue
                rf = extract_raw_fields(response_content[offset:])
                acc = rf.get(1)
                tok = rf.get(8)
                srv = rf.get(10)
                if isinstance(acc, int) and acc > 0 and isinstance(tok, (bytes, bytearray)) and isinstance(srv, (bytes, bytearray)):
                    res_proto.account_id = acc
                    res_proto.token = tok.decode("utf-8", errors="replace")
                    res_proto.url = srv.decode("utf-8", errors="replace")
                    if isinstance(rf.get(2), (bytes, bytearray)):
                        res_proto.region = rf[2].decode("utf-8", errors="replace")
                    if isinstance(rf.get(21), int):
                        res_proto.server_time = rf[21]
                    if isinstance(rf.get(22), (bytes, bytearray)) and len(rf[22]) == 16:
                        res_proto.aes_ak = bytes(rf[22])
                    if isinstance(rf.get(23), (bytes, bytearray)) and len(rf[23]) == 16:
                        res_proto.iv_i = bytes(rf[23])
                    break

        dict_res = {}
        try:
            parsed = Parser().parse(response_content.hex())
            dict_res = await parse_results(parsed)
        except Exception:
            pass

        key_val = get_proto_field(dict_res, 22) or res_proto.aes_ak
        iv_val = get_proto_field(dict_res, 23) or res_proto.iv_i

        if isinstance(key_val, str):
            try:
                key_val = bytes.fromhex(key_val)
            except Exception:
                pass
        if isinstance(iv_val, str):
            try:
                iv_val = bytes.fromhex(iv_val)
            except Exception:
                pass

        if isinstance(key_val, (bytes, bytearray)):
            res_proto.aes_ak = bytes(key_val)
        if isinstance(iv_val, (bytes, bytearray)):
            res_proto.iv_i = bytes(iv_val)

        if not res_proto.account_id or res_proto.account_id <= 0:
            return None
        return res_proto
    except Exception as e:
        print_error(f"[AUTH] send_majorlogin error: {e}")
        return None


async def send_getlogin(data: bytes, base_url: str, token: str, release_version: str):
    try:
        url = f"{base_url.rstrip('/')}/GetLoginData"
        req_headers = headers.copy()
        req_headers["ReleaseVersion"] = release_version
        req_headers["Authorization"] = f"Bearer {token}"
        req_headers["Host"] = base_url.replace("https://", "").replace("http://", "").split("/")[0]
        response = await client.post(url, headers=req_headers, data=data)
        if response.status_code != 200:
            return None
        response_content = response.content

        res_proto = thunderFF_pb2.GetLoginDataRes()
        try:
            res_proto.ParseFromString(response_content)
        except Exception:
            pass

        def _extract_addr(raw_bytes: bytes, field_no: int) -> Optional[str]:
            try:
                rf = extract_raw_fields(raw_bytes)
                if field_no in rf:
                    v = rf[field_no]
                    if isinstance(v, (bytes, bytearray)):
                        return bytes(v).decode("utf-8", errors="replace")
                    return str(v)
            except Exception:
                pass
            return None

        for offset in range(0, min(80, len(response_content))):
            fa = _extract_addr(response_content[offset:], 14)
            ia = _extract_addr(response_content[offset:], 32)
            if fa and ":" in fa and ia and ":" in ia:
                res_proto.functional_addrs = fa
                res_proto.informational_addrs = ia
                break

        dict_res = {}
        try:
            parsed = Parser().parse(response_content.hex())
            dict_res = await parse_results(parsed)
        except Exception:
            pass

        return res_proto, dict_res
    except Exception as e:
        print_error(f"[AUTH] send_getlogin error: {e}")
        return None


async def send_workshop_like(account_data: Dict[str, Any], map_code_full: str, variant_id: int = 1068479512) -> Tuple[bool, int]:
    if not account_data or not map_code_full:
        return False, 0
    try:
        base_url = str(account_data.get("server_url") or "https://clientbp.ppmainecoonghj.com").rstrip("/")
        jwt_token = account_data.get("token")
        release_ver = str(account_data.get("release_version") or "OB55")
        if not jwt_token:
            return False, 0

        raw_code = normalize_map_code(map_code_full)
        if raw_code.upper().startswith("#FREEFIRE"):
            raw_code = raw_code[len("#FREEFIRE"):]

        like_fields = {
            1: raw_code,
            2: int(variant_id) if variant_id else 1068479512,
            4: 12,
            5: 53,
            6: 30,
        }
        proto_bytes = create_proto(like_fields)
        encrypted_body = await aes_encrypt(proto_bytes, AES_KEY, AES_IV)

        url = f"{base_url}/SendWorkshopLike"
        req_headers = {
            "Host": "clientbp.ppmainecoonghj.com",
            "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Accept": "*/*",
            "Accept-Encoding": "deflate, gzip",
            "X-GA-SV": "1796145544",
            "Authorization": f"Bearer {jwt_token}",
            "X-GA": "v1 1",
            "ReleaseVersion": release_ver,
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Unity-Version": "2018.4.12f1",
        }
        resp = await client.post(url, headers=req_headers, content=encrypted_body, timeout=12.0)
        if resp.status_code == 200:
            raw_body = resp.content or b""
            if len(raw_body) == 0 or len(raw_body) >= 4:
                return True, 200
            return False, 400
        return False, resp.status_code
    except Exception:
        return False, 0


# ==================== TCP & CRAFTLAND PACKETS ====================
def _tcp_region_byte(region: str = "BD") -> str:
    reg = str(region).upper() if region else "BD"
    return "19" if reg == "BD" else ("14" if reg == "IND" else "15")


async def build_tcp_startup_packet(account_id, token, server_time, key, iv, region="BD", typ="OnLine") -> str:
    uid_hex = f"{int(account_id):016x}"
    ts_hex = f"{int(server_time):08x}"
    enc = (await aes_encrypt(token.encode("utf-8", errors="replace"), key, iv)).hex()
    enc_len = f"{len(enc) // 2:08x}"
    rb = _tcp_region_byte(region)
    if typ == "OnLine":
        op = CRAFTLAND_AUTH_OPCODE if CRAFTLAND_MODE_ENABLED else "90"
        return f"{op}{rb}{uid_hex}{ts_hex}00000000{enc_len}{enc}"
    return f"81{rb}{uid_hex}{ts_hex}{enc_len}{enc}"


def craftland_client_info_packet(key, iv, region="BD", device_id=CRAFTLAND_DEVICE_ID) -> bytes:
    rb = _tcp_region_byte(region)
    proto = create_proto({
        1: 6,
        2: {1: 3, 2: str(device_id), 3: 2, 4: 1},
    })
    return create_packet(proto.hex(), f"1d{rb}", key, iv)


def craftland_preload_packet(key, iv, region="BD") -> bytes:
    rb = _tcp_region_byte(region)
    return create_packet("0820", f"0e{rb}", key, iv)


def craftland_heartbeat_packet(key, iv, region="BD") -> bytes:
    rb = _tcp_region_byte(region)
    return create_packet("080f", f"0e{rb}", key, iv)


async def send_keep_alive(region="BD", key=AES_KEY, iv=AES_IV) -> bytes:
    rb = _tcp_region_byte(region)
    return create_packet("080f", f"0e{rb}", key, iv)


async def Craftland_Solo_Start_Matchmaking_Packet(key, iv, account_id, map_code=None, region="BD") -> bytes:
    if not map_code:
        maps = get_maps()
        map_code = maps[0] if maps else DEFAULT_CRAFTLAND_MAPS[0]
    full_code = normalize_map_code(map_code)
    raw_code = full_code[len("#FREEFIRE"):]

    f15_f3 = bytes.fromhex(
        "7f585e501001094d5607035c07040c52065803050d055f01545006065c04540255000406055056581206054d7c5c42414a18"
        "091d061d1208034e05557e7b02586c40637e78674a467b67597d750f770a607802707c0a1700457b5f6752765a7c4d7b657e"
        "7654547776405a79555e5b5b535460470412515b5f4d1e617d1e7749410648666b66420540445c4b5b4166124b7a4d440960"
        "7e7f5f446b1e440d0e1308024b5e704d6067455773435d6d515d097a664118066c7a436e4377766b081008454500641e5262"
        "601a69097d426d5e4252437b5e4a1b771a584c42780c11074f747853735e49415379591c094b7060077c4e404a7259575e06"
        "62790c1a084e0259654c57444d657b42787354680f404678626f437f6d7f5173640a1700014d7a4f797a4a66075109015900"
        "7d49567f5c43606860425464615c090c14074d711a035160630875411f035f055a6306514c1a58077612771962030d1a054b"
        "52487e50457f6a7108606e01436868740060445a1e444e067e7477081002094d46730712505b477d5775435c61654b434704"
        "04487702425d7e4e700f16064c5647445d795f5f597441524c5c1c60765141517f62471608636e4604"
    )
    f15_f7 = bytes.fromhex("1305424a42000601030815137d5f5d58536a7f595b725f515252")
    f15_f11 = bytes.fromhex(
        "03626253513634614174746e53417456324b796f566c553830755549304745586b56484865494c6e674a354f324f48436549"
        "776472635a5a4c6d662f4c4f74546339487966536954386c5262527948795938526e6d634b714c4e52324f2b4d4d7965555a"
        "305a616730686443576447496f325632363677747751527055695744354b327a6933466649566e73515a552f7a4a4d656242"
        "67506a7a4a6f717162664369425358674732774e507a7663733264486b65383869702f424f73544f62354f4e31394e586731"
        "4d412f336e584d47434f64724a4b482b4332512f3178485336447771486a535941437a556448655a7565345577347366684a"
        "5955667952354a73445167326344734f2b344e38522b306c77396f456a6e536439506a436758314a4c564f51647537376a51"
        "444574354973694738666e59632b4371535538454167356549687a6a59466b6b2b6e627a7970664745455a6c4b5758665074"
        "5653427932484a475a3061627852435a792b48486578466d726b48796c4f4f456a304a58336e522b7650597961627a572f49"
        "374733672b523853663237506d387348336f656e4e66374c6f69706a454868525955337166506562695956446d7a756a766a"
        "37773953486a6b30375a724a6c4c6137726f6e48315650623042684d554754796b732f6c6d304e6964437a4b695330646561"
        "6f772b4f2b4e3742313131577175376778742b6848544a39352b6b4237376e737657445051746d73716a6c545653495a3649"
        "32394d79434c78376c4d33736251484c7a5552596e72614b454352676474396f5946766e493247727837456f63706670427a"
        "43326163676152545a57786a69365441464674487368596b5569666f3931666e505933535875317a72374b4454686c685436"
        "75547645415261785430384576574266356d4d6c465a2f3934345176475362474144616e3538367758534e726b49616f4952"
        "446f5158466a32346c4d5475704d4c3555394d30762f4a3241396b622f534f7a4e38673d3d"
    )

    fields = {
        1: 51,
        2: {
            1: 1,
            2: raw_code,
            5: bytes.fromhex("01090a121920222729"),
            6: 6,
            8: "en",
            14: 1,
            15: {
                1: f"INDIA_NOTINIT?{account_id}",
                2: 130,
                3: f15_f3,
                4: bytes.fromhex("795b5f5c"),
                6: 12,
                7: f15_f7,
                8: CRAFTLAND_CLIENT_VERSION,
                9: 3,
                10: 1,
                11: f15_f11,
            },
            17: {
                1: "Craftland_Search",
                2: f"{full_code}/1",
            },
        },
    }
    proto_hex = create_proto(fields).hex()
    rb = _tcp_region_byte(region)
    return create_packet(proto_hex, f"0e{rb}", key, iv)


# ==================== TEA / RUDP PROTOCOL ====================
async def has_ssan_zig(n: int) -> bytes:
    z = (n << 1) & 0xFFFFFFFFFFFFFFFF
    out = bytearray()
    while z >= 0x80:
        out.append((z & 0x7F) | 0x80)
        z >>= 7
    out.append(z)
    return bytes(out)


async def uleb_encode(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


async def tea_enc(v0: int, v1: int, k0: int, k1: int, k2: int, k3: int) -> Tuple[int, int]:
    s = 0
    for _ in range(_ROUNDS):
        s = (s + _DELTA) & 0xFFFFFFFF
        v0 = (v0 + (((((v1 << 4) & 0xFFFFFFFF) + k0) & 0xFFFFFFFF ^ ((v1 + s) & 0xFFFFFFFF) ^ (((v1 >> 5) + k1) & 0xFFFFFFFF)))) & 0xFFFFFFFF
        v1 = (v1 + (((((v0 << 4) & 0xFFFFFFFF) + k2) & 0xFFFFFFFF ^ ((v0 + s) & 0xFFFFFFFF) ^ (((v0 >> 5) + k3) & 0xFFFFFFFF)))) & 0xFFFFFFFF
    return v0, v1


async def tea_dec(v0: int, v1: int, k0: int, k1: int, k2: int, k3: int) -> Tuple[int, int]:
    s = (_DELTA * _ROUNDS) & 0xFFFFFFFF
    for _ in range(_ROUNDS):
        v1 = (v1 - (((((v0 << 4) & 0xFFFFFFFF) + k2) & 0xFFFFFFFF ^ ((v0 + s) & 0xFFFFFFFF) ^ (((v0 >> 5) + k3) & 0xFFFFFFFF)))) & 0xFFFFFFFF
        v0 = (v0 - (((((v1 << 4) & 0xFFFFFFFF) + k0) & 0xFFFFFFFF ^ ((v1 + s) & 0xFFFFFFFF) ^ (((v1 >> 5) + k1) & 0xFFFFFFFF)))) & 0xFFFFFFFF
        s = (s - _DELTA) & 0xFFFFFFFF
    return v0, v1


async def tea_cbc_encrypt(padded: bytes, key_bytes: bytes) -> bytes:
    k0, k1, k2, k3 = (struct.unpack_from("<I", key_bytes, o)[0] for o in (0, 4, 8, 12))
    out = bytearray(len(padded))
    prev_cipher = bytearray(8)
    prev_intermediate = bytearray(8)
    for i in range(0, len(padded), 8):
        xored = bytearray(8)
        for j in range(8):
            xored[j] = padded[i + j] ^ prev_cipher[j]
        e0, e1 = await tea_enc(
            struct.unpack_from("<I", xored, 0)[0],
            struct.unpack_from("<I", xored, 4)[0],
            k0, k1, k2, k3,
        )
        enc = bytearray(8)
        struct.pack_into("<I", enc, 0, e0)
        struct.pack_into("<I", enc, 4, e1)
        for j in range(8):
            out[i + j] = enc[j] ^ prev_intermediate[j]
        prev_cipher[:] = out[i:i + 8]
        prev_intermediate[:] = xored
    return bytes(out)


async def tea_cbc_decrypt(body: bytes, key_bytes: bytes) -> bytes:
    k0, k1, k2, k3 = (struct.unpack_from("<I", key_bytes, o)[0] for o in (0, 4, 8, 12))
    out = bytearray(len(body))
    prev_intermediate = bytearray(8)
    prev_cipher = bytearray(8)
    xored = bytearray(8)
    dec = bytearray(8)
    for i in range(0, len(body), 8):
        for j in range(8):
            xored[j] = body[i + j] ^ prev_intermediate[j]
        d0, d1 = await tea_dec(
            struct.unpack_from("<I", xored, 0)[0],
            struct.unpack_from("<I", xored, 4)[0],
            k0, k1, k2, k3,
        )
        struct.pack_into("<I", dec, 0, d0)
        struct.pack_into("<I", dec, 4, d1)
        for j in range(8):
            out[i + j] = dec[j] ^ prev_cipher[j]
        prev_cipher[:] = body[i:i + 8]
        prev_intermediate[:] = dec
    return bytes(out)


async def build_padded(content: bytes) -> bytes:
    pad_len = (8 - (len(content) + 10) % 8) % 8
    return bytes([pad_len, 0, 0]) + b"\x00" * pad_len + content + b"\x00" * 7


async def encode_header(layout, send_option, cmd, order_id, flags, length, k, v80) -> bytes:
    out = bytearray()
    for code in layout:
        value = {0: send_option, 1: cmd, 2: order_id, 3: flags, 4: length}[code]
        if _FIELD_SIZES[code] == 1:
            out.append((value & 0xFF) ^ k)
        else:
            v = ((value & 0xFFFF) ^ v80) & 0xFFFF
            out.append(v & 0xFF)
            out.append((v >> 8) & 0xFF)
    return bytes(out)


async def crc7_buff(crc: int, buf: bytes) -> int:
    c = crc & 0x7F
    for b in buf:
        c = CRC7_TABLE[((2 * (c & 0xFF)) ^ (b & 0xFF)) & 0xFF] & 0x7F
    return c & 0x7F


async def sv_frame(msg_key, layout, send_option, cmd, order_id, flags, content, key, encrypted=True) -> bytes:
    k = key[0]
    v80 = ((k << 8) | k) & 0xFFFF
    body = await tea_cbc_encrypt(await build_padded(content), key) if encrypted else content
    hdr = bytearray([msg_key, 0]) + await encode_header(layout, send_option, cmd, order_id, flags, len(body), k, v80)
    packet = bytearray(hdr + body)
    packet[1] = await crc7_buff(0, bytes(packet[2:])) & 0x7F
    return bytes(packet)


async def parse_layout(layout) -> List[int]:
    if isinstance(layout, str):
        return [int(ch) for ch in layout.strip()]
    return list(layout)


async def classify(frame: dict) -> str:
    cmd = frame["cmd"]
    msg_name = MESSAGE_ID_TO_NAME.get(cmd, f"UNKNOWN_{cmd}")
    if msg_name == "UDP_HELLO":
        return "HELLO"
    if msg_name == "UDP_ACK":
        return "ACK"
    if msg_name == "UDP_PING":
        return "PING"
    if msg_name == "RUDP_JOIN_MATCH":
        return "JOIN_MATCH"
    if msg_name.startswith(("RUDP_", "UDP_")):
        return msg_name
    return "DATA"


async def build_packet(msg_key, layout, send_option, cmd, order_id, flags, content, key, encrypted=True) -> bytes:
    k = key[0]
    v80 = ((k << 8) | k) & 0xFFFF
    body = await tea_cbc_encrypt(await build_padded(content), key) if encrypted else content
    hdr = bytearray([msg_key, 0])
    for code in layout:
        value = {0: send_option, 1: cmd, 2: order_id, 3: flags, 4: len(body)}[code]
        if _FIELD_SIZES[code] == 1:
            hdr.append((value & 0xFF) ^ k)
        else:
            v = ((value & 0xFFFF) ^ v80) & 0xFFFF
            hdr.append(v & 0xFF)
            hdr.append((v >> 8) & 0xFF)
    packet = bytearray(hdr + body)
    packet[1] = await crc7_buff(0, bytes(packet[2:])) & 0x7F
    return bytes(packet)


async def layouts_from_mask(mask) -> Tuple[List[int], List[int]]:
    ru = [int(c) for c in str(mask).strip()]
    nr = [c for c in ru if c != 2]
    return ru, nr


async def reply_for(frame, key, mask, ack_key=0x68, ping_key=0x6D, hello_key=0x5B, ack_style="short"):
    _, nr = await layouts_from_mask(mask)
    typ = await classify(frame)
    if typ == "HELLO":
        if ack_style == "echo":
            content = frame["content"] if frame["content"] else b"\x10\x00\x00\x00"
            return typ, await build_packet(hello_key, nr, 1, 1, None, 1, content, key)
        return typ, await build_packet(ack_key, nr, 0, 2, None, 1, b"\x01\x00", key)
    if typ == "ACK":
        content = frame["content"] if frame["content"] else b"\x01\x00"
        return typ, await build_packet(ack_key, nr, 0, 2, None, 1, content, key)
    if typ == "PING":
        c = frame["content"]
        counter = c[:4] if len(c) >= 4 else c
        return typ, await build_packet(ping_key, nr, 0, 3, None, 0, counter + b"\x00\x00\x00", key, encrypted=False)
    if typ == "JOIN_MATCH":
        return typ, await build_packet(ack_key, nr, 0, 2, None, 1, b"\x02\x00", key)
    return typ, None


async def keepalive_ping(sock, ip, port, key_bytes, mask, stop_event, move_state=None):
    nr = (await layouts_from_mask(mask))[1]
    ping_keys = [0x66, 0x6D, 0x69, 0x6C, 0x6B, 0x6E, 0x6F, 0x70]
    loop = asyncio.get_running_loop()
    i = 0
    while not stop_event.is_set():
        pk = ping_keys[i % len(ping_keys)]
        counter = int(time.time() * 1000) & 0xFFFFFFFF
        pkt = await build_packet(
            pk, nr, 0, 3, None, 0,
            struct.pack("<I", counter) + b"\x00\x00\x00",
            key_bytes, encrypted=False,
        )
        try:
            await _udp_send(sock, pkt, (ip, port))
            if move_state is not None:
                now_ts = time.time()
                if len(move_state.ping_sent) > 64:
                    cutoff = now_ts - 10.0
                    move_state.ping_sent = {c: t for c, t in move_state.ping_sent.items() if t > cutoff}
                move_state.ping_sent[counter] = now_ts
        except Exception:
            pass
        i += 1
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=1.0)
        except asyncio.TimeoutError:
            pass


async def try_header(buf, layout, k, v80):
    off = 2
    out = {}
    for code in layout:
        size = _FIELD_SIZES[code]
        if off + size > len(buf):
            return None
        out[_FIELD_NAMES[code]] = (buf[off] ^ k) if size == 1 else ((buf[off] | (buf[off + 1] << 8)) ^ v80) & 0xFFFF
        off += size
    out["headerLen"] = off
    return out


async def oicq_unpad(padded: bytes) -> Optional[bytes]:
    if not padded or len(padded) < 8:
        return None
    if not all(padded[-1 - i] == 0 for i in range(7)):
        return None
    pad_len = padded[0] & 0x07
    s = 3 + pad_len
    e = len(padded) - 7
    return padded[s:e] if s < e else b""


async def peek_reliable_order(packet, key, mask) -> Optional[int]:
    try:
        data = bytes(packet)
        if len(data) < 8:
            return None
        k = key[0]
        v80 = ((k << 8) | k) & 0xFFFF
        if (data[1] & 0x7F) != await crc7_buff(0, data[2:]):
            return None
        f = await try_header(data, (await layouts_from_mask(mask))[0], k, v80)
        if not f or f["flags"] > 7 or f["sendOption"] > 7 or f.get("orderId") is None:
            return None
        extra = 3 if (f["flags"] & 4) else 0
        if f["length"] != len(data) - f["headerLen"] - extra or not (f["flags"] & 1):
            return None
        return f["orderId"]
    except Exception:
        return None


async def decode_packet(packet, key, mask=None) -> Optional[dict]:
    try:
        data = bytes(packet) if isinstance(packet, bytes) else bytes.fromhex(packet)
        if len(data) < 8:
            return None
        k = key[0]
        v80 = ((k << 8) | k) & 0xFFFF
        crc_ok = (data[1] & 0x7F) == await crc7_buff(0, data[2:])
        candidates = []
        if mask:
            ru, nr = await layouts_from_mask(mask)
            layouts = [("RUDP", ru), ("nonRUDP", nr)]
        else:
            layouts = [("RUDP", list(p)) for p in itertools.permutations([0, 1, 2, 3, 4])]
            layouts += [("nonRUDP", list(p)) for p in itertools.permutations([0, 1, 3, 4])]
        for kind, layout in layouts:
            f = await try_header(data, layout, k, v80)
            if not f or f["flags"] > 7 or f["sendOption"] > 7:
                continue
            extra = 3 if f["flags"] & 4 else 0
            if f["length"] != len(data) - f["headerLen"] - extra:
                continue
            ack_order = None
            if extra:
                ack_order = ((data[f["headerLen"]] | (data[f["headerLen"] + 1] << 8)) ^ v80) & 0xFFFF
                f["headerLen"] += extra
            body = data[f["headerLen"]:f["headerLen"] + f["length"]]
            content = None
            padded = None
            if f["flags"] & 1:
                if len(body) < 8 or len(body) % 8 != 0:
                    continue
                padded = await tea_cbc_decrypt(body, key)
                content = await oicq_unpad(padded)
                if content is None:
                    continue
            else:
                content = body
            score = (1 if crc_ok else 0) + (1 if content is not None else 0)
            candidates.append({
                "kind": kind, "layout": layout, "headerLen": f["headerLen"],
                "msgKey": data[0], "cmd": f["cmd"], "flags": f["flags"],
                "sendOption": f["sendOption"], "orderId": f.get("orderId"),
                "ackOrder": ack_order, "length": f["length"],
                "content": content, "crcOk": crc_ok, "padded": padded,
                "score": score, "total": len(data),
            })
        if not candidates:
            return None
        candidates.sort(key=lambda c: c["score"], reverse=True)
        return candidates[0]
    except Exception:
        return None


async def build_craftland_hello_packet(text: str, key: bytes, layout) -> str:
    data = text.encode("utf-8", errors="replace")[:25]
    content = b"\x10\x00\x00\x00" + data + b"\x00" * (29 - 4 - len(data))
    ru_layout = await parse_layout(layout)
    pkt = await build_packet(0x5E, ru_layout, 1, 1, 0, 1, content, key, encrypted=True)
    return pkt.hex()


async def build_craftland_join_packet(step: int, account_id, match_id, order_id: int, key: bytes, layout) -> str:
    content = bytes([step]) + await uleb_encode(int(account_id)) + await uleb_encode(int(match_id))
    ru_layout = await parse_layout(layout)
    msg_key = 0x5C if step == 1 else 0x5E
    pkt = await build_packet(msg_key, ru_layout, 2, 3043, order_id, 1, content, key, encrypted=True)
    return pkt.hex()


async def build_craftland_auth448_packet(
    udp_key_hex,
    match_code,
    account_id,
    match_id,
    room_code,
    room_name_bytes=b"",
    client_version=CRAFTLAND_CLIENT_VERSION,
    device_id=CRAFTLAND_DEVICE_ID,
    slot_byte=12,
) -> Tuple[str, str]:
    udp_key = bytes.fromhex(udp_key_hex) if isinstance(udp_key_hex, str) else bytes(udp_key_hex)
    ru_layout = await parse_layout(match_code)

    A_block = bytes.fromhex("2000e90700000000010103010104494e0003030001000004")
    cv_b = str(client_version).encode("utf-8", errors="replace")
    dev_b = str(device_id).encode("utf-8", errors="replace")
    rc_b = str(room_code).encode("utf-8", errors="replace")
    rn_b = bytes(room_name_bytes) if isinstance(room_name_bytes, (bytes, bytearray)) else str(room_name_bytes).encode("utf-8", errors="replace")

    block16 = bytes([0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, slot_byte & 0xFF, 0])
    dotnet_ticks = 621355968000000000 + int(time.time() * 10_000_000)
    ticks_zig = await has_ssan_zig(dotnet_ticks)
    ip_b = b"127.0.0.1"
    dh_b = hashlib.sha256(f"craftland_{account_id}".encode()).hexdigest().encode("utf-8")

    body = (
        await uleb_encode(int(account_id))
        + await uleb_encode(int(match_id))
        + b"\x01"
        + await uleb_encode(53)
        + await uleb_encode(int(match_id))
        + A_block
        + await has_ssan_zig(len(cv_b)) + cv_b
        + await has_ssan_zig(len(dev_b)) + dev_b
        + (b"\x00" * 8)
        + await has_ssan_zig(len(rc_b)) + rc_b
        + await has_ssan_zig(len(rn_b)) + rn_b
        + (b"\x00" * 8)
        + block16
        + ticks_zig
        + b"\x02\x00"
        + await has_ssan_zig(len(ip_b)) + ip_b
        + await has_ssan_zig(len(dh_b)) + dh_b
        + b"\x00"
    )

    pkt1 = await sv_frame(0x60, ru_layout, 2, 448, 2, 1, body, udp_key)
    pkt2 = await sv_frame(0x5A, ru_layout, 2, 448, 2, 1, body, udp_key)
    return pkt1.hex(), pkt2.hex()


# ==================== MOVEMENT ENGINE (2001 / 2002 / 2003) ====================
def read_varint(data: bytes, offset: int) -> Tuple[int, int]:
    r, s = 0, 0
    while True:
        if offset >= len(data):
            raise IndexError("offset out of bounds")
        b = data[offset]
        offset += 1
        r |= (b & 0x7F) << s
        if not (b & 0x80):
            break
        s += 7
    return r, offset


async def zigzag_encode(n: int) -> bytes:
    z = ((n << 1) ^ (n >> 63)) & 0xFFFFFFFFFFFFFFFF
    return await uleb_encode(z)


def zigzag_decode(n: int) -> int:
    return (n >> 1) ^ -(n & 1)


def read_varints(buf: bytes) -> List[int]:
    out = []
    off = 0
    while off < len(buf):
        v, off = read_varint(buf, off)
        out.append(v)
    return out


def float_to_u32(f: float) -> int:
    return struct.unpack("<I", struct.pack("<f", float(f) + 0.0))[0]


class MoveState:
    def __init__(self):
        self.session_start = time.time()
        self.slot = None
        self.player_id = None
        self.server_pos = None
        self.server_physx_state = None
        self.server_vel_y = 0
        self.server_update_seq = 0
        self.pending_ack = None
        self.rtt_ms = None
        self.ping_sent = {}
        self.ping_seq = itertools.count(1)
        self.cmd_counts = collections.Counter()
        self.undecoded = 0
        self.owner_uid = None
        self.enemy_positions = {}
        self.target = None
        self.target_set_at = 0.0

    def diagnostics(self) -> str:
        top = ", ".join(f"{c}x{n}" for c, n in self.cmd_counts.most_common(8)) or "none"
        return f"cmds[{top}] | undecoded {self.undecoded} | 2001 seq {self.server_update_seq} | slot {self.slot}"

    def on_server_frame(self, frame: dict):
        self.cmd_counts[frame["cmd"]] += 1
        if frame.get("kind") == "RUDP" and frame.get("orderId") is not None:
            oid = frame["orderId"]
            if self.pending_ack is None or ((oid - self.pending_ack) & 0xFFFF) < 0x8000:
                self.pending_ack = oid

        if frame["cmd"] == 101:
            c = frame.get("content") or b""
            try:
                _, p = read_varint(c, 0)
                _, p = read_varint(c, p)
                self.player_id, _ = read_varint(c, p)
            except Exception:
                pass

        if frame["cmd"] == MSG_PLAYER_STATE_SYNC:
            self._on_own_state(frame["content"] or b"")
        elif frame["cmd"] == 3:
            c = frame.get("content") or b""
            if len(c) >= 4:
                echoed = struct.unpack_from("<I", c, 0)[0]
                sent = self.ping_sent.pop(echoed, None)
                if sent is None and len(c) >= 8:
                    echoed2 = struct.unpack_from("<I", c, 4)[0]
                    sent = self.ping_sent.pop(echoed2, None)
                if sent is not None:
                    self.rtt_ms = max(1, int((time.time() - sent) * 1000))

    def _on_own_state(self, content: bytes):
        try:
            v = read_varints(content)
        except Exception:
            return
        if len(v) < 16 or v[0] != 0 or v[1] != 2:
            return
        self.slot = v[2]
        self.server_pos = (zigzag_decode(v[3]), zigzag_decode(v[4]), zigzag_decode(v[5]))
        self.server_vel_y = zigzag_decode(v[12])
        self.server_physx_state = v[14]
        self.server_update_seq += 1
        try:
            self._try_parse_extra_players(v)
        except Exception:
            pass

    def _try_parse_extra_players(self, v: List[int]):
        own = self.slot
        idx = 27
        now = time.time()
        while idx + 3 < len(v):
            slot = v[idx]
            if 1 <= slot <= 50 and slot != own:
                try:
                    px = zigzag_decode(v[idx + 1])
                    py = zigzag_decode(v[idx + 2])
                    pz = zigzag_decode(v[idx + 3])
                    if -10000 <= px <= 10000 and -2000 <= py <= 5000 and -10000 <= pz <= 10000:
                        self.enemy_positions[slot] = (px, py, pz, now)
                        idx += 4
                        continue
                except Exception:
                    pass
            idx += 1

    def nearest_enemy(self, from_pos):
        now = time.time()
        self.enemy_positions = {s: p for s, p in self.enemy_positions.items() if now - p[3] < ENEMY_TTL}
        if not self.enemy_positions:
            return None
        best = None
        best_d = float("inf")
        for p in self.enemy_positions.values():
            d = math.hypot(p[0] - from_pos[0], p[2] - from_pos[2])
            if d < best_d:
                best_d = d
                best = (p[0], p[1], p[2])
        return best


async def build_player_state_sync_2001(
    key_bytes, mask, msg_key, slot, pos, stick, move_input, vel,
    physx_state, physx_pose, facing, net_tick, counter_ms, ack_order=None,
) -> bytes:
    body = bytearray()
    body += await uleb_encode((1 << 24) | int(slot))
    for value in (*pos, *stick, *move_input, *vel):
        body += await zigzag_encode(int(round(value)))
    body += await uleb_encode(int(physx_state))
    body += await uleb_encode(int(physx_pose))
    for f in facing:
        body += await uleb_encode(float_to_u32(f))
    body += b"\x00\x00"
    body += await uleb_encode(int(net_tick))
    body += b"\x00\x00\x00"
    body += await uleb_encode(int(counter_ms))
    body = bytes(body)

    k = key_bytes[0]
    v80 = ((k << 8) | k) & 0xFFFF
    flags = 4 if ack_order is not None else 0
    nr = (await layouts_from_mask(mask))[1]
    hdr = bytearray([msg_key & 0xFF, 0])
    hdr += await encode_header(nr, 0, MSG_PLAYER_STATE_SYNC, None, flags, len(body), k, v80)
    if ack_order is not None:
        a = ((int(ack_order) & 0xFFFF) ^ v80) & 0xFFFF
        hdr += bytes([a & 0xFF, a >> 8, k])
    packet = bytearray(hdr + body)
    packet[1] = await crc7_buff(0, bytes(packet[2:])) & 0x7F
    return bytes(packet)


async def build_action_beacon_2002(key_bytes, mask, msg_key, slot, pos, action_type=1, ack_order=None) -> bytes:
    body = bytearray()
    body += await uleb_encode((2 << 24) | int(slot))
    body += await zigzag_encode(int(pos[0]))
    body += await zigzag_encode(int(pos[2]))
    body += await uleb_encode(int(action_type))
    body += b"\x00\x00"
    k = key_bytes[0]
    v80 = ((k << 8) | k) & 0xFFFF
    nr = (await layouts_from_mask(mask))[1]
    hdr = bytearray([msg_key & 0xFF, 0])
    hdr += await encode_header(nr, 0, 2002, None, 4 if ack_order else 0, len(body), k, v80)
    if ack_order:
        a = ((int(ack_order) & 0xFFFF) ^ v80) & 0xFFFF
        hdr += bytes([a & 0xFF, a >> 8, k])
    pkt = bytearray(hdr + body)
    pkt[1] = await crc7_buff(0, bytes(pkt[2:])) & 0x7F
    return bytes(pkt)


async def build_position_heartbeat_2003(key_bytes, mask, msg_key, slot, pos, ack_order=None) -> bytes:
    body = bytearray()
    body += await uleb_encode((3 << 24) | int(slot))
    for v in (pos[0], pos[1], pos[2]):
        body += await zigzag_encode(int(v))
    body += b"\x00\x00\x00\x00"
    k = key_bytes[0]
    v80 = ((k << 8) | k) & 0xFFFF
    nr = (await layouts_from_mask(mask))[1]
    hdr = bytearray([msg_key & 0xFF, 0])
    hdr += await encode_header(nr, 0, 2003, None, 4 if ack_order else 0, len(body), k, v80)
    if ack_order:
        a = ((int(ack_order) & 0xFFFF) ^ v80) & 0xFFFF
        hdr += bytes([a & 0xFF, a >> 8, k])
    pkt = bytearray(hdr + body)
    pkt[1] = await crc7_buff(0, bytes(pkt[2:])) & 0x7F
    return bytes(pkt)


async def build_extra_ping_cmd3(key_bytes, mask, msg_key, counter) -> bytes:
    body = struct.pack("<I", counter & 0xFFFFFFFF) + b"\x00\x00\x00"
    k = key_bytes[0]
    v80 = ((k << 8) | k) & 0xFFFF
    nr = (await layouts_from_mask(mask))[1]
    hdr = bytearray([msg_key & 0xFF, 0])
    hdr += await encode_header(nr, 0, 3, None, 0, len(body), k, v80)
    pkt = bytearray(hdr + body)
    pkt[1] = await crc7_buff(0, bytes(pkt[2:])) & 0x7F
    return bytes(pkt)


async def auto_move_loop(sock, ip, port, key_bytes, mask, state: MoveState, stop_event, label=""):
    loop = asyncio.get_running_loop()

    async def wait(seconds):
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=seconds)
            return True
        except asyncio.TimeoutError:
            return False

    next_report = time.time() + 2.5
    landed_deadline = None
    while True:
        if state.slot is not None and state.server_pos is not None:
            if landed_deadline is None:
                landed_deadline = time.time() + AUTO_MOVE_LAND_TIMEOUT
            if (state.server_physx_state == 0 and state.server_vel_y == 0) or time.time() > landed_deadline:
                break
        elif time.time() > next_report:
            state.slot = state.slot or 1
            state.server_pos = state.server_pos or (0, 0, 0)
            state.server_physx_state = 0
            state.server_vel_y = 0
            break
        if await wait(0.2):
            return

    if await wait(AUTO_MOVE_START_DELAY):
        return

    state.slot = state.slot or 1
    state.server_pos = state.server_pos or (0, 0, 0)

    pos = list(state.server_pos)
    seen_seq = state.server_update_seq
    heading = random.uniform(-math.pi, math.pi)
    stick = (math.sin(heading) * 100, 0.0, math.cos(heading) * 100)
    last_send = time.time()
    last_pos = tuple(pos)
    stuck_timer = 0.0
    last_stuck_log = 0.0

    afk_decision_at = time.time() + ANTI_AFK_DECISION_SEC
    afk_jump_at = time.time() + ANTI_AFK_JUMP_EVERY
    cur_state = "run"
    cur_speed_update = time.time()
    speed_mult = 1.0
    circle_angle = random.uniform(-math.pi, math.pi)
    circle_dir = random.choice([-1, 1])

    last_glory_ping = 0.0
    last_action_beacon = 0.0
    last_pos_hb = 0.0

    print_success(f"[MOVE]{label} Active | uid={state.owner_uid} slot={state.slot} spawn={[round(x) for x in pos]}", uid=state.owner_uid)

    while not stop_event.is_set():
        if _GLOBAL_STOP_EVENT.is_set():
            return
        now = time.time()
        dt_ms = (now - last_send) * 1000.0
        last_send = now

        if state.server_update_seq != seen_seq and state.server_pos:
            seen_seq = state.server_update_seq
            sx, sy, sz = state.server_pos
            if math.hypot(sx - pos[0], sz - pos[2]) > AUTO_MOVE_RESYNC_DISTANCE:
                pos = [sx, sy, sz]

        moved = math.hypot(pos[0] - last_pos[0], pos[2] - last_pos[2])
        if moved < 4.0:
            stuck_timer += AUTO_MOVE_TICK_INTERVAL
        else:
            stuck_timer = 0.0
            last_pos = tuple(pos)
        if stuck_timer > STUCK_THRESHOLD and (now - last_stuck_log) > STUCK_LOG_COOLDOWN:
            last_stuck_log = now
            state.target = None

        target_age = (now - state.target_set_at) if state.target else 999
        nearest = state.nearest_enemy(pos)
        if nearest is not None:
            state.target = nearest
            state.target_set_at = now
        elif state.target is None or target_age > TARGET_TIMEOUT:
            ang = random.uniform(-math.pi, math.pi)
            dist = random.uniform(1200, AUTO_MOVE_RADIUS)
            state.target = (pos[0] + math.sin(ang) * dist, pos[1], pos[2] + math.cos(ang) * dist)
            state.target_set_at = now

        if ENABLE_SPEED_MOVEMENT and (now - cur_speed_update) >= MOVEMENT_UPDATE_SPEED_EVERY:
            cur_speed_update = now
            speed_mult = random.uniform(MOVEMENT_SPEED_MIN, MOVEMENT_SPEED_MAX)

        if now >= afk_decision_at:
            afk_decision_at = now + ANTI_AFK_DECISION_SEC
            weights = [
                ("idle", MOVEMENT_STATE_IDLE_CHANCE),
                ("walk", MOVEMENT_STATE_WALK_CHANCE),
                ("run", MOVEMENT_STATE_RUN_CHANCE),
                ("sprint", MOVEMENT_STATE_SPRINT_CHANCE),
                ("jump", MOVEMENT_STATE_JUMP_CHANCE),
                ("crouch", MOVEMENT_STATE_CROUCH_CHANCE),
                ("prone", MOVEMENT_STATE_PRONE_CHANCE),
            ]
            r = random.uniform(0, sum(w for _, w in weights))
            acc = 0.0
            cur_state = "run"
            for name, w in weights:
                acc += w
                if r <= acc:
                    cur_state = name
                    break
            if random.random() < ANTI_AFK_IDLE_CHANCE:
                heading += random.uniform(-math.pi, math.pi)
                stick = (math.sin(heading) * 100, 0.0, math.cos(heading) * 100)

        move_input = (0, 0)
        vel = (0, 0, 0)
        pose = 0
        chasing = False

        if state.target is not None:
            dx = state.target[0] - pos[0]
            dz = state.target[2] - pos[2]
            if math.hypot(dx, dz) < TARGET_ARRIVAL_RADIUS:
                state.target = None
            else:
                chasing = True
                speed = AUTO_MOVE_RUN_SPEED * speed_mult
                step = speed * dt_ms / 100.0
                want = math.atan2(dx, dz)
                diff = (want - heading + math.pi) % (2 * math.pi) - math.pi
                max_turn = math.radians(AUTO_MOVE_TURN_PER_TICK)
                heading += max(-max_turn, min(max_turn, diff))
                ux, uz = math.sin(heading), math.cos(heading)
                stick = (ux * 100, 0.0, uz * 100)
                move_input = (stick[0], stick[2])
                vel = (ux * speed, 0, uz * speed)
                pose = MOVE_STATE_MAP.get("run", 2)
                pos[0] += ux * step
                pos[2] += uz * step

        if not chasing:
            if cur_state == "idle":
                pose = PLAYER_STATE_MAP["idle"]
            else:
                if MOVEMENT_PATTERN == "circle":
                    circle_angle += circle_dir * (MOVEMENT_TICK_MS / 1000.0) * 1.2
                    wx = pos[0] + math.sin(circle_angle) * MOVEMENT_RADIUS
                    wz = pos[2] + math.cos(circle_angle) * MOVEMENT_RADIUS
                else:
                    if random.random() < 0.05:
                        heading += random.uniform(-math.pi / 3, math.pi / 3)
                    wx = pos[0] + math.sin(heading) * MOVEMENT_RADIUS
                    wz = pos[2] + math.cos(heading) * MOVEMENT_RADIUS

                dx, dz = wx - pos[0], wz - pos[2]
                if abs(dx) + abs(dz) < 1.0:
                    dx, dz = math.sin(heading), math.cos(heading)
                want = math.atan2(dx, dz)
                diff = (want - heading + math.pi) % (2 * math.pi) - math.pi
                heading += max(-math.radians(15), min(math.radians(15), diff))
                ux, uz = math.sin(heading), math.cos(heading)

                speed = STATE_SPEED.get(cur_state, 70) * speed_mult
                step = speed * dt_ms / 100.0
                stick = (ux * 100, 0.0, uz * 100)
                move_input = (stick[0], stick[2])
                vel = (ux * speed, 0, uz * speed)
                pose = MOVE_STATE_MAP.get(cur_state, 1)
                pos[0] += ux * step
                pos[2] += uz * step

            if now >= afk_jump_at:
                afk_jump_at = now + ANTI_AFK_JUMP_EVERY
                pose = PLAYER_STATE_MAP["jump"]

        facing = (math.sin(heading), 0.0, math.cos(heading))
        rtt = state.rtt_ms if state.rtt_ms is not None else AUTO_MOVE_DEFAULT_RTT
        ack = None
        if AUTO_MOVE_PIGGYBACK_ACK and state.pending_ack is not None:
            ack, state.pending_ack = state.pending_ack, None

        try:
            pkt = await build_player_state_sync_2001(
                key_bytes, mask, random.choice(AUTO_MOVE_MSG_KEYS), state.slot,
                pos, stick, move_input, vel, 0, pose, facing,
                max(1, min(1000, rtt)), int((now - state.session_start) * 1000), ack_order=ack,
            )
            await _udp_send(sock, pkt, (ip, port))
        except Exception:
            pass

        if GLORY_BOOST_ENABLED:
            if now - last_glory_ping >= GLORY_PING_EVERY:
                last_glory_ping = now
                try:
                    ctr = int(now * 1000) & 0xFFFFFFFF
                    p = await build_extra_ping_cmd3(
                        key_bytes, mask, random.choice(GLORY_MSG_KEYS), ctr
                    )
                    await _udp_send(sock, p, (ip, port))
                    move_state.ping_sent[ctr] = now
                    if len(move_state.ping_sent) > 64:
                        cutoff = now - 10.0
                        move_state.ping_sent = {c: t for c, t in move_state.ping_sent.items() if t > cutoff}
                except Exception:
                    pass

            if now - last_action_beacon >= GLORY_ACTION_EVERY:
                last_action_beacon = now
                try:
                    b = await build_action_beacon_2002(
                        key_bytes, mask, random.choice(GLORY_MSG_KEYS),
                        state.slot, pos, action_type=random.choice([1, 2, 3, 4]),
                    )
                    await _udp_send(sock, b, (ip, port))
                except Exception:
                    pass

            if now - last_pos_hb >= GLORY_ACTION_EVERY:
                last_pos_hb = now
                try:
                    hb = await build_position_heartbeat_2003(
                        key_bytes, mask, random.choice(GLORY_MSG_KEYS), state.slot, pos
                    )
                    await _udp_send(sock, hb, (ip, port))
                except Exception:
                    pass

        if await wait(GLORY_TICK_INTERVAL if GLORY_BOOST_ENABLED else AUTO_MOVE_TICK_INTERVAL):
            return


# ==================== UDP SAFE SEND/RECV (uvloop-proof) ====================
async def _udp_send(sock, data: bytes, addr):
    """uvloop-safe UDP send using run_in_executor fallback."""
    try:
        sock.sendto(data, addr)
    except BlockingIOError:
        await asyncio.sleep(0.001)
        try:
            sock.sendto(data, addr)
        except Exception:
            pass
    except Exception:
        pass


async def _udp_recv(sock, timeout: float = 1.0):
    """uvloop-safe UDP recv using run_in_executor."""
    loop = asyncio.get_running_loop()

    def _recv():
        try:
            sock.settimeout(timeout)
            return sock.recvfrom(65535)
        except socket.timeout:
            return None
        except Exception:
            return None

    try:
        return await loop.run_in_executor(None, _recv)
    except Exception:
        return None


# ==================== CRAFTLAND UDP GAMEPLAY ====================
async def play_game_craftland(
    server_ip_port, auth448_pkt1_hex, auth448_pkt2_hex,
    udp_key, match_code, account_id, match_id, match_index,
    map_slot: int = 1, map_code: str = "",
):
    match_start_time = time.time()
    ping_task = None
    move_task = None
    force_move_task = None
    sock = None
    ping_stop = asyncio.Event()
    move_state = MoveState()
    uid_str = str(account_id)
    move_state.owner_uid = uid_str
    completed_cleanly = False

    try:
        ip, port = server_ip_port.split(":")
        port = int(port)
        resolved_ip = await resolve_host_cloudflare(ip)

        loop = asyncio.get_running_loop()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        optimize_udp_socket(sock)
        sock.setblocking(False)

        udp_key_bytes = bytes.fromhex(udp_key)
        nr_layout = (await layouts_from_mask(match_code))[1]

        hello_hex = await build_craftland_hello_packet(
            f"{account_id}_{random.randint(1000, 9999)}", udp_key_bytes, match_code
        )
        join1_hex = await build_craftland_join_packet(1, account_id, match_id, 0, udp_key_bytes, match_code)
        join2_hex = await build_craftland_join_packet(2, account_id, match_id, 1, udp_key_bytes, match_code)

        await _udp_send(sock, bytes.fromhex(hello_hex), (resolved_ip, port))
        phase = "hello"
        phase_ts = time.time()
        auth_sent = False
        local_closed = False
        send_lock = asyncio.Lock()

        ping_task = asyncio.create_task(
            keepalive_ping(sock, resolved_ip, port, udp_key_bytes, match_code, ping_stop, move_state)
        )
        last_activity = time.time()
        ack_top, ack_sent_at = None, 0.0

        print_info(f"[UDP #{match_index}] Connected -> {server_ip_port} (DNS: {resolved_ip})", uid=uid_str)

        async def force_move_after_delay():
            nonlocal move_task
            await asyncio.sleep(12.0)
            if AUTO_MOVE_ENABLED and move_task is None:
                print_warning(f"[MOVE][#{match_index}] Force-starting movement (12s fallback)", uid=uid_str)
                move_task = asyncio.create_task(
                    auto_move_loop(sock, resolved_ip, port, udp_key_bytes, match_code,
                                   move_state, ping_stop, label=f"[#{match_index}]")
                )

        force_move_task = asyncio.create_task(force_move_after_delay())

        async def send_auth448():
            nonlocal phase, auth_sent, move_task, last_activity
            if auth_sent:
                return
            async with send_lock:
                if auth_sent:
                    return
                auth_sent = True
                phase = "in_game"
                last_activity = time.time()
                # === MATCH COUNT: auth dispatch হওয়ার সাথে সাথেই count (Railway-safe) ===
                counted_key = f"{uid_str}:{match_index}"
                if counted_key not in _COUNTED_MATCH_KEYS:
                    _COUNTED_MATCH_KEYS.add(counted_key)
                    try:
                        bot_state.increment_match(uid_str, map_slot=map_slot, map_code=map_code)
                    except Exception as e:
                        print_warning(f"[COUNT] increment_match failed: {e}", uid=uid_str)
                    try:
                        acc_obj = bot_state.account_credentials.get(uid_str)
                        if acc_obj and map_code:
                            async def _send_bg_like(_acc, _map, _uid):
                                await asyncio.sleep(0.5)
                                ok_like, code_like = await send_workshop_like(_acc, _map)
                                if ok_like:
                                    bot_state.total_likes += 1
                                    if _uid in bot_state.accounts:
                                        bot_state.accounts[_uid]["likes"] = bot_state.accounts[_uid].get("likes", 0) + 1
                                    print_success(
                                        f"[LIKE] Real workshop like sent for {_map[:24]}... (HTTP {code_like}) | Total Likes: {bot_state.total_likes}",
                                        uid=_uid,
                                    )
                                else:
                                    print_warning(f"[LIKE] Workshop like skipped/failed (HTTP {code_like})", uid=_uid)
                            asyncio.create_task(_send_bg_like(acc_obj, map_code, uid_str))
                    except Exception:
                        pass
                try:
                    await _udp_send(sock, bytes.fromhex(auth448_pkt1_hex), (resolved_ip, port))
                    await asyncio.sleep(0.6)
                    await _udp_send(sock, bytes.fromhex(auth448_pkt2_hex), (resolved_ip, port))
                    print_success(f"[UDP #{match_index}] JOIN(3043) + AUTH(448) dispatched", uid=uid_str)
                    bot_state.update_status(uid_str, "IN_MATCH", await _get_match_count(uid_str))
                    if AUTO_MOVE_ENABLED and move_task is None:
                        move_task = asyncio.create_task(
                            auto_move_loop(sock, resolved_ip, port, udp_key_bytes, match_code,
                                           move_state, ping_stop, label=f"[#{match_index}]")
                        )
                except Exception as e:
                    print_error(f"[UDP #{match_index}] auth448 error: {e}", uid=uid_str)

        while not local_closed:
            if _GLOBAL_STOP_EVENT.is_set():
                print_info(f"[STOP] UDP #{match_index} halted (global stop)", uid=uid_str)
                break
            if time.time() - match_start_time > CRAFTLAND_MAX_MATCH_DURATION:
                completed_cleanly = True
                break
            try:
                _recv_res = await _udp_recv(sock, timeout=1.0)
                if _recv_res is None:
                    raise asyncio.TimeoutError()
                response, server_addr = _recv_res
                if response:
                    last_activity = time.time()
                    frame = await decode_packet(response, udp_key_bytes, match_code)
                    if not frame:
                        move_state.undecoded += 1
                        oid = await peek_reliable_order(response, udp_key_bytes, match_code)
                        if oid is not None:
                            nxt = (oid + 1) & 0xFFFF
                            fresh_ack = ack_top is None or (((nxt - ack_top) & 0xFFFF) < 0x8000 and nxt != ack_top)
                            if fresh_ack or time.time() - ack_sent_at > 0.25:
                                try:
                                    top_ = nxt if fresh_ack else ack_top
                                    pkt_ = await build_packet(
                                        0x68, nr_layout, 0, 2, None, 1,
                                        top_.to_bytes(2, "little"), udp_key_bytes,
                                    )
                                    await _udp_send(sock, pkt_, server_addr)
                                    ack_top, ack_sent_at = top_, time.time()
                                except Exception:
                                    pass
                        continue

                    move_state.on_server_frame(frame)
                    cmd = frame.get("cmd")
                    order_id = frame.get("orderId")
                    flags = frame.get("flags", 0)

                    if cmd in (103, 107):
                        print_success(f"[UDP #{match_index}] Match completed (cmd={cmd})", uid=uid_str)
                        completed_cleanly = True
                        local_closed = True
                        continue

                    if (flags & 1) and order_id is not None:
                        try:
                            next_expected = (order_id + 1) & 0xFFFF
                            if ack_top is None or ((next_expected - ack_top) & 0xFFFF) < 0x8000:
                                ack_top, ack_sent_at = next_expected, time.time()
                            data_ack = await build_packet(
                                0x68, nr_layout, 0, 2, None, 1,
                                next_expected.to_bytes(2, "little"), udp_key_bytes,
                            )
                            await _udp_send(sock, data_ack, server_addr)
                        except Exception:
                            pass

                    if cmd == 130:
                        print_success(f"[UDP #{match_index}] Loaded into Craftland arena", uid=uid_str)
                        continue

                    ptype = await classify(frame)
                    if ptype == "PING":
                        _, reply = await reply_for(frame, udp_key_bytes, match_code)
                        if reply:
                            await _udp_send(sock, reply, server_addr)
                        continue

                    if phase == "hello" and cmd == 1:
                        phase = "join1"
                        phase_ts = time.time()
                        await _udp_send(sock, bytes.fromhex(join1_hex), (resolved_ip, port))
                    elif phase == "join1" and (cmd == 3045 or (order_id is not None and order_id >= 1)):
                        phase = "join2"
                        phase_ts = time.time()
                        await _udp_send(sock, bytes.fromhex(join2_hex), (resolved_ip, port))
                    elif phase == "join2" and (cmd == 3045 or (order_id is not None and order_id >= 3)):
                        await send_auth448()

            except asyncio.TimeoutError:
                now = time.time()
                if phase == "hello":
                    if now - phase_ts > 5.0:
                        try:
                            await _udp_send(sock, bytes.fromhex(hello_hex), (resolved_ip, port))
                        except Exception:
                            pass
                        phase_ts = now
                    if now - match_start_time > 25.0:
                        print_warning(f"[UDP #{match_index}] Handshake timeout", uid=uid_str)
                        break
                elif phase == "join1":
                    if now - phase_ts > 2.0:
                        try:
                            await _udp_send(sock, bytes.fromhex(join1_hex), (resolved_ip, port))
                        except Exception:
                            pass
                        phase_ts = now
                    if now - match_start_time > 25.0:
                        print_warning(f"[UDP #{match_index}] JOIN1 timeout", uid=uid_str)
                        break
                elif phase == "join2":
                    if now - phase_ts > 2.0:
                        try:
                            await _udp_send(sock, bytes.fromhex(join2_hex), (resolved_ip, port))
                        except Exception:
                            pass
                        phase_ts = now
                    if now - match_start_time > 25.0:
                        await send_auth448()
                elif phase == "in_game":
                    if now - last_activity > CRAFTLAND_MATCH_IDLE_TIMEOUT:
                        print_success(f"[UDP #{match_index}] Match finished cleanly", uid=uid_str)
                        completed_cleanly = True
                        break
                continue
            except BlockingIOError:
                await asyncio.sleep(0.05)
            except Exception:
                await asyncio.sleep(0.5)
                continue

        return f"match #{match_index} finished"
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print_error(f"[UDP #{match_index}] error ({type(e).__name__}): {repr(e)}", uid=uid_str)
        return f"match #{match_index} error"
    finally:
        # Match count & like এখন send_auth448()-এ dispatch-এর সময়ই হয়ে গেছে।
        # এখানে duplicate করা যাবে না।
        ping_stop.set()
        for t in (force_move_task, move_task, ping_task):
            if t:
                t.cancel()
                try:
                    await t
                except (asyncio.CancelledError, Exception):
                    pass
        if sock:
            try:
                sock.close()
            except Exception:
                pass
        remaining = await _dec_match(uid_str)
        total = await _get_total_match_count()
        print_info(f"[UDP #{match_index}] Closed | UID active: {remaining} | Total active: {total}", uid=uid_str)
        try:
            bot_state.update_status(uid_str, "IN_MATCH" if remaining > 0 else "ONLINE", remaining)
        except Exception:
            pass


# ==================== SEQUENTIAL MULTI-MAP GATEWAY LOOP ====================
async def functional_lone_wolf(
    addrs, starter_packet, account_region, client_version,
    key, iv, account_id="", account_data=None, max_reconnects=10,
):
    reconnects = 0
    ip, port = addrs.split(":")
    play_matches: List[asyncio.Task] = []
    no_response_count = 0
    search_attempts = 0
    last_start_time = 0.0
    uid_str = str(account_id)
    consecutive_parse_failures = 0
    map_idx = 0

    current_token = starter_packet
    current_key = key
    current_iv = iv
    current_account_data = account_data

    async def _read_tcp_frames(reader, buf: bytearray, timeout_sec: float = 0.5):
        frames = []
        try:
            chunk = await asyncio.wait_for(reader.read(8192), timeout=timeout_sec)
            if not chunk:
                raise ConnectionError("Connection closed by server")
            buf.extend(chunk)
        except asyncio.TimeoutError:
            return frames
        while len(buf) >= 5:
            plen = int.from_bytes(buf[2:5], "big")
            if plen > 262144:
                buf.clear()
                break
            if len(buf) < 5 + plen:
                break
            frames.append(bytes(buf[:5 + plen]))
            del buf[:5 + plen]
        return frames

    try:
        while True:
            if _GLOBAL_STOP_EVENT.is_set():
                print_info(f"[STOP] {uid_str} worker halted by global stop", uid=uid_str)
                return "stopped"
            writer = None
            try:
                if current_account_data:
                    fresh = None
                    if current_account_data.get("auth_type") == "guest" and current_account_data.get("auth_uid"):
                        fresh = cache_get(str(current_account_data["auth_uid"]))
                    elif current_account_data.get("auth_type") == "token" and current_account_data.get("auth_token"):
                        fresh = cache_get(f"tok_{current_account_data['auth_token'][:20]}")

                    if fresh:
                        current_account_data = fresh
                        current_key = fresh["aes_ak"]
                        current_iv = fresh["iv_i"]
                        current_token = await build_tcp_startup_packet(
                            fresh["account_id"], fresh["token"], fresh["server_time"],
                            current_key, current_iv,
                            region=fresh.get("region", account_region), typ="OnLine",
                        )
                    else:
                        print_warning(f"[GATEWAY] Cache miss for {uid_str} -> triggering re-login", uid=uid_str)
                        if current_account_data.get("auth_uid"):
                            cache_invalidate(str(current_account_data["auth_uid"]))
                        if current_account_data.get("auth_token"):
                            cache_invalidate(f"tok_{current_account_data['auth_token'][:20]}")
                        raise ConnectionError("Cache expired, triggering fresh login")

                resolved_ip = await resolve_host_cloudflare(ip)
                reader, writer = await asyncio.open_connection(resolved_ip, int(port))
                raw_sock = writer.get_extra_info("socket")
                if raw_sock:
                    optimize_tcp_socket(raw_sock)

                writer.write(bytes.fromhex(current_token))
                await writer.drain()

                try:
                    init_ka = await send_keep_alive(account_region, current_key, current_iv)
                    if init_ka and writer and not writer.is_closing():
                        writer.write(init_ka)
                        await asyncio.wait_for(writer.drain(), timeout=3)
                except Exception:
                    pass

                print_success(f"[GATEWAY] TCP Connected for UID {uid_str} (DNS: {resolved_ip})", uid=uid_str)
                nick = bot_state.accounts.get(uid_str, {}).get("nickname", uid_str)
                print_status_box(nick, "ONLINE", uid_str)

                reconnects = 0
                no_response_count = 0
                rx_buf = bytearray()
                own_id = current_account_data.get("account_id") if current_account_data else uid_str
                fallback_room_name = b""

                # Step 1: Drain initial frames briefly
                drain_until = asyncio.get_running_loop().time() + 0.1
                while asyncio.get_running_loop().time() < drain_until:
                    await _read_tcp_frames(reader, rx_buf, 0.1)

                # Step 2: Client info (1d)
                writer.write(craftland_client_info_packet(current_key, current_iv, region=account_region))
                await writer.drain()
                await asyncio.sleep(0.1)

                # Step 3: Preload (0820)
                writer.write(craftland_preload_packet(current_key, current_iv, region=account_region))
                await writer.drain()

                # Step 4: Wait for preload ack (f4 == 32)
                ack_deadline = asyncio.get_running_loop().time() + 2.5
                preload_ok = False
                while not preload_ok and asyncio.get_running_loop().time() < ack_deadline:
                    for frm in await _read_tcp_frames(reader, rx_buf, 0.4):
                        if frm.hex().startswith("0e00"):
                            rf = extract_raw_fields(frm[5:])
                            if rf.get(4) == 32:
                                preload_ok = True
                                print_success(f"[CRAFTLAND] {uid_str} preload ack OK", uid=uid_str)
                                break

                # Step 5: Pick current map in sequential rotation queue (Map 1 -> Map N -> Map 1)
                active_maps = get_maps()
                if not active_maps:
                    active_maps = list(DEFAULT_CRAFTLAND_MAPS)
                map_idx = map_idx % len(active_maps)
                section_num = map_idx + 1
                target_map = active_maps[map_idx]
                raw_map_fallback = target_map.replace("#FREEFIRE", "").split("/")[0]

                bot_state.update_map_progress(uid_str, section_num, target_map)
                bot_state.update_status(uid_str, "SEARCHING", await _get_match_count(uid_str))

                cl_start = await Craftland_Solo_Start_Matchmaking_Packet(
                    current_key, current_iv, own_id,
                    map_code=target_map, region=account_region,
                )
                writer.write(cl_start)
                await writer.drain()
                search_attempts += 1
                last_start_time = asyncio.get_running_loop().time()
                last_hb_time = last_start_time
                print_info(f"[PLAY SECTION {section_num}] {uid_str} -> Target Map: {target_map}", uid=uid_str)

                # Step 6: Heartbeat & Match Loop
                while True:
                    if _GLOBAL_STOP_EVENT.is_set():
                        print_info(f"[STOP] {uid_str} gateway halted (global stop)", uid=uid_str)
                        for m in play_matches:
                            if not m.done():
                                m.cancel()
                        try:
                            writer.close()
                            await writer.wait_closed()
                        except Exception:
                            pass
                        return "stopped"
                    play_matches[:] = [m for m in play_matches if not m.done()]
                    now = asyncio.get_running_loop().time()

                    active_count = await _get_match_count(uid_str)
                    bot_state.update_status(uid_str, "SEARCHING" if active_count == 0 else "IN_MATCH", active_count)

                    if now - last_hb_time >= CRAFTLAND_HEARTBEAT_SEC:
                        writer.write(craftland_heartbeat_packet(current_key, current_iv, region=account_region))
                        await writer.drain()
                        last_hb_time = now

                    if now - last_start_time >= CRAFTLAND_START_RETRY:
                        active_maps = get_maps() or list(DEFAULT_CRAFTLAND_MAPS)
                        map_idx = map_idx % len(active_maps)
                        section_num = map_idx + 1
                        target_map = active_maps[map_idx]
                        bot_state.update_map_progress(uid_str, section_num, target_map)
                        search_attempts += 1
                        cl_start = await Craftland_Solo_Start_Matchmaking_Packet(
                            current_key, current_iv, own_id,
                            map_code=target_map, region=account_region,
                        )
                        writer.write(cl_start)
                        await writer.drain()
                        last_start_time = now
                        print_info(f"[PLAY SECTION {section_num}] {uid_str} -> Retry #{search_attempts} Map: {target_map}", uid=uid_str)

                    frames = await _read_tcp_frames(reader, rx_buf, 0.35)
                    if not frames:
                        no_response_count += 1
                        if no_response_count > 120:
                            print_warning(f"[GATEWAY] Silent timeout ({uid_str}). Reconnecting...", uid=uid_str)
                            raise ConnectionError("Gateway idle timeout")
                        continue

                    no_response_count = 0
                    matched_and_restarting = False

                    for frm in frames:
                        fh = frm.hex()
                        if not fh.startswith("0e00"):
                            continue

                        rf = extract_raw_fields(frm[5:])
                        f4 = rf.get(4)

                        if f4 == 2 and isinstance(rf.get(5), (bytes, bytearray)):
                            try:
                                f5_room = extract_raw_fields(rf[5])
                                if isinstance(f5_room.get(27), (bytes, bytearray)):
                                    f27 = extract_raw_fields(f5_room[27])
                                    if isinstance(f27.get(2), (bytes, bytearray)):
                                        fallback_room_name = bytes(f27[2])
                            except Exception:
                                pass
                            continue

                        if f4 == 16 and isinstance(rf.get(5), (bytes, bytearray)):
                            f5 = extract_raw_fields(rf[5])
                            block_val = f5.get(1)
                            srv_raw = f5.get(2)
                            key_raw = f5.get(3)
                            rc_raw = f5.get(19)
                            rn_raw = f5.get(20)
                            mask_raw = f5.get(42) or rf.get(42)

                            server_ip_port = srv_raw.decode("utf-8", errors="replace").strip() if isinstance(srv_raw, (bytes, bytearray)) else ""
                            if isinstance(key_raw, (bytes, bytearray)):
                                udp_key = key_raw.hex() if len(key_raw) == 16 else key_raw.decode("utf-8", errors="replace").strip()
                            else:
                                udp_key = ""
                            room_code = rc_raw.decode("utf-8", errors="replace").strip() if isinstance(rc_raw, (bytes, bytearray)) else raw_map_fallback
                            room_name_b = bytes(rn_raw) if isinstance(rn_raw, (bytes, bytearray)) else fallback_room_name
                            match_code = ""
                            if isinstance(mask_raw, (bytes, bytearray)):
                                match_code = mask_raw.decode("utf-8", errors="replace").strip()[-5:]
                            elif mask_raw is not None:
                                match_code = str(mask_raw).strip()[-5:]

                            effective_acc_id = rf.get(1) or account_id or own_id

                            if udp_key and match_code and ":" in server_ip_port and block_val:
                                print_match_found(uid_str, server_ip_port, match_code, section_num, target_map)

                                p448_1, p448_2 = await build_craftland_auth448_packet(
                                    udp_key, match_code, effective_acc_id, block_val,
                                    room_code=room_code or raw_map_fallback,
                                    room_name_bytes=room_name_b,
                                    client_version=CRAFTLAND_CLIENT_VERSION,
                                    device_id=CRAFTLAND_DEVICE_ID,
                                )

                                match_index = await _inc_match(uid_str)
                                total = await _get_total_match_count()
                                print_success(f"[CRAFTLAND] UDP task #{match_index} started (Total active: {total})", uid=uid_str)
                                bot_state.update_status(uid_str, "IN_MATCH", match_index)

                                new_match = asyncio.create_task(
                                    play_game_craftland(
                                        server_ip_port, p448_1, p448_2, udp_key, match_code,
                                        effective_acc_id, block_val, match_index,
                                        map_slot=section_num, map_code=target_map,
                                    )
                                )
                                play_matches.append(new_match)
                                consecutive_parse_failures = 0

                                try:
                                    writer.close()
                                    await asyncio.wait_for(writer.wait_closed(), timeout=0.4)
                                except Exception:
                                    pass

                                # Wait until active matches for this UID drop below MAX_PARALLEL_PER_ACCOUNT
                                while await _get_match_count(uid_str) >= MAX_PARALLEL_PER_ACCOUNT:
                                    await asyncio.sleep(0.5)

                                # Advance sequentially to the next map (1 -> 2 -> ... -> N -> 1)
                                active_maps = get_maps() or list(DEFAULT_CRAFTLAND_MAPS)
                                map_idx = (map_idx + 1) % len(active_maps)
                                next_section = map_idx + 1
                                print_info(f"[ROTATION] {uid_str} spawned Map {section_num} -> Next: Map {next_section} in {NEW_MATCH_DELAY}s", uid=uid_str)
                                await asyncio.sleep(NEW_MATCH_DELAY)
                                reconnects = 0
                                matched_and_restarting = True
                                break
                            else:
                                consecutive_parse_failures += 1
                                print_warning(
                                    f"[GATEWAY] Incomplete match packet (#{consecutive_parse_failures}/{MAX_CONSECUTIVE_PARSE_FAILURES})",
                                    uid=uid_str,
                                )
                                if consecutive_parse_failures >= MAX_CONSECUTIVE_PARSE_FAILURES:
                                    if current_account_data:
                                        if current_account_data.get("auth_uid"):
                                            cache_invalidate(str(current_account_data["auth_uid"]))
                                        if current_account_data.get("auth_token"):
                                            cache_invalidate(f"tok_{current_account_data['auth_token'][:20]}")
                                    consecutive_parse_failures = 0

                    if matched_and_restarting:
                        break

            except asyncio.CancelledError:
                for m in play_matches:
                    if not m.done():
                        m.cancel()
                if play_matches:
                    await asyncio.gather(*play_matches, return_exceptions=True)
                play_matches.clear()
                raise
            except Exception as e:
                print_error(f"[GATEWAY] TCP state ({uid_str}): {e}", uid=uid_str)
                play_matches[:] = [m for m in play_matches if not m.done()]
                if writer:
                    try:
                        writer.close()
                        await writer.wait_closed()
                    except Exception:
                        pass
                if "Cache expired" in str(e):
                    break
                reconnects += 1
                if reconnects > max_reconnects:
                    reconnects = 0
                    await asyncio.sleep(3)
                    continue
                await asyncio.sleep(min(reconnects, 2))
    except asyncio.CancelledError:
        for m in play_matches:
            if not m.done():
                m.cancel()
        if play_matches:
            await asyncio.gather(*play_matches, return_exceptions=True)
        play_matches.clear()
        raise


async def informational(addrs, starter_packet, key, iv, region="BD", max_reconnects=3):
    reconnects = 0
    ip, port = addrs.split(":")
    while True:
        writer = None
        ping_task = None
        try:
            resolved_ip = await resolve_host_cloudflare(ip)
            reader, writer = await asyncio.open_connection(resolved_ip, int(port))
            raw_sock = writer.get_extra_info("socket")
            if raw_sock:
                optimize_tcp_socket(raw_sock)

            writer.write(bytes.fromhex(starter_packet))
            await writer.drain()
            reconnects = 0

            try:
                init_ka = await send_keep_alive(region, key, iv)
                if init_ka and writer and not writer.is_closing():
                    writer.write(init_ka)
                    await asyncio.wait_for(writer.drain(), timeout=3)
            except Exception:
                pass

            async def info_keepalive():
                ka_bytes = await send_keep_alive(region, key, iv)
                while True:
                    await asyncio.sleep(5)
                    try:
                        if writer and not writer.is_closing():
                            writer.write(ka_bytes)
                            await writer.drain()
                    except Exception:
                        break

            ping_task = asyncio.create_task(info_keepalive())
            while True:
                data = await reader.read(8192)
                if not data:
                    raise ConnectionError("Connection closed")
        except asyncio.CancelledError:
            if ping_task:
                ping_task.cancel()
            if writer:
                try:
                    writer.close()
                    await writer.wait_closed()
                except Exception:
                    pass
            raise
        except Exception:
            if ping_task:
                ping_task.cancel()
            if writer:
                try:
                    writer.close()
                    await writer.wait_closed()
                except Exception:
                    pass
            reconnects += 1
            await asyncio.sleep(3 if reconnects > max_reconnects else 1)
            if reconnects > max_reconnects:
                reconnects = 0


# ==================== ACCOUNT PROCESSORS ====================
def _register_credentials(account_data: Dict[str, Any]):
    try:
        acc_id = str(account_data["account_id"])
        bot_state.account_credentials[acc_id] = account_data
        if account_data.get("auth_uid"):
            bot_state.account_credentials[str(account_data["auth_uid"])] = account_data
        if account_data.get("auth_token"):
            bot_state.account_credentials[f"tok_{account_data['auth_token'][:20]}"] = account_data
    except Exception:
        pass


async def refresh_account_profile(account_data_or_uid: Any):
    try:
        if isinstance(account_data_or_uid, str):
            uid = str(account_data_or_uid)
            account_data = bot_state.account_credentials.get(uid)
        else:
            account_data = account_data_or_uid
            uid = str(account_data.get("account_id"))
        if not account_data:
            return
        # Ensure guest stub is cleaned up if real account_id exists
        real_id = str(account_data.get("account_id", ""))
        auth_u = str(account_data.get("auth_uid", ""))
        if real_id and auth_u and real_id != auth_u:
            bot_state.accounts.pop(auth_u, None)
        url = account_data.get("server_url")
        token = account_data.get("token")
        release_version = account_data.get("release_version")
        payload = account_data.get("login_payload_data")
        if not (url and token and release_version and payload):
            return
        res = await send_getlogin(payload, url, token, release_version)
        if res:
            res_proto, dict_res = res
            level = int(get_proto_field(dict_res, 6, 1))
            exp = int(get_proto_field(dict_res, 7, 0))
            likes = int(get_proto_field(dict_res, 8, 0))
            nickname = res_proto.nickname or get_proto_field(dict_res, 4, "")

            acc_id = str(account_data["account_id"])
            if exp > 0:
                bot_state.update_exp(acc_id, exp, level)
            if nickname and acc_id in bot_state.accounts:
                bot_state.accounts[acc_id]["nickname"] = nickname
            bot_state.recalc_totals()
            print_info(f"[PROFILE] UID {acc_id} -> LVL {level} | EXP {exp} | Likes {likes}", uid=acc_id)
    except Exception as e:
        print_error(f"[PROFILE] Refresh error: {e}")


async def process_account_uid_pass(uid: str, password: str) -> Optional[Dict[str, Any]]:
    cached = cache_get(uid)
    if cached:
        print_success(f"[CACHE] Hit for UID {uid} from {TOKEN_CACHE_FILE}", uid=uid)
        acc_id = str(cached["account_id"])
        if str(uid) != acc_id:
            bot_state.accounts.pop(str(uid), None)
        bot_state.register_account(
            uid=acc_id,
            nickname=cached.get("nickname", f"Player_{acc_id}"),
            region=cached.get("region", "BD"),
            level=cached.get("level", 1),
            exp=cached.get("exp", 0),
            likes=cached.get("likes", 0),
        )
        _register_credentials(cached)
        return cached

    print_info(f"[LOGIN] Authenticating UID {uid}...", uid=uid)
    async with LOGIN_SEMAPHORE:
        await asyncio.sleep(LOGIN_STAGGER_DELAY)
        try:
            verconfig_res = await version_config()
            if verconfig_res is None:
                print_error(f"[LOGIN] UID {uid} -> version_config failed", uid=uid)
                return None
            release_version, client_version, server_url = verconfig_res

            tokengrant_response = await get_access_token(uid, password)
            if tokengrant_response is None:
                print_error(f"[LOGIN] UID {uid} -> get_access_token failed", uid=uid)
                return None
            open_id, access_token, platform = tokengrant_response

            device_info = get_device_for_account(uid)
            login_payload_data = await build_majorlogin_payload(open_id, access_token, platform, client_version, device_info)
            if login_payload_data is None:
                print_error(f"[LOGIN] UID {uid} -> payload build failed", uid=uid)
                return None

            majorlogin_response = await send_majorlogin(login_payload_data, release_version, server_url)
            if majorlogin_response is None:
                print_error(f"[LOGIN] UID {uid} -> MajorLogin failed", uid=uid)
                return None

            getlogin_result = await send_getlogin(login_payload_data, majorlogin_response.url, majorlogin_response.token, release_version)
            if getlogin_result is None:
                print_error(f"[LOGIN] UID {uid} -> GetLoginData failed", uid=uid)
                return None
            res_proto, dict_res = getlogin_result

            acc_id = str(majorlogin_response.account_id)
            level = int(get_proto_field(dict_res, 6, 1))
            exp = int(get_proto_field(dict_res, 7, 0))
            likes = int(get_proto_field(dict_res, 8, 0))
            nickname = res_proto.nickname or get_proto_field(dict_res, 4, f"Player_{acc_id}")
            region = majorlogin_response.region or get_proto_field(dict_res, 3, "BD")

            func_addr = res_proto.functional_addrs
            info_addr = res_proto.informational_addrs
            if not isinstance(func_addr, str) or ":" not in func_addr:
                func_addr = None
            if not isinstance(info_addr, str) or ":" not in info_addr:
                info_addr = None

            key_val = majorlogin_response.aes_ak
            iv_val = majorlogin_response.iv_i
            if not isinstance(key_val, (bytes, bytearray)) or len(key_val) < 16:
                key_val = AES_KEY
            if not isinstance(iv_val, (bytes, bytearray)) or len(iv_val) < 16:
                iv_val = AES_IV

            # Remove temporary guest UID stub so only the real in-game account & nickname remain
            if str(uid) != acc_id:
                bot_state.accounts.pop(str(uid), None)
            if str(uid) != acc_id:
                bot_state.accounts.pop(str(uid), None)
            bot_state.register_account(uid=acc_id, nickname=nickname, region=region, level=level, exp=exp, likes=0)

            account_data = {
                "account_id": majorlogin_response.account_id,
                "nickname": nickname,
                "region": region,
                "level": level,
                "exp": exp,
                "likes": likes,
                "open_id": open_id,
                "access_token": access_token,
                "platform": str(platform),
                "token": majorlogin_response.token,
                "server_time": majorlogin_response.server_time,
                "aes_ak": key_val,
                "iv_i": iv_val,
                "functional_addrs": func_addr,
                "informational_addrs": info_addr,
                "release_version": release_version,
                "client_version": client_version,
                "server_url": majorlogin_response.url,
                "login_payload_data": login_payload_data,
                "auth_type": "guest",
                "auth_uid": uid,
                "auth_password": password,
            }
            _register_credentials(account_data)
            cache_set(uid, account_data)
            return account_data
        except Exception as e:
            print_error(f"[LOGIN] UID {uid} failed: {e}", uid=uid)
            return None


async def process_account_token(access_token: str) -> Optional[Dict[str, Any]]:
    cache_key = f"tok_{access_token[:20]}"
    cached = cache_get(cache_key)
    if cached:
        print_success("[CACHE] Token loaded from cache")
        acc_id = str(cached["account_id"])
        bot_state.register_account(
            uid=acc_id,
            nickname=cached.get("nickname", f"Player_{acc_id}"),
            region=cached.get("region", "BD"),
            level=cached.get("level", 1),
            exp=cached.get("exp", 0),
            likes=cached.get("likes", 0),
        )
        _register_credentials(cached)
        return cached

    print_info("[LOGIN] Authenticating via Access Token...")
    async with LOGIN_SEMAPHORE:
        try:
            verconfig_res = await version_config()
            if verconfig_res is None:
                return None
            release_version, client_version, server_url = verconfig_res

            url = f"https://100067.connect.garena.com/oauth/token/inspect?token={access_token}"
            hdrs = {
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "close",
                "Content-Type": "application/x-www-form-urlencoded",
                "Host": "100067.connect.garena.com",
                "User-Agent": "GarenaMSDK/4.0.19P4(G011A ;Android 9;en;US;)",
            }
            resp = await client.get(url, headers=hdrs, timeout=10.0)
            data = resp.json()
            if "error" in data:
                return None
            open_id = data.get("open_id")
            platform = data.get("platform", 4)
            if not open_id:
                return None

            device_info = get_device_for_account(open_id)
            login_payload_data = await build_majorlogin_payload(open_id, access_token, str(platform), client_version, device_info)
            if not login_payload_data:
                return None

            majorlogin_response = await send_majorlogin(login_payload_data, release_version, server_url)
            if majorlogin_response is None:
                return None

            getlogin_result = await send_getlogin(
                login_payload_data, majorlogin_response.url, majorlogin_response.token, release_version
            )
            if getlogin_result is None:
                return None

            res_proto, dict_res = getlogin_result
            acc_id = str(majorlogin_response.account_id)
            level = int(get_proto_field(dict_res, 6, 1))
            exp = int(get_proto_field(dict_res, 7, 0))
            likes = int(get_proto_field(dict_res, 8, 0))
            nickname = res_proto.nickname or get_proto_field(dict_res, 4, f"Player_{acc_id}")
            region = majorlogin_response.region or get_proto_field(dict_res, 3, "BD")

            key_val = majorlogin_response.aes_ak
            iv_val = majorlogin_response.iv_i
            if not isinstance(key_val, (bytes, bytearray)) or len(key_val) < 16:
                key_val = AES_KEY
            if not isinstance(iv_val, (bytes, bytearray)) or len(iv_val) < 16:
                iv_val = AES_IV

            bot_state.register_account(uid=acc_id, nickname=nickname, region=region, level=level, exp=exp, likes=likes)

            account_data = {
                "account_id": majorlogin_response.account_id,
                "nickname": nickname,
                "region": region,
                "level": level,
                "exp": exp,
                "likes": likes,
                "open_id": open_id,
                "access_token": access_token,
                "platform": str(platform),
                "token": majorlogin_response.token,
                "server_time": majorlogin_response.server_time,
                "aes_ak": key_val,
                "iv_i": iv_val,
                "functional_addrs": res_proto.functional_addrs or get_proto_field(dict_res, 14),
                "informational_addrs": res_proto.informational_addrs or get_proto_field(dict_res, 32),
                "release_version": release_version,
                "client_version": client_version,
                "server_url": majorlogin_response.url,
                "login_payload_data": login_payload_data,
                "auth_type": "token",
                "auth_token": access_token,
            }
            _register_credentials(account_data)
            cache_set(cache_key, account_data)
            return account_data
        except Exception as e:
            print_error(f"[LOGIN] Token error: {e}")
            return None


async def run_account_worker(account_data: Dict[str, Any], label: str):
    acc_id = str(account_data["account_id"])
    informational_task = None
    exp_task = None
    functional_task = None
    try:
        reg = account_data.get("region", "BD")
        func_addr = account_data.get("functional_addrs")
        info_addr = account_data.get("informational_addrs")

        if not func_addr or not isinstance(func_addr, str) or ":" not in func_addr:
            print_warning(f"[WORKER] No functional gateway address for {acc_id}", uid=acc_id)
            bot_state.update_status(acc_id, "ERROR", error_msg="No functional gateway address")
            while True:
                await asyncio.sleep(60)

        tcp_packet_online = await build_tcp_startup_packet(
            account_data["account_id"], account_data["token"], account_data["server_time"],
            account_data["aes_ak"], account_data["iv_i"], region=reg, typ="OnLine",
        )
        tcp_packet_chat = await build_tcp_startup_packet(
            account_data["account_id"], account_data["token"], account_data["server_time"],
            account_data["aes_ak"], account_data["iv_i"], region=reg, typ="ChaT",
        )

        if info_addr and isinstance(info_addr, str) and ":" in info_addr:
            informational_task = asyncio.create_task(
                informational(info_addr, tcp_packet_chat, account_data["aes_ak"], account_data["iv_i"], region=reg)
            )

        async def exp_refresher():
            while True:
                await asyncio.sleep(90)
                fresh = bot_state.account_credentials.get(acc_id)
                if fresh:
                    await refresh_account_profile(fresh)

        exp_task = asyncio.create_task(exp_refresher())
        functional_task = asyncio.create_task(
            functional_lone_wolf(
                func_addr, tcp_packet_online, account_data["region"],
                account_data["client_version"], account_data["aes_ak"], account_data["iv_i"],
                account_id=acc_id, account_data=account_data,
            )
        )
        await functional_task
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print_error(f"[WORKER] Error for {label}: {e}", uid=acc_id)
    finally:
        for t in (informational_task, exp_task, functional_task):
            if t and not t.done():
                t.cancel()
        for t in (informational_task, exp_task, functional_task):
            if t:
                try:
                    await t
                except (asyncio.CancelledError, Exception):
                    pass


def _begin_login_slot():
    global _PENDING_LOGINS
    _PENDING_LOGINS += 1
    _ALL_LOGINS_READY.clear()


def _end_login_slot():
    global _PENDING_LOGINS
    _PENDING_LOGINS = max(0, _PENDING_LOGINS - 1)
    if _PENDING_LOGINS == 0:
        _ALL_LOGINS_READY.set()


async def account_loop_guest(uid: str, password: str):
    while True:
        try:
            bot_state.ensure_account_stub(uid, "CONNECTING")
            _begin_login_slot()
            try:
                account_data = await asyncio.wait_for(process_account_uid_pass(uid, password), timeout=22.0)
            except asyncio.TimeoutError:
                print_warning(f"[FAST-LOGIN] Timeout for UID {uid} -> instant retry...", uid=uid)
                bot_state.update_status(str(uid), "CONNECTING", error_msg="Retrying login")
                await asyncio.sleep(1.0)
                continue
            finally:
                _end_login_slot()

            if not account_data:
                print_error(f"[LOGIN] Failed for UID {uid}. Retrying in 12s...", uid=uid)
                bot_state.update_status(str(uid), "CONNECTING", error_msg="Auth failed - retrying")
                await asyncio.sleep(12)
                continue

            # Wait up to 12s so all accounts finish logging in together before heavy match traffic starts
            try:
                await asyncio.wait_for(_ALL_LOGINS_READY.wait(), timeout=12.0)
            except asyncio.TimeoutError:
                pass

            await run_account_worker(account_data, uid)
            print_warning(f"[WORKER] Session finished for {uid}. Reconnecting in 1.5s...", uid=uid)
            await asyncio.sleep(1.5)
        except asyncio.CancelledError:
            print_warning(f"[WORKER] Stopped for UID {uid}", uid=uid)
            bot_state.update_status(str(uid), "OFFLINE")
            break
        except Exception as e:
            print_error(f"[WORKER] Exception for UID {uid}: {e}. Retrying in 3s...", uid=uid)
            bot_state.update_status(str(uid), "ERROR", error_msg=str(e))
            await asyncio.sleep(3)


async def account_loop_token(token: str):
    token_label = token[:10]
    while True:
        try:
            bot_state.ensure_account_stub(token_label, "CONNECTING")
            try:
                account_data = await asyncio.wait_for(process_account_token(token), timeout=35.0)
            except asyncio.TimeoutError:
                print_warning(f"[WATCHDOG] Token login timed out ({token_label}...) -> fast retry in 2s...", uid=token_label)
                bot_state.update_status(token_label, "CONNECTING", error_msg="Token login timeout, retrying")
                await asyncio.sleep(2)
                continue

            if not account_data:
                print_error(f"[LOGIN] Token {token_label}... failed. Retrying in 6s...", uid=token_label)
                bot_state.update_status(token_label, "ERROR", error_msg="Token authentication failed")
                await asyncio.sleep(6)
                continue
            bot_state.accounts.pop(token_label, None)
            acc_id = str(account_data["account_id"])
            await run_account_worker(account_data, acc_id)
            print_warning(f"[WORKER] Token session {token_label}... finished. Reconnecting in 2s...", uid=acc_id)
            await asyncio.sleep(2)
        except asyncio.CancelledError:
            print_warning(f"[WORKER] Token worker {token_label}... stopped", uid=token_label)
            bot_state.update_status(token_label, "OFFLINE")
            break
        except Exception as e:
            print_error(f"[WORKER] Token error {token_label}...: {e}. Retrying in 5s...", uid=token_label)
            bot_state.update_status(token_label, "ERROR", error_msg=str(e))
            await asyncio.sleep(5)


def load_accounts() -> List[Dict[str, Any]]:
    data = _safe_read_json(ACCOUNTS_FILE, [])
    if isinstance(data, list):
        return data
    return []


def _purge_account_permanently(uid: str):
    uid_str = str(uid).strip()
    existing = load_accounts()
    filtered = [a for a in existing if str(a.get("uid", "")) != uid_str and str(a.get("token", ""))[:10] != uid_str and str(a.get("token", "")) != uid_str]
    _atomic_write_json(ACCOUNTS_FILE, filtered)

    cred = bot_state.account_credentials.pop(uid_str, None)
    auth_uid = str(cred.get("auth_uid")) if cred and cred.get("auth_uid") else uid_str
    auth_tok = cred.get("auth_token") if cred else None

    cache_invalidate(uid_str)
    if auth_uid != uid_str:
        cache_invalidate(auth_uid)
    if auth_tok:
        cache_invalidate(f"tok_{auth_tok[:20]}")

    for key in {uid_str, auth_uid, (auth_tok[:10] if auth_tok else "")}:
        if not key:
            continue
        w = bot_state.account_workers.pop(key, None)
        if w and not w.done():
            w.cancel()

    bot_state.accounts.pop(uid_str, None)
    bot_state.recalc_totals()


# ==================== WEB DASHBOARD ROUTES & SECURITY ====================
def _get_client_ip(request: web.Request) -> str:
    xff = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    if xff:
        return xff
    return request.remote or "unknown"


def _get_token(request: web.Request) -> str:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:].strip()
    return request.cookies.get(SESSION_COOKIE_NAME, "")


def require_auth(handler):
    async def wrapper(request: web.Request):
        tok = _get_token(request)
        sess = bot_state.get_session(tok)
        if not sess:
            return web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
        request["session"] = sess
        request["token"] = tok
        return await handler(request)
    return wrapper


async def handle_index(request: web.Request) -> web.Response:
    if os.path.exists(TEMPLATE_PATH):
        with open(TEMPLATE_PATH, "r", encoding="utf-8", errors="replace") as f:
            return web.Response(text=f.read(), content_type="text/html", charset="utf-8")
    return web.Response(text="<h1>index.html not found</h1>", content_type="text/html")


async def handle_health(request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "service": APP_TITLE, "uptime": int(time.time() - bot_state.start_time)})


async def handle_login(request: web.Request) -> web.Response:
    ip = _get_client_ip(request)
    if bot_state.is_rate_limited(ip):
        return web.json_response({"ok": False, "error": "Too many failed attempts. Try again in 60s."}, status=429)

    try:
        data = await request.json()
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON payload"}, status=400)

    username = str(data.get("username") or "admin").strip().lower()
    password = str(data.get("password") or "")
    user = verify_login_credentials(username, password)
    if not user:
        bot_state.record_login_failure(ip)
        print_warning(f"[AUTH] Failed login attempt from {ip}")
        return web.json_response({"ok": False, "error": "Invalid credentials"}, status=401)

    bot_state.clear_login_failures(ip)
    tok = bot_state.create_session(user)
    resp = web.json_response({"ok": True, "token": tok, "user": user})
    resp.set_cookie(
        SESSION_COOKIE_NAME,
        tok,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        samesite="Strict",
    )
    print_success(f"[AUTH] {user['username']} signed in from {ip}")
    return resp


@require_auth
async def handle_logout(request: web.Request) -> web.Response:
    bot_state.drop_session(request["token"])
    resp = web.json_response({"ok": True})
    resp.del_cookie(SESSION_COOKIE_NAME)
    return resp


@require_auth
async def handle_me(request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "user": request["session"]["user"]})


@require_auth
async def handle_change_password(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        if not isinstance(data, dict):
            raise ValueError("Invalid JSON")
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

    user = request["session"]["user"]
    ok, msg = change_user_password(
        user.get("username", "admin"),
        str(data.get("old_password", "")),
        str(data.get("new_password", "")),
    )
    return web.json_response({"ok": ok, "error": None if ok else msg, "message": msg})


@require_auth
async def handle_get_maps(request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "maps": get_maps(), "max_slots": MAX_MAP_SLOTS})


@require_auth
async def handle_set_maps(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        if not isinstance(data, dict) or not isinstance(data.get("maps"), list):
            return web.json_response({"ok": False, "error": "maps array is required"}, status=400)
        updated = set_maps([str(x) for x in data["maps"]])
        return web.json_response({"ok": True, "maps": updated})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)


@require_auth
async def handle_get_map_code(request: web.Request) -> web.Response:
    maps = get_maps()
    return web.json_response({"ok": True, "code": maps[0] if maps else "", "maps": maps})


@require_auth
async def handle_set_map_code(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        new_code = set_map_code(str(data.get("code", "")))
        return web.json_response({"ok": True, "code": new_code, "maps": get_maps()})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)


@require_auth
async def handle_accounts_list(request: web.Request) -> web.Response:
    accounts_data = list(bot_state.accounts.values())
    accounts_data.sort(key=lambda x: x.get("matches_played", 0), reverse=True)
    workers_alive = sum(1 for t in bot_state.account_workers.values() if not t.done())
    total_active = await _get_total_match_count()
    return web.json_response({
        "ok": True,
        "accounts": accounts_data,
        "workers": workers_alive,
        "active_matches": total_active,
        "total_matches": bot_state.total_matches,
        "maps": get_maps(),
    })


@require_auth
async def handle_get_stats(request: web.Request) -> web.Response:
    accounts_data = list(bot_state.accounts.values())
    accounts_data.sort(key=lambda x: x.get("matches_played", 0), reverse=True)
    workers_alive = sum(1 for t in bot_state.account_workers.values() if not t.done())
    total_active = await _get_total_match_count()
    online_count = sum(1 for a in accounts_data if a.get("status") in ("ONLINE", "SEARCHING", "IN_MATCH"))
    return web.json_response({
        "ok": True,
        "total_accounts": len(accounts_data),
        "online_accounts": online_count,
        "total_matches": bot_state.total_matches,
        "total_gained_exp": bot_state.total_gained_exp,
        "total_likes": bot_state.total_likes,
        "accounts": accounts_data,
        "maps": get_maps(),
        "logs": bot_state.logs[-100:],
        "uptime": int(time.time() - bot_state.start_time),
        "workers": workers_alive,
        "active_matches": total_active,
    })


@require_auth
async def handle_add_account(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        if not isinstance(data, dict):
            raise ValueError("Invalid JSON")
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

    existing = load_accounts()
    if "uid" in data and "password" in data:
        uid = str(data["uid"]).strip()
        pwd = str(data["password"]).strip()
        if not uid or not pwd:
            return web.json_response({"ok": False, "error": "UID and Password required"}, status=400)
        existing = [a for a in existing if str(a.get("uid")) != uid]
        existing.append({"uid": uid, "password": pwd})
    elif "token" in data and data["token"]:
        tok = str(data["token"]).strip()
        if not tok:
            return web.json_response({"ok": False, "error": "Token required"}, status=400)
        existing = [a for a in existing if a.get("token") != tok]
        existing.append({"token": tok})
    else:
        return web.json_response({"ok": False, "error": "Invalid payload"}, status=400)

    _atomic_write_json(ACCOUNTS_FILE, existing)
    cb = bot_state.refresh_callbacks.get("on_account_added")
    if callable(cb):
        await cb(data)
    print_success(f"[ADD] Account queued: {data.get('uid') or 'Token'}")
    return web.json_response({"ok": True})


@require_auth
async def handle_bulk_add(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        if not isinstance(data, dict):
            raise ValueError("Invalid JSON")
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

    accounts = data.get("accounts") or []
    if not isinstance(accounts, list):
        return web.json_response({"ok": False, "error": "accounts must be a list"}, status=400)

    existing = load_accounts()
    index = {}
    for a in existing:
        if isinstance(a, dict):
            if "uid" in a:
                index[("uid", str(a["uid"]))] = a
            elif "token" in a:
                index[("token", str(a["token"]))] = a

    added = 0
    normalized_list = []
    for acc in accounts:
        if isinstance(acc, str) and (":" in acc or "|" in acc):
            sep = ":" if ":" in acc else "|"
            parts = acc.split(sep, 1)
            acc = {"uid": parts[0].strip(), "password": parts[1].strip()}
        if not isinstance(acc, dict):
            continue
        if acc.get("uid") and acc.get("password"):
            u = str(acc["uid"]).strip()
            p = str(acc["password"]).strip()
            if u and p:
                item = {"uid": u, "password": p}
                index[("uid", u)] = item
                normalized_list.append(item)
                added += 1
        elif acc.get("token"):
            t = str(acc["token"]).strip()
            if t:
                item = {"token": t}
                index[("token", t)] = item
                normalized_list.append(item)
                added += 1

    _atomic_write_json(ACCOUNTS_FILE, list(index.values()))
    cb = bot_state.refresh_callbacks.get("on_account_bulk_added")
    if callable(cb):
        await cb(normalized_list)
    print_success(f"[BULK] {added} accounts added & started")
    return web.json_response({"ok": True, "added": added})


@require_auth
async def handle_delete_account(request: web.Request) -> web.Response:
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)
    uid = str(data.get("uid", "")).strip()
    if not uid:
        return web.json_response({"ok": False, "error": "uid required"}, status=400)

    _purge_account_permanently(uid)
    print_warning(f"[MGMT] Permanently purged account {uid}", uid=uid)
    return web.json_response({"ok": True})


@require_auth
async def handle_remove_failed(request: web.Request) -> web.Response:
    failed_uids = [
        uid for uid, acc in list(bot_state.accounts.items())
        if acc.get("status") in ("ERROR", "FAILED", "OFFLINE")
    ]
    for uid in failed_uids:
        _purge_account_permanently(uid)
    print_warning(f"[MGMT] Purged {len(failed_uids)} failed/offline account(s)")
    return web.json_response({"ok": True, "removed": len(failed_uids), "uids": failed_uids})


@require_auth
async def handle_refresh_account(request: web.Request) -> web.Response:
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)
    uid = str(data.get("uid", "")).strip()
    if not uid:
        return web.json_response({"ok": False, "error": "uid required"}, status=400)
    cb = bot_state.refresh_callbacks.get("on_refresh_account")
    if callable(cb):
        asyncio.create_task(cb(uid))
    return web.json_response({"ok": True})


@require_auth
async def handle_restart_account(request: web.Request) -> web.Response:
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)
    uid = str(data.get("uid", "")).strip()
    if not uid:
        return web.json_response({"ok": False, "error": "uid required"}, status=400)
    cb = bot_state.refresh_callbacks.get("on_account_restart")
    if not callable(cb):
        return web.json_response({"ok": False, "error": "Restart handler not wired"}, status=500)
    result = await cb(uid)
    return web.json_response(result or {"ok": True})


@require_auth
async def handle_restart_all(request: web.Request) -> web.Response:
    cb = bot_state.refresh_callbacks.get("on_accounts_restart_all")
    if not callable(cb):
        return web.json_response({"ok": False, "error": "Restart-all handler not wired"}, status=500)
    result = await cb()
    return web.json_response(result or {"ok": True})


@require_auth
async def handle_logs(request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "logs": bot_state.logs[-200:]})


# ==================== ACCOUNT WORKER SPAWNER (START AGAIN) ====================
async def _spawn_account_worker(uid: str, cred: dict):
    uid_str = str(uid)
    try:
        account_data = None
        if cred.get("auth_type") == "guest" and cred.get("auth_uid"):
            account_data = cache_get(str(cred["auth_uid"]))
        elif cred.get("auth_type") == "token" and cred.get("auth_token"):
            account_data = cache_get(f"tok_{cred['auth_token'][:20]}")

        if not account_data:
            if cred.get("auth_type") == "guest" and cred.get("auth_uid") and cred.get("password"):
                token_result = await get_access_token(cred["auth_uid"], cred["password"])
                if not token_result:
                    print_warning(f"[WORKER] {uid_str} login failed (get_access_token)", uid=uid_str)
                    return
                open_id, access_token, platform = token_result
                device_info = get_device_for_account(cred["auth_uid"])
                encrypted = await build_majorlogin_payload(open_id, access_token, platform, "1.132.9", device_info)
                if not encrypted:
                    return
                res = await send_majorlogin(encrypted, "OB55", "https://loginbp.ppmainecoonghj.com")
                if not res:
                    return
                account_data = {
                    "account_id": res.account_id,
                    "region": res.region or cred.get("region", "BD"),
                    "token": res.token,
                    "server_url": res.url,
                    "server_time": res.server_time,
                    "aes_ak": res.aes_ak,
                    "iv_i": res.iv_i,
                    "release_version": "OB55",
                    "auth_type": "guest",
                    "auth_uid": cred["auth_uid"],
                }
                cache_set(str(cred["auth_uid"]), account_data)
            else:
                print_warning(f"[WORKER] {uid_str} no usable credentials", uid=uid_str)
                return

        bot_state.account_credentials[uid_str] = account_data
        bot_state.ensure_account_stub(uid_str, "CONNECTING")
        # এখানে আপনার functional_lone_wolf কল বসান (নিচের কমেন্টের বদলে)
        # যেমন:
        # starter_packet = await build_tcp_startup_packet(
        #     account_data["account_id"], account_data["token"], account_data["server_time"],
        #     account_data["aes_ak"], account_data["iv_i"],
        #     region=account_data.get("region", "BD"), typ="OnLine",
        # )
        # await functional_lone_wolf(
        #     addrs, starter_packet, account_data.get("region", "BD"), "1.132.9",
        #     account_data["aes_ak"], account_data["iv_i"],
        #     account_id=uid_str, account_data=account_data
        # )
        # উদাহরণ নিচে কমেন্টে দেওয়া আছে — তোমার কোড অনুযায়ী adjust করো।
        # resolved = account_data
        # starter_packet = await build_tcp_startup_packet(
        #     resolved["account_id"], resolved["token"], resolved["server_time"],
        #     resolved["aes_ak"], resolved["iv_i"],
        #     region=resolved.get("region", "BD"), typ="OnLine",
        # )
        # await functional_lone_wolf(
        #     addrs, starter_packet, resolved.get("region", "BD"), "1.132.9",
        #     resolved["aes_ak"], resolved["iv_i"],
        #     account_id=uid_str, account_data=resolved
        # )
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print_error(f"[WORKER] {uid_str} crash: {e}", uid=uid_str)


# ==================== CONTROL ENDPOINTS (4 Buttons + REMOVE ALL) ====================
async def _api_clear_token_cache(request):
    try:
        if os.path.exists(TOKEN_CACHE_FILE):
            os.remove(TOKEN_CACHE_FILE)
        _token_cache_memo.clear()
        global _token_cache_memo_time
        _token_cache_memo_time = 0.0
        print_warning("[CONTROL] token_cache.json cleared by admin")
        return web.json_response({"ok": True, "message": "token_cache.json cleared"})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=500)


async def _api_clear_devices(request):
    try:
        if os.path.exists(DEVICES_FILE):
            os.remove(DEVICES_FILE)
        print_warning("[CONTROL] devices.json cleared by admin")
        return web.json_response({"ok": True, "message": "devices.json cleared"})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=500)


async def _api_offline_all(request):
    try:
        _GLOBAL_STOP_EVENT.set()
        for uid, task in list(bot_state.account_workers.items()):
            if task and not task.done():
                task.cancel()
        for t in list(asyncio.all_tasks()):
            if t is asyncio.current_task():
                continue
            try:
                name = str(t.get_coro())
                if "play_game_craftland" in name or "functional_lone_wolf" in name:
                    t.cancel()
            except Exception:
                pass
        for uid, acc in bot_state.accounts.items():
            acc["status"] = "OFFLINE"
            acc["active_matches"] = 0
            acc["last_updated"] = time.strftime("%H:%M:%S")
        async with _match_counter_lock:
            _active_udp_sessions.clear()
        print_warning("[CONTROL] OFF LINE ALL — all workers stopped, all accounts OFFLINE")
        return web.json_response({"ok": True, "message": "All accounts offline"})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=500)


async def _api_start_again(request):
    try:
        _GLOBAL_STOP_EVENT.clear()
        spawned = 0
        for uid, cred in list(bot_state.account_credentials.items()):
            existing = bot_state.account_workers.get(uid)
            if existing and not existing.done():
                continue
            acc = bot_state.accounts.get(uid, {})
            acc["status"] = "CONNECTING"
            acc["last_updated"] = time.strftime("%H:%M:%S")
            try:
                task = asyncio.create_task(_spawn_account_worker(uid, cred))
                bot_state.account_workers[uid] = task
                spawned += 1
            except Exception as e:
                print_error(f"[START_AGAIN] Failed spawn {uid}: {e}", uid=uid)
        print_success(f"[CONTROL] START AGAIN — {spawned} worker(s) restarted")
        return web.json_response({"ok": True, "message": f"{spawned} workers started"})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=500)


async def _api_remove_all_accounts(request):
    try:
        _GLOBAL_STOP_EVENT.set()
        for uid, task in list(bot_state.account_workers.items()):
            if task and not task.done():
                task.cancel()
        bot_state.account_workers.clear()
        for t in list(asyncio.all_tasks()):
            if t is asyncio.current_task():
                continue
            try:
                name = str(t.get_coro())
                if "play_game_craftland" in name or "functional_lone_wolf" in name:
                    t.cancel()
            except Exception:
                pass
        bot_state.accounts.clear()
        bot_state.account_credentials.clear()
        bot_state.account_workers.clear()
        async with _match_counter_lock:
            _active_udp_sessions.clear()
            _match_counters.clear()
        for f in (ACCOUNTS_FILE, TOKEN_CACHE_FILE, DEVICES_FILE):
            try:
                if os.path.exists(f):
                    os.remove(f)
            except Exception:
                pass
        _token_cache_memo.clear()
        global _token_cache_memo_time
        _token_cache_memo_time = 0.0
        print_warning("[CONTROL] REMOVE ALL ACCOUNTS — everything cleared, system halted")
        return web.json_response({"ok": True, "message": "All accounts removed, system halted"})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=500)


async def start_web_dashboard(host: str = WEB_HOST, port: int = WEB_PORT):
    app = web.Application(client_max_size=4 * 1024 * 1024)

    # ==================== GOLDEN CONTROL BAR AUTO-INJECT MIDDLEWARE ====================
    GOLDEN_BAR_HTML = """
<style>
#agsGoldenBar{position:fixed!important;top:76px!important;left:50%!important;transform:translateX(-50%)!important;z-index:35!important;display:flex!important;gap:8px!important;justify-content:center!important;align-items:center!important;padding:6px 12px!important;background:transparent!important;backdrop-filter:none!important;border:1px solid rgba(56,189,248,0.28)!important;border-radius:999px!important;box-shadow:0 0 16px rgba(0,163,255,0.16)!important;flex-wrap:wrap!important;visibility:visible!important;opacity:1!important;}
#agsGoldenBar .ags-ctrl-btn{position:relative!important;display:inline-flex!important;align-items:center!important;gap:6px!important;padding:6px 13px!important;font-family:'JetBrains Mono','Segoe UI',monospace!important;font-size:10.5px!important;font-weight:700!important;letter-spacing:0.6px!important;text-transform:uppercase!important;color:#7dd3fc!important;cursor:pointer!important;user-select:none!important;border-radius:999px!important;background:rgba(9,21,43,0.32)!important;backdrop-filter:blur(8px)!important;border:1px solid rgba(56,189,248,0.45)!important;transition:all 0.22s ease!important;box-shadow:0 0 10px rgba(0,163,255,0.22),inset 0 0 8px rgba(56,189,248,0.08)!important;text-shadow:0 0 8px rgba(56,189,248,0.55)!important;white-space:nowrap!important;}
#agsGoldenBar .ags-ctrl-btn:hover{background:rgba(0,163,255,0.22)!important;border-color:#38bdf8!important;color:#e0f2fe!important;transform:translateY(-1px)!important;box-shadow:0 0 18px rgba(56,189,248,0.55),inset 0 0 12px rgba(56,189,248,0.18)!important;text-shadow:0 0 12px rgba(56,189,248,0.9)!important;}
#agsGoldenBar .ags-dot{width:6px!important;height:6px!important;border-radius:50%!important;background:#38bdf8!important;box-shadow:0 0 8px #38bdf8,0 0 14px #00a3ff!important;}
#agsGoldenBar .ags-ctrl-danger{color:#fecaca!important;background:rgba(239,68,68,0.12)!important;border-color:rgba(248,113,113,0.5)!important;box-shadow:0 0 10px rgba(239,68,68,0.22)!important;text-shadow:0 0 8px rgba(248,113,113,0.5)!important;}
#agsGoldenBar .ags-ctrl-danger:hover{background:rgba(239,68,68,0.28)!important;border-color:#f87171!important;color:#ffffff!important;box-shadow:0 0 16px rgba(248,113,113,0.5)!important;}
#agsGoldenBar .ags-ctrl-danger .ags-dot{background:#f87171!important;box-shadow:0 0 8px #ef4444!important;}
</style>
<div id="agsGoldenBar">
  <button class="ags-ctrl-btn" data-action="clear-token"><span class="ags-dot"></span>CLEAR TOKEN</button>
  <button class="ags-ctrl-btn" data-action="clear-devices"><span class="ags-dot"></span>CLEAR DEVICES</button>
  <button class="ags-ctrl-btn" data-action="offline-all"><span class="ags-dot"></span>OFF LINE ALL</button>
  <button class="ags-ctrl-btn" data-action="start-again"><span class="ags-dot"></span>START AGAIN</button>
  <button class="ags-ctrl-btn ags-ctrl-danger" data-action="remove-all"><span class="ags-dot"></span>REMOVE ALL ACCOUNTS</button>
</div>
<script>
(function(){
  if (window.__agsGoldenBarBound) return;
  window.__agsGoldenBarBound = true;
  const urls={'clear-token':'/api/control/clear-token','clear-devices':'/api/control/clear-devices','offline-all':'/api/control/offline-all','start-again':'/api/control/start-again','remove-all':'/api/control/remove-all-accounts'};
  document.addEventListener('click', async function(e){
    const btn = e.target.closest && e.target.closest('#agsGoldenBar .ags-ctrl-btn');
    if(!btn) return;
    if(!confirm('Are you sure? Action: '+btn.dataset.action)) return;
    const orig = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span class="ags-dot"></span>WORKING...';
    try{
      const res = await fetch(urls[btn.dataset.action], {method:'POST',headers:{'Content-Type':'application/json'}});
      const data = await res.json().catch(()=>({ok:res.ok}));
      if(res.ok && data.ok){ btn.innerHTML='<span class="ags-dot"></span>✔ DONE'; }
      else { btn.innerHTML='<span class="ags-dot"></span>✖ FAILED'; }
    }catch(err){ btn.innerHTML='<span class="ags-dot"></span>✖ ERROR'; }
    setTimeout(()=>{ btn.innerHTML=orig; btn.disabled=false; }, 1800);
  });
})();
</script>
"""

    @web.middleware
    async def golden_bar_middleware(request, handler):
        resp = await handler(request)
        ct = resp.headers.get("Content-Type", "")
        if "text/html" in ct and hasattr(resp, "text"):
            try:
                html = resp.text
                # Avoid duplicate injection if already present in index.html
                if "agsGoldenBar" not in html and "agsControlBar" not in html:
                    if "</body>" in html.lower():
                        idx = html.lower().rfind("</body>")
                        html = html[:idx] + GOLDEN_BAR_HTML + html[idx:]
                    else:
                        html += GOLDEN_BAR_HTML
                    return web.Response(
                        text=html,
                        status=resp.status,
                        content_type="text/html",
                        headers={k: v for k, v in resp.headers.items() if k.lower() not in ("content-length", "content-type")}
                    )
            except Exception as e:
                print_error(f"[MW] Golden bar inject failed: {e}")
        return resp

    app.middlewares.append(golden_bar_middleware)
    app.router.add_get("/", handle_index)
    app.router.add_post("/api/control/clear-token", _api_clear_token_cache)
    app.router.add_post("/api/control/clear-devices", _api_clear_devices)
    app.router.add_post("/api/control/offline-all", _api_offline_all)
    app.router.add_post("/api/control/start-again", _api_start_again)
    app.router.add_post("/api/control/remove-all-accounts", _api_remove_all_accounts)
    app.router.add_get("/index.html", handle_index)
    app.router.add_get("/api/health", handle_health)

    app.router.add_post("/api/login", handle_login)
    app.router.add_get("/api/me", handle_me)
    app.router.add_post("/api/change-password", handle_change_password)

    app.router.add_get("/api/maps", handle_get_maps)
    app.router.add_post("/api/maps", handle_set_maps)
    app.router.add_get("/api/map-code", handle_get_map_code)
    app.router.add_post("/api/map-code", handle_set_map_code)

    app.router.add_get("/api/accounts", handle_accounts_list)
    app.router.add_get("/api/stats", handle_get_stats)
    app.router.add_post("/api/account/add", handle_add_account)
    app.router.add_post("/api/account/delete", handle_delete_account)
    app.router.add_post("/api/accounts/remove-failed", handle_remove_failed)
    app.router.add_post("/api/account/refresh", handle_refresh_account)
    app.router.add_post("/api/accounts/bulk", handle_bulk_add)
    app.router.add_post("/api/account/restart", handle_restart_account)
    app.router.add_post("/api/accounts/restart-all", handle_restart_all)
    app.router.add_get("/api/logs", handle_logs)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    await site.start()
    print_success(f"[WEB] Dashboard active at http://{host}:{port}")
    return runner


# ==================== MAIN ORCHESTRATOR ====================
async def main():
    load_settings()

    print_colored("╔══════════════════════════════════════════════════════════════╗", Colors.CYAN)
    print_colored(f"║  {APP_TITLE:<58}  ║", Colors.GREEN + Colors.BOLD)
    print_colored(f"║  {ORG_NAME}  •  {DEV_CREDIT:<42}  ║", Colors.BRIGHT_WHITE)
    print_colored("╚══════════════════════════════════════════════════════════════╝", Colors.CYAN)
    print_info(f"Binding Web Server on {WEB_HOST}:{WEB_PORT}")
    print_info(f"Active Map Rotation Queue: {len(get_maps())} map(s) loaded")
    print_info(f"Concurrency Pool: 15 parallel logins | HTTPX 200 max connections")

    await start_web_dashboard(host=WEB_HOST, port=WEB_PORT)

    async def on_account_added_handler(data: Dict[str, Any]):
        if not data:
            return
        if data.get("token"):
            t = str(data["token"]).strip()
            key = t[:10]
            if key not in bot_state.account_workers or bot_state.account_workers[key].done():
                bot_state.account_workers[key] = asyncio.create_task(account_loop_token(t))
        elif data.get("uid") and data.get("password"):
            u = str(data["uid"]).strip()
            p = str(data["password"]).strip()
            if u not in bot_state.account_workers or bot_state.account_workers[u].done():
                bot_state.account_workers[u] = asyncio.create_task(account_loop_guest(u, p))

    async def on_account_bulk_added_handler(accounts: List[Dict[str, Any]]):
        for data in accounts:
            stub_id = str(data.get("uid") or (data.get("token", "")[:10] if data.get("token") else "")).strip()
            if stub_id:
                bot_state.ensure_account_stub(stub_id, "CONNECTING")
            await on_account_added_handler(data)

    async def on_refresh_account_handler(uid: str):
        await refresh_account_profile(uid)

    async def on_account_restart_handler(uid: str):
        uid = str(uid).strip()
        account_data = bot_state.account_credentials.get(uid)
        auth_uid = account_data.get("auth_uid") if account_data else None
        auth_token = account_data.get("auth_token") if account_data else None
        auth_password = account_data.get("auth_password") if account_data else None

        if not auth_uid and not auth_token:
            for acc in load_accounts():
                if str(acc.get("uid")) == uid:
                    auth_uid = acc["uid"]
                    auth_password = acc.get("password")
                    break
                if acc.get("token") and acc["token"][:10] == uid:
                    auth_token = acc["token"]
                    break

        for k in {uid, str(auth_uid or ""), (f"tok_{auth_token[:20]}" if auth_token else ""), (auth_token[:10] if auth_token else "")}:
            if not k:
                continue
            w = bot_state.account_workers.pop(k, None)
            if w and not w.done():
                w.cancel()

        await asyncio.sleep(0.3)
        if auth_token:
            bot_state.account_workers[auth_token[:10]] = asyncio.create_task(account_loop_token(auth_token))
        elif auth_uid and auth_password:
            bot_state.account_workers[str(auth_uid)] = asyncio.create_task(account_loop_guest(str(auth_uid), str(auth_password)))
        else:
            return {"ok": False, "error": "Credentials not found"}
        return {"ok": True}

    async def on_accounts_restart_all_handler():
        accounts = load_accounts()
        restarted = 0
        for acc in accounts:
            if acc.get("token"):
                tok = str(acc["token"]).strip()
                key = tok[:10]
                w = bot_state.account_workers.pop(key, None)
                if w and not w.done():
                    w.cancel()
                bot_state.account_workers[key] = asyncio.create_task(account_loop_token(tok))
                restarted += 1
            elif acc.get("uid") and acc.get("password"):
                u = str(acc["uid"]).strip()
                p = str(acc["password"]).strip()
                w = bot_state.account_workers.pop(u, None)
                if w and not w.done():
                    w.cancel()
                bot_state.account_workers[u] = asyncio.create_task(account_loop_guest(u, p))
                restarted += 1
        return {"ok": True, "restarted": restarted}

    bot_state.refresh_callbacks["on_account_added"] = on_account_added_handler
    bot_state.refresh_callbacks["on_account_bulk_added"] = on_account_bulk_added_handler
    bot_state.refresh_callbacks["on_refresh_account"] = on_refresh_account_handler
    bot_state.refresh_callbacks["on_account_restart"] = on_account_restart_handler
    bot_state.refresh_callbacks["on_accounts_restart_all"] = on_accounts_restart_all_handler

    accounts = load_accounts()
    if not accounts:
        print_warning(f"No accounts in {ACCOUNTS_FILE}. Add accounts from the dashboard.")
    for acc in accounts:
        try:
            stub_id = str(acc.get("uid") or (acc.get("token", "")[:10] if acc.get("token") else "")).strip()
            if stub_id:
                bot_state.ensure_account_stub(stub_id, "CONNECTING")
            await on_account_added_handler(acc)
        except Exception as e:
            print_error(f"[STARTUP] Failed to launch worker: {e}")

    async def alive_watchdog_loop():
        """Ensures every configured account stays alive and never gets stuck in CONNECTING/ERROR."""
        stub_seen_at: Dict[str, float] = {}
        while True:
            await asyncio.sleep(12.0)
            try:
                now = time.time()
                saved_accs = load_accounts()

                # 1. Respawn any missing or finished workers from accounts.json
                for acc in saved_accs:
                    if acc.get("token"):
                        tok = str(acc["token"]).strip()
                        key = tok[:10]
                        if key and (key not in bot_state.account_workers or bot_state.account_workers[key].done()):
                            print_info(f"[WATCHDOG] Reviving token worker {key}...")
                            bot_state.account_workers[key] = asyncio.create_task(account_loop_token(tok))
                    elif acc.get("uid") and acc.get("password"):
                        u = str(acc["uid"]).strip()
                        p = str(acc["password"]).strip()
                        if u and p and (u not in bot_state.account_workers or bot_state.account_workers[u].done()):
                            print_info(f"[WATCHDOG] Reviving guest worker UID {u}...", uid=u)
                            bot_state.account_workers[u] = asyncio.create_task(account_loop_guest(u, p))

                # 2. Unstick any account trapped in CONNECTING or ERROR for more than 45 seconds
                for acc in saved_accs:
                    u = str(acc.get("uid", "")).strip()
                    p = str(acc.get("password", "")).strip()
                    if not (u and p):
                        continue
                    stub = bot_state.accounts.get(u)
                    if stub and stub.get("status") == "CONNECTING":
                        first_seen = stub_seen_at.setdefault(u, now)
                        if (now - first_seen) > 90.0:
                            stub_seen_at[u] = now
                            print_warning(f"[WATCHDOG] UID {u} stuck in CONNECTING >90s -> restarting worker...", uid=u)
                            old_w = bot_state.account_workers.pop(u, None)
                            if old_w and not old_w.done():
                                old_w.cancel()
                            await asyncio.sleep(0.3)
                            bot_state.account_workers[u] = asyncio.create_task(account_loop_guest(u, p))
                    else:
                        stub_seen_at.pop(u, None)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print_error(f"[WATCHDOG] Loop error: {e}")

    watchdog_task = asyncio.create_task(alive_watchdog_loop())

    try:
        while True:
            await asyncio.sleep(1)
            dead = [k for k, t in bot_state.account_workers.items() if t.done()]
            for k in dead:
                bot_state.account_workers.pop(k, None)
    except (KeyboardInterrupt, asyncio.CancelledError):
        watchdog_task.cancel()
        print_warning("[STOP] Gracefully shutting down all workers...")
        for t in list(bot_state.account_workers.values()):
            if not t.done():
                t.cancel()
        if bot_state.account_workers:
            await asyncio.gather(*bot_state.account_workers.values(), return_exceptions=True)
        await client.aclose()
        print_success("[STOP] All sessions closed.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_warning("Stopped by user.")
