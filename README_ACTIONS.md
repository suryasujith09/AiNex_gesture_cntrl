# 🎭 Adding New Actions to the Mimic System

## Where to Add New Action Files

### Action Files Location:
```
/home/ubuntu/software/ainex_controller/ActionGroups/
```

All `.d6a` action files must be placed in this directory.

## Current Actions

The system currently recognizes these actions:

| Pose Name | Action File | Description |
|-----------|-------------|-------------|
| HANDS UP | `hands_up.d6a` | Both arms raised above head |
| T-POSE | `hands_straight.d6a` | Arms extended horizontally |
| WAVE | `wave.d6a` | Right hand raised to wave |
| PLACE BLOCK | `place_block.d6a` | Reach forward with both hands |
| GREET | `greet.d6a` | Hands together in greeting |
| HANDS AT SIDES | `hands_sides.d6a` | Arms relaxed at sides |

## How to Add New Actions

### Step 1: Create the Action File
Create your action using the AiNex Action Editor or copy an existing `.d6a` file.
Place it in: `/home/ubuntu/software/ainex_controller/ActionGroups/your_action.d6a`

### Step 2: Add Pose Detection Function
Edit: `/home/ubuntu/ros_ws/src/humanoid_mimic/scripts/mimic_node.py`

Find the `setup_poses()` method and add your detection function:

```python
def check_your_new_pose(lm):
    """Description of what pose to detect"""
    # lm[0] = nose
    # lm[11], lm[12] = shoulders (left, right)
    # lm[13], lm[14] = elbows
    # lm[15], lm[16] = wrists (left, right)
    # lm[23], lm[24] = hips
    
    # Example: both hands touching head
    head_y = lm[0].y
    left_hand_y = lm[15].y
    right_hand_y = lm[16].y
    
    return (left_hand_y < head_y and 
            right_hand_y < head_y and
            abs(lm[15].x - lm[0].x) < 0.15)
```

### Step 3: Register the Pose
In the same `setup_poses()` method, add to the `self.poses` list:

```python
self.poses = [
    # ... existing poses ...
    
    PoseSignature(
        name="YOUR NEW POSE",
        action_name="your_action",  # matches your_action.d6a
        check_func=check_your_new_pose,
        description="Description shown to user",
        priority=3  # 1-5, higher = checked first
    ),
]
```

### Step 4: Rebuild the Package
```bash
cd /home/ubuntu/ros_ws
catkin build humanoid_mimic
```

### Step 5: Test
```bash
cd /home/ubuntu/ros_ws/src/humanoid_mimic
python3 main.py
```

## MediaPipe Landmarks Reference

Key body landmarks for pose detection:

```
0  = Nose
1  = Left Eye Inner
2  = Left Eye
3  = Left Eye Outer
4  = Right Eye Inner
5  = Right Eye
6  = Right Eye Outer
7  = Left Ear
8  = Right Ear
9  = Mouth Left
10 = Mouth Right
11 = Left Shoulder
12 = Right Shoulder
13 = Left Elbow
14 = Right Elbow
15 = Left Wrist
16 = Right Wrist
17 = Left Pinky
18 = Right Pinky
19 = Left Index
20 = Right Index
21 = Left Thumb
22 = Right Thumb
23 = Left Hip
24 = Right Hip
25 = Left Knee
26 = Right Knee
27 = Left Ankle
28 = Right Ankle
29 = Left Heel
30 = Right Heel
31 = Left Foot Index
32 = Right Foot Index
```

## Tips for Creating Good Pose Detectors

1. **Use relative positions** - Compare landmark positions to each other, not absolute coordinates
2. **Add thresholds** - Use small values like 0.1-0.2 for position differences
3. **Test multiple conditions** - Combine Y (up/down), X (left/right), and Z (forward/back)
4. **Set appropriate priority** - Specific poses should have higher priority than general ones
5. **Test thoroughly** - Try different angles and distances from camera

## Example: Adding "Dab" Pose

1. Create action file (or use existing):
   - `/home/ubuntu/software/ainex_controller/ActionGroups/dab.d6a`

2. Add detection function in mimic_node.py:
```python
def check_dab(lm):
    """One arm up near face, other extended"""
    # Right arm up near head
    right_up = lm[16].y < lm[0].y
    # Left arm extended
    left_out = lm[15].x < lm[11].x - 0.3
    return right_up and left_out
```

3. Register pose:
```python
PoseSignature(
    name="DAB",
    action_name="dab",
    check_func=check_dab,
    description="Dab pose - one arm up, one extended",
    priority=4
),
```

4. Rebuild and test!

## Viewing Camera Feed

To see what the robot sees on your laptop:

```bash
# On Raspberry Pi (in Docker):
# The camera feed is published to ROS topic

# On your laptop (with ROS installed):
export ROS_MASTER_URI=http://raspberrypi:11311
rqt_image_view /mimic_node/mimic_image

# Or use web-based viewer:
rosrun web_video_server web_video_server
# Then open browser: http://raspberrypi:8080/
```

## Troubleshooting

### Action not executing?
- Check file exists: `ls /home/ubuntu/software/ainex_controller/ActionGroups/*.d6a`
- Check action name matches file (without .d6a)
- Check servo power is on

### Pose not detecting?
- Print landmark values: `print(f"Wrist Y: {lm[15].y}")` 
- Adjust thresholds
- Check lighting and camera angle
- Make pose more exaggerated

### Need to adjust cooldown?
- Edit `COOLDOWN_TIME` in mimic_node.py (default: 2.0 seconds)

---

**Files to Edit:**
- Action Files: `/home/ubuntu/software/ainex_controller/ActionGroups/`
- Pose Detection: `/home/ubuntu/ros_ws/src/humanoid_mimic/scripts/mimic_node.py`
- Launch Script: `/home/ubuntu/ros_ws/src/humanoid_mimic/main.py`
