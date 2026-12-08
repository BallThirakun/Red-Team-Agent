"""
registry.py — สารบัญท่าโจมตี (Attack Registry)
หน้าที่: รวมรายชื่อท่าโจมตี A1-A6 เพื่อให้ env.py และ attacker_node.py เรียกใช้ได้อัตโนมัติ
"""

ATTACK_REGISTRY = {}


def register_attack(name: str):
    """Decorator สำหรับลงทะเบียนท่าโจมตี"""
    def decorator(fn):
        ATTACK_REGISTRY[name] = fn
        return fn
    return decorator
