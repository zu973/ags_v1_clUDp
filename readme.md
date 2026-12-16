<div align="center">

<!-- CYBER-PANDA HERO BANNER -->
<svg width="220" height="220" viewBox="0 0 260 260" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <radialGradient id="navyGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#00a3ff" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#09152b" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="visorGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00a3ff"/>
      <stop offset="50%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#00a3ff"/>
    </linearGradient>
  </defs>
  <circle cx="130" cy="130" r="118" fill="url(#navyGlow)"/>
  <circle cx="64" cy="64" r="30" fill="#09152b" stroke="#38bdf8" stroke-width="3"/>
  <circle cx="196" cy="64" r="30" fill="#09152b" stroke="#38bdf8" stroke-width="3"/>
  <circle cx="64" cy="64" r="14" fill="#00a3ff" fill-opacity="0.25"/>
  <circle cx="196" cy="64" r="14" fill="#00a3ff" fill-opacity="0.25"/>
  <rect x="44" y="54" width="172" height="154" rx="74" fill="#0d1b36" stroke="#38bdf8" stroke-width="3.5"/>
  <rect x="64" y="102" width="132" height="44" rx="22" fill="#04060b" stroke="url(#visorGrad)" stroke-width="3"/>
  <circle cx="98" cy="124" r="11" fill="#00a3ff"/>
  <circle cx="162" cy="124" r="11" fill="#00a3ff"/>
  <circle cx="101" cy="121" r="4" fill="#e0f2fe"/>
  <circle cx="165" cy="121" r="4" fill="#e0f2fe"/>
  <ellipse cx="130" cy="160" rx="10" ry="6" fill="#38bdf8"/>
  <path d="M118 174 Q130 184 142 174" stroke="#38bdf8" stroke-width="3" stroke-linecap="round" fill="none"/>
  <path d="M40 120 Q40 42 130 42 Q220 42 220 120" stroke="#00a3ff" stroke-width="3" stroke-dasharray="6 4" fill="none"/>
  <text x="130" y="238" text-anchor="middle" fill="#38bdf8" font-family="monospace" font-size="11" letter-spacing="3">AGS // CYBER PANDA</text>
</svg>

# 🐼 AGS CRAFTLAND UDP
### **Next-Gen High-Concurrency Craftland Automation Engine & Real-Time Telemetry Suite**

[![Developer](https://img.shields.io/badge/Developer-%40ags__atif-00a3ff?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/ags_atif)
[![Python](https://img.shields.io/badge/Python-3.11%2B-38bdf8?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Engine](https://img.shields.io/badge/Async_Core-uvloop_%2B_asyncio-22c55e?style=for-the-badge)](#)
[![Cloud Ready](https://img.shields.io/badge/Deploy-Railway_Ready-c084fc?style=for-the-badge&logo=railway&logoColor=white)](#)

---

*Engineered from the ground up with ultra-low-latency asynchronous networking, custom TEA/AES cryptographic pipelines, RUDP protocol emulation, and an obsidian-glass telemetry web dashboard.*

</div>

---

## ⚡ Why AGS CRAFTLAND UDP is Unmatched

Unlike conventional single-threaded scripts that lag, drop packets, or get stuck in infinite loading states, **AGS CRAFTLAND UDP** is built like a bare-metal game networking engine:

| Feature | Engine Capability |
| :--- | :--- |
| 🚀 **Hyper-Concurrency Core** | Powered by `asyncio` + `uvloop` (on Linux/Railway) with `TCP_NODELAY`, `128KB` UDP socket buffers, and a `200`-connection `HTTPX` pool. |
| 🔐 **Military-Grade Packet Crypto** | Full implementation of **AES-CBC**, custom **16-round TEA-CBC** stream encryption, `CRC7` checksums, ZigZag/ULEB128 varint encoding, and dynamic header mask parsing. |
| 🌐 **Cloudflare Zero-Latency DNS** | Built-in direct UDP DNS resolver (`1.1.1.1` / `1.0.0.1`) with in-memory TTL caching to bypass ISP DNS throttling and resolve game gateways in milliseconds. |
| 🗺️ **Sequential 10-Map Rotation** | Automated queue engine that cycles smoothly through up to **10 Craftland Map Codes** (`Map 01` → `Map 10` → `Loop`), tracking per-map match matrices in real time. |
| 🎮 **Smart Anti-AFK & Physics Sync** | Realistic in-match movement simulator (`2001` State Sync, `2002` Action Beacon, `2003` Position Heartbeat) with dynamic speed multipliers, circular/chase vectors, and jump triggers. |
| ❤️ **Automated Workshop Like Engine** | Dispatches authentic encrypted `SendWorkshopLike` protobuf payloads upon match completion to boost map engagement automatically. |
| 🛡️ **Self-Healing Watchdog** | Continuously monitors all worker tasks every `12s`—automatically reviving dropped sessions, refreshing expired tokens, and unsticking stalled connections. |

---

## 🧠 How the Engine Works (Architecture Pipeline)

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                     AGS CRAFTLAND UDP // ARCHITECTURE                        │
└──────────────────────────────────────────────────────────────────────────────┘
                                       │
       ┌───────────────────────────────┴───────────────────────────────┐
       ▼                                                               ▼
┌──────────────────────────────┐                                ┌──────────────────────────────┐
│   1. TURBO AUTH & CACHE      │                                │   5. TELEMETRY DASHBOARD     │
│  • 15-Slot Login Semaphore   │                                │  • Obsidian Cyber-Panda UI   │
│  • OAuth + MajorLogin Proto  │                                │  • Live Log Stream & Filters │
│  • 20-Min Token Cache TTL    │                                │  • Bulk UID:PASS / JSON Drop │
└──────────────┬───────────────┘                                └──────────────▲───────────────┘
               │                                                               │
               ▼                                                               │
┌──────────────────────────────┐     ┌──────────────────────────────┐          │
│   2. TCP GATEWAY & ROTATION  │────▶│   3. RUDP / TEA ARENA ENGINE │──────────┘
│  • Cloudflare 1.1.1.1 DNS    │     │  • HELLO → JOIN(3043) → 448  │
│  • Preload (0820) + Ack      │     │  • 2001/2002/2003 Move Sync  │
│  • Map 01 → Map 10 Queue     │     │  • Auto Workshop Like API    │
└──────────────────────────────┘     └──────────────────────────────┘
```

### Step-by-Step Execution Flow:
1. **Turbo Synchronized Login:** Up to `15` accounts authenticate concurrently using randomized Android hardware profiles (`devices.json`), caching session keys (`aes_ak` & `iv_i`) in `token_cache.json` to eliminate redundant login overhead.
2. **Gateway Handshake & Matchmaking:** Connects via optimized TCP sockets (`TCP_NODELAY`), sends client telemetry (`1d`), completes preload (`0820`), and dispatches the Craftland matchmaking packet for the active map slot.
3. **UDP / RUDP Arena Execution:** Once a match server (`IP:PORT` + dynamic `5-digit` header mask) is assigned, the engine opens a non-blocking UDP socket, completes the `HELLO` → `JOIN(3043)` → `AUTH(448)` handshake, and runs live physics/movement packets until match completion (`cmd 103/107`).
4. **Reward & Next-Map Loop:** Increments match/EXP telemetry, triggers the Workshop Like request, and advances seamlessly to the next map slot in the rotation.

---

## 🖥️ Cyber-Panda Web Dashboard

Access the built-in web control center on port `8080` (or your Railway public domain) protected by a rate-limited authentication gate:

* **01 // AGS UDP:** Live KPI overview (Online Accounts, Active Matches, Total Matches, Total Likes) with interactive cursor-tracking Cyber-Panda HUD.
* **02 // LIVE CONSOL:** Real-time color-coded telemetry stream with instant filtering (`ALL`, `INFO`, `OK`, `WARN`, `ERR`, `MATCH FOUND`).
* **03 // ACCOUNTS:** Scrollable live fleet monitor with search filtering and one-click UID copy.
* **04 // MATCH HISTORY:** Detailed `M1`–`M10` per-account rotation matrix.
* **05 // FULL DB:** Global aggregated analytics and system uptime tracker.
* **06 // MAP ADD:** Configure and hot-reload up to 10 Craftland map codes without restarting the engine.
* **07 // ACCOUNT ADD:** Instant bulk importer supporting `.json`, `.txt`, and direct `UID:PASSWORD` paste.
* **08 // MANAGEMENT:** Health & recovery deck to restart individual workers, restart all, or purge failed accounts.

---

## ☁️ Quick Deploy on Railway

1. Push all project files (`app.py`, `index.html`, `nixpacks.toml`, `requirements.txt`, `settings.json`, `users.json`, `thunderFF_pb2.py`, `message_ids.py`) to a **Private GitHub Repository**.
2. Create a **New Project** on [Railway](https://railway.app) → **Deploy from GitHub repo**.
3. *(Optional)* Add an environment variable `AGS_ADMIN_PASSWORD` in Railway's **Variables** tab to set your custom dashboard password.
4. Go to **Settings → Networking → Public Networking** and click **Generate Domain** (Port `8080`).
5. Open your generated URL, sign in with `admin` and your password, and launch your workers!

---

## 📁 Project Structure

```text
├── app.py              # Core Async UDP/TCP Engine, Crypto, Watchdog & Web API
├── index.html          # Cyber-Panda Obsidian Glass Web Dashboard
├── nixpacks.toml       # Railway Python 3.11 & Dependency Build Config
├── requirements.txt    # High-Performance Python Packages (uvloop, aiohttp, etc.)
├── settings.json       # Active 10-Slot Craftland Map Rotation Queue
├── users.json          # Dashboard Admin Credentials
├── thunderFF_pb2.py    # Compiled Protobuf Definitions
└── message_ids.py      # RUDP / UDP Protocol Opcode Dictionary
```

---

<div align="center">

### 👑 Exclusively Developed & Engineered By
## **[@ags_atif](https://t.me/ags_atif)**

*All rights reserved. Built with precision, speed, and zero compromise.*

</div>