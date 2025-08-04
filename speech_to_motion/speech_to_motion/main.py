
import rclpy

from speech_to_motion.speech_node import SpeechToTextNode
from speech_to_motion.intent_parser import parse_intent
from speech_to_motion.command_publisher import MotionCommander
from speech_to_motion.policy_controller import PolicyPlanner  # NEW

def main():
    rclpy.init()

    mode = input("Select input mode:\n1. Voice command\n2. Typed command\nEnter 1 or 2: ")
    motion_commander = MotionCommander()
    policy_planner = PolicyPlanner(motion_commander)

    if mode == '1':
        speech_node = SpeechToTextNode(callback=lambda text: handle_input(text, policy_planner))
        try:
            rclpy.spin(speech_node)
        except KeyboardInterrupt:
            pass
        speech_node.destroy_node()
    elif mode == '2':
        try:
            while True:
                typed_input = input("Type your command (or 'exit' to quit): ")
                if typed_input.lower() == 'exit':
                    break
                handle_input(typed_input, policy_planner)
        except KeyboardInterrupt:
            pass
    else:
        print("Invalid input. Exiting.")

    motion_commander.destroy_node()
    rclpy.shutdown()

def handle_input(text, planner):
    print(f"[User Input] '{text}'")
    cmd = parse_intent(text)
    if cmd:
        print(f"[Parsed Intent] {cmd}")
        planner.process_command(cmd)
    else:
        print("[Warning] Could not parse intent from input.")


if __name__ == '__main__':
    main()



"""
import rclpy
from speech_to_motion.command_publisher import MotionCommander

def main():
    rclpy.init()
    motion_commander = MotionCommander()

    move_cmd = {
        'intent': 'move',
        'params': {
            'joint': 'elbow',
            'value': 0.5
        }
    }
    motion_commander.send_motion(move_cmd)

    try:
        rclpy.spin(motion_commander)
    except KeyboardInterrupt:
        pass

    motion_commander.destroy_node()
    rclpy.shutdown()
"""
