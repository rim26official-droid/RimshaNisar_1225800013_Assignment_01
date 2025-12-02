python WebServer_realtime.py
```

Output:
```
============================================================
🚀 WebSocket Server berjalan di port 8080
📱 Akses: http://localhost:8080
============================================================
```

### **3. Buka Multiple Browsers:**
```
Chrome:  http://localhost:8080
Firefox: http://localhost:8080
Edge:    http://localhost:8080
```

Semua browser akan:
- ✅ Auto-connect ke server
- ✅ Terima notifikasi real-time
- ✅ Bisa kirim pesan
- ✅ Lihat stats live

---

## 🎯 Testing Scenarios:

### **Test 1: Single Client**
1. Buka browser → Auto connect
2. Ketik pesan → Klik "Kirim"
3. Lihat pesan muncul di notifications

### **Test 2: Multiple Clients**
1. Buka 3 browser tabs/windows
2. Semua akan auto-connect
3. Kirim pesan dari Tab 1
4. **Tab 2 dan 3 akan terima pesan secara real-time!** ⚡

### **Test 3: Broadcasting**
1. Buka 5 clients
2. Server akan broadcast: "Client baru bergabung"
3. Semua client terima notifikasi bersamaan
4. Setiap 10 detik, semua terima stats update

---

## 💡 Cara Kerja WebSocket:

### **HTTP vs WebSocket:**
```
HTTP:
Client → Request → Server
Client ← Response ← Server
[Connection closed]

WebSocket:
Client ⟷ Connection Upgrade ⟷ Server
Client ⟷ Persistent Connection ⟷ Server
Client ⟷ Real-time Messages ⟷ Server
[Connection stays open]# socket-progamming-simple
