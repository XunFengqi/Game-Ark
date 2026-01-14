import requests
import json
import datetime
import sys
import io
import time
import random
import os

# Set stdout encoding to UTF-8 for console compatibility
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ==========================================
# [SYSTEM] Path & Configuration Initialization
# ==========================================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)
CONFIG_PATH = os.path.join(ROOT_DIR, "config.json")
OUTPUT_DIR = os.path.join(ROOT_DIR, "output")

# Ensure output directory exists
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

# Load configuration from JSON
try:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)
        API_KEY = config.get("api_key")
        STEAM_ID = config.get("steam_id")
        FAMILY_SHARE_IDS = config.get("family_share_ids", [])
        
        if not API_KEY or not STEAM_ID:
            raise ValueError("Missing API_KEY or STEAM_ID in config.json")
            
except FileNotFoundError:
    print(f"[FATAL] Config file not found at: {CONFIG_PATH}")
    sys.exit(1)
except Exception as e:
    print(f"[FATAL] Configuration load failed: {str(e)}")
    sys.exit(1)

# ==========================================
# [CORE] API Utility Functions
# ==========================================

def get_game_schema(appid):
    """
    Retrieve game metadata (Name, Icon) via Store or Schema API.
    Fallback to generic naming if fetch fails.
    """
    # Strategy 1: Storefront API (Better metadata)
    try:
        store_url = f"https://store.steampowered.com/api/appdetails?appids={appid}"
        res = requests.get(store_url, timeout=5)
        if res.status_code == 200:
            data = res.json()
            if data[str(appid)]['success']:
                game_data = data[str(appid)]['data']
                return {
                    "name": game_data['name'],
                    "icon": "", 
                    "header_image": game_data['header_image']
                }
    except Exception:
        pass

    # Strategy 2: UserStats Schema API
    try:
        url = f"http://api.steampowered.com/ISteamUserStats/GetSchemaForGame/v2/?key={API_KEY}&appid={appid}&l=schinese"
        res = requests.get(url, timeout=5)
        if res.status_code == 200:
            data = res.json()
            game_params = data.get('game', {})
            return {
                "name": game_params.get('gameName', f"AppID {appid}"),
                "icon": "", 
                "header_image": f"https://steamcdn-a.akamaihd.net/steam/apps/{appid}/header.jpg"
            }
    except Exception:
        pass
    
    # Fallback
    return {
        "name": f"Unknown Game ({appid})", 
        "icon": "", 
        "header_image": f"https://steamcdn-a.akamaihd.net/steam/apps/{appid}/header.jpg"
    }

def get_achievement_details(appid):
    """
    Fetch player achievement status and map to localized schema.
    Returns: (completion_rate, details_list)
    """
    # 1. Fetch Schema (Map internal ID to Display Name)
    schema_map = {}
    try:
        s_url = f"http://api.steampowered.com/ISteamUserStats/GetSchemaForGame/v2/?key={API_KEY}&appid={appid}&l=schinese"
        s_res = requests.get(s_url, timeout=10)
        if s_res.status_code == 200:
            stats = s_res.json().get('game', {}).get('availableGameStats', {}).get('achievements', [])
            for item in stats:
                schema_map[item['name']] = {
                    "title": item.get('displayName', item['name']),
                    "icon": item.get('icon'),
                    "desc": item.get('description', '')
                }
    except Exception:
        pass

    # 2. Fetch Player Stats
    url = f"http://api.steampowered.com/ISteamUserStats/GetPlayerAchievements/v0001/?appid={appid}&key={API_KEY}&steamid={STEAM_ID}"
    try:
        res = requests.get(url, timeout=10)
        if res.status_code != 200: return 0, []
        
        achievements = res.json().get('playerstats', {}).get('achievements', [])
        if not achievements: return 0, []
        
        unlocked_list = []
        for a in achievements:
            if a['achieved'] == 1:
                internal_name = a['apiname']
                unlock_time = a.get('unlocktime', 0)
                
                # Format timestamp: YYYY-MM-DD HH:MM:SS
                time_str = datetime.datetime.fromtimestamp(unlock_time).strftime('%Y-%m-%d %H:%M:%S') if unlock_time > 0 else "Legacy Unlock"
                
                info = schema_map.get(internal_name, {"title": internal_name, "icon": "", "desc": ""})
                unlocked_list.append({
                    "name": info['title'],
                    "desc": info['desc'],
                    "icon": info['icon'],
                    "time": time_str
                })
        
        total = len(achievements)
        rate = int((len(unlocked_list) / total) * 100) if total > 0 else 0
        return rate, unlocked_list
    except Exception:
        return 0, []

# ==========================================
# [EXECUTION] Main Data Pipeline
# ==========================================

# Step 1: Fetch User Profile Metadata
print(f"[INFO] Initializing User Profile Fetch: {STEAM_ID}")
u_res = requests.get(f"http://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/?key={API_KEY}&steamids={STEAM_ID}")
user_info = u_res.json().get("response", {}).get("players", [])[0]

# Step 2: Retrieve Owned Games (Library)
print("[INFO] retrieving Steam Library Index...")
g_res = requests.get(f"http://api.steampowered.com/IPlayerService/GetOwnedGames/v0001/?key={API_KEY}&steamid={STEAM_ID}&format=json&include_appinfo=1")
games = g_res.json().get("response", {}).get("games", [])

# Build ownership index for deduplication
owned_ids = set([g['appid'] for g in games])

# Step 3: Inject Ghost/Shared Assets
print(f"[INFO] Injecting {len(FAMILY_SHARE_IDS)} External Asset IDs...")
for fid in FAMILY_SHARE_IDS:
    if fid not in owned_ids:
        print(f"   > Injecting Non-Library AppID: {fid}")
        meta = get_game_schema(fid)
        games.append({
            "appid": fid,
            "name": meta['name'],
            "playtime_forever": 0, # Placeholder for external assets
            "is_manual_inject": True
        })
    else:
        # AppID exists in library, will tag as shared later
        pass

# Sort by playtime (descending)
games = sorted(games, key=lambda x: x.get('playtime_forever', 0), reverse=True)

# Step 4: Deep Analysis & Achievement Scraping
processed_games = []
total_games = len(games)
print(f"[INFO] Starting Deep Analysis on {total_games} assets...")

for index, game in enumerate(games):
    appid = game.get('appid')
    name = game.get('name')
    
    # Calculate playtime (minutes -> hours)
    playtime_raw = game.get('playtime_forever', 0)
    playtime = round(playtime_raw / 60, 1)
    
    # Check if asset is flagged as shared/injected
    is_shared = (appid in FAMILY_SHARE_IDS)
    
    # Analysis Logic: Analyze if playtime > 1h OR explicitly shared/injected
    should_analyze = (playtime > 1.0) or is_shared
    
    ach_rate = 0
    ach_details = []
    
    if should_analyze:
        print(f"[{index+1}/{total_games}] Analyzing: {name} ({appid})")
        ach_rate, ach_details = get_achievement_details(appid)
        time.sleep(0.2) # Rate limit compliance
    
    # Format playtime string
    display_playtime = str(playtime)
    if game.get('is_manual_inject') and playtime == 0:
        display_playtime = "N/A"

    processed_games.append({
        "appid": appid,
        "name": name,
        "playtime": display_playtime,
        "image": f"https://steamcdn-a.akamaihd.net/steam/apps/{appid}/header.jpg",
        "achievement_rate": ach_rate,
        "achievement_details": ach_details,
        "is_shared": is_shared
    })

# Step 5: Construct Final Payload
cert_id = f"NFT-{random.randint(1000,9999)}-{int(time.time())}"
timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

asset_data = {
    "certificate": {
        "id": cert_id,
        "issuer": "XunFengqi",
        "issue_date": timestamp,
        "version": "Diamond Protocol v3.0"
    },
    "owner": {
        "steam_id": STEAM_ID,
        "nickname": user_info.get('personaname'),
        "avatar": user_info.get('avatarfull')
    },
    "assets": processed_games
}

# Step 6: Serialization (Save to Output)
proof_path = os.path.join(OUTPUT_DIR, "proof.json")
with open(proof_path, "w", encoding="utf-8") as f:
    json.dump(asset_data, f, indent=4, ensure_ascii=False)

print(f"\n[SUCCESS] Asset snapshot serialized to: {proof_path}")
print("[NEXT OP] Run 'src/sign_proof.py' to generate cryptographic signature.")