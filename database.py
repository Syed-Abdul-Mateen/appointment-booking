import json
import urllib.request
import urllib.parse
from datetime import datetime
import os

def load_env():
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    if not os.path.exists(env_path):
        return
    with open(env_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                parts = line.split('=', 1)
                if len(parts) == 2:
                    os.environ[parts[0].strip()] = parts[1].strip()

load_env()

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_ANON_KEY", "")

def _make_request(endpoint, method='GET', data=None, additional_headers=None):
    url = f"{SUPABASE_URL}/rest/v1/{endpoint}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json"
    }
    if additional_headers:
        headers.update(additional_headers)
        
    req_body = None
    if data:
        req_body = json.dumps(data).encode('utf-8')
        
    req = urllib.request.Request(url, data=req_body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            resp_data = response.read().decode('utf-8')
            return json.loads(resp_data) if resp_data else None
    except urllib.error.HTTPError as e:
        error_info = e.read().decode('utf-8')
        print(f"Supabase HTTPError: {e.code} - {error_info}")
        return {"error": True, "message": error_info, "code": e.code}

def init_db():
    pass

def get_slots(date_str):
    query = f"slots?select=*&slot_time=gte.{date_str}T00:00:00&slot_time=lte.{date_str}T23:59:59&order=slot_time.asc"
    rows = _make_request(query, 'GET')
    
    if not rows or not isinstance(rows, list):
        return []
        
    results = []
    for row in rows:
        if isinstance(row, dict) and 'slot_time' in row:
            formatted_time = row['slot_time'].replace('T', ' ')
            results.append({
                "slot_time": formatted_time,
                "is_booked": row['is_booked']
            })
    return results

def initialize_slots_for_date(date_str):
    slots = []
    for hour in range(9, 17):
        for minute in (0, 30):
            slot_time_str = f"{date_str}T{hour:02d}:{minute:02d}:00"
            slots.append({
                "slot_time": slot_time_str,
                "is_booked": False
            })
    
    headers = {"Prefer": "resolution=ignore-duplicates"}
    res = _make_request("slots", 'POST', slots, headers)
    if isinstance(res, dict) and res.get("error"):
        return False, res.get("message")
    return True, "Success"

def book_slot(slot_time_str):
    return book_slots([slot_time_str])

def book_slots(slot_time_strs):
    if not slot_time_strs:
        return False, "No slots provided"
        
    try:
        iso_slots = [s.replace(' ', 'T') for s in slot_time_strs]
        slots_list = ",".join(iso_slots)
        
        endpoint = f"slots?slot_time=in.({slots_list})&is_booked=is.false"
        headers = {"Prefer": "return=representation"}
        updated_rows = _make_request(endpoint, 'PATCH', {"is_booked": True}, headers)
        
        if isinstance(updated_rows, dict) and updated_rows.get("error"):
            return False, f"Supabase Error: {updated_rows.get('message')}"
            
        if updated_rows and len(updated_rows) == len(slot_time_strs):
            return True, "Success"
        else:
            if updated_rows and len(updated_rows) > 0:
                revert_list = [row['slot_time'] for row in updated_rows]
                revert_endpoint = f"slots?slot_time=in.({','.join(revert_list)})"
                _make_request(revert_endpoint, 'PATCH', {"is_booked": False})
            
            return False, "Failed to book all slots (some might be booked already)"
            
    except Exception as e:
        return False, str(e)

if __name__ == '__main__':
    pass
