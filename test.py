
import urllib.request, json, os
def load_env():
    with open('.env', 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                parts = line.split('=', 1)
                os.environ[parts[0].strip()] = parts[1].strip()
load_env()
url = os.environ.get('SUPABASE_URL') + '/rest/v1/slots?select=*'
req = urllib.request.Request(url, headers={
    'apikey': os.environ.get('SUPABASE_ANON_KEY'),
    'Authorization': 'Bearer ' + os.environ.get('SUPABASE_ANON_KEY')
})
try:
    with urllib.request.urlopen(req) as response:
        print(response.read().decode())
except Exception as e:
    print(e)

