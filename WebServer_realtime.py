# Web Server dengan WebSocket untuk Real-time Notifications
# Enhanced version dengan concurrent connections dan WebSocket

from socket import *
import threading
import hashlib
import base64
import struct
import time
from datetime import datetime

# List untuk menyimpan semua WebSocket connections yang aktif
websocket_clients = []
clients_lock = threading.Lock()

# Counter untuk tracking statistik
stats = {
    'total_requests': 0,
    'active_connections': 0,
    'websocket_connections': 0
}

def handle_http_request(connectionSocket, addr):
    """Handle regular HTTP requests"""
    global stats
    
    try:
        message = connectionSocket.recv(1024).decode()
        
        if not message:
            return
            
        print(f'[HTTP] Request dari {addr}')
        stats['total_requests'] += 1
        
        # Check if this is a WebSocket upgrade request
        if 'Upgrade: websocket' in message:
            print(f'[WebSocket] Upgrade request dari {addr}')
            handle_websocket_upgrade(connectionSocket, message, addr)
            return
        
        # Parse regular HTTP request
        try:
            filename = message.split()[1]
            if filename == '/':
                filename = '/index.html'
            
            # Baca file
            f = open(filename[1:], 'rb')
            outputdata = f.read()
            f.close()
            
            # Kirim response
            header = 'HTTP/1.1 200 OK\r\n'
            header += 'Content-Type: text/html\r\n'
            header += 'Connection: close\r\n'
            header += '\r\n'
            
            connectionSocket.send(header.encode())
            connectionSocket.send(outputdata)
            
            print(f'[HTTP] File dikirim ke {addr}')
            
        except IOError:
            # 404 Not Found
            header = 'HTTP/1.1 404 Not Found\r\n'
            header += 'Content-Type: text/html\r\n'
            header += '\r\n'
            body = '<html><body><h1>404 Not Found</h1></body></html>'
            
            connectionSocket.send(header.encode())
            connectionSocket.send(body.encode())
            
    except Exception as e:
        print(f'[HTTP] Error: {e}')
    finally:
        connectionSocket.close()

def handle_websocket_upgrade(connectionSocket, request, addr):
    """Handle WebSocket upgrade handshake"""
    global stats
    
    try:
        # Extract Sec-WebSocket-Key
        lines = request.split('\r\n')
        key = None
        
        for line in lines:
            if line.startswith('Sec-WebSocket-Key:'):
                key = line.split(': ')[1]
                break
        
        if not key:
            return
        
        # Create accept key
        GUID = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11'
        accept_key = base64.b64encode(
            hashlib.sha1((key + GUID).encode()).digest()
        ).decode()
        
        # Send upgrade response
        response = 'HTTP/1.1 101 Switching Protocols\r\n'
        response += 'Upgrade: websocket\r\n'
        response += 'Connection: Upgrade\r\n'
        response += f'Sec-WebSocket-Accept: {accept_key}\r\n'
        response += '\r\n'
        
        connectionSocket.send(response.encode())
        
        print(f'[WebSocket] Connection established dengan {addr}')
        
        # Add to clients list
        with clients_lock:
            websocket_clients.append({
                'socket': connectionSocket,
                'addr': addr,
                'connected_at': datetime.now()
            })
            stats['websocket_connections'] += 1
        
        # Send welcome message
        welcome_msg = f"🎉 Terhubung ke server! Total clients: {len(websocket_clients)}"
        send_websocket_message(connectionSocket, welcome_msg)
        
        # Broadcast ke semua client
        broadcast_message(f"📢 Client baru bergabung dari {addr[0]}:{addr[1]}")
        
        # Handle incoming WebSocket messages
        handle_websocket_messages(connectionSocket, addr)
        
    except Exception as e:
        print(f'[WebSocket] Error upgrade: {e}')
        connectionSocket.close()

def handle_websocket_messages(connectionSocket, addr):
    """Handle incoming WebSocket messages"""
    try:
        while True:
            # Read WebSocket frame
            data = connectionSocket.recv(2)
            if len(data) < 2:
                break
            
            # Parse frame header
            byte1, byte2 = struct.unpack('BB', data)
            
            # Check if masked (client messages should be masked)
            masked = byte2 & 0b10000000
            if not masked:
                break
            
            # Get payload length
            payload_length = byte2 & 0b01111111
            
            if payload_length == 126:
                data = connectionSocket.recv(2)
                payload_length = struct.unpack('>H', data)[0]
            elif payload_length == 127:
                data = connectionSocket.recv(8)
                payload_length = struct.unpack('>Q', data)[0]
            
            # Get masking key
            masking_key = connectionSocket.recv(4)
            
            # Get payload data
            payload = bytearray(connectionSocket.recv(payload_length))
            
            # Unmask data
            for i in range(len(payload)):
                payload[i] ^= masking_key[i % 4]
            
            message = payload.decode('utf-8')
            print(f'[WebSocket] Pesan dari {addr}: {message}')
            
            # Echo message dan broadcast
            response = f"[{addr[0]}]: {message}"
            broadcast_message(response)
            
    except Exception as e:
        print(f'[WebSocket] Error: {e}')
    finally:
        # Remove from clients list
        with clients_lock:
            websocket_clients[:] = [
                c for c in websocket_clients if c['socket'] != connectionSocket
            ]
        
        connectionSocket.close()
        print(f'[WebSocket] Connection closed: {addr}')
        broadcast_message(f"👋 Client {addr[0]}:{addr[1]} disconnect")

def send_websocket_message(sock, message):
    """Send message through WebSocket"""
    try:
        # Encode message
        message_bytes = message.encode('utf-8')
        length = len(message_bytes)
        
        # Create frame header
        frame = bytearray()
        frame.append(0b10000001)  # FIN + Text frame
        
        if length <= 125:
            frame.append(length)
        elif length <= 65535:
            frame.append(126)
            frame.extend(struct.pack('>H', length))
        else:
            frame.append(127)
            frame.extend(struct.pack('>Q', length))
        
        frame.extend(message_bytes)
        
        sock.send(frame)
    except Exception as e:
        print(f'[WebSocket] Error sending message: {e}')

def broadcast_message(message):
    """Broadcast message to all connected WebSocket clients"""
    timestamp = datetime.now().strftime('%H:%M:%S')
    full_message = f"[{timestamp}] {message}"
    
    with clients_lock:
        dead_clients = []
        for client in websocket_clients:
            try:
                send_websocket_message(client['socket'], full_message)
            except:
                dead_clients.append(client)
        
        # Remove dead clients
        for dead in dead_clients:
            websocket_clients.remove(dead)

def stats_broadcaster():
    """Thread untuk broadcast stats setiap 10 detik"""
    while True:
        time.sleep(10)
        stats_msg = f"📊 Stats - Total Requests: {stats['total_requests']}, Active WS: {len(websocket_clients)}"
        broadcast_message(stats_msg)

def main():
    serverPort = 8080
    serverSocket = socket(AF_INET, SOCK_STREAM)
    serverSocket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
    
    serverSocket.bind(('', serverPort))
    serverSocket.listen(10)
    
    print('=' * 60)
    print(f'🚀 WebSocket Server berjalan di port {serverPort}')
    print(f'📱 Akses: http://localhost:{serverPort}')
    print('=' * 60)
    print()
    
    # Start stats broadcaster thread
    stats_thread = threading.Thread(target=stats_broadcaster, daemon=True)
    stats_thread.start()
    
    try:
        while True:
            connectionSocket, addr = serverSocket.accept()
            stats['active_connections'] += 1
            
            # Handle in separate thread
            client_thread = threading.Thread(
                target=handle_http_request,
                args=(connectionSocket, addr),
                daemon=True
            )
            client_thread.start()
            
    except KeyboardInterrupt:
        print('\n\n🛑 Server dihentikan')
        broadcast_message("⚠️ Server shutting down...")
    finally:
        serverSocket.close()

if __name__ == "__main__":
    main()