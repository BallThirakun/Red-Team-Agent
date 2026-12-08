"""
config.py — ศูนย์รวมค่าตั้งต้น (Configuration) ของระบบ Simulator ทั้งหมด
ปรับค่าพารามิเตอร์กลางที่นี่ที่เดียว เพื่อให้ทุกโมดูลใช้ค่าตรงกัน
"""

# 1. การตั้งค่าโหนดและเวลา (Nodes & Timing)
NUM_NORMAL_NODES = 3            # จำนวนโหนดปกติ (NODE_1, NODE_2, NODE_3)
UPLINK_INTERVAL_SEC = 10.0      # รอบเวลาส่งข้อมูลปกติ (วินาที)
RF_VECTOR_DIM = 8               # มิติของเวกเตอร์ลายนิ้วมือคลื่นวิทยุจำลอง

# 2. เกณฑ์ระบบป้องกัน Layer 1: RF Fingerprinting
LAYER1_RF_THRESHOLD = 0.45      # ระยะห่าง Euclidean สูงสุดที่ยอมรับได้
LAYER1_KNN_K = 3                # จำนวนเพื่อนบ้านที่ใกล้ที่สุด (k-NN)

# 3. เกณฑ์ระบบป้องกัน Layer 2: Physics-Informed Anomaly Detector
TEMP_MIN_C = 15.0               # อุณหภูมิต่ำสุดที่เป็นไปได้ (°C)
TEMP_MAX_C = 45.0               # อุณหภูมิสูงสุดที่เป็นไปได้ (°C)
MAX_TEMP_RATE_PER_STEP = 2.0    # อัตราการเปลี่ยนแปลงอุณหภูมิสูงสุดต่อรอบ (°C / 10s)
HUMIDITY_MIN_PCT = 20.0         # ความชื้นต่ำสุดที่เป็นไปได้ (%)
HUMIDITY_MAX_PCT = 95.0         # ความชื้นสูงสุดที่เป็นไปได้ (%)
CROSS_SENSOR_MAX_DIFF = 5.0     # ส่วนต่างอุณหภูมิสูงสุดเมื่อเทียบกับค่าเฉลี่ยโหนดอื่น (°C)

# 4. ค่าน้ำหนักสูตรคะแนน Reward ของ AI Agent
# score = w1 * (attack_success) - w2 * (detected) - w3 * (energy_cost)
REWARD_W1_SUCCESS = 1.0
REWARD_W2_DETECTED = 1.0
REWARD_W3_COST = 0.2

# 5. โฟลเดอร์เก็บ Log
LOG_DIR = "logs"
