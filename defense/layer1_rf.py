"""
layer1_rf.py — ระบบป้องกันชั้นที่ 1: Physical Layer (RF Fingerprinting Detector)
หน้าที่: เก็บฐานข้อมูลลายนิ้วมือ RF ของโหนดจริง 3 ตัว และตรวจจับโหนดเถื่อนด้วย k-NN (Euclidean Distance)
"""

import math
from typing import Dict, List, Tuple

import config
from schema import Packet


def euclidean_distance(v1: List[float], v2: List[float]) -> float:
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(v1, v2)))


class Layer1RFDetector:
    """Layer 1: ตรวจสอบลายนิ้วมือคลื่นวิทยุของฮาร์ดแวร์ด้วย k-NN"""

    def __init__(self, threshold: float = config.LAYER1_RF_THRESHOLD, k: int = config.LAYER1_KNN_K):
        self.threshold = threshold
        self.k = k
        self.enrollment_db: Dict[str, List[List[float]]] = {}

    def enroll(self, dev_addr: str, samples: List[List[float]]) -> None:
        """ลงทะเบียนลายนิ้วมือคลื่นวิทยุของโหนดจริงเข้าฐานข้อมูล"""
        self.enrollment_db[dev_addr] = [list(s) for s in samples]

    def inspect(self, packet: Packet) -> Tuple[bool, str, float]:
        """
        ตรวจ Packet ที่เข้ามา
        คืนค่า: (passed, reason, distance)
        """
        if packet.dev_addr not in self.enrollment_db:
            return False, f"Unknown device address: {packet.dev_addr}", 99.0

        samples = self.enrollment_db[packet.dev_addr]
        distances = sorted(euclidean_distance(packet.rf_vector, s) for s in samples)
        top_k = distances[: max(1, min(self.k, len(distances)))]
        avg_dist = round(sum(top_k) / len(top_k), 4)

        if avg_dist > self.threshold:
            return (
                False,
                f"RF mismatch for {packet.dev_addr}: dist={avg_dist:.3f} > threshold={self.threshold:.2f}",
                avg_dist,
            )

        return (
            True,
            f"RF verified for {packet.dev_addr} (dist={avg_dist:.3f} <= {self.threshold:.2f})",
            avg_dist,
        )
