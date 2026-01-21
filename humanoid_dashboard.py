#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Humanoid Dashboard - Professional ROS Desktop GUI Application
A modern, app-like GUI for controlling AiNex humanoid robot actions
"""

import sys
import os
import threading
import queue
from datetime import datetime
from typing import Dict, List, Optional

# Check for customtkinter, fallback to tkinter
try:
    import customtkinter as ctk
    USE_CUSTOM_TK = True
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
except ImportError:
    import tkinter as tk
    from tkinter import ttk, scrolledtext
    USE_CUSTOM_TK = False
    print("CustomTkinter not available, using standard tkinter with dark theme")

# Try to import the robot controller directly
ROBOT_CONTROLLER_AVAILABLE = False
try:
    # Add the controller path
    sys.path.insert(0, '/home/ubuntu/software/ainex_controller')
    import servo_controller
    ROBOT_CONTROLLER_AVAILABLE = True
    print("✓ Robot controller loaded successfully")
except ImportError as e:
    print(f"⚠ Robot controller not available: {e}")
    print("  Running in simulation mode")

# ROS imports (for future expansion)
try:
    import rospy
    from std_msgs.msg import String
    from geometry_msgs.msg import Twist
    ROS_AVAILABLE = True
except ImportError:
    ROS_AVAILABLE = False
    print("⚠ ROS not available")


class HumanoidDashboardApp:
    """
    Professional Desktop Application for Humanoid Robot Control
    Structured as a class-based application with modern UI design
    """
    
    # Action groups organized by category
    ACTION_GROUPS = {
        "Basic Movements": [
            ("Stand", "stand"),
            ("Walk Ready", "walk_ready"),
            ("Forward", "forward"),
            ("Back", "back"),
            ("Turn Left", "turn_left"),
            ("Turn Right", "turn_right"),
            ("Move Left", "move_left"),
            ("Move Right", "move_right"),
        ],
        "Upper Body": [
            ("Wave", "wave"),
            ("Greet", "greet"),
            ("Hands Up", "hands_up"),
            ("Hands Open", "hand_open"),
            ("Hands Straight", "hands_straight"),
            ("Hands Sides", "hands_sides"),
            ("Shake Hands", "shake_hands"),
            ("Raise Right Hand", "raise_right_hand"),
        ],
        "Advanced Actions": [
            ("Sit (Hands Front)", "sit_hands_front"),
            ("Sit (Hands Open)", "sit_hands_open"),
            ("Lie to Stand", "lie_to_stand"),
            ("Recline to Stand", "recline_to_stand"),
            ("Twist", "twist"),
            ("Place Block", "place_block"),
            ("Put Down", "put_down"),
        ],
        "Locomotion": [
            ("Forward Step", "forward_step"),
            ("Back Step", "back_step"),
            ("Forward One Step", "forward_one_step"),
            ("Climb Stairs", "climb_stairs"),
            ("Descend Stairs", "descend_stairs"),
            ("Stair Up", "stair_up"),
            ("Stair Down", "stair_down"),
            ("Hurdles", "hurdles"),
        ],
        "Special Actions": [
            ("Left Shot", "left_shot"),
            ("Right Shot", "right_shot"),
            ("Crawl Left", "crawl_left"),
            ("Crawl Right", "crawl_right"),
            ("Clamp Left", "clamp_left"),
            ("Clamp Right", "clamp_right"),
            ("Turn 30° Left", "turn_left_30"),
            ("Turn 30° Right", "turn_right_30"),
        ],
    }
    
    def __init__(self):
        """Initialize the Humanoid Dashboard Application"""
        self.root = None
        self.controller_active = ROBOT_CONTROLLER_AVAILABLE
        self.ros_node_active = False
        self.action_publisher = None
        self.log_queue = queue.Queue(maxsize=1000)
        self.action_buttons = []
        self.current_action_thread = None
        
        # Initialize ROS if available (optional)
        if ROS_AVAILABLE:
            try:
                self._init_ros_node()
            except:
                pass
        
        # Create GUI
        self._create_gui()
        
        # Start log update thread
        self._start_log_updater()
        
    def _init_ros_node(self):
        """Initialize ROS node and publisher"""
        try:
            rospy.init_node('humanoid_gui_app', anonymous=True, disable_signals=True)
            self.action_publisher = rospy.Publisher('/ainex/action_command', String, queue_size=10)
            self.ros_node_active = True
            self._log("ROS node initialized successfully")
            self._log(f"Publishing to topic: /ainex/action_command")
        except Exception as e:
            self._log(f"Failed to initialize ROS: {e}", level="ERROR")
            self.ros_node_active = False
    
    def _create_gui(self):
        """Create the main GUI window with professional styling"""
        if USE_CUSTOM_TK:
            self.root = ctk.CTk()
        else:
            self.root = tk.Tk()
            self._apply_dark_theme()
        
        # Window configuration
        self.root.title("AiNex Humanoid Dashboard")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # Try to set window icon
        try:
            icon_path = "/home/pi/ainex/app.png"
            self.root.iconphoto(True, tk.PhotoImage(file=icon_path))
        except:
            pass
        
        # Main layout: Sidebar + Main Area
        self._create_sidebar()
        self._create_main_area()
        
        # Protocol handler for clean shutdown
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
    
    def _apply_dark_theme(self):
        """Apply dark theme for standard tkinter"""
        if USE_CUSTOM_TK:
            return
        
        # Configure dark theme colors
        bg_color = "#1a1a1a"
        fg_color = "#ffffff"
        accent_color = "#0066cc"
        
        self.root.configure(bg=bg_color)
        
        # Configure ttk styles
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure(".", background=bg_color, foreground=fg_color,
                       fieldbackground=bg_color, bordercolor=accent_color)
        style.configure("TFrame", background=bg_color)
        style.configure("TLabel", background=bg_color, foreground=fg_color)
        style.configure("TButton", background=accent_color, foreground=fg_color,
                       borderwidth=1, focuscolor=accent_color)
        style.map("TButton", background=[('active', '#0052a3')])
    
    def _create_sidebar(self):
        """Create sidebar with connection status and emergency stop"""
        if USE_CUSTOM_TK:
            sidebar = ctk.CTkFrame(self.root, width=250, corner_radius=0)
            sidebar.pack(side="left", fill="y", padx=0, pady=0)
        else:
            sidebar = ttk.Frame(self.root, width=250)
            sidebar.pack(side="left", fill="y", padx=5, pady=5)
        
        sidebar.pack_propagate(False)
        
        # Application Title
        if USE_CUSTOM_TK:
            title_label = ctk.CTkLabel(sidebar, text="AiNex Control", 
                                       font=ctk.CTkFont(size=24, weight="bold"))
            title_label.pack(pady=(30, 10))
        else:
            title_label = ttk.Label(sidebar, text="AiNex Control", 
                                   font=("Helvetica", 24, "bold"))
            title_label.pack(pady=(30, 10))
        
        # Connection Status
        status_frame = self._create_status_section(sidebar)
        status_frame.pack(pady=20, padx=20, fill="x")
        
        # Emergency Stop Button
        self._create_emergency_stop(sidebar)
        
        # Info Section
        self._create_info_section(sidebar)
    
    def _create_status_section(self, parent):
        """Create connection status section"""
        if USE_CUSTOM_TK:
            frame = ctk.CTkFrame(parent)
            
            status_label = ctk.CTkLabel(frame, text="Robot Status", 
                                       font=ctk.CTkFont(size=14, weight="bold"))
            status_label.pack(pady=(10, 5))
            
            status = "Connected" if self.controller_active else "Disconnected"
            color = "green" if self.controller_active else "red"
            
            self.status_indicator = ctk.CTkLabel(frame, text=f"● {status}", 
                                                 text_color=color,
                                                 font=ctk.CTkFont(size=12))
            self.status_indicator.pack(pady=5)
            
            mode = "Hardware" if self.controller_active else "Simulation"
            node_label = ctk.CTkLabel(frame, text=mode, 
                                     font=ctk.CTkFont(size=10))
            node_label.pack(pady=5)
        else:
            frame = ttk.Frame(parent)
            
            status_label = ttk.Label(frame, text="Robot Status", 
                                    font=("Helvetica", 14, "bold"))
            status_label.pack(pady=(10, 5))
            
            status = "Connected" if self.controller_active else "Disconnected"
            color = "green" if self.controller_active else "red"
            
            self.status_indicator = tk.Label(frame, text=f"● {status}", 
                                            fg=color, bg="#1a1a1a",
                                            font=("Helvetica", 12))
            self.status_indicator.pack(pady=5)
            
            mode = "Hardware" if self.controller_active else "Simulation"
            node_label = ttk.Label(frame, text=mode, 
                                  font=("Helvetica", 10))
            node_label.pack(pady=5)
        
        return frame
    
    def _create_emergency_stop(self, parent):
        """Create large emergency stop button"""
        if USE_CUSTOM_TK:
            stop_btn = ctk.CTkButton(parent, text="⚠ EMERGENCY STOP", 
                                    command=self._emergency_stop,
                                    fg_color="red", hover_color="darkred",
                                    height=60, font=ctk.CTkFont(size=16, weight="bold"))
            stop_btn.pack(pady=20, padx=20, fill="x")
        else:
            stop_btn = tk.Button(parent, text="⚠ EMERGENCY STOP", 
                               command=self._emergency_stop,
                               bg="red", fg="white", activebackground="darkred",
                               height=3, font=("Helvetica", 14, "bold"),
                               cursor="hand2")
            stop_btn.pack(pady=20, padx=20, fill="x")
    
    def _create_info_section(self, parent):
        """Create info section in sidebar"""
        if USE_CUSTOM_TK:
            info_frame = ctk.CTkFrame(parent)
            info_frame.pack(side="bottom", pady=20, padx=20, fill="x")
            
            info_label = ctk.CTkLabel(info_frame, 
                                     text="Humanoid Dashboard v1.0\n\nSelect actions from\nthe main panel",
                                     font=ctk.CTkFont(size=10),
                                     justify="center")
            info_label.pack(pady=10)
        else:
            info_frame = ttk.Frame(parent)
            info_frame.pack(side="bottom", pady=20, padx=20, fill="x")
            
            info_label = ttk.Label(info_frame, 
                                  text="Humanoid Dashboard v1.0\n\nSelect actions from\nthe main panel",
                                  font=("Helvetica", 10),
                                  justify="center")
            info_label.pack(pady=10)
    
    def _create_main_area(self):
        """Create main area with tabs for action groups"""
        if USE_CUSTOM_TK:
            main_frame = ctk.CTkFrame(self.root)
            main_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        else:
            main_frame = ttk.Frame(self.root)
            main_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        
        # Create tab view
        if USE_CUSTOM_TK:
            self.tabview = ctk.CTkTabview(main_frame)
            self.tabview.pack(fill="both", expand=True, pady=(0, 10))
        else:
            self.tabview = ttk.Notebook(main_frame)
            self.tabview.pack(fill="both", expand=True, pady=(0, 10))
        
        # Create tabs for each action group
        for group_name, actions in self.ACTION_GROUPS.items():
            self._create_action_tab(group_name, actions)
        
        # Console Log at bottom
        self._create_console_log(main_frame)
    
    def _create_action_tab(self, group_name: str, actions: List[tuple]):
        """Create a tab with action buttons"""
        if USE_CUSTOM_TK:
            tab = self.tabview.add(group_name)
            
            # Scrollable frame for actions
            scroll_frame = ctk.CTkScrollableFrame(tab)
            scroll_frame.pack(fill="both", expand=True)
        else:
            scroll_frame = ttk.Frame(self.tabview)
            self.tabview.add(scroll_frame, text=group_name)
        
        # Create grid of action buttons
        row, col = 0, 0
        max_cols = 4
        
        for display_name, action_name in actions:
            btn = self._create_action_button(scroll_frame, display_name, action_name)
            btn.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
        
        # Configure grid weights for responsive layout
        for i in range(max_cols):
            scroll_frame.columnconfigure(i, weight=1)
    
    def _create_action_button(self, parent, display_name: str, action_name: str):
        """Create an individual action button"""
        if USE_CUSTOM_TK:
            btn = ctk.CTkButton(parent, text=display_name,
                               command=lambda: self._send_action(action_name),
                               height=50, font=ctk.CTkFont(size=13))
        else:
            btn = tk.Button(parent, text=display_name,
                          command=lambda: self._send_action(action_name),
                          bg="#0066cc", fg="white", activebackground="#0052a3",
                          height=2, font=("Helvetica", 11),
                          cursor="hand2", relief="raised", bd=2)
        
        self.action_buttons.append(btn)
        return btn
    
    def _create_console_log(self, parent):
        """Create scrolling console log"""
        if USE_CUSTOM_TK:
            log_label = ctk.CTkLabel(parent, text="Console Log", 
                                    font=ctk.CTkFont(size=14, weight="bold"))
            log_label.pack(anchor="w", pady=(5, 5))
            
            self.console_log = ctk.CTkTextbox(parent, height=150, 
                                             font=ctk.CTkFont(family="Courier", size=10))
            self.console_log.pack(fill="both", padx=5, pady=5)
        else:
            log_label = ttk.Label(parent, text="Console Log", 
                                 font=("Helvetica", 14, "bold"))
            log_label.pack(anchor="w", pady=(5, 5))
            
            self.console_log = scrolledtext.ScrolledText(parent, height=10, 
                                                        bg="#0a0a0a", fg="#00ff00",
                                                        font=("Courier", 9),
                                                        insertbackground="white")
            self.console_log.pack(fill="both", padx=5, pady=5)
        
        # Initial log messages
        self._log("=== Humanoid Dashboard Started ===")
        self._log(f"Robot Controller: {'Active' if self.controller_active else 'Simulation Mode'}")
        self._log(f"ROS Status: {'Active' if self.ros_node_active else 'Inactive'}")
        if not ROBOT_CONTROLLER_AVAILABLE:
            self._log("Running in SIMULATION MODE - Robot controller not available", level="WARNING")
            self._log("To connect to real robot, ensure you're in the Docker container", level="WARNING")
    
    def _send_action(self, action_name: str):
        """Send action command to robot"""
        self._log(f"► Executing action: {action_name}")
        
        # Method 1: Direct hardware control (preferred)
        if self.controller_active:
            try:
                # Execute action in a separate thread to avoid blocking GUI
                def execute_action():
                    try:
                        servo_controller.run_action_group(action_name)
                        self._log(f"✓ Action '{action_name}' completed", level="SUCCESS")
                    except Exception as e:
                        self._log(f"✗ Action execution error: {e}", level="ERROR")
                
                self.current_action_thread = threading.Thread(target=execute_action, daemon=True)
                self.current_action_thread.start()
                self._log(f"  Action '{action_name}' started", level="INFO")
                
            except Exception as e:
                self._log(f"✗ Failed to execute action: {e}", level="ERROR")
        
        # Method 2: ROS topic (if available)
        elif self.ros_node_active and self.action_publisher:
            try:
                msg = String()
                msg.data = action_name
                self.action_publisher.publish(msg)
                self._log(f"✓ Action '{action_name}' published via ROS", level="SUCCESS")
            except Exception as e:
                self._log(f"✗ Failed to publish action: {e}", level="ERROR")
        
        # Method 3: Simulation mode
        else:
            self._log(f"⚠ SIMULATION: Would execute '{action_name}'", level="WARNING")
            self._log(f"  To control real robot, run inside Docker container", level="WARNING")
    
    def _emergency_stop(self):
        """Execute emergency stop"""
        self._log("🚨 EMERGENCY STOP ACTIVATED!", level="ERROR")
        
        # Method 1: Direct hardware control (preferred)
        if self.controller_active:
            try:
                # Stop any running action
                servo_controller.stop_action_group()
                self._log("✓ Action stopped", level="SUCCESS")
                
                # Give it a moment
                threading.Thread(target=lambda: (
                    __import__('time').sleep(0.5),
                    servo_controller.run_action_group("stand"),
                    self._log("✓ Robot returned to neutral stance", level="SUCCESS")
                ), daemon=True).start()
                
            except Exception as e:
                self._log(f"✗ Emergency stop error: {e}", level="ERROR")
        
        # Method 2: ROS topic (if available)
        elif self.ros_node_active and self.action_publisher:
            try:
                msg = String()
                msg.data = "stop"
                self.action_publisher.publish(msg)
                self._log("✓ Stop command sent via ROS", level="SUCCESS")
            except Exception as e:
                self._log(f"✗ Failed to send stop command: {e}", level="ERROR")
        
        # Method 3: Simulation mode
        else:
            self._log("⚠ SIMULATION: Would execute emergency stop", level="WARNING")
    
    def _log(self, message: str, level: str = "INFO"):
        """Add message to console log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        level_prefix = {
            "INFO": "[INFO]",
            "SUCCESS": "[✓]",
            "WARNING": "[⚠]",
            "ERROR": "[✗]"
        }.get(level, "[INFO]")
        
        log_message = f"{timestamp} {level_prefix} {message}\n"
        self.log_queue.put(log_message)
    
    def _start_log_updater(self):
        """Start thread to update log display"""
        def update_log():
            while True:
                try:
                    message = self.log_queue.get(timeout=0.1)
                    if self.console_log:
                        if USE_CUSTOM_TK:
                            self.console_log.insert("end", message)
                            self.console_log.see("end")
                        else:
                            self.console_log.insert(tk.END, message)
                            self.console_log.see(tk.END)
                except queue.Empty:
                    pass
                except:
                    break
        
        log_thread = threading.Thread(target=update_log, daemon=True)
        log_thread.start()
    
    def _on_closing(self):
        """Handle window close event"""
        self._log("Shutting down Humanoid Dashboard...")
        
        if self.ros_node_active:
            try:
                rospy.signal_shutdown("GUI closed")
            except:
                pass
        
        self.root.quit()
        self.root.destroy()
    
    def run(self):
        """Start the application main loop"""
        self._log("Starting GUI main loop...")
        self.root.mainloop()


def main():
    """Main entry point"""
    print("=" * 60)
    print("AiNex Humanoid Dashboard")
    print("Professional ROS Desktop GUI Application")
    print("=" * 60)
    
    # Check dependencies
    if not ROS_AVAILABLE:
        print("\n⚠ WARNING: ROS not available. Running in demo mode.")
        print("To use full functionality, ensure ROS is properly installed.")
    
    if not USE_CUSTOM_TK:
        print("\n⚠ INFO: CustomTkinter not available. Using standard tkinter.")
        print("For better UI, install: pip3 install customtkinter")
    
    print("\nStarting application...\n")
    
    # Create and run application
    try:
        app = HumanoidDashboardApp()
        app.run()
    except KeyboardInterrupt:
        print("\n\nApplication interrupted by user")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\nApplication closed.")


if __name__ == "__main__":
    main()
