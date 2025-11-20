# app.py

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import json
import os

app = Flask(__name__)
# Geliştirme aşamasında tarayıcıdan gelen istekleri kabul etmek için CORS ekliyoruz.
CORS(app) 

DB_FILE = 'db.json'
INITIAL_ADMIN = { "id": "ADM1", "name": "Muhammedd", "username": "Muhammedd", "password": "1905", "email": "admin@edu.com", "role": "admin" }

# Veritabanını yükler veya ilk kez oluşturur
def load_data():
    if not os.path.exists(DB_FILE) or os.stat(DB_FILE).st_size == 0:
        print("Veritabanı dosyası bulunamadı, varsayılan veri oluşturuluyor.")
        default_data = {
            "classes": [],
            "teachers": [],
            "admins": [INITIAL_ADMIN]
        }
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(default_data, f, ensure_ascii=False, indent=4)
        return default_data
    
    with open(DB_FILE, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
            # Ana adminin her zaman var olduğundan emin olun
            if not any(a for a in data.get("admins", []) if a["id"] == INITIAL_ADMIN["id"]):
                 if "admins" not in data: data["admins"] = []
                 data["admins"].append(INITIAL_ADMIN)
            return data
        except json.JSONDecodeError:
            print("Veritabanı dosyası bozuk, yeniden oluşturuluyor.")
            return load_data() # Tekrar dene

# Veritabanını kaydeder
def save_data(data):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# ----------------- API ROTLARI -----------------

# Ana sayfayı döndürür (index.html)
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# Verileri döndürür (Tüm Frontend için gerekli başlangıç verisi)
@app.route('/api/data', methods=['GET'])
def get_data():
    data = load_data()
    return jsonify(data)

# Verileri kaydeder (Tüm uygulamadaki değişiklikler bu rotaya POST edilir)
@app.route('/api/data', methods=['POST'])
def update_data():
    try:
        new_data = request.json
        save_data(new_data)
        return jsonify({"message": "Veri başarıyla güncellendi."}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Kullanıcı Girişi (API)
@app.route('/api/login', methods=['POST'])
def login():
    data = load_data()
    req = request.json
    username = req.get('username')
    password = req.get('password')
    role = req.get('role')
    
    user = None
    
    if role == 'admin':
        user = next((a for a in data['admins'] if a['username'] == username and a['password'] == password), None)
    elif role == 'teacher':
        user = next((t for t in data['teachers'] if t['username'] == username and t['password'] == password), None)
    else: # Student
        for cls in data['classes']:
            student = next((s for s in cls['students'] if s['automaticName'] == username and s['password'] == password), None)
            if student:
                user = student
                user['classId'] = cls['id']
                break
    
    if user:
        # Şifreyi güvenlik nedeniyle döndürme
        user_info = {k: v for k, v in user.items() if k != 'password'}
        user_info['role'] = role # Rol bilgisini ekle
        if role == 'student' and 'classId' in user:
            user_info['selectedClassId'] = user['classId']
        
        return jsonify(user_info), 200
    else:
        return jsonify({"error": "Giriş Başarısız. Kullanıcı adı veya şifre yanlış."}), 401

# Uygulamayı çalıştır
if __name__ == '__main__':
    # İlk çalıştırmada db.json dosyasını oluşturur
    load_data() 
    # Flask sunucusunu başlatır
    app.run(host='0.0.0.0', port=5000, debug=True)