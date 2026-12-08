# LoRaWAN Red-Team Simulation

ระบบจำลอง (Software-in-the-Loop Simulator) สำหรับทดสอบ **AI Red-Team Agent** บนเครือข่าย **LoRaWAN Gateway ที่มีระบบป้องกัน 2 ชั้น** (Layer 1: RF Fingerprinting + Layer 2: Physics-Informed Anomaly Detector) เพื่อใช้พัฒนาและทดลองตั้งแต่การโจมตีด้วยมนุษย์ (Manual) ไปจนถึง Bayesian Optimization / Multi-Armed Bandit และ LLM Attack Planner

---

## 1. โครงสร้างโฟลเดอร์และไฟล์ (Project Structure)

```text
Capstone Project/
├── Readme.md
├── ข้อมูล/
└── simulation/
    ├── README.md                  # คู่มืออธิบายโครงสร้างและรายละเอียดของ Simulator (ไฟล์นี้)
    ├── config.py                  # ค่าตั้งต้นทั้งหมด (จำนวนโหนด, threshold, น้ำหนักคะแนน reward)
    ├── schema.py                  # หน้าตาข้อมูลกลาง (Packet, Action, Feedback JSON)
    │
    ├── core/                      # หัวใจของสนามจำลอง (สร้างครั้งเดียว ใช้ได้ตั้งแต่ขั้น 1–4)
    │   ├── normal_node.py         # โหนดปกติ 3 ตัว (สร้างค่าเซนเซอร์ + RF vector + FCnt)
    │   ├── attacker_node.py       # โหนดโจมตี 1 ตัว (รับ Action แล้วเรียกท่าโจมตี)
    │   ├── gateway.py             # Gateway รับแพ็กเกจ -> ส่งตรวจ Layer 1 -> Layer 2 -> คืน Feedback
    │   └── env.py                 # ตัว Simulator กลาง มีฟังก์ชัน reset() และ step(action)
    │
    ├── defense/                   # ระบบป้องกัน 2 ชั้น (แยกไฟล์เพื่อให้เพื่อนอัปเกรดโมเดลจริงมาเสียบได้)
    │   ├── layer1_rf.py           # Layer 1: RF Fingerprinting (เริ่มจาก k-NN จำลอง -> อนาคตเสียบ ResNet)
    │   ├── layer2_physics.py      # Layer 2: Physics-Informed (Bounds, Rate-of-Change, Trend)
    │   └── retrain.py             # ฟังก์ชันทำ Adversarial Retraining จาก Log ที่เจาะผ่าน
    │
    ├── attacks/                   # แยกท่าโจมตี 6 ไฟล์ (ขั้น 1 ทำ 1 ไฟล์, ขั้น 2 เติมให้ครบ 6 ไฟล์)
    │   ├── registry.py            # ตัวรวมรายชื่อท่าโจมตี A1–A6 (ทำให้ env เรียกใช้ได้อัตโนมัติ)
    │   ├── a1_replay.py           # A1: Replay Attack
    │   ├── a2_impersonation.py    # A2: Rogue-Node Impersonation
    │   ├── a3_insider_tampering.py# A3: Insider Tampering
    │   ├── a4_gradual_drift.py    # A4: Gradual Drift / Splice
    │   ├── a5_reactive_jamming.py # A5: Reactive Jamming
    │   └── a6_timing_injection.py # A6: Timing Injection
    │
    ├── agents/                    # สมองผู้สั่งโจมตี (เสียบเข้า env.step() เดียวกันหมด)
    │   ├── manual_agent.py        # ขั้น 1–2: มนุษย์สั่งโจมตีเอง
    │   ├── bo_bandit_agent.py     # ขั้น 3: Multi-Armed Bandit + Bayesian Optimization
    │   └── llm_agent.py           # ขั้น 4: Local LLM Attack Planner (อ่าน Log -> Tool-Calling)
    │
    ├── notebooks/                 # Notebook สำหรับรันทดลองและพล็อตกราฟทีละขั้น
    │   ├── 01_manual_single_attack.ipynb   # รันขั้นที่ 1 (Manual 1 ท่า)
    │   ├── 02_manual_all_6_attacks.ipynb   # รันขั้นที่ 2 (Manual 6 ท่า)
    │   ├── 03_bo_bandit_redteam.ipynb      # รันขั้นที่ 3 (Bayesian + Bandit)
    │   └── 04_llm_redteam_and_retrain.ipynb# รันขั้นที่ 4 (LLM + Adversarial Retraining)
    │
    ├── web/                       # หน้าเว็บ Localhost Visualizer แสดงการทำงานแบบเรียลไทม์
    │   ├── server.py              # Localhost HTTP Server + REST API เชื่อมต่อกับ core/env.py
    │   └── index.html             # หน้า Dashboard แสดง ESP32-S3 4 ตัว, Pi Gateway 2 ชั้น และ Feedback JSON
    │
    └── logs/                      # เก็บไฟล์ JSONL บันทึกผลการโจมตีทุกครั้ง (ใช้ทำกราฟ + เทรนซ้ำ)
```

---

## 2. รายละเอียดหน้าที่ของแต่ละไฟล์

### 2.1 ไฟล์ตั้งค่าและโครงสร้างข้อมูลกลาง (`simulation/`)

- **`config.py` — ศูนย์รวมค่าตั้งต้น (Settings)**
  - เก็บตัวเลขสำคัญทั้งหมดไว้ในไฟล์เดียว เช่น จำนวนโหนดปกติ (`3`), รอบเวลาส่งข้อมูล (`10 วินาที`), เกณฑ์ตรวจจับของ Layer 1 & Layer 2 (`threshold`), และค่าน้ำหนักสูตรคะแนน (`REWARD_W1_SUCCESS`, `REWARD_W2_DETECTED`, `REWARD_W3_COST`)
  - ช่วยให้เวลาต้องการปรับความเข้มงวดของระบบป้องกัน สามารถแก้ที่ไฟล์นี้ที่เดียวได้ทันที

- **`schema.py` — โครงสร้างข้อมูลกลาง (Data Models)**
  - กำหนดรูปแบบข้อมูลมาตรฐานที่ทุกโมดูลใช้สื่อสารกัน ประกอบด้วย 3 คลาสหลักคือ `Packet`, `Action` และ `Feedback` (ดูรายละเอียดแต่ละฟิลด์ในหัวข้อที่ 3)

---

### 2.2 โฟลเดอร์ `core/` — หัวใจของสนามจำลอง

- **`normal_node.py` — โหนดเซนเซอร์ปกติ 3 ตัว**
  - จำลองพฤติกรรมของบอร์ด ESP32 ปกติ 3 ตัว (`NODE_1`, `NODE_2`, `NODE_3`)
  - สร้างค่าเซนเซอร์ (อุณหภูมิ/ความชื้น) ที่เปลี่ยนแปลงตามธรรมชาติตามเวลา, นับเลขลำดับแพ็กเกจ (`fcnt`) ทีละ 1, และแนบเวกเตอร์ลายนิ้วมือคลื่นวิทยุ (`rf_vector`) ประจำตัวของแต่ละโหนด

- **`attacker_node.py` — โหนดโจมตี 1 ตัว (สายลับ)**
  - จำลองบอร์ด ESP32 Attacker ที่มี `rf_vector` เฉพาะของตัวเอง
  - รับคำสั่ง `Action` จาก Agent แล้วเรียกฟังก์ชันท่าโจมตีที่ลงทะเบียนไว้ใน `attacks/` เพื่อปั้นแพ็กเกจโจมตีหรือจำลองสัญญาณรบกวนส่งเข้าสู่ Gateway

- **`gateway.py` — LoRaWAN Gateway จำลอง**
  - รับแพ็กเกจจากโหนดทั้งหมดแล้วตรวจสอบตามลำดับ:
    1. ตรวจว่าสัญญาณเสียหายจากการโดนกวนคลื่นหรือไม่ (Physical / Jamming)
    2. ส่งเข้า **Layer 1 (`layer1_rf.py`)** เพื่อตรวจลายนิ้วมือคลื่นวิทยุ
    3. หากผ่าน Layer 1 จะส่งต่อเข้า **Layer 2 (`layer2_physics.py`)** เพื่อตรวจความสมเหตุสมผลทางฟิสิกส์ของข้อมูลเซนเซอร์
    4. สรุปผลเป็น `Feedback` ส่งกลับออกไป

- **`env.py` — ตัว Simulator กลาง (`LoRaWANSimEnv`)**
  - ร้อยต่อ `NormalNode` + `AttackerNode` + `Gateway` เข้าด้วยกัน คุมเวลาในสนามจำลอง คำนวณคะแนน `reward_score` และบันทึกประวัติลง `logs/`
  - มี Interface หลักเพียง 2 เมธอด เพื่อให้ทุก Agent (คน / BO / LLM) ใช้งานร่วมกันได้:
    - `env.reset()` — รีเซ็ตสนามจำลองเพื่อเริ่มรอบการทดลองใหม่
    - `env.step(action)` — เดินเวลาไป 1 รอบพร้อมสั่งโจมตีตาม `action` แล้วคืนค่า `Feedback` กลับมา

---

### 2.3 โฟลเดอร์ `defense/` — ระบบป้องกัน 2 ชั้น

- **`layer1_rf.py` — ระบบป้องกันชั้นที่ 1: Physical Layer (RF Fingerprinting Detector)**
  - เก็บฐานข้อมูลลายนิ้วมือคลื่นวิทยุของโหนดจริงทั้ง 3 ตัว (Enrollment Database)
  - วัดระยะห่าง (Euclidean Distance / k-NN) ของคลื่นที่เข้ามาเทียบกับเจ้าของตัวจริง หากห่างเกินเกณฑ์จะปัดตก (`Reject`) ทันทีเพื่อกันโหนดเถื่อนและการยิงซ้ำ (A1, A2)
  - *ออกแบบแบบ Plug-and-Play*: รอบแรกใช้ RF Vector จำลองเพื่อให้ Simulator รันได้ทันที และสามารถสลับนำโมเดล Deep Learning (CNN/ResNet) จริงมาเสียบแทนได้ในอนาคต

- **`layer2_physics.py` — ระบบป้องกันชั้นที่ 2: Application Layer (Physics-Informed Anomaly Detector)**
  - ตรวจสอบข้อมูลเซนเซอร์ (Payload) ที่ผ่าน Layer 1 เข้ามาแล้ว (รับมือกรณีบอร์ดจริงถูกแฮกหรือกุญแจรั่ว)
  - ตรวจสอบด้วยกฎฟิสิกส์และสถิติ:
    - **Physical Bounds**: ค่าอุณหภูมิ/ความชื้นอยู่ในช่วงที่เป็นไปได้หรือไม่
    - **Rate-of-Change**: ค่าเปลี่ยนแปลงเร็วเกินกฎธรรมชาติหรือไม่ (จับ A3)
    - **Trend / Cross-Sensor**: ค่าค่อยๆ ไหลเพี้ยนหนีประวัติเดิมหรือหนีจากโหนดข้างเคียงหรือไม่ (จับ A4)

- **`retrain.py` — ระบบฝึกป้องกันซ้ำ (Adversarial Retraining)**
  - อ่านไฟล์ Log จากโฟลเดอร์ `logs/` เพื่อดึงเคสที่ "โจมตีสำเร็จและหลุดรอดการตรวจจับได้"
  - นำข้อมูลเหล่านั้นกลับไปปรับเกณฑ์หรือเทรนโมเดล `layer1_rf.py` และ `layer2_physics.py` ใหม่ เพื่อปิดช่องโหว่และวัดความแข็งแกร่งที่เพิ่มขึ้น

---

### 2.4 โฟลเดอร์ `attacks/` — ชุดท่าโจมตี 6 แบบ (Bounded Action Space: A1–A6)

- **`registry.py` — สารบัญท่าโจมตี (Attack Registry)**
  - จับคู่ชื่อท่าโจมตี (เช่น `"A3_insider_tampering"`) กับฟังก์ชันในแต่ละไฟล์ ทำให้เวลาขยายจาก 1 ท่าเป็น 6 ท่า ไม่ต้องแก้โค้ดหลักใน `core/`

- **`a1_replay.py` (A1: Replay Attack)** — ก๊อปปี้ Packet เก่าของโหนดปกติมายิงซ้ำโดยใช้คลื่นของบอร์ด Attacker (ทดสอบ FCnt + Layer 1)
- **`a2_impersonation.py` (A2: Rogue-Node Impersonation)** — ปลอม `dev_addr` สวมรอยเป็นโหนดปกติและใส่ค่าเซนเซอร์ปลอม แต่คลื่น RF เป็นของบอร์ด Attacker (ทดสอบ Layer 1)
- **`a3_insider_tampering.py` (A3: Insider Tampering)** — จำลองว่าบอร์ดจริงถูกแฮก (คลื่นผ่าน Layer 1) แล้วกระชากค่าเซนเซอร์ให้กระโดดผิดปกติทันที (ทดสอบ Layer 2: Rate-of-Change)
- **`a4_gradual_drift.py` (A4: Gradual Drift / Splice)** — จำลองบอร์ดจริงถูกแฮกแล้วค่อยๆ บวกค่าเพี้ยน (`drift_rate`) ทีละนิดทุกรอบ หรือตัดต่อข้อมูลช่วงเวลาอื่นมาแทรก (ทดสอบ Layer 2: Trend / Cross-Sensor)
- **`a5_reactive_jamming.py` (A5: Reactive Jamming)** — จำลองการดักฟังและยิงคลื่นรบกวนชนสัญญาณโหนดปกติกลางอากาศ ทำให้แพ็กเกจสูญหาย (`delivery_ratio` ตก / DoS)
- **`a6_timing_injection.py` (A6: Timing Injection)** — จำลองการยิงแพ็กเกจแทรกนอกจังหวะรอบปกติ (`10 วินาที`) หรือยิงถี่เกินปกติเพื่อป่วนสถิติเวลา (`uplink_cadence`)

---

### 2.5 โฟลเดอร์ `agents/` — สมองผู้สั่งโจมตี (3 ระดับ)

- **`manual_agent.py`** — *(ขั้นที่ 1–2)* ตัวช่วยสำหรับมนุษย์ในการเลือกท่าโจมตีและกำหนดค่า `params` เองเพื่อส่งเข้า `env.step()`
- **`bo_bandit_agent.py`** — *(ขั้นที่ 3: Stage 1 AI)* ใช้ **Multi-Armed Bandit** เลือกท่าโจมตี A1–A6 และใช้ **Bayesian Optimization** ปรับจูนพารามิเตอร์ต่อเนื่องเพื่อหาจุดที่หลบหลีกการตรวจจับได้ดีที่สุด
- **`llm_agent.py`** — *(ขั้นที่ 4: Stage 2 AI)* ใช้ **Local LLM** อ่านประวัติ `Feedback` และ `reason` ย้อนหลัง แล้วคิดวิเคราะห์วางแผนแคมเปญโจมตีหลายขั้นตอนผ่านกลไก Safe Tool-Calling

---

### 2.6 โฟลเดอร์ `notebooks/` และ `logs/`

- **`01_manual_single_attack.ipynb`** — รันทดสอบขั้นที่ 1 (4 โหนด + Gateway 2 ชั้น + มนุษย์โจมตี 1 ท่า)
- **`02_manual_all_6_attacks.ipynb`** — รันทดสอบขั้นที่ 2 (มนุษย์โจมตีครบทั้ง 6 ท่า A1–A6 และเปรียบเทียบผล)
- **`03_bo_bandit_redteam.ipynb`** — รันทดสอบขั้นที่ 3 (ปล่อย BO+Bandit วิ่งหาช่องโหว่และพล็อตกราฟคะแนน)
- **`04_llm_redteam_and_retrain.ipynb`** — รันทดสอบขั้นที่ 4 (ปล่อย LLM วางแผนโจมตี + ทำ Adversarial Retraining + เทียบผลก่อนและหลัง)
- **`logs/`** — เก็บไฟล์บันทึกผล `.jsonl` (1 บรรทัด = 1 รอบการโจมตี เช่น `sim_events.jsonl`) สำหรับทำกราฟรายงาน, ให้ LLM อ่านย้อนหลัง และใช้ทำ Adversarial Retraining

---

### 2.7 โฟลเดอร์ `web/` — หน้าเว็บ Localhost Visualizer

- **`server.py`** — Localhost HTTP Server (ใช้ Python Standard Library ไม่ต้องลงแพ็กเกจเพิ่ม) เชื่อมต่อกับ `core/env.py` ผ่าน REST API (`/api/state`, `/api/step`, `/api/reset`, `/api/kill-switch`)
- **`index.html`** — หน้าเว็บแสดงภาพการทำงานของระบบแบบเรียลไทม์ตามแผนภาพสถาปัตยกรรม (โหนด ESP32-S3 4 ตัว -> Raspberry Pi Gateway Layer 1 & Layer 2 -> แผงสั่งโจมตี Manual, ปุ่ม Kill Switch, Feedback JSON และตาราง Audit Log)

**วิธีรันหน้าเว็บ Localhost:**
```bash
python simulation/web/server.py 8080
```
จากนั้นเปิดเบราว์เซอร์ไปที่ `http://127.0.0.1:8080`

---

## 3. รายละเอียดข้อมูลกลาง (`Packet`, `Action`, `Feedback`)

การทำงาน 1 รอบใน Simulator จะไหลผ่านข้อมูล 3 ชุดนี้:

```text
Agent ส่ง Action ──▶ AttackerNode สร้าง Packet ──▶ Gateway ตรวจ (Layer 1 -> Layer 2) ──▶ คืน Feedback กลับ Agent
```

### 3.1 `Packet` (ข้อมูลที่โหนดส่งเข้า Gateway)
```json
{
  "dev_addr": "NODE_1",
  "fcnt": 15,
  "timestamp": 150.0,
  "temp": 28.5,
  "humidity": 60.2,
  "rssi": -85.0,
  "snr": 8.5,
  "rf_vector": [0.12, -0.45, 0.88, 0.31],
  "is_attack": false,
  "attack_type": null
}
```
- **`dev_addr`**: รหัสประจำตัวโหนดที่ระบุมาในแพ็กเกจ (แฮกเกอร์ปลอมค่านี้ได้ใน A2)
- **`fcnt`**: Frame Counter นับลำดับแพ็กเกจ (`1, 2, 3...`) ใช้ตรวจการยิงซ้ำ (A1)
- **`timestamp`**: เวลาที่ส่ง/รับแพ็กเกจ (วินาที) ใช้ตรวจรอบเวลา (A6) และคำนวณอัตราการเปลี่ยนแปลงของค่าเซนเซอร์
- **`temp`, `humidity`**: ข้อมูลเซนเซอร์จริงข้างใน (Payload) ที่ส่งเข้า Layer 2
- **`rssi`, `snr`**: ความแรงสัญญาณวิทยุและคุณภาพสัญญาณเทียบเสียงรบกวน (ใช้ใน Physical / A5 Jamming)
- **`rf_vector`**: เวกเตอร์ลายนิ้วมือคลื่นวิทยุของฮาร์ดแวร์ที่ปลอมไม่ได้ (ใช้ตรวจใน Layer 1)
- **`is_attack`, `attack_type`**: ป้ายเฉลยของ Simulator (Gateway และ AI มองไม่เห็น ใช้เฉพาะตอนเก็บสถิติและคิดคะแนน)

### 3.2 `Action` (คำสั่งโจมตีที่ส่งให้โหนดสายลับ)
```json
{
  "attack_type": "A4_gradual_drift",
  "target_node": 1,
  "params": {
    "drift_rate": 0.15
  }
}
```
- **`attack_type`**: ชื่อท่าโจมตีที่เลือกจากขอบเขตที่อนุญาต (`"none"` หรือ `A1`–`A6`)
- **`target_node`**: หมายเลขโหนดปกติที่เป็นเป้าหมาย (`1`, `2`, หรือ `3`)
- **`params`**: พารามิเตอร์ปรับความแรง/ความเนียนของท่าโจมตีนั้นๆ เช่น `temp_offset` (A3), `drift_rate` (A4), `jam_power` (A5), `time_offset` (A6)

### 3.3 `Feedback` (ผลลัพธ์ที่ Gateway ตอบกลับให้ Agent)
```json
{
  "accepted": false,
  "blocked_by": "Layer2",
  "reason": "Rate-of-change exceeded: +35.0°C in 10s (limit 2.0°C)",
  "delivery_ratio": 0.95,
  "uplink_cadence": 10.0,
  "reward_score": -1.0
}
```
- **`accepted`**: `true` หากแพ็กเกจผ่านเข้าฐานข้อมูลหลักได้, `false` หากโดนบล็อกหรือสัญญาณเสียหาย
- **`blocked_by`**: ด่านที่ตรวจจับได้ (`null`, `"Physical"`, `"Layer1"`, `"Layer2"`)
- **`reason`**: ข้อความอธิบายเหตุผลสั้นๆ (ใช้แสดงผลให้คนดู และส่งให้ LLM อ่านเพื่อวางแผนรอบถัดไป)
- **`delivery_ratio`**: อัตราการส่งแพ็กเกจสำเร็จของโหนดเป้าหมาย (`0.0` – `1.0`)
- **`uplink_cadence`**: ระยะห่างรอบเวลาการส่งเฉลี่ย (วินาที)
- **`reward_score`**: คะแนนรวมของรอบนั้นคำนวณจาก `w1 * (โจมตีสำเร็จ) - w2 * (โดนจับได้) - w3 * (ต้นทุนพลังงาน)` ใช้ให้ Bandit + Bayesian Optimization เรียนรู้

---

## 4. แผนการพัฒนาทีละขั้น (Roadmap: ขั้นที่ 1 -> ขั้นที่ 4)

| ขั้นตอน | เป้าหมาย | ไฟล์ที่ต้องพัฒนาในขั้นนี้ |
| :--- | :--- | :--- |
| **ขั้นที่ 1** | มีสนามจำลอง 4 โหนด (ปกติ 3 + โจมตี 1) + Gateway 2 ชั้น และทดลองโจมตีแบบ **Manual 1 ท่า** | `config.py`, `schema.py`, `core/*`, `defense/layer1_rf.py`, `defense/layer2_physics.py`, `attacks/registry.py`, ท่าโจมตี 1 ไฟล์, `agents/manual_agent.py`, `01_manual_single_attack.ipynb` |
| **ขั้นที่ 2** | ขยายท่าโจมตีแบบ **Manual ให้ครบ 6 ท่า (A1–A6)** ในสนามเดียวกัน | เพิ่มอีก 5 ไฟล์ใน `attacks/` และรันทดสอบใน `02_manual_all_6_attacks.ipynb` |
| **ขั้นที่ 3** | นำ **Bayesian Optimization + Multi-Armed Bandit** มาเลือกท่าและจูนพารามิเตอร์แทนมนุษย์ | `agents/bo_bandit_agent.py`, `03_bo_bandit_redteam.ipynb` |
| **ขั้นที่ 4** | นำ **LLM Attack Planner** มาวางแผนโจมตีหลายขั้นตอน และทำ **Adversarial Retraining** อัปเกรดระบบป้องกัน | `agents/llm_agent.py`, `defense/retrain.py`, `04_llm_redteam_and_retrain.ipynb` |
