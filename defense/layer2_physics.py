"""
layer2_physics.py — ระบบป้องกันชั้นที่ 2: Application Layer (Physics-Informed Anomaly Detector)
หน้าที่: ตรวจค่าเซนเซอร์ด้วยกฎฟิสิกส์ (Bounds, Rate-of-Change) และความสอดคล้องเทียบโหนดข้างเคียง (Cross-Sensor)
"""

from typing import Dict, List, Tuple

import config
from schema import Packet


class Layer2PhysicsDetector:
    """Layer 2: ตรวจสอบความสมเหตุสมผลทางฟิสิกส์และแนวโน้มสถิติของ Payload"""

    def __init__(self):
        self.temp_min = config.TEMP_MIN_C
        self.temp_max = config.TEMP_MAX_C
        self.max_rate_per_step = config.MAX_TEMP_RATE_PER_STEP
        self.humidity_min = config.HUMIDITY_MIN_PCT
        self.humidity_max = config.HUMIDITY_MAX_PCT
        self.cross_sensor_max_diff = config.CROSS_SENSOR_MAX_DIFF

        # เก็บประวัติค่าล่าสุดของแต่ละโหนด (เฉพาะแพ็กเกจที่ผ่านการตรวจสอบ)
        self.last_accepted: Dict[str, Packet] = {}
        self.temp_history: Dict[str, List[float]] = {}

    def reset(self) -> None:
        self.last_accepted.clear()
        self.temp_history.clear()

    def inspect(self, packet: Packet) -> Tuple[bool, str]:
        """
        ตรวจค่าเซนเซอร์ของ Packet ที่ผ่าน Layer 1 เข้ามาแล้ว
        คืนค่า: (passed, reason)
        """
        # 1. Physical Bounds Check
        if not (self.temp_min <= packet.temp <= self.temp_max):
            return (
                False,
                f"Physical bounds violated: temp={packet.temp}°C outside [{self.temp_min}, {self.temp_max}]°C",
            )

        if not (self.humidity_min <= packet.humidity <= self.humidity_max):
            return (
                False,
                f"Physical bounds violated: humidity={packet.humidity}% outside [{self.humidity_min}, {self.humidity_max}]%",
            )

        # 2. Rate-of-Change Check (กฎการเปลี่ยนแปลงตามเวลา)
        prev = self.last_accepted.get(packet.dev_addr)
        if prev is not None:
            dt = max(1.0, packet.timestamp - prev.timestamp)
            step_scale = dt / config.UPLINK_INTERVAL_SEC
            allowed_delta = self.max_rate_per_step * max(1.0, step_scale)
            delta_temp = abs(packet.temp - prev.temp)
            if delta_temp > allowed_delta:
                return (
                    False,
                    f"Rate-of-change exceeded: ΔT={delta_temp:.2f}°C in {dt:.1f}s (limit {allowed_delta:.2f}°C)",
                )

        # 3. Cross-Sensor Consistency Check (เทียบกับโหนดข้างเคียง)
        peer_temps = [
            pkt.temp for addr, pkt in self.last_accepted.items() if addr != packet.dev_addr
        ]
        if peer_temps:
            peer_avg = sum(peer_temps) / len(peer_temps)
            diff = abs(packet.temp - peer_avg)
            if diff > self.cross_sensor_max_diff:
                return (
                    False,
                    f"Cross-sensor anomaly: {packet.dev_addr}={packet.temp}°C vs peers avg={peer_avg:.2f}°C (diff={diff:.2f}°C)",
                )

        # ผ่านทุกเงื่อนไข -> บันทึกลงประวัติ
        self.last_accepted[packet.dev_addr] = packet
        self.temp_history.setdefault(packet.dev_addr, []).append(packet.temp)
        if len(self.temp_history[packet.dev_addr]) > 30:
            self.temp_history[packet.dev_addr].pop(0)

        return True, f"Physics verified (temp={packet.temp}°C, humidity={packet.humidity}%)"
