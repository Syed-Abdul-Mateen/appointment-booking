import json
import urllib.parse
from http.server import BaseHTTPRequestHandler
import sys
import os

# Ensure the root directory is in the python path to import database.py
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import init_db, get_slots, initialize_slots_for_date, book_slots

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path)
        
        if parsed_path.path == '/api/slots':
            query = urllib.parse.parse_qs(parsed_path.query)
            date_str = query.get('date', [None])[0]
            
            if date_str:
                slots = get_slots(date_str)
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(slots).encode('utf-8'))
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error": "Missing date parameter"}')
            return
            
        self.send_response(404)
        self.end_headers()
        self.wfile.write(b'{"error": "Endpoint not found"}')

    def do_POST(self):
        parsed_path = urllib.parse.urlparse(self.path)
        
        if parsed_path.path == '/api/slots/initialize':
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 0:
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data)
                date_str = data.get('date')
                
                if date_str:
                    success, msg = initialize_slots_for_date(date_str)
                    if success:
                        self.send_response(200)
                        response_data = {"status": "success", "message": f"Slots initialized for {date_str}"}
                    else:
                        self.send_response(500)
                        response_data = {"status": "error", "message": f"Failed to initialize. Details: {msg}"}
                    
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps(response_data).encode('utf-8'))
                else:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b'{"error": "Missing date parameter"}')
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error": "Missing content"}')
            return

        if parsed_path.path == '/api/slots/book':
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 0:
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data)
                
                slot_times = data.get('slot_times')
                if not slot_times and data.get('slot_time'):
                    slot_times = [data.get('slot_time')]
                
                if slot_times and isinstance(slot_times, list) and len(slot_times) > 0:
                    success, message = book_slots(slot_times)
                    if success:
                        self.send_response(200)
                    else:
                        self.send_response(409) # Conflict
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "success" if success else "error", "message": message}).encode('utf-8'))
                else:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b'{"error": "Missing slot_times parameter"}')
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error": "Missing content"}')
            return
                
        self.send_response(404)
        self.end_headers()
        self.wfile.write(b'{"error": "Endpoint not found"}')
