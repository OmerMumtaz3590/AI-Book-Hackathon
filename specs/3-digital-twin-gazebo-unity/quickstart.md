# Quickstart Guide: Digital Twin (Gazebo & Unity)

## Prerequisites

Before starting with the Digital Twin environment, ensure you have the following installed:

- Ubuntu 22.04 LTS (recommended) or compatible Linux distribution
- ROS 2 Humble Hawksbill
- Gazebo 11 (comes with ROS 2 Humble)
- Unity 2022.3 LTS (for Unity components)
- Python 3.10+
- Git

## Installation Steps

### 1. Install ROS 2 Humble Hawksbill

Follow the official ROS 2 installation guide for Ubuntu 22.04:
```bash
# Setup locale
sudo locale-gen en_US.UTF-8
export LANG=en_US.UTF-8

# Setup sources
sudo apt update && sudo apt install curl gnupg lsb-release
curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key | sudo gpg --dearmor -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

# Install ROS 2 packages
sudo apt update
sudo apt install ros-humble-desktop ros-humble-gazebo-ros-pkgs
sudo apt install python3-colcon-common-extensions python3-rosdep python3-vcstool
sudo rosdep init
rosdep update

# Source ROS 2
source /opt/ros/humble/setup.bash
```

### 2. Set up the workspace

```bash
# Create workspace directory
mkdir -p ~/digital_twin_ws/src
cd ~/digital_twin_ws

# Source ROS 2 in your bashrc to automatically source it in new terminals
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

### 3. Clone the digital twin components

```bash
cd ~/digital_twin_ws/src

# Clone the gazebo simulation package
git clone <gazebo_simulation_repo>

# Clone the ROS 2 bridge package
git clone <ros2_bridge_repo>

# For Unity components, follow the specific Unity project setup instructions
```

### 4. Build the workspace

```bash
cd ~/digital_twin_ws
colcon build --packages-select gazebo_sim ros2_bridge
source install/setup.bash
```

## Running the Digital Twin Environment

### 1. Start the Gazebo Simulation

```bash
# Source the workspace
cd ~/digital_twin_ws
source install/setup.bash

# Launch the basic physics simulation
ros2 launch gazebo_sim basic_physics_world.launch.py
```

### 2. Connect Unity Visualization (when available)

The Unity visualization component will connect to the ROS 2 network to display the physics simulation in real-time. Follow the Unity project instructions to build and run the visualization component.

### 3. Add Objects to the Simulation

```bash
# In a new terminal, source the workspace
cd ~/digital_twin_ws
source install/setup.bash

# Spawn a simple sphere object
ros2 run gazebo_sim spawn_object --ros-args -p name:=test_sphere -p type:=sphere -p x:=0.0 -p y:=0.0 -p z:=2.0
```

### 4. Add Sensors to Objects

```bash
# Add a LiDAR sensor to an object
ros2 run gazebo_sim attach_sensor --ros-args -p object_name:=test_sphere -p sensor_type:=lidar -p sensor_name:=lidar_1

# Add an IMU sensor
ros2 run gazebo_sim attach_sensor --ros-args -p object_name:=test_sphere -p sensor_type:=imu -p sensor_name:=imu_1
```

### 5. Monitor Sensor Data

```bash
# Listen to LiDAR data
ros2 topic echo /lidar_1/point_cloud

# Listen to IMU data
ros2 topic echo /imu_1/data
```

## Running the Humanoid Example

### 1. Launch the Humanoid Simulation

```bash
# Source the workspace
cd ~/digital_twin_ws
source install/setup.bash

# Launch the humanoid in the simulation environment
ros2 launch gazebo_sim humanoid_demo.launch.py
```

### 2. Control the Humanoid

```bash
# Send joint commands to the humanoid
ros2 action send_goal /humanoid_controller/follow_joint_trajectory control_msgs/action/FollowJointTrajectory "{trajectory: {joint_names: ['joint1', 'joint2'], points: [{positions: [0.5, -0.3], time_from_start: {sec: 1, nanosec: 0}}]}}"
```

## Troubleshooting

### Common Issues:

1. **Gazebo won't start**:
   - Ensure your system has adequate graphics support
   - Check that you're not running in a headless environment without proper display forwarding

2. **ROS 2 nodes can't communicate**:
   - Verify that all terminals have sourced the workspace: `source ~/digital_twin_ws/install/setup.bash`
   - Check that ROS_DOMAIN_ID is consistent across all terminals

3. **Sensor data not publishing**:
   - Confirm that the sensor plugins are properly loaded in Gazebo
   - Check the sensor configuration files for correct parameter settings

4. **Physics simulation running slowly**:
   - Reduce the number of objects in the simulation
   - Adjust physics parameters in the configuration files for better performance

## Next Steps

1. Explore the example worlds in the `gazebo_sim/worlds` directory
2. Review the API documentation for programmatic control
3. Experiment with different sensor configurations
4. Try implementing your own robot models in URDF format