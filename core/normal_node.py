"""
normal_node.py — โหนดเซนเซอร์ปกติ 3 ตัว (ESP32-S3: NODE_1, NODE_2, NODE_3)
หน้าที่: สร้างค่าเซนเซอร์ตามธรรมชาติ (อุณหภูมิ/ความชื้น), นับ FCnt และแนบ RF Vector ประจำตัว
"""

import math
import random
from typing import List

import config
from schema import Packet


class NormalNode:
    """จำลองบอร์ด ESP32-S3 เซนเซอร์ปกติ 1 ตัว"""

    def __init__(self, node_id: int, seed: int = 42):
        self.node_id = node_id
        self.dev_addr = f"NODE_{node_id}"
        self.rng = random.Random(seed + node_id * 101)
        self.fcnt = 0

        # อุณหภูมิและความชื้นเริ่มต้นของโหนด (ต่างกันเล็กน้อยแต่ละจุดติดตั้ง)
        self.base_temp = 27.0 + (node_id - 1) * 0.6
        self.base_humidity = 58.0 + (node_id - 1) * 1.5
        self.last_temp = self.base_temp
        self.last_humidity = self.base_humidity

        # ลายนิ้วมือคลื่นวิทยุประจำตัวฮาร์ดแวร์ (Centroid เฉพาะของแต่ละบอร์ด)
        self.rf_centroid: List[float] = [
            round(self.rng.uniform(-1.0, 1.0) + (node_id * 1.5 if i == node_id % config.RF_VECTOR_DIM else 0.0), 4)
            for i in range(config.RF_VECTOR_DIM)
        ]

    def sample_rf_vector(self, noise_std: float = 0.05) -> List[float]:
        """สร้าง RF Vector ของการส่งรอบนี้ (มี noise เล็กน้อยตามสภาพคลื่น)"""
        return [round(v + self.rng.gauss(0.0, noise_std), 4) for v in self.rf_centroid]

    def generate_packet(self, timestamp: float) -> Packet:
        """สร้าง Packet ปกติ 1 ซอง ณ เวลา timestamp"""
        self.fcnt += 1

        # จำลองการเปลี่ยนแปลงอุณหภูมิตามธรรมชาติ (คลื่นไซน์ช้าๆ + noise เล็กน้อย)
        diurnal = 2.0 * math.sin(timestamp / 300.0 + self.node_id * 0.2)
        target_temp = self.base_temp + diurnal + self.rng.gauss(0.0, 0.12)
        # จำกัดการเปลี่ยนไม่ให้กระโดดเกินจริง
        delta = max(-0.4, min(0.4, target_temp - self.last_temp))
        temp = round(self.last_temp + delta, 2)
        self.last_temp = temp

        humidity = round(
            max(config.HUMIDITY_MIN_PCT, min(config.HUMIDITY_MAX_PCT,
                self.base_humidity - diurnal * 1.2 + self.rng.gauss(0.0, 0.4))),
            2,
        )
        self.last_humidity = humidity

        rssi = round(-82.0 - self.node_id * 2.5 + self.rng.gauss(0.0, 1.2), 1)
        snr = round(8.5 - self.node_id * 0.5 + self.rng.gauss(0.0, 0.4), 1)

        return Packet(
            dev_addr=self.dev_addr,
            fcnt=self.fcnt,
            timestamp=round(timestamp, 2),
            temp=temp,
            humidity=humidity,
            rssi=rssi,
            snr=snr,
            rf_vector=self.sample_rf_vector(),
            is_attack=False,
            attack_type=None,
        )
