#!/bin/bash
# Docker Launcher for Humanoid Dashboard
# This script should be run INSIDE the Docker container

echo "=========================================="
echo "  Humanoid Dashboard (Docker Mode)"
echo "=========================================="
echo ""

# Check if we're in Docker
if [ ! -f "/.dockerenv" ]; then
    echo "⚠ WARNING: This script should run inside the Docker container"
    echo ""
    echo "To run from host, use:"
    echo "  xhost +"
    echo "  docker exec -it -e DISPLAY=\$DISPLAY -u ubuntu ainex bash"
    echo "  cd /home/ubuntu/ros_ws/src/humanoid_mimc"
    echo "  ./launch_docker.sh"
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Source ROS environment
if [ -f "$HOME/ros_ws/.robotrc" ]; then
    echo "Sourcing ROS environment..."
    source $HOME/ros_ws/.robotrc
fi

# Navigate to script directory
cd "$(dirname "$0")"

# Check Python dependencies
echo "Checking dependencies..."
python3 -c "import tkinter" 2>/dev/null && echo "✓ tkinter available" || echo "✗ tkinter missing"

# Check robot controller
if [ -f "/home/ubuntu/software/ainex_controller/servo_controller.py" ]; then
    echo "✓ Robot controller available"
else
    echo "⚠ Robot controller not found"
fi

echo ""
echo "Launching Humanoid Dashboard..."
echo "Robot hardware control: ENABLED"
echo ""

# Launch the dashboard
python3 ./humanoid_dashboard.py

echo ""
echo "Dashboard closed."
