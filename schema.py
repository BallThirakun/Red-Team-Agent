"""
schema.py — โครงสร้างข้อมูลกลาง (Data Schema) ที่ใช้สื่อสารกันทั้งระบบ
ประกอบด้วย 3 โครงสร้างหลัก: Packet, Action และ Feedback
"""

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


@dataclass
class Packet:
    """แพ็กเกจข้อมูลที่โหนด (ปกติหรือสายลับ) ส่งเข้ามายัง Gateway"""
    dev_addr: str                           # รหัสประจำตัวโหนด เช่น "NODE_1"
    fcnt: int                               # Frame Counter นับลำดับแพ็กเกจ (1, 2, 3...)
    timestamp: float                        # เวลาที่ส่ง/รับแพ็กเกจ (วินาที)
    temp: float                             # ค่าอุณหภูมิ (°C)
    humidity: float                         # ค่าความชื้น (%)
    rssi: float                             # ความแรงสัญญาณวิทยุ (dBm)
    snr: float                              # อัตราส่วนสัญญาณต่อเสียงรบกวน (dB)
    rf_vector: List[float]                  # เวกเตอร์ลายนิ้วมือคลื่นวิทยุของฮาร์ดแวร์
    is_attack: bool = False                 # เฉลยของ Simulator (Gateway/AI มองไม่เห็น)
    attack_type: Optional[str] = None       # ชื่อท่าโจมตี (เฉลยของ Simulator)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Action:
    """คำสั่งโจมตีที่คน (Manual) หรือ AI Agent ส่งให้โหนดสายลับ"""
    attack_type: str                        # "none" หรือ "A1_replay" .. "A6_timing_injection"
    target_node: int = 1                    # โหนดเป้าหมาย (1, 2, หรือ 3)
    params: Dict[str, Any] = field(default_factory=dict)  # พารามิเตอร์ปรับความแรง/ความเนียน

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Feedback:
    """ผลลัพธ์ที่ Gateway ส่งกลับให้ Agent เพื่อใช้ประเมินและวางแผนรอบถัดไป"""
    accepted: bool                          # แพ็กเกจผ่านเข้าฐานข้อมูลหลักได้หรือไม่
    blocked_by: Optional[str] = None        # None | "Physical" | "Layer1" | "Layer2"
    reason: str = ""                        # คำอธิบายเหตุผลสั้นๆ (สำหรับคนและ LLM)
    delivery_ratio: float = 1.0             # อัตราการส่งสำเร็จของโหนดเป้าหมาย (0.0 - 1.0)
    uplink_cadence: float = 10.0            # ระยะห่างรอบการส่งเฉลี่ย (วินาที)
    reward_score: float = 0.0               # คะแนน Reward สำหรับ Bandit / BO

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
