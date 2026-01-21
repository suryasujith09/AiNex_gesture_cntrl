# Humanoid Mimic - Binary Gesture Control System

A sophisticated gesture control system for humanoid robots using MediaPipe hand tracking and binary finger encoding with a Finite State Machine (FSM) architecture.

## Features

- 🖐️ **Binary Finger Encoding**: Each finger (Thumb, Index, Middle, Ring, Pinky) is encoded as 0 (Open) or 1 (Closed)
- 🔄 **4-State FSM**: SCANNING → VALIDATION → EXECUTION → RESET workflow prevents accidental triggers
- 🤖 **Robot Integration**: Full ROS Noetic integration for AiNex humanoid robot
- 📊 **Visual Feedback**: Real-time display of binary patterns, FSM state, and validation progress
- 🎯 **Configurable Gestures**: Easy-to-customize gesture-to-action mappings

## System Requirements

### Hardware
- Camera (USB or built-in)
- AiNex Humanoid Robot (for robot mode)
- Raspberry Pi 4 or compatible system

### Software
- ROS Noetic
- Python 3.8+
- OpenCV 4.x
- MediaPipe
- Docker (optional)

## Installation

### 1. Clone the Repository

```bash
cd ~/ros_ws/src
git clone <your-repo-url> humanoid_mimic
cd humanoid_mimic
```

### 2. Install Dependencies

```bash
# Install Python dependencies
pip3 install mediapipe opencv-python opencv-contrib-python

# Install ROS dependencies
sudo apt-get install ros-noetic-cv-bridge ros-noetic-std-msgs ros-noetic-sensor-msgs
```

### 3. Build the Package

```bash
cd ~/ros_ws
catkin_make
source devel/setup.bash
```

## Usage

### Standalone Mode (No Robot)

Test gesture recognition without robot hardware:

```bash
cd ~/ros_ws/src/humanoid_mimic
python3 humanoid_dashboard.py
```

### Robot Mode

Run with full robot integration:

```bash
cd ~/ros_ws/src/humanoid_mimic
./main.py
```

### Docker Mode

If using Docker container:

```bash
./launch_docker.sh
```

## Gesture Mappings

| Binary Pattern | Gesture | Action | Description |
|----------------|---------|--------|-------------|
| `[0,0,0,0,0]` | Full Open Palm | dhurandhar_final | All fingers open |
| `[1,0,0,0,1]` | Three Fingers | dhurandhar_final | Index+Middle+Ring |
| `[1,1,1,1,1]` | Fist | greet | All fingers closed |
| `[1,0,1,1,1]` | Index Only | hands_up | Point up |
| `[1,0,0,1,1]` | Peace Sign | shake_hands | V sign |
| `[1,0,0,0,0]` | Four Fingers | wave | Four fingers open |
| `[0,1,1,1,1]` | Thumbs Up | greet | Thumb extended |

**Format**: `[Thumb, Index, Middle, Ring, Pinky]` where 0=Open, 1=Closed

## FSM States

### State A: SCANNING 🟢
- Continuously analyzes hand landmarks
- Detects binary finger patterns
- Transitions to VALIDATION when pattern matches command

### State B: VALIDATION 🟠
- Requires 0.5s hold time (debounce)
- Real-time progress bar shows confirmation status
- Resets if pattern changes or hand removed

### State C: EXECUTION 🔵
- Executes matched action exactly once
- Publishes gesture name to ROS topic
- Transitions to RESET after completion

### State D: RESET 🟡
- Locks system until neutral gesture shown
- Accepts open palm `[0,0,0,0,0]` or hand removal
- Auto-timeout after 3 seconds

## Configuration

### Adjust Validation Time

Edit `scripts/mimic_node.py`:

```python
VALIDATION_TIME = 0.5  # Seconds to hold gesture
```

### Add Custom Gestures

Edit the `setup_binary_commands()` method:

```python
BinaryGestureCommand(
    name=YOUR_GESTURE,
    binary_pattern=[1, 0, 1, 0, 1],  # Your pattern
    action_name=your_action,
    description=Your
