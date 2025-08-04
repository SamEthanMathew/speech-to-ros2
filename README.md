# speech-to-ros2

## Overview

This project enables controlling the LeRobot SO100 robotic arm using speech input. It converts spoken commands into ROS2 motion commands that move the robot accordingly. This integration allows intuitive voice-driven control of the robot's movements.

## Features

- Speech recognition input interface
- Conversion of speech commands into ROS2 robot motion commands
- Supported on LeRobot SO100 robot arm (5-DOF)
- Designed with ROS2 middleware for ease of integration
- Extensible for additional speech commands and robot platforms

## Requirements

- ROS2 (version compatible with your environment)
- Microphone for speech input
- LeRobot SO100 robot arm setup with ROS2
- Speech recognition dependencies (e.g., Python packages)

## Setup

1. Clone the repository:

```
git clone https://github.com/SamEthanMathew/speech-to-ros2.git
cd speech-to-ros2
```


2. Install dependencies as needed (e.g., speech recognition libraries, ROS2 packages).

3. Build the ROS2 workspace if applicable.

## Usage

1. Ensure your LeRobot SO100 robotic arm is powered and ROS2 nodes for the robot are running.

2. Launch the speech-to-ROS2 bridge:

```
ros2 launch speech_to_ros2 speech_to_ros2.launch.py
```

3. Speak commands into your microphone following the supported vocabulary; these will be translated into corresponding motion commands for the robot.

## Extending

You can customize or extend the speech commands mapping to control additional robot features or other ROS2-enabled robots by modifying the speech command processing node.

## Notes

- Currently tested and set up specifically for LeRobot SO100.
- Adaptations may be required for other robots or ROS2 configurations.


