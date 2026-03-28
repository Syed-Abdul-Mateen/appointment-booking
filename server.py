import http.server
import socketserver
import json
import os
import urllib.parse
from database import init_db, get_slots, initialize_slots_for_date, book_slot, book_slots

PORT = 8080
DIRECTORY = "static"

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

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
                self.wfile.write(json.dumps(slots).encode())
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error": "Missing date parameter"}')
            return
            
        return super().do_GET()

    def do_POST(self):
        parsed_path = urllib.parse.urlparse(self.path)
        
        if parsed_path.path == '/api/slots/initialize':
            content_length = int(self.headers['Content-Length'])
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
                    response_data = {"status": "error", "message": f"Failed to initialize. Did you run supabase.sql in your dashboard? Details: {msg}"}
                
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(response_data).encode())
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error": "Missing date parameter"}')
            return

        if parsed_path.path == '/api/slots/book':
            content_length = int(self.headers['Content-Length'])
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
                self.wfile.write(json.dumps({"status": "success" if success else "error", "message": message}).encode())
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error": "Missing slot_times parameter"}')
            return
            
        self.send_error(404, "Endpoint not found")

if __name__ == '__main__':
    init_db()
    
    # Ensure static directory exists
    if not os.path.exists(DIRECTORY):
        os.makedirs(DIRECTORY)
        
    print(f"Serving at http://localhost:{PORT}")
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        httpd.server_close()
