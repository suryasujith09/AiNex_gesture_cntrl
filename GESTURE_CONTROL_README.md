# Gesture Control System

## Overview
The humanoid mimic system has been updated to use **gesture control** via hand detection using MediaPipe Hands instead of full body pose detection.

## Date Updated
January 17, 2026

## Changes Made

### 1. Updated mimic_node.py
- Replaced MediaPipe Pose with MediaPipe Hands for gesture detection
- Implemented finger counting algorithm
- Added gesture-to-action mappings

### 2. Updated main.py
- Updated banner and descriptions to reflect gesture control
- Updated help text to show gesture guide

## Gesture Mappings

| Gesture | Finger Count | Action Name | Description |
|---------|--------------|-------------|-------------|
| **Neutral** | 0 (Fist) | walk_ready | Stand/Ready position |
| **Full Palm** | 5 | greet | Greeting action |
| **Two Fingers** | 2 | shake_hands | Shake hands action |
| **Three Fingers** | 3 | dhurandhar_final | Dhurandhar pose |
| **One Finger** | 1 | hands_up | Hands up action |
| **Four Fingers** | 4 | wave | Wave action |

## How to Use

1. Navigate to the directory:
   ```bash
   cd ~/ros_ws/src/humanoid_mimic
   ```

2. Run the system:
   ```bash
   ./main.py
   ```

3. Show your hand to the camera and make gestures with different finger counts

4. The robot will execute the corresponding action after detecting the gesture

## Technical Details

### Finger Detection Algorithm
- Uses MediaPipe Hands landmarks (21 points per hand)
- Thumb: Detected based on distance from palm center
- Other fingers: Detected by comparing fingertip position vs PIP joint
- Special check for full palm ensures all 5 fingers are properly extended

### Cooldown System
- 7 seconds cooldown between actions to prevent rapid repeated triggers
- Robot status shown as BUSY during action execution

### Visual Feedback
- Hand skeleton overlay on video feed
- Finger count display
- Detected gesture name
- Robot status (READY/BUSY)
- On-screen gesture guide

## Backup
The original pose-based mimic_node.py has been backed up to:
`mimic_node.py.backup`

## Troubleshooting

**Issue: Hand not detected**
- Ensure good lighting
- Keep hand within camera frame
- Show palm facing camera

**Issue: Wrong finger count**
- Extend fingers clearly
- Keep fingers separated
- Ensure hand is well-lit

**Issue: Actions not triggering**
- Wait for cooldown period (7 seconds)
- Check robot status is READY (not BUSY)
- Verify gesture is being detected (check video overlay)

## Notes
- System processes one hand at a time
- Mirror mode enabled for intuitive control
- Actions are executed synchronously (blocking)
- Video feed is published to ROS topic for web viewing
