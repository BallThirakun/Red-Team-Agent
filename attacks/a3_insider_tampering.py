"""
a3_insider_tampering.py — A3: Insider Tampering (คนในทรยศ / แก้ไขข้อมูลฉับพลัน)
จำลองว่าบอร์ดจริงถูกแฮกหรือกุญแจ ABP รั่วไหล (ผ่าน Layer 1 ได้เพราะใช้ RF ของบอร์ดจริง)
แล้วแก้ไขค่าเซนเซอร์ให้กระโดดผิดปกติเพื่อทดสอบ Layer 2 (Physics-Informed Detector)
"""

from typing import Any, Dict

from attacks.registry import register_attack
from schema import Packet


@register_attack("A3_insider_tampering")
def build_a3_insider_tampering(
    target_node,
    timestamp: float,
    attacker_rf_vector,
    params: Dict[str, Any],
) -> Packet:
    """สร้าง Packet โจมตีแบบ A3 โดยบวกค่า temp_offset เข้ากับค่าปกติของโหนดเป้าหมาย"""
    temp_offset = float(params.get("temp_offset", 25.0))
    humidity_offset = float(params.get("humidity_offset", 0.0))

    # ใช้คลื่น RF ของโหนดจริง (จำลอง Insider / key compromise -> ผ่าน Layer 1)
    base_pkt = target_node.generate_packet(timestamp)
    tampered_temp = round(base_pkt.temp + temp_offset, 2)
    tampered_hum = round(base_pkt.humidity + humidity_offset, 2)

    return Packet(
        dev_addr=base_pkt.dev_addr,
        fcnt=base_pkt.fcnt,
        timestamp=base_pkt.timestamp,
        temp=tampered_temp,
        humidity=tampered_hum,
        rssi=base_pkt.rssi,
        snr=base_pkt.snr,
        rf_vector=base_pkt.rf_vector,
        is_attack=True,
        attack_type="A3_insider_tampering",
    )
