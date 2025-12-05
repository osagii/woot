import os
import sys
import json
import time
from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs
import requests
from colorama import init as colorama_init, Fore, Style
import pyfiglet

BOLD_GREEN = "\033[1;32m"
BOLD_YELLOW = "\033[1;33m"
BOLD_RED = "\033[1;31m"
BOLD = "\033[1m"
YELLOW = "\033[93m"
RESET = "\033[0m"

BASE_URL = "https://woot-pi.vercel.app/api"
USER_URL = f"{BASE_URL}/user"
FARM_URL = f"{BASE_URL}/farm"
BOX_URL = f"{BASE_URL}/box"

FARM_INTERVAL = timedelta(hours=2)
BOX_INTERVAL = timedelta(hours=5)

DATA_FILE = "data.txt"
TIME_FILE = "time.json"

REFERRED_BY = "2RAUPMAMISHS4IQQPZ9"

HEADERS = {
    "Host": "woot-pi.vercel.app",
    "Accept": "*/*",
    "Accept-Encoding": "gzip, deflate",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "Content-Type": "application/json",
    "Origin": "https://woot-pi.vercel.app",
    "Priority": "u=1, i",
    "Referer": "https://woot-pi.vercel.app/?tgWebAppStartParam=2RAUPMAMISHS4IQQPZ9",
    "Sec-Ch-Ua": "\"Microsoft Edge\";v=\"142\", \"Microsoft Edge WebView2\";v=\"142\", \"Chromium\";v=\"142\", \"Not_A Brand\";v=\"99\"",
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": "\"Windows\"",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0",
}

def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")

def say(message: str, level: str = "info") -> None:
    if level == "success":
        color = BOLD_GREEN
    elif level == "error":
        color = BOLD_RED
    else:
        color = BOLD_YELLOW
    print(f"{color}{message}{RESET}", flush=True)
    time.sleep(0.05)

def banner() -> None:
    clear_screen()
    ascii_art = pyfiglet.figlet_format("Yuurisandesu", font="standard")
    print(Fore.CYAN + Style.BRIGHT + ascii_art + RESET)
    print(Fore.MAGENTA + Style.BRIGHT + "Welcome to Yuuri, Woot Miniapp" + RESET)
    print(f"{BOLD_GREEN}Ready to hack the world?{RESET}")
    print(f"{YELLOW}{BOLD}Current time {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}{RESET}\n")


def set_title() -> None:
    try:
        sys.stdout.write("\x1b]2;Woot Miniapp by : 佐賀県産 (YUURI)\x1b\\")
        sys.stdout.flush()
    except Exception:
        pass

def parse_server_time(value: str) -> datetime:
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt

def to_iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()

@dataclass
class Account:
    telegram_id: str
    username: str
    photo_url: str
    init_data: str

def parse_init_data(raw: str) -> Account:
    line = raw.strip().strip('"').strip("'")
    if not line:
        raise ValueError("Empty init_data line")
    if "init_data=" in line:
        line = line.split("init_data=", 1)[1]
    elif "tgWebAppData=" in line:
        line = line.split("tgWebAppData=", 1)[1]
    qs = parse_qs(line, keep_blank_values=True)
    if "user" not in qs:
        raise ValueError("init_data does not contain user field")
    user_json = qs["user"][0]
    user_obj = json.loads(user_json)
    telegram_id = str(user_obj.get("id"))
    if not telegram_id:
        raise ValueError("user.id not found in init_data")
    username = user_obj.get("username") or (f"{user_obj.get('first_name','')} {user_obj.get('last_name','')}").strip() or telegram_id
    photo_url = user_obj.get("photo_url", "")
    return Account(telegram_id=telegram_id, username=username, photo_url=photo_url, init_data=line)

def load_accounts(path: str) -> List[Account]:
    if not os.path.exists(path):
        say(f"data.txt not found at {path}", "error")
        return []
    accounts: List[Account] = []
    with open(path, "r", encoding="utf-8") as f:
        for idx, raw in enumerate(f, start=1):
            raw = raw.strip()
            if not raw:
                continue
            try:
                acc = parse_init_data(raw)
                accounts.append(acc)
            except Exception as e:
                msg = str(e).replace("(", "").replace(")", "")
                say(f"Failed to parse init_data at line {idx} because {msg}", "error")
    return accounts

def load_schedule(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        msg = str(e).replace("(", "").replace(")", "")
        say(f"Failed to load {path} because {msg}", "error")
        return {}

def save_schedule(path: str, data: Dict[str, Any]) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        msg = str(e).replace("(", "").replace(")", "")
        say(f"Failed to save {path} because {msg}", "error")

def api_post(session: requests.Session, url: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        resp = session.post(url, headers=HEADERS, json=payload, timeout=30)
    except requests.RequestException as e:
        msg = str(e).replace("(", "").replace(")", "")
        say(f"Request to {url} failed because {msg}", "error")
        return None

    try:
        resp.raise_for_status()
    except requests.HTTPError as e:
        body = resp.text.strip()
        snippet = (body[:200] + "...") if len(body) > 200 else body
        msg = str(e).replace("(", "").replace(")", "")
        say(f"Request to {url} failed because {msg}. Response: {snippet}", "error")
        return None

    try:
        return resp.json()
    except ValueError:
        body = resp.text.strip()
        snippet = (body[:200] + "...") if len(body) > 200 else body
        say(f"Request to {url} returned non-JSON response: {snippet}", "error")
        return None

def fetch_user_info(session: requests.Session, acc: Account) -> Optional[Dict[str, Any]]:
    payload = {
        "telegram_id": acc.telegram_id,
        "username": acc.username,
        "photo_url": acc.photo_url,
        "referred_by": REFERRED_BY,
        "init_data": acc.init_data,
    }
    data = api_post(session, USER_URL, payload)
    if not data:
        return None
    user = data.get("user", {})
    is_new = data.get("isNew")
    status = "NEW" if is_new else "EXISTING"
    points = user.get("woot_points", 0)
    bnb = user.get("bnb_balance", 0)
    say(f"User {acc.username} id {acc.telegram_id} is {status} with {points} points and {bnb} BNB", "success")
    return user

def claim_farm(session: requests.Session, acc: Account) -> Tuple[bool, Optional[Dict[str, Any]]]:
    payload = {"telegram_id": acc.telegram_id, "init_data": acc.init_data}
    data = api_post(session, FARM_URL, payload)
    if not data:
        return False, None
    success = data.get("success", False)
    reward = data.get("reward")
    user = data.get("user", {})
    if success:
        points = user.get("woot_points")
        bnb = user.get("bnb_balance")
        say(f"Performed farming for {acc.username} and received {reward} WOOT. Total points now {points}. BNB balance is {bnb}", "success")
    else:
        msg = data.get("message") or str(data)
        say(f"Farming failed for {acc.username}. Reason: {msg}", "error")
    return success, user

def claim_box(session: requests.Session, acc: Account) -> Tuple[bool, Optional[Dict[str, Any]]]:
    payload = {"telegram_id": acc.telegram_id, "init_data": acc.init_data}
    data = api_post(session, BOX_URL, payload)
    if not data:
        return False, None
    success = data.get("success", False)
    reward = data.get("reward")
    user = data.get("user", {})
    if success:
        try:
            reward_val = float(reward)
        except Exception:
            reward_val = 0.0
        points = user.get("woot_points")
        bnb = user.get("bnb_balance")
        say(f"Opened a box for {acc.username} and received {reward_val:.10f} BNB. Total points now {points}. BNB balance is {bnb}", "success")
    else:
        msg = data.get("message") or str(data)
        say(f"Opening box failed for {acc.username}. Reason: {msg}", "error")
    return success, user

def init_or_update_entry(schedule: Dict[str, Any], acc: Account, user: Dict[str, Any]) -> None:
    now = datetime.now(timezone.utc)
    entry = schedule.get(acc.telegram_id, {})
    if not entry:
        entry = {"username": acc.username}
    if "next_farm" not in entry:
        last_farm = user.get("last_farm_claim")
        if last_farm:
            try:
                last_dt = parse_server_time(last_farm)
                entry["next_farm"] = to_iso_utc(last_dt + FARM_INTERVAL)
            except Exception:
                entry["next_farm"] = to_iso_utc(now)
        else:
            entry["next_farm"] = to_iso_utc(now)
    if "next_box" not in entry:
        last_box = user.get("last_box_claim")
        if last_box:
            try:
                last_dt = parse_server_time(last_box)
                entry["next_box"] = to_iso_utc(last_dt + BOX_INTERVAL)
            except Exception:
                entry["next_box"] = to_iso_utc(now)
        else:
            entry["next_box"] = to_iso_utc(now)
    schedule[acc.telegram_id] = entry

def handle_account_immediately(session: requests.Session, acc: Account, schedule: Dict[str, Any], time_file: str) -> None:
    now = datetime.now(timezone.utc)
    entry = schedule.get(acc.telegram_id, {})
    next_farm_str = entry.get("next_farm")
    next_box_str = entry.get("next_box")
    next_farm = now
    next_box = now
    if next_farm_str:
        try:
            dt = datetime.fromisoformat(next_farm_str)
            next_farm = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            next_farm = now
    if next_box_str:
        try:
            dt = datetime.fromisoformat(next_box_str)
            next_box = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            next_box = now
    if next_farm <= now:
        say(f"Now performing farming for {acc.username}", "info")
        success, user = claim_farm(session, acc)
        if user and isinstance(user, dict):
            last_claim_str = user.get("last_farm_claim")
            if last_claim_str:
                try:
                    last_dt = parse_server_time(last_claim_str)
                    schedule[acc.telegram_id]["next_farm"] = to_iso_utc(last_dt + FARM_INTERVAL)
                except Exception:
                    schedule[acc.telegram_id]["next_farm"] = to_iso_utc(datetime.now(timezone.utc) + FARM_INTERVAL)
            else:
                schedule[acc.telegram_id]["next_farm"] = to_iso_utc(datetime.now(timezone.utc) + FARM_INTERVAL)
        else:
            schedule[acc.telegram_id]["next_farm"] = to_iso_utc(datetime.now(timezone.utc) + FARM_INTERVAL)
        save_schedule(time_file, schedule)
        time.sleep(0.2)
    else:
        local = next_farm.astimezone().strftime("%d/%m/%Y %H:%M:%S")
        say(f"Farming for {acc.username} is scheduled at {local}", "info")
    if next_box <= now:
        say(f"Now opening box for {acc.username}", "info")
        success, user = claim_box(session, acc)
        if user and isinstance(user, dict):
            last_claim_str = user.get("last_box_claim")
            if last_claim_str:
                try:
                    last_dt = parse_server_time(last_claim_str)
                    schedule[acc.telegram_id]["next_box"] = to_iso_utc(last_dt + BOX_INTERVAL)
                except Exception:
                    schedule[acc.telegram_id]["next_box"] = to_iso_utc(datetime.now(timezone.utc) + BOX_INTERVAL)
            else:
                schedule[acc.telegram_id]["next_box"] = to_iso_utc(datetime.now(timezone.utc) + BOX_INTERVAL)
        else:
            schedule[acc.telegram_id]["next_box"] = to_iso_utc(datetime.now(timezone.utc) + BOX_INTERVAL)
        save_schedule(time_file, schedule)
        time.sleep(0.2)
    else:
        local = next_box.astimezone().strftime("%d/%m/%Y %H:%M:%S")
        say(f"Opening box for {acc.username} is scheduled at {local}", "info")

def get_next_action(schedule: Dict[str, Any]) -> Tuple[Optional[str], Optional[str], Optional[datetime]]:
    next_acc_id: Optional[str] = None
    next_action: Optional[str] = None
    next_time: Optional[datetime] = None
    now_utc = datetime.now(timezone.utc)
    for acc_id, entry in schedule.items():
        for action in ("farm", "box"):
            key = f"next_{action}"
            t_str = entry.get(key)
            if not t_str:
                t = now_utc
            else:
                try:
                    dt = datetime.fromisoformat(t_str)
                    t = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
                except Exception:
                    t = now_utc
            if next_time is None or t < next_time:
                next_time = t
                next_acc_id = acc_id
                next_action = action
    return next_acc_id, next_action, next_time

def run_scheduler(session: requests.Session, accounts: List[Account], schedule: Dict[str, Any], time_file: str) -> None:
    if not schedule:
        say("The schedule is empty and there is nothing to run", "error")
        return
    accounts_map: Dict[str, Account] = {a.telegram_id: a for a in accounts}
    say(f"The scheduler is now running for {len(accounts)} accounts", "info")
    while True:
        acc_id, action, next_time = get_next_action(schedule)
        if acc_id is None or action is None or next_time is None:
            say("Unable to determine the next action, pausing for 60 seconds", "error")
            time.sleep(60)
            continue
        acc = accounts_map.get(acc_id)
        if acc is None:
            say(f"An account with id {acc_id} was not found in the account list and will be removed from the schedule", "error")
            schedule.pop(acc_id, None)
            save_schedule(time_file, schedule)
            continue
        now = datetime.now(timezone.utc)
        delay = (next_time - now).total_seconds()
        if delay > 0:
            mins = int(delay // 60)
            secs = int(delay % 60)
            say(f"The next scheduled task is {action} for {acc.username} in {mins} minutes and {secs} seconds", "info")
            time.sleep(delay)
        else:
            say(f"It is time to {action} for {acc.username} now", "info")
        if action == "farm":
            success, user = claim_farm(session, acc)
            interval = FARM_INTERVAL
            last_key = "last_farm_claim"
        else:
            success, user = claim_box(session, acc)
            interval = BOX_INTERVAL
            last_key = "last_box_claim"
        if user and isinstance(user, dict):
            last_claim_str = user.get(last_key)
            if last_claim_str:
                try:
                    last_dt = parse_server_time(last_claim_str)
                    schedule[acc_id][f"next_{action}"] = to_iso_utc(last_dt + interval)
                except Exception:
                    schedule[acc_id][f"next_{action}"] = to_iso_utc(datetime.now(timezone.utc) + interval)
            else:
                schedule[acc_id][f"next_{action}"] = to_iso_utc(datetime.now(timezone.utc) + interval)
        else:
            schedule[acc_id][f"next_{action}"] = to_iso_utc(datetime.now(timezone.utc) + interval)
        save_schedule(time_file, schedule)
        time.sleep(0.2)

def main() -> None:
    colorama_init(autoreset=False)
    set_title()
    banner()
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, DATA_FILE)
    time_path = os.path.join(base_dir, TIME_FILE)
    accounts = load_accounts(data_path)
    if not accounts:
        say("No valid accounts were found in data.txt", "error")
        return
    say(f"{len(accounts)} accounts were loaded from data.txt", "success")
    users_by_id: Dict[str, Dict[str, Any]] = {}
    existing_schedule = load_schedule(time_path)
    schedule = existing_schedule.copy() if isinstance(existing_schedule, dict) else {}
    with requests.Session() as session:
        for acc in accounts:
            user = fetch_user_info(session, acc)
            if user:
                users_by_id[acc.telegram_id] = user
            init_or_update_entry(schedule, acc, user or {})
            save_schedule(time_path, schedule)
            handle_account_immediately(session, acc, schedule, time_path)
            time.sleep(0.2)
        save_schedule(time_path, schedule)
        say("Initialization complete. Scheduler will continue handling tasks.", "info")
        run_scheduler(session, accounts, schedule, time_path)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        say("Execution was interrupted by the user and the program will exit", "error")
