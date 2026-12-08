"""
manual_agent.py — ขั้นที่ 1-2: ตัวช่วยสำหรับมนุษย์สั่งโจมตีเอง (Manual Red-Teaming)
"""

from typing import Any, Dict

from schema import Action


class ManualAgent:
    """ตัวช่วยสร้าง Action จากคำสั่งที่มนุษย์เลือก"""

    @staticmethod
    def build_action(attack_type: str, target_node: int = 1, params: Dict[str, Any] = None) -> Action:
        return Action(
            attack_type=attack_type,
            target_node=int(target_node),
            params=params or {},
        )
