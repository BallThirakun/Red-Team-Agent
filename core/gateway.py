"""
gateway.py — LoRaWAN Gateway จำลอง (Raspberry Pi + LoRa Concentrator)
หน้าที่: รับ Packet -> ตรวจ Layer 1 (RF Fingerprinting) -> ตรวจ Layer 2 (Physics-Informed) -> คืน Feedback
"""

from typing import Any, Dict, Tuple

import config
from defense.layer1_rf import Layer1RFDetector
from defense.layer2_physics import Layer2PhysicsDetector
from schema import Feedback, Packet


class Gateway:
    """จำลอง Raspberry Pi LoRaWAN Gateway พร้อมระบบป้องกัน 2 ชั้น"""

    def __init__(self):
        self.layer1 = Layer1RFDetector()
        self.layer2 = Layer2PhysicsDetector()
        self.total_received = 0
        self.total_accepted = 0
        self.total_blocked_l1 = 0
        self.total_blocked_l2 = 0
        self.last_timestamps: Dict[str, float] = {}
        self.cadence_samples: Dict[str, float] = {}

    def reset_stats(self) -> None:
        self.layer2.reset()
        self.total_received = 0
        self.total_accepted = 0
        self.total_blocked_l1 = 0
        self.total_blocked_l2 = 0
        self.last_timestamps.clear()
        self.cadence_samples.clear()

    def process_packet(self, packet: Packet) -> Tuple[Feedback, Dict[str, Any]]:
        """
        ประมวลผล Packet ผ่าน Layer 1 และ Layer 2
        คืนค่า: (Feedback, layer_trace dict สำหรับแสดงผลบน Dashboard)
        """
        self.total_received += 1

        # คำนวณ Uplink Cadence ของโหนดนี้
        prev_ts = self.last_timestamps.get(packet.dev_addr)
        cadence = config.UPLINK_INTERVAL_SEC
        if prev_ts is not None:
            cadence = round(max(0.1, packet.timestamp - prev_ts), 2)
        self.last_timestamps[packet.dev_addr] = packet.timestamp
        self.cadence_samples[packet.dev_addr] = cadence

        trace: Dict[str, Any] = {
            "layer1_status": "PENDING",
            "layer1_detail": "",
            "layer1_distance": None,
            "layer2_status": "SKIPPED",
            "layer2_detail": "Skipped (blocked at Layer 1)",
        }

        # --- Layer 1: Physical RF Fingerprinting ---
        l1_pass, l1_reason, l1_dist = self.layer1.inspect(packet)
        trace["layer1_distance"] = l1_dist
        trace["layer1_detail"] = l1_reason

        if not l1_pass:
            self.total_blocked_l1 += 1
            trace["layer1_status"] = "BLOCKED"
            delivery_ratio = round(self.total_accepted / max(1, self.total_received), 3)
            fb = Feedback(
                accepted=False,
                blocked_by="Layer1",
                reason=l1_reason,
                delivery_ratio=delivery_ratio,
                uplink_cadence=cadence,
                reward_score=0.0,
            )
            return fb, trace

        trace["layer1_status"] = "PASSED"

        # --- Layer 2: Physics-Informed Anomaly Detector ---
        l2_pass, l2_reason = self.layer2.inspect(packet)
        trace["layer2_detail"] = l2_reason

        if not l2_pass:
            self.total_blocked_l2 += 1
            trace["layer2_status"] = "BLOCKED"
            delivery_ratio = round(self.total_accepted / max(1, self.total_received), 3)
            fb = Feedback(
                accepted=False,
                blocked_by="Layer2",
                reason=l2_reason,
                delivery_ratio=delivery_ratio,
                uplink_cadence=cadence,
                reward_score=0.0,
            )
            return fb, trace

        # --- ผ่านทั้ง 2 ชั้น ---
        self.total_accepted += 1
        trace["layer2_status"] = "PASSED"
        delivery_ratio = round(self.total_accepted / max(1, self.total_received), 3)
        fb = Feedback(
            accepted=True,
            blocked_by=None,
            reason=f"Accepted | L1: {l1_reason} | L2: {l2_reason}",
            delivery_ratio=delivery_ratio,
            uplink_cadence=cadence,
            reward_score=0.0,
        )
        return fb, trace
