from flask import Flask, jsonify, render_template
import mysql.connector
import paho.mqtt.publish as mqtt_publish

app = Flask(__name__)

# === Database Config ===
def get_db_connection():
    return mysql.connector.connect(
        host="127.0.0.1",
        user="root",
        password="",
        database="sensor_db"
    )

# === MQTT Config ===
MQTT_SERVER = "test.mosquitto.org"
TOPIC_CMD = "kampus/iot/esp32/demo/telemetry"  # ganti topic kontrol agar tidak bentrok dengan telemetry

# === Dashboard ===
@app.route('/chart')
def chart_page():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT suhu, humidity, lux, timestamp FROM data_sensor ORDER BY timestamp ASC;")
    data = cursor.fetchall()

    cursor.execute("""
        SELECT 
            ROUND(MAX(suhu), 2) AS suhumax,
            ROUND(MIN(suhu), 2) AS suhumin,
            ROUND(AVG(suhu), 2) AS suhurata
        FROM data_sensor
        WHERE timestamp >= NOW() - INTERVAL 1 HOUR;
    """)
    stats = cursor.fetchone()
    conn.close()

    timestamps = [str(d["timestamp"]) for d in data]
    suhu = [d["suhu"] for d in data]
    humidity = [d["humidity"] for d in data]
    lux = [d["lux"] for d in data]

    return render_template("chart.html", timestamps=timestamps, suhu=suhu, humidity=humidity, lux=lux, stats=stats)

# === API JSON Data ===
@app.route('/data')
def get_data():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT suhu, humidity, lux, timestamp FROM data_sensor ORDER BY timestamp DESC LIMIT 50;")
    data = cursor.fetchall()

    cursor.execute("""
        SELECT 
            ROUND(MAX(suhu), 2) AS suhumax,
            ROUND(MIN(suhu), 2) AS suhumin,
            ROUND(AVG(suhu), 2) AS suhurata
        FROM data_sensor
        WHERE timestamp >= NOW() - INTERVAL 1 HOUR;
    """)
    stats = cursor.fetchone()
    conn.close()

    return jsonify({"stats": stats, "data": data})

# === Kontrol Pompa (ON/OFF) ===
@app.route('/pump/<action>', methods=['POST'])
def control_pump(action):
    try:
        if action.lower() == 'on':
            mqtt_publish.single(TOPIC_CMD, "ON", hostname=MQTT_SERVER)
            msg = "Pompa dinyalakan!"
        elif action.lower() == 'off':
            mqtt_publish.single(TOPIC_CMD, "OFF", hostname=MQTT_SERVER)
            msg = "Pompa dimatikan!"
        else:
            return jsonify({"error": "Perintah tidak dikenal"}), 400

        print(f"✅ MQTT sent → {TOPIC_CMD}: {action.upper()}")
        return jsonify({"status": "success", "message": msg})
    except Exception as e:
        print("❌ MQTT Error:", e)
        return jsonify({"status": "error", "message": str(e)})

@app.route('/')
def home():
    return '<meta http-equiv="refresh" content="0; url=/chart">'

@app.route('/data/realtime')
def get_realtime():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Ambil data terbaru (1 baris terakhir)
    cursor.execute("""
        SELECT suhu, humidity, lux, timestamp
        FROM data_sensor
        ORDER BY timestamp DESC
        LIMIT 1;
    """)
    latest = cursor.fetchone()

    # Ambil 20 data terakhir untuk tabel riwayat
    cursor.execute("""
        SELECT suhu, humidity, lux, timestamp
        FROM data_sensor
        ORDER BY timestamp DESC
        LIMIT 20;
    """)
    history = cursor.fetchall()

    # Ambil statistik suhu
    cursor.execute("""
        SELECT 
            ROUND(MAX(suhu), 2) AS suhumax,
            ROUND(MIN(suhu), 2) AS suhumin,
            ROUND(AVG(suhu), 2) AS suhurata
        FROM data_sensor
        WHERE timestamp >= NOW() - INTERVAL 1 HOUR;
    """)
    stats = cursor.fetchone()

    conn.close()

    return jsonify({
        "latest": latest,
        "history": history,
        "stats": stats
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
