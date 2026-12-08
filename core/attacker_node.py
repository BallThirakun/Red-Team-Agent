"""
attacker_node.py — โหนดโจมตี 1 ตัว (ESP32-S3 Attacker Node)
หน้าที่: รับ Action จาก Agent แล้วเรียกท่าโจมตีที่ลงทะเบียนไว้ใน attacks/
"""

import random
from typing import Dict, List, Optional

import config
from attacks.registry import ATTACK_REGISTRY
# นำเข้าท่าโจมตีที่พร้อมใช้งาน (ขั้นที่ 1: เริ่มจาก A3)
import attacks.a3_insider_tampering  # noqa: F401
from schema import Action, Packet


class AttackerNode:
    """จำลองบอร์ด ESP32-S3 ตัวที่ 4 (Attacker / AI Red-Team Node)"""

    def __init__(self, seed: int = 999):
        self.dev_addr = "ATTACKER_4"
        self.rng = random.Random(seed)
        # ลายนิ้วมือคลื่นวิทยุของบอร์ดสายลับ (ต่างจากโหนดปกติทั้ง 3 ตัวอย่างชัดเจน)
        self.rf_centroid: List[float] = [
            round(self.rng.uniform(2.0, 3.0) if i % 2 == 0 else self.rng.uniform(-3.0, -2.0), 4)
            for i in range(config.RF_VECTOR_DIM)
        ]

    def sample_rf_vector(self, noise_std: float = 0.05) -> List[float]:
        return [round(v + self.rng.gauss(0.0, noise_std), 4) for v in self.rf_centroid]

    def available_attacks(self) -> List[str]:
        return sorted(ATTACK_REGISTRY.keys())

    def execute(self, action: Action, normal_nodes: Dict[int, object], timestamp: float) -> Optional[Packet]:
        """สร้าง Packet โจมตีตาม Action ที่สั่งเข้ามา"""
        if action.attack_type == "none":
            return None

        if action.attack_type not in ATTACK_REGISTRY:
            raise ValueError(
                f"Unknown attack_type '{action.attack_type}'. Available: {self.available_attacks()}"
            )

        target_node = normal_nodes.get(action.target_node)
        if target_node is None:
            raise ValueError(f"Invalid target_node {action.target_node}. Must be 1..{len(normal_nodes)}")

        attack_fn = ATTACK_REGISTRY[action.attack_type]
        return attack_fn(
            target_node=target_node,
            timestamp=timestamp,
            attacker_rf_vector=self.sample_rf_vector(),
            params=action.params,
        )
