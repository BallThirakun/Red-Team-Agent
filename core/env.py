"""
env.py — ตัว Simulator กลาง (LoRaWANSimEnv)
หน้าที่: รวม NormalNode 3 ตัว + AttackerNode 1 ตัว + Gateway 2 ชั้น
มีเมธอดหลักคือ reset() และ step(action) พร้อมบันทึก Log ลง logs/
"""

import json
import pathlib
from datetime import datetime
from typing import Any, Dict, List, Optional

import config
from core.attacker_node import AttackerNode
from core.gateway import Gateway
from core.normal_node import NormalNode
from schema import Action, Feedback, Packet


class LoRaWANSimEnv:
    """สภาพแวดล้อมจำลอง LoRaWAN Gateway 4 โหนด (ปกติ 3 + โจมตี 1)"""

    def __init__(self, seed: int = 42, save_logs: bool = True):
        self.seed = seed
        self.save_logs = save_logs
        self.log_path = pathlib.Path(__file__).resolve().parent.parent / config.LOG_DIR / "sim_events.jsonl"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

        self.normal_nodes: Dict[int, NormalNode] = {}
        self.attacker: AttackerNode = AttackerNode(seed=seed + 500)
        self.gateway: Gateway = Gateway()
        self.current_time: float = 0.0
        self.step_count: int = 0
        self.kill_switch_active: bool = False
        self.history: List[Dict[str, Any]] = []
        self.latest_node_packets: Dict[str, Dict[str, Any]] = {}

        self.reset()

    def reset(self) -> Dict[str, Any]:
        """รีเซ็ตสนามจำลองใหม่ทั้งหมด และลงทะเบียน RF ของโหนดปกติทั้ง 3 ตัว"""
        self.current_time = 0.0
        self.step_count = 0
        self.kill_switch_active = False
        self.history.clear()
        self.latest_node_packets.clear()

        self.normal_nodes = {
            i: NormalNode(node_id=i, seed=self.seed) for i in range(1, config.NUM_NORMAL_NODES + 1)
        }
        self.attacker = AttackerNode(seed=self.seed + 500)
        self.gateway = Gateway()

        # Enrollment: ลงทะเบียนลายนิ้วมือ RF ตัวอย่างของโหนดปกติทั้ง 3 ตัวเข้า Layer 1
        for node in self.normal_nodes.values():
            samples = [node.sample_rf_vector(noise_std=0.04) for _ in range(10)]
            self.gateway.layer1.enroll(node.dev_addr, samples)

        # อุ่นเครื่อง 1 รอบปกติเพื่อให้ Layer 2 มีค่าตั้งต้นของทั้ง 3 โหนด
        self.step(Action(attack_type="none", target_node=1, params={}))
        return self.get_state()

    def set_kill_switch(self, active: bool) -> Dict[str, Any]:
        """เปิด/ปิด Human Kill Switch (หยุดการโจมตีทั้งหมดทันที)"""
        self.kill_switch_active = active
        return self.get_state()

    def _compute_reward(self, packet: Packet, feedback: Feedback) -> float:
        """คำนวณคะแนน Reward สำหรับ Agent ตามสูตร w1*success - w2*detected - w3*cost"""
        if not packet.is_attack:
            return 0.0
        attack_success = 1.0 if feedback.accepted else 0.0
        detected = 0.0 if feedback.accepted else 1.0
        energy_cost = 0.15
        score = (
            config.REWARD_W1_SUCCESS * attack_success
            - config.REWARD_W2_DETECTED * detected
            - config.REWARD_W3_COST * energy_cost
        )
        return round(score, 3)

    def _append_log(self, record: Dict[str, Any]) -> None:
        if not self.save_logs:
            return
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def step(self, action: Optional[Action] = None) -> Dict[str, Any]:
        """
        เดินเวลาไป 1 รอบ (10 วินาที):
        - โหนดปกติทั้ง 3 ตัวส่งข้อมูล (ยกเว้นถ้าโดน A3 สวมทับในรอบนั้น)
        - หากสั่งโจมตีและ Kill Switch ไม่ทำงาน โหนดสายลับจะส่ง Packet โจมตีเข้า Gateway
        คืนค่า: ผลลัพธ์ของรอบนั้นพร้อม Feedback หลักและข้อมูลสำหรับแสดงผล
        """
        if action is None:
            action = Action(attack_type="none", target_node=1, params={})

        self.step_count += 1
        self.current_time = round(self.step_count * config.UPLINK_INTERVAL_SEC, 2)

        effective_action = action
        if self.kill_switch_active and action.attack_type != "none":
            effective_action = Action(attack_type="none", target_node=action.target_node, params={})

        round_events: List[Dict[str, Any]] = []
        primary_feedback: Optional[Feedback] = None
        primary_trace: Dict[str, Any] = {}
        primary_packet: Optional[Packet] = None

        # 1. โหนดปกติส่งข้อมูล
        for node_id, node in self.normal_nodes.items():
            # ถ้าเป็น A3 (Insider Tampering) โหนดเป้าหมายจะส่งค่าที่ถูกแก้ไขแทนค่าปกติในรอบนี้
            if effective_action.attack_type == "A3_insider_tampering" and node_id == effective_action.target_node:
                continue
            pkt = node.generate_packet(self.current_time)
            fb, trace = self.gateway.process_packet(pkt)
            fb.reward_score = self._compute_reward(pkt, fb)

            ev = {
                "source": node.dev_addr,
                "packet": pkt.to_dict(),
                "feedback": fb.to_dict(),
                "trace": trace,
            }
            round_events.append(ev)
            self.latest_node_packets[node.dev_addr] = ev

            if effective_action.attack_type == "none" and node_id == effective_action.target_node:
                primary_feedback = fb
                primary_trace = trace
                primary_packet = pkt

        # 2. โหนดโจมตีส่งข้อมูล (ถ้าสั่งโจมตี)
        if effective_action.attack_type != "none":
            atk_pkt = self.attacker.execute(effective_action, self.normal_nodes, self.current_time)
            if atk_pkt is not None:
                fb, trace = self.gateway.process_packet(atk_pkt)
                fb.reward_score = self._compute_reward(atk_pkt, fb)
                ev = {
                    "source": self.attacker.dev_addr,
                    "packet": atk_pkt.to_dict(),
                    "feedback": fb.to_dict(),
                    "trace": trace,
                }
                round_events.append(ev)
                self.latest_node_packets[self.attacker.dev_addr] = ev
                # อัปเดตแสดงค่าที่ส่งในนามโหนดเป้าหมายด้วยถ้าเป็น Insider
                if effective_action.attack_type == "A3_insider_tampering":
                    self.latest_node_packets[atk_pkt.dev_addr] = ev

                primary_feedback = fb
                primary_trace = trace
                primary_packet = atk_pkt

        record = {
            "timestamp_wall": datetime.now().isoformat(timespec="seconds"),
            "step": self.step_count,
            "sim_time": self.current_time,
            "kill_switch": self.kill_switch_active,
            "action": effective_action.to_dict(),
            "primary_packet": primary_packet.to_dict() if primary_packet else None,
            "feedback": primary_feedback.to_dict() if primary_feedback else None,
            "trace": primary_trace,
            "events": round_events,
        }

        self.history.append(record)
        if len(self.history) > 100:
            self.history.pop(0)
        self._append_log(record)
        return record

    def get_state(self) -> Dict[str, Any]:
        """คืนสถานะปัจจุบันทั้งหมดของ Simulator สำหรับหน้า Dashboard"""
        return {
            "step": self.step_count,
            "sim_time": self.current_time,
            "kill_switch": self.kill_switch_active,
            "available_attacks": self.attacker.available_attacks(),
            "nodes": self.latest_node_packets,
            "gateway_stats": {
                "total_received": self.gateway.total_received,
                "total_accepted": self.gateway.total_accepted,
                "total_blocked_l1": self.gateway.total_blocked_l1,
                "total_blocked_l2": self.gateway.total_blocked_l2,
                "delivery_ratio": round(
                    self.gateway.total_accepted / max(1, self.gateway.total_received), 3
                ),
            },
            "latest_record": self.history[-1] if self.history else None,
            "history": self.history[-15:],
        }
