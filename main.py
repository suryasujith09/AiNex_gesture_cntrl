#!/usr/bin/env python3
"""
AiNex Humanoid Gesture Control System - Main Launcher (Fast Response)
Launch the gesture-controlled robot system with minimal delays
"""
import os
import sys
import subprocess
import signal
import time
import socket

def get_ip():
    """Get local IP address"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "raspberrypi.local"

def print_banner():
    print("=" * 60)
    print("👋 AiNex Humanoid Gesture Control System (Fast Mode)")
    print("=" * 60)
    print()

def check_ros():
    """Check if ROS is available"""
    ros_setup = "/opt/ros/noetic/setup.bash"
    if os.path.exists(ros_setup):
        return True
    return False


def cleanup_existing_processes():
    """Kill any existing ROS processes to prevent conflicts"""
    print("🧹 Cleaning up existing processes...")
    subprocess.run(['pkill', '-9', '-f', 'ros'], stderr=subprocess.DEVNULL)
    subprocess.run(['pkill', '-9', '-f', 'sensor'], stderr=subprocess.DEVNULL)
    subprocess.run(['pkill', '-9', '-f', 'mimic'], stderr=subprocess.DEVNULL)
    time.sleep(0.5)  # Minimal delay
    print("✅ Cleanup complete")

def start_roscore():
    """Start ROS master if not running"""
    try:
        subprocess.run(['bash', '-c', 'source /opt/ros/noetic/setup.bash && rostopic list'], check=True, capture_output=True, timeout=2)
        print("✅ ROS master already running")
        return None
    except:
        print("🚀 Starting ROS master...")
        proc = subprocess.Popen(['bash', '-c', 'source /opt/ros/noetic/setup.bash && roscore'],
                               stdout=subprocess.DEVNULL, 
                               stderr=subprocess.DEVNULL)
        time.sleep(3)  # Minimal delay
        return proc

def start_web_video_server():
    """Start web_video_server for browser viewing"""
    print("📺 Starting web video server...")
    try:
        proc = subprocess.Popen([
            'bash', '-c',
            'source /opt/ros/noetic/setup.bash && rosrun web_video_server web_video_server'
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)  # Minimal delay
        return proc
    except Exception as e:
        print(f"⚠️  Could not start web video server: {e}")
        return None

def main():
    print_banner()
    
    # Check ROS
    if not check_ros():
        print("❌ ROS not found! Make sure ROS Noetic is installed.")
        sys.exit(1)
    
    # Clean up any existing processes first
    cleanup_existing_processes()
    
    # Start roscore
    roscore_proc = start_roscore()
    
    print("\n👋 Starting gesture control system...")
    print("🤖 Robot will respond to your hand gestures!\n")
    print("Available gestures:")
    print("  • Neutral (Fist) - Stand/Walk Ready")
    print("  • Full Palm (5 fingers) - Greet")
    print("  • Two Fingers - Shake Hands")
    print("  • Three Fingers - Dhurandhar Final")
    print("  • One Finger - Hands Up")
    print("  • Four Fingers - Wave")
    print()
    print("⏱️  Cooldown: 2 seconds between actions (FAST MODE)")
    print()
    print("🖥️  Local video window will open automatically")
    print("   (Hand tracking overlay included)")
    print()
    print("Press Ctrl+C to stop")
    print("=" * 60)
    print()
    
    # Setup environment with DISPLAY
    env = os.environ.copy()
    if 'DISPLAY' not in env:
        env['DISPLAY'] = ':0'
    
    # Source ROS - only main workspace
    ros_setup = """
source /opt/ros/noetic/setup.bash
source /home/ubuntu/ros_ws/devel/setup.bash
"""
    
    # Launch the system
    launch_cmd = [
        'bash', '-c',
        ros_setup + ' roslaunch humanoid_mimic mimic_node.launch'
    ]
    
    mimic_proc = None
    web_proc = None
    
    try:
        # Start mimic system
        mimic_proc = subprocess.Popen(launch_cmd, env=env)
        
        # Wait for nodes to start and camera to be ready
        print("⏳ Waiting for camera and gesture detection to initialize...")
        time.sleep(3)  # Minimal delay
        
        # Start web video server
        web_proc = start_web_video_server()
        
        # Get IP and show URL
        ip = get_ip()
        print("\n" + "=" * 60)
        print("📺 VIDEO READY!")
        print("=" * 60)
        print(f"\n🖥️  Local Display: Check the OpenCV window")
        print(f"    'AiNex Gesture Control - Camera Feed'\n")
        print(f"🌐 Web Browser (laptop): Open this URL:\n")
        print(f"   http://{ip}:8080/stream_viewer?topic=/mimic_node/mimic_image")
        print()
        print("   Both show:")
        print("   - Live camera feed")
        print("   - Hand tracking landmarks")
        print("   - Detected finger count")
        print("   - Current gesture status")
        print("   - Gesture guide overlay")
        print()
        print("=" * 60)
        print()
        
        # Wait for mimic process
        mimic_proc.wait()
        
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down...")
    finally:
        # Cleanup
        if web_proc:
            web_proc.kill()
        if mimic_proc:
            mimic_proc.kill()
        subprocess.run(['pkill', '-9', '-f', 'ros'], stderr=subprocess.DEVNULL)
        if roscore_proc:
            roscore_proc.kill()
        print("✅ Shutdown complete")

if __name__ == '__main__':
    main()
