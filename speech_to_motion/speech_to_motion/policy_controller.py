"""High‑level task planner (PPO + IK fallback).

New feature: cartesian target `move_xyz` where target is (x,y,z) in cm
relative to the gripper tip being 0,0,0.
"""

import time
from pathlib import Path
from typing import Dict, Tuple
import numpy as np

try:
    from stable_baselines3 import PPO
except ImportError:
    PPO = None

# Optional lightweight IK fallback
try:
    from ikpy.chain import Chain
except ImportError:
    Chain = None


class PolicyPlanner:
    def __init__(self, motion_commander):
        self.mc = motion_commander
        self.models: Dict[str, "PPO"] = {}
        self.device = 'cpu'
        self._load_policies(['move_forward', 'move_up', 'move_xyz'])

        # Build IK chain if ikpy is available
        self.ik_chain = self._build_ik_chain() if Chain else None

    # -------------- Public entry --------------
    def process_command(self, cmd: dict):
        if cmd.get('type') == 'joint':
            self.mc.send_motion({'intent': 'move', 'params': {'joint': cmd['joint'], 'value': cmd['value']}})
            return

        if cmd.get('type') != 'task':
            self._log("Unsupported command structure")
            return

        task = cmd['task']
        if task in ['return_home', 'return home']:
            self._log("Routing return_home to motion commander.")
            self.mc.send_motion({'intent': 'return_home'})
        elif task == 'move_xyz':
            self._move_xyz(cmd['target_cm'])
        elif task == 'move_forward':
            self._move_forward(cmd['distance_cm'])
        elif task == 'move_up':
            self._move_up(cmd['distance_cm'])
        else:
            self._log(f"Unknown task {task}")


    # -------------- Cartesian move --------------
    def _move_xyz(self, target_cm: Tuple[float,float,float]):
        if self._execute_policy('move_xyz', target_cm):
            return
        if self.ik_chain is None:
            self._log("Neither PPO nor IK available for move_xyz."); return
        self._ik_move(target_cm)

    def _ik_move(self, target_cm):
        tx, ty, tz = [c/100.0 for c in target_cm]  # convert cm→m
        target_frame = np.eye(4)
        target_frame[:3, 3] = [tx, ty, tz]
        ik_sol = self.ik_chain.inverse_kinematics(target_frame)
        joint_keys = ['base', 'shoulder_rotation', 'shoulder_pitch', 'elbow', 'wrist_pitch', 'wrist_roll']
        for i, val in enumerate(ik_sol[1:7]):  # skip fixed base index 0
            self.mc.send_motion({'intent': 'move', 'params': {'joint': joint_keys[i], 'value': float(val)}})
        time.sleep(0.1)

    # -------------- Simple existing tasks --------------
    def _move_forward(self, dist_cm):
        if self._execute_policy('move_forward', dist_cm):
            return
        delta = dist_cm / 100.0
        self._heuristic_joint_delta(elbow=delta, shoulder_pitch=-delta/2)

    def _move_up(self, dist_cm):
        if self._execute_policy('move_up', dist_cm):
            return
        delta = dist_cm / 100.0
        self._heuristic_joint_delta(shoulder_pitch=delta, elbow=-delta/2)

    # -------------- Helpers --------------
    def _load_policies(self, skills):
        if PPO is None:
            self._log("Stable‑Baselines3 missing – skipping PPO load."); return
        policy_dir = Path(__file__).resolve().parent / 'policies'
        for s in skills:
            ck = policy_dir / f'ppo_{s}.zip'
            if ck.exists():
                self.models[s] = PPO.load(ck, device=self.device)
                self._log(f"Loaded PPO for {s}.")

    def _execute_policy(self, skill, target):
        model = self.models.get(skill)
        if model is None:
            return False
        obs = np.zeros(model.observation_space.shape)
        if isinstance(target, tuple):
            obs[:3] = np.array(target) / 100.0  # normalize xyz
        else:
            obs[0] = float(target) / 100.0
        for _ in range(30):
            action, _ = model.predict(obs, deterministic=False)
            self._apply_action_vector(action)
            time.sleep(0.1)
        return True

    def _apply_action_vector(self, vec):
        joints = ['base', 'shoulder_rotation', 'shoulder_pitch', 'elbow', 'wrist_pitch', 'wrist_roll', 'gripper']
        for idx, delta in enumerate(vec[:len(joints)]):
            self.mc.send_motion({'intent': 'move', 'params': {'joint': joints[idx], 'value': float(delta)}})

    def _heuristic_joint_delta(self, **joint_deltas):
        for j, val in joint_deltas.items():
            self.mc.send_motion({'intent': 'move', 'params': {'joint': j, 'value': val}})
        time.sleep(0.1)

    def _build_ik_chain(self):
        if Chain is None:
            return None
        urdf_path = Path(__file__).resolve().parent.parent / '..' / '..' / 'SO-100-arm' / 'urdf' / 'so_100_arm_5dof.urdf'
        if not urdf_path.exists():
            self._log("IK URDF not found; IK disabled.")
            return None
        return Chain.from_urdf_file(str(urdf_path))

    def _log(self, msg):
        try:
            self.mc.get_logger().info(f"[PolicyPlanner] {msg}")
        except AttributeError:
            print(f"[PolicyPlanner] {msg}")
