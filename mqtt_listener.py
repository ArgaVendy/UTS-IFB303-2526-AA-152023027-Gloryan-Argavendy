import json
import mysql.connector
import paho.mqtt.client as mqtt

# === Konfigurasi MySQL ===
db = mysql.connector.connect(
    host="127.0.0.1",
    user="root",
    password="",  # ganti jika MySQL-mu ada password
    database="sensor_db"
)
cursor = db.cursor()

# === Konfigurasi MQTT ===
MQTT_SERVER = "broker.hivemq.com"
MQTT_PORT = 1883
TOPIC_TELE = "kampus/iot/esp32/demo/telemetry"

# === Callback saat connect ===
def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        print("✅ Terhubung ke broker MQTT")
        client.subscribe(TOPIC_TELE)
        print(f"📡 Subscribed ke topik: {TOPIC_TELE}")
    else:
        print(f"❌ Gagal connect MQTT (kode: {reason_code})")

# === Callback saat pesan diterima ===
def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        data = json.loads(payload)
        suhu = float(data.get("suhu", 0))
        humidity = float(data.get("humidity", 0))
        lux = float(data.get("lux", 0))
        timestamp = data.get("timestamp", "").replace("T", " ").replace("Z", "")

        print(f"📩 Data diterima → Suhu: {suhu}, Humidity: {humidity}, Lux: {lux}, Time: {timestamp}")  # 👈 Tambahkan baris ini

        cursor.execute("""
            INSERT INTO data_sensor (suhu, humidity, lux, timestamp)
            VALUES (%s, %s, %s, %s)
        """, (suhu, humidity, lux, timestamp))
        db.commit()

        print("✅ Data disimpan ke database.")
    except Exception as e:
        print("❌ Error saat memproses pesan:", e)

client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

print("🔌 Menghubungkan ke broker MQTT...")
client.connect(MQTT_SERVER, MQTT_PORT, 60)

try:
    client.loop_forever(retry_first_connection=True)
except KeyboardInterrupt:
    print("\n🛑 Dihentikan oleh user.")
    client.disconnect()
    db.close()
