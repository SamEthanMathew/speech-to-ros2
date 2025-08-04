"""ROS 2 Action‑based motion commander supporting:
  * Multi‑point trajectories
  * Joint limits
  * Feedback & retry
"""

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectoryPoint
from controller_manager_msgs.srv import ListControllers, SwitchController, LoadController

SUCCESS_STATUS = 4 


class MotionCommander(Node):
    def __init__(self):
        super().__init__('motion_commander')

        self.joint_names = [
            "Shoulder_Rotation",
            "Shoulder_Pitch",
            "Elbow",
            "Wrist_Pitch",
            "Wrist_Roll"
        ]

        self.joint_limits = {
            "Shoulder_Rotation": (-1.57, 1.57),
            "Shoulder_Pitch": (-1.57, 1.57),
            "Elbow": (-1.57, 1.57),
            "Wrist_Pitch": (-1.57, 1.57),
            "Wrist_Roll": (-3.1416, 3.1416)
        }

        self.current_positions = [0.0] * len(self.joint_names)
        self.points_buffer = []
        self.next_time_from_start = 2

        self.retry_attempted = False
        self._last_goal_msg = None

        self.traj_client = ActionClient(self, FollowJointTrajectory,
                                        '/so_100_arm_controller/follow_joint_trajectory')
        self._activate_controller('so_100_arm_controller')

    # ——— Controller activation utilities ———
    def _activate_controller(self, name: str):
        list_cli = self.create_client(ListControllers, '/controller_manager/list_controllers')
        load_cli = self.create_client(LoadController, '/controller_manager/load_controller')
        switch_cli = self.create_client(SwitchController, '/controller_manager/switch_controller')

        list_cli.wait_for_service(); load_cli.wait_for_service(); switch_cli.wait_for_service()
        fut = list_cli.call_async(ListControllers.Request()); rclpy.spin_until_future_complete(self, fut)
        running = [c.name for c in fut.result().controller] if fut.result() else []
        if name not in running:
            fut2 = load_cli.call_async(LoadController.Request(name=name)); rclpy.spin_until_future_complete(self, fut2)
            sreq = SwitchController.Request(activate_controllers=[name], strictness=SwitchController.Request.BEST_EFFORT)
            fut3 = switch_cli.call_async(sreq); rclpy.spin_until_future_complete(self, fut3)

    # ——— Public API ———
    def send_motion(self, move_cmd: dict):
        print("SEND MOTION HAS BEEN ACTIVATED")
        if move_cmd.get('intent') == 'return_home':
            self._send_home_position()
            return

        if move_cmd.get('intent') != 'move':
            return

        joint = move_cmd['params']['joint']
        value = float(move_cmd['params']['value'])

        key_map = {
            'shoulder_rotation': 'Shoulder_Rotation',
            'shoulder_pitch': 'Shoulder_Pitch',
            'elbow': 'Elbow',
            'wrist_pitch': 'Wrist_Pitch',
            'wrist_roll': 'Wrist_Roll'
        }
        joint_name = key_map.get(joint)
        if joint_name not in self.joint_names:
            self.get_logger().warn(f"Unknown joint: {joint_name}")
            return

        lo, hi = self.joint_limits[joint_name]
        value = max(min(value, hi), lo)
        idx = self.joint_names.index(joint_name)
        self.current_positions[idx] = value

        p = JointTrajectoryPoint()
        p.positions = self.current_positions.copy()
        p.velocities = [0.0]*len(self.joint_names)
        p.time_from_start.sec = self.next_time_from_start
        self.next_time_from_start += 2
        self.points_buffer = [p]
        self._send_buffered_goal()

    def _send_home_position(self):
        self.get_logger().info("Sending robot to home position")
        # Convert home position servo values to radians
        home_servo_values = [2066, 373, 3371, 2081, 2030]  # raw positions for servos 1-5
        radians = [(val - 2048) / 4096.0 * 2 * 3.1416 for val in home_servo_values]
        self.current_positions = radians

        p = JointTrajectoryPoint()
        p.positions = self.current_positions
        p.velocities = [0.0]*len(self.joint_names)
        p.time_from_start.sec = self.next_time_from_start
        self.next_time_from_start += 2
        self.points_buffer = [p]
        self._send_buffered_goal()

    # ——— Internal: send & feedback ———
    def _send_buffered_goal(self):
        goal = FollowJointTrajectory.Goal(); goal.trajectory.joint_names = self.joint_names
        goal.trajectory.points = list(self.points_buffer)
        self.traj_client.wait_for_server()
        goal_future = self.traj_client.send_goal_async(goal)
        goal_future.add_done_callback(self._goal_response_callback)

    def _goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error("Goal rejected by controller.")
            return

        self.get_logger().info("Goal accepted")
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self._result_callback)

    def _result_callback(self, future):
        result = future.result().result
        status = future.result().status
        if status == SUCCESS_STATUS:
            self.get_logger().info("Trajectory completed successfully.")
        else:
            self.get_logger().error(f"Trajectory failed with status {status}")