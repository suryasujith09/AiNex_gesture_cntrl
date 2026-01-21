#!/usr/bin/env python3
# encoding: utf-8
# @date:2026/01/17
# Humanoid Mimic System - Binary Finger Encoding with FSM
# Robot control using binary finger patterns and state machine

import sys
import os

# Add ainex packages to Python path
sys.path.insert(0, '/home/ubuntu/ros_ws/src/ainex_driver/ainex_kinematics/src')
sys.path.insert(0, "/home/ubuntu/ros_ws/devel/lib/python3/dist-packages")
sys.path.insert(0, '/home/ubuntu/ros_ws/src/ainex_driver/ainex_sdk/src')

import cv2
import mediapipe as mp
import time
import rospy
import signal
from dataclasses import dataclass
from typing import List, Tuple
from enum import Enum
from ainex_kinematics.motion_manager import MotionManager
from ainex_kinematics.gait_manager import GaitManager
from ainex_sdk import common
from std_msgs.msg import String
from std_srvs.srv import SetBool, SetBoolResponse
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

class FSMState(Enum):
    """Finite State Machine States"""
    SCANNING = "SCANNING"           # State A: Continuously calculate binary array
    VALIDATION = "VALIDATION"       # State B: Debounce - hold gesture for T seconds
    EXECUTION = "EXECUTION"         # State C: Execute command once
    RESET = "RESET"                 # State D: Wait for neutral position

@dataclass
class BinaryGestureCommand:
    """Binary gesture pattern mapping to robot action"""
    name: str
    binary_pattern: List[int]  # [Thumb, Index, Middle, Ring, Pinky] - 0=Open, 1=Closed
    action_name: str
    description: str
    is_neutral: bool = False

class MimicNode:
    """ROS Node for binary finger encoding gesture control"""
    
    # Action Groups Path
    ACTION_GROUPS_PATH = '/home/ubuntu/software/ainex_controller/ActionGroups'
    
    # Camera configuration
    CAMERA_INDEX = 0
    CAMERA_WIDTH = 1280
    CAMERA_HEIGHT = 720
    CAMERA_FPS = 30
    
    # FSM Control Parameters
    VALIDATION_TIME = 0.5      # T seconds to hold gesture for validation (debounce)
    NEUTRAL_TIMEOUT = 3.0      # Max seconds to wait for neutral before auto-reset
    
    # Binary encoding thresholds
    THUMB_OPEN_THRESHOLD = 0.06    # Horizontal distance for thumb open/closed
    FINGER_OPEN_THRESHOLD = -0.05  # Vertical distance (tip vs PIP) for finger open/closed
    
    def __init__(self, name):
        rospy.init_node(name)
        self.name = name
        self.running = True
        self.start = False
        self.busy = False
        self.cap = None
        self.hands = None
        
        # FSM State Variables
        self.state = FSMState.SCANNING
        self.current_binary_array = [0, 0, 0, 0, 0]
        self.validation_start_time = None
        self.validation_pattern = None
        self.validation_command = None
        self.execution_complete_time = None
        
        # Wait for ROS services
        rospy.loginfo('Waiting for servo controller services...')
        try:
            rospy.wait_for_service('ros_robot_controller/bus_servo/get_position', timeout=30)
            rospy.loginfo('Servo controller services ready')
        except rospy.ROSException:
            rospy.logerr('Timeout waiting for servo controller services')
            rospy.logerr('   Make sure base.launch is included and running!')
            rospy.signal_shutdown('Servo controller not available')
            return
        
        # Initialize managers
        try:
            time.sleep(0.1)
            self.gait_manager = GaitManager()
            self.motion_manager = MotionManager(self.ACTION_GROUPS_PATH)
            rospy.loginfo('GaitManager and MotionManager initialized successfully')
        except Exception as e:
            rospy.logerr(f'Failed to initialize managers: {e}')
            import traceback
            rospy.logerr(traceback.format_exc())
            rospy.signal_shutdown('Manager initialization failed')
            return
        
        # Initialize MediaPipe Hands
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7,
        )
        
        # Initialize CV Bridge
        self.bridge = CvBridge()
        
        # Initialize camera
        self.cap = cv2.VideoCapture(self.CAMERA_INDEX)
        if not self.cap.isOpened():
            rospy.logerr('Camera failed to open')
            rospy.signal_shutdown('Camera initialization failed')
            return
            
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.CAMERA_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, self.CAMERA_FPS)
        rospy.loginfo('Camera initialized')
        
        # Define binary gesture command mappings
        self.setup_binary_commands()
        
        # Define neutral patterns
        self.neutral_patterns = [
            [0, 0, 0, 0, 0],  # Open palm
        ]
        
        # ROS Publishers
        self.status_pub = rospy.Publisher('~status', String, queue_size=1)
        self.binary_pub = rospy.Publisher('~binary_array', String, queue_size=1)
        self.gesture_pub = rospy.Publisher('~detected_gesture', String, queue_size=1)
        self.image_pub = rospy.Publisher('~mimic_image', Image, queue_size=1)
        
        # ROS Services
        rospy.Service('~start', SetBool, self.start_srv_callback)
        rospy.Service('~stop', SetBool, self.stop_srv_callback)
        
        # Signal handling
        signal.signal(signal.SIGINT, self.shutdown)
        
        # Initialize robot
        rospy.loginfo('Initializing robot to ready position...')
        try:
            time.sleep(0.3)
            self.gait_manager.disable()
            time.sleep(0.05)
            self.motion_manager.run_action('walk_ready')
            time.sleep(0.1)
            rospy.loginfo('Robot ready')
        except Exception as e:
            rospy.logwarn(f'Could not initialize robot position: {e}')
        
        rospy.loginfo(f'{self.name} initialized successfully')
        rospy.loginfo(f'Loaded {len(self.commands)} binary gesture commands')
        rospy.loginfo('BINARY FINGER ENCODING SYSTEM')
        rospy.loginfo(f'Validation time: {self.VALIDATION_TIME}s | Auto-reset: {self.NEUTRAL_TIMEOUT}s')
        rospy.loginfo('Format: [Thumb, Index, Middle, Ring, Pinky] - 0=Open, 1=Closed')
        
        # Auto-start
        if rospy.get_param('~start', True):
            self.start = True
            rospy.loginfo('Auto-starting binary gesture control system')
    
    def setup_binary_commands(self):
        """Setup binary gesture command mappings"""
        self.commands = [
            BinaryGestureCommand(
                name="OPEN_PALM",
                binary_pattern=[0, 0, 0, 0, 0],
                action_name="walk_ready",
                description="All fingers open - Neutral/Ready",
                is_neutral=True
            ),
            BinaryGestureCommand(
                name="FIST",
                binary_pattern=[1, 1, 1, 1, 1],
                action_name="greet",
                description="All fingers closed - Greet"
            ),
            BinaryGestureCommand(
                name="INDEX_ONLY",
                binary_pattern=[1, 0, 1, 1, 1],
                action_name="hands_up",
                description="Only index finger open - Hands Up"
            ),
            BinaryGestureCommand(
                name="PEACE_SIGN",
                binary_pattern=[1, 0, 0, 1, 1],
                action_name="shake_hands",
                description="Index + Middle open - Shake Hands"
            ),
            BinaryGestureCommand(
                name="THREE_FINGERS",
                binary_pattern=[1, 0, 0, 0, 1],
                action_name="dhurandhar_final",
                description="Index + Middle + Ring open - Dhurandhar"
            ),
            BinaryGestureCommand(
                name="FOUR_FINGERS",
                binary_pattern=[1, 0, 0, 0, 0],
                action_name="wave",
                description="Four fingers open (no thumb) - Wave"
            ),
            BinaryGestureCommand(
                name="THUMB_UP",
                binary_pattern=[0, 1, 1, 1, 1],
                action_name="greet",
                description="Only thumb open - Thumbs Up (Greet)"
            ),
        ]
    
    def encode_finger_binary(self, hand_landmarks) -> List[int]:
        """
        Convert hand landmarks to binary finger encoding
        Returns: [Thumb, Index, Middle, Ring, Pinky] where 0=Open, 1=Closed
        """
        try:
            landmarks = hand_landmarks.landmark
            binary_array = [0, 0, 0, 0, 0]
            
            # Thumb (landmark 4 vs 3) - Check horizontal distance
            thumb_tip = landmarks[4]
            thumb_ip = landmarks[3]
            thumb_distance = abs(thumb_tip.x - thumb_ip.x)
            binary_array[0] = 1 if thumb_distance < self.THUMB_OPEN_THRESHOLD else 0
            
            # Index finger (landmark 8 vs 6)
            index_tip = landmarks[8]
            index_pip = landmarks[6]
            index_diff = index_tip.y - index_pip.y
            binary_array[1] = 1 if index_diff > self.FINGER_OPEN_THRESHOLD else 0
            
            # Middle finger (landmark 12 vs 10)
            middle_tip = landmarks[12]
            middle_pip = landmarks[10]
            middle_diff = middle_tip.y - middle_pip.y
            binary_array[2] = 1 if middle_diff > self.FINGER_OPEN_THRESHOLD else 0
            
            # Ring finger (landmark 16 vs 14)
            ring_tip = landmarks[16]
            ring_pip = landmarks[14]
            ring_diff = ring_tip.y - ring_pip.y
            binary_array[3] = 1 if ring_diff > self.FINGER_OPEN_THRESHOLD else 0
            
            # Pinky finger (landmark 20 vs 18)
            pinky_tip = landmarks[20]
            pinky_pip = landmarks[18]
            pinky_diff = pinky_tip.y - pinky_pip.y
            binary_array[4] = 1 if pinky_diff > self.FINGER_OPEN_THRESHOLD else 0
            
            return binary_array
        except Exception as e:
            rospy.logerr_throttle(5.0, f'Error encoding binary: {e}')
            return [0, 0, 0, 0, 0]
    
    def find_matching_command(self, binary_array: List[int]) -> BinaryGestureCommand:
        """Find command matching the binary pattern"""
        for cmd in self.commands:
            if cmd.binary_pattern == binary_array:
                return cmd
        return None
    
    def is_neutral_pattern(self, binary_array: List[int]) -> bool:
        """Check if pattern is neutral"""
        return binary_array in self.neutral_patterns
    
    def execute_action(self, action_name: str, command_name: str) -> bool:
        """Execute robot action"""
        rospy.loginfo(f'>>> EXECUTING: {command_name} -> {action_name}')
        
        self.busy = True
        success = False
        
        try:
            self.gait_manager.disable()
            time.sleep(0.02)
            
            self.motion_manager.run_action(action_name)
            time.sleep(0.1)
            
            rospy.loginfo(f'<<< COMPLETED: {action_name}')
            success = True
        except Exception as e:
            rospy.logerr(f'Action failed: {e}')
        finally:
            self.busy = False
        
        return success
    
    def update_fsm(self, binary_array: List[int], hand_detected: bool):
        """
        Update Finite State Machine
        State A: SCANNING → State B: VALIDATION → State C: EXECUTION → State D: RESET
        """
        now = time.time()
        
        if self.state == FSMState.SCANNING:
            # STATE A: Continuously calculate binary array
            if not hand_detected:
                return
            
            # Check if pattern matches a command
            matched_command = self.find_matching_command(binary_array)
            
            if matched_command and not matched_command.is_neutral:
                # Found a command - move to VALIDATION
                self.state = FSMState.VALIDATION
                self.validation_pattern = binary_array.copy()
                self.validation_command = matched_command
                self.validation_start_time = now
                rospy.loginfo(f'[SCANNING→VALIDATION] Pattern detected: {matched_command.name} {binary_array}')
        
        elif self.state == FSMState.VALIDATION:
            # STATE B: Debounce - user must hold gesture for T seconds
            if not hand_detected or binary_array != self.validation_pattern:
                # Pattern changed or hand removed - reset to SCANNING
                self.state = FSMState.SCANNING
                rospy.loginfo('[VALIDATION→SCANNING] Pattern changed or lost')
                self.validation_pattern = None
                self.validation_command = None
                self.validation_start_time = None
                return
            
            # Check if held long enough
            hold_time = now - self.validation_start_time
            if hold_time >= self.VALIDATION_TIME:
                # Validated! Move to EXECUTION
                self.state = FSMState.EXECUTION
                rospy.loginfo(f'[VALIDATION→EXECUTION] Confirmed: {self.validation_command.name}')
        
        elif self.state == FSMState.EXECUTION:
            # STATE C: Execute command once
            if self.execute_action(self.validation_command.action_name, self.validation_command.name):
                self.state = FSMState.RESET
                self.execution_complete_time = now
                rospy.loginfo('[EXECUTION→RESET] Action complete - waiting for neutral')
                self.gesture_pub.publish(self.validation_command.name)
            else:
                # Execution failed - reset
                self.state = FSMState.SCANNING
                rospy.loginfo('[EXECUTION→SCANNING] Action failed')
            
            # Clear validation data
            self.validation_pattern = None
            self.validation_command = None
            self.validation_start_time = None
        
        elif self.state == FSMState.RESET:
            # STATE D: Wait for neutral position or hand removal
            if not hand_detected:
                # Hand removed - return to SCANNING
                self.state = FSMState.SCANNING
                rospy.loginfo('[RESET→SCANNING] Hand removed - ready')
                return
            
            if self.is_neutral_pattern(binary_array):
                # Neutral pattern detected - return to SCANNING
                self.state = FSMState.SCANNING
                rospy.loginfo('[RESET→SCANNING] Neutral pattern - ready')
                return
            
            # Check timeout
            if now - self.execution_complete_time > self.NEUTRAL_TIMEOUT:
                # Force reset after timeout
                self.state = FSMState.SCANNING
                rospy.logwarn('[RESET→SCANNING] Timeout - forced reset')
    
    def get_state_display_info(self) -> Tuple[str, Tuple[int, int, int]]:
        """Get display information for current FSM state"""
        if self.state == FSMState.SCANNING:
            return "STATE A: SCANNING", (0, 255, 0)
        elif self.state == FSMState.VALIDATION:
            if self.validation_start_time:
                hold_time = time.time() - self.validation_start_time
                progress = min(hold_time / self.VALIDATION_TIME, 1.0) * 100
                return f"STATE B: VALIDATION {progress:.0f}%", (255, 165, 0)
            return "STATE B: VALIDATION", (255, 165, 0)
        elif self.state == FSMState.EXECUTION:
            return "STATE C: EXECUTING", (0, 165, 255)
        elif self.state == FSMState.RESET:
            return "STATE D: RESET - Show Neutral", (255, 255, 0)
        return "UNKNOWN", (128, 128, 128)
    
    def start_srv_callback(self, req):
        """Start service callback"""
        self.start = req.data
        if self.start:
            rospy.loginfo('Binary gesture control system started')
        return SetBoolResponse(success=True, message='started')
    
    def stop_srv_callback(self, req):
        """Stop service callback"""
        self.start = not req.data
        if not self.start:
            rospy.loginfo('Binary gesture control system stopped')
        return SetBoolResponse(success=True, message='stopped')
    
    def shutdown(self, signum, frame):
        """Shutdown handler"""
        self.running = False
        rospy.loginfo(f'{self.name} shutdown')
    
    def draw_binary_visualization(self, frame, binary_array: List[int], y_start: int):
        """Draw binary finger encoding visualization"""
        finger_names = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']
        x_start = 10
        bar_width = 150
        bar_height = 25
        spacing = 30
        
        for i, (name, state) in enumerate(zip(finger_names, binary_array)):
            y_pos = y_start + i * spacing
            
            # Draw finger name
            cv2.putText(frame, f'{name}:', 
                       (x_start, y_pos + 18), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.5, (255, 255, 255), 1)
            
            # Draw state box
            box_x = x_start + 80
            box_color = (0, 0, 255) if state == 1 else (0, 255, 0)  # Red=Closed, Green=Open
            cv2.rectangle(frame, (box_x, y_pos), 
                         (box_x + bar_width, y_pos + bar_height),
                         box_color, -1)
            
            # Draw state text
            state_text = "CLOSED [1]" if state == 1 else "OPEN [0]"
            cv2.putText(frame, state_text, 
                       (box_x + 10, y_pos + 18), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.5, (255, 255, 255), 1)
    
    def process_frame(self, frame):
        """Process frame with binary encoding and FSM"""
        try:
            frame = cv2.flip(frame, 1)
            
            # Process with MediaPipe
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            result = self.hands.process(rgb)
            rgb.flags.writeable = True
            
            hand_detected = False
            binary_array = [0, 0, 0, 0, 0]
            matched_command = None
            
            if result.multi_hand_landmarks:
                hand_detected = True
                for hand_landmarks in result.multi_hand_landmarks:
                    # Draw hand landmarks
                    self.mp_draw.draw_landmarks(
                        frame,
                        hand_landmarks,
                        self.mp_hands.HAND_CONNECTIONS,
                        landmark_drawing_spec=self.mp_draw.DrawingSpec(
                            color=(0, 255, 0), thickness=2, circle_radius=2
                        ),
                        connection_drawing_spec=self.mp_draw.DrawingSpec(
                            color=(0, 255, 255), thickness=2
                        )
                    )
                    
                    # Encode to binary
                    binary_array = self.encode_finger_binary(hand_landmarks)
                    self.current_binary_array = binary_array
                    
                    # Find matching command
                    matched_command = self.find_matching_command(binary_array)
                    
                    break
                
                # Update FSM
                if not self.busy:
                    self.update_fsm(binary_array, hand_detected)
            else:
                # No hand detected
                if not self.busy:
                    self.update_fsm(binary_array, hand_detected)
            
            # Display FSM state
            state_text, state_color = self.get_state_display_info()
            cv2.rectangle(frame, (5, 5), (650, 55), (0, 0, 0), -1)
            cv2.putText(frame, f'FSM: {state_text}', 
                       (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 
                       1.0, state_color, 2)
            
            # Display binary array
            binary_str = f"Binary: {binary_array}"
            cv2.putText(frame, binary_str, 
                       (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.7, (255, 255, 0), 2)
            
            # Display matched command
            if matched_command:
                cv2.putText(frame, f'Command: {matched_command.name}', 
                           (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.7, (0, 255, 255), 2)
            elif hand_detected:
                cv2.putText(frame, 'Command: UNKNOWN PATTERN', 
                           (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.7, (128, 128, 128), 2)
            else:
                cv2.putText(frame, 'No hand detected', 
                           (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.7, (0, 0, 255), 2)
            
            # Draw binary visualization
            if hand_detected:
                self.draw_binary_visualization(frame, binary_array, 140)
            
            # Draw validation progress bar
            if self.state == FSMState.VALIDATION and self.validation_start_time:
                hold_time = time.time() - self.validation_start_time
                progress = min(hold_time / self.VALIDATION_TIME, 1.0)
                
                bar_width = 400
                bar_height = 30
                bar_x = 10
                bar_y = 300
                
                # Background
                cv2.rectangle(frame, (bar_x, bar_y), 
                             (bar_x + bar_width, bar_y + bar_height),
                             (50, 50, 50), -1)
                
                # Progress
                cv2.rectangle(frame, (bar_x, bar_y), 
                             (bar_x + int(bar_width * progress), bar_y + bar_height),
                             (0, 255, 0), -1)
                
                # Border
                cv2.rectangle(frame, (bar_x, bar_y), 
                             (bar_x + bar_width, bar_y + bar_height),
                             (255, 255, 255), 2)
                
                cv2.putText(frame, f'Hold: {hold_time:.2f}s / {self.VALIDATION_TIME}s', 
                           (bar_x + 5, bar_y + 20), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.6, (255, 255, 255), 2)
            
            # Display instructions
            y_pos = frame.shape[0] - 100
            cv2.putText(frame, 'BINARY FINGER ENCODING CONTROL', 
                       (10, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.6, (255, 255, 255), 2)
            y_pos += 20
            cv2.putText(frame, 'Format: [Thumb, Index, Middle, Ring, Pinky] - 0=Open, 1=Closed', 
                       (10, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.45, (200, 200, 200), 1)
            y_pos += 18
            cv2.putText(frame, f'Hold gesture {self.VALIDATION_TIME}s to execute | Show [0,0,0,0,0] to reset', 
                       (10, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.45, (200, 200, 200), 1)
            
            cv2.putText(frame, 'Press Q to quit', 
                       (10, frame.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.5, (255, 255, 255), 1)
            
            # Publish binary array
            self.binary_pub.publish(str(binary_array))
            
            return frame
        except Exception as e:
            rospy.logerr_throttle(5.0, f'Error processing frame: {e}')
            return frame
    
    def run(self):
        """Main execution loop"""
        rospy.loginfo('Binary gesture control running!')
        
        rate = rospy.Rate(30)
        frame_skip = 0
        max_skip = 5
        
        while self.running and not rospy.is_shutdown():
            try:
                if self.start:
                    if frame_skip > 0:
                        frame_skip -= 1
                        rate.sleep()
                        continue
                    
                    ret, frame = self.cap.read()
                    if not ret:
                        rospy.logwarn_throttle(5.0, 'Failed to grab frame')
                        frame_skip = max_skip
                        continue
                    
                    if frame is None or frame.size == 0:
                        rospy.logwarn_throttle(5.0, 'Invalid frame received')
                        frame_skip = max_skip
                        continue
                    
                    # Process frame
                    processed_frame = self.process_frame(frame)
                    
                    # Publish status
                    self.status_pub.publish(self.state.value)
                    
                    # Publish and display
                    try:
                        if processed_frame is not None and processed_frame.size > 0:
                            image_msg = self.bridge.cv2_to_imgmsg(processed_frame, 'bgr8')
                            self.image_pub.publish(image_msg)
                            
                            cv2.imshow("AiNex Binary Gesture Control", processed_frame)
                            key = cv2.waitKey(1) & 0xFF
                            
                            if key == ord('q'):
                                rospy.loginfo('Quit requested')
                                self.running = False
                                break
                    except Exception as e:
                        rospy.logerr_throttle(5.0, f'Failed to publish/display: {e}')
                        
            except KeyboardInterrupt:
                rospy.loginfo('Keyboard interrupt')
                break
            except Exception as e:
                rospy.logerr_throttle(5.0, f'Error in main loop: {e}')
                frame_skip = max_skip
            
            rate.sleep()
        
        # Cleanup
        rospy.loginfo('Shutting down')
        if self.cap is not None:
            self.cap.release()
            cv2.destroyAllWindows()
        if self.hands is not None:
            self.hands.close()
        rospy.signal_shutdown('shutdown')

if __name__ == "__main__":
    try:
        node = MimicNode('mimic_node')
        node.run()
    except rospy.ROSInterruptException:
        pass
