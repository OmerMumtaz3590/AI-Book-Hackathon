# Quickstart Guide: AI-Robot Brain (NVIDIA Isaac)

## Prerequisites

Before starting with the AI-Robot Brain system, ensure you have the following installed:

- Ubuntu 22.04 LTS
- NVIDIA GPU with CUDA support (RTX 4090, RTX 6000 Ada, or Jetson AGX Orin)
- NVIDIA Isaac Sim (with synthetic data generation tools)
- ROS 2 Humble Hawksbill
- NVIDIA Isaac ROS packages
- Nav2 navigation stack
- Python 3.10+
- Git

## Installation Steps

### 1. Install NVIDIA Isaac Sim

Follow the official NVIDIA Isaac Sim installation guide:
```bash
# Download and install Isaac Sim from NVIDIA Developer website
# Ensure you have the latest CUDA drivers installed
# Verify installation by launching Isaac Sim
./isaac-sim/python.sh -c "import omni; print('Isaac Sim installed successfully')"
```

### 2. Install ROS 2 Humble Hawksbill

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
sudo apt install ros-humble-desktop ros-humble-navigation2 ros-humble-nav2-bringup
sudo apt install python3-colcon-common-extensions python3-rosdep python3-vcstool
sudo rosdep init
rosdep update

# Source ROS 2
source /opt/ros/humble/setup.bash
```

### 3. Install NVIDIA Isaac ROS packages

```bash
# Install Isaac ROS packages
sudo apt install ros-humble-isaac-ros-common ros-humble-isaac-ros-perception
sudo apt install ros-humble-isaac-ros-vslam ros-humble-isaac-ros-gxf
```

### 4. Set up the workspace

```bash
# Create workspace directory
mkdir -p ~/ai_robot_ws/src
cd ~/ai_robot_ws

# Source ROS 2 in your bashrc to automatically source it in new terminals
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

### 5. Clone the AI-Robot Brain components

```bash
cd ~/ai_robot_ws/src

# Clone the Isaac Sim components
git clone <isaac_sim_repo>

# Clone the Isaac ROS components
git clone <isaac_ros_repo>

# Clone the Nav2 bipedal navigation components
git clone <nav2_bipedal_repo>

# Clone the AI Brain integration components
git clone <ai_brain_repo>
```

### 6. Build the workspace

```bash
cd ~/ai_robot_ws
colcon build --packages-select isaac_sim isaac_ros nav2_bipedal ai_brain
source install/setup.bash
```

## Running the AI-Robot Brain System

### 1. Start Isaac Sim with Photorealistic Environment

```bash
# Source the workspace
cd ~/ai_robot_ws
source install/setup.bash

# Launch Isaac Sim with a photorealistic environment
ros2 launch isaac_sim launch_photorealistic_env.launch.py
```

### 2. Generate Synthetic Training Data

```bash
# In a new terminal, source the workspace
cd ~/ai_robot_ws
source install/setup.bash

# Generate synthetic RGB, depth, and segmentation data
ros2 run isaac_sim synthetic_data_generator --ros-args -p scene:=office -p quantity:=1000 -p data_types:=["rgb","depth","segmentation"]
```

### 3. Start Isaac ROS VSLAM

```bash
# Launch hardware-accelerated VSLAM
ros2 launch isaac_ros_vslam launch_vslam.launch.py
```

### 4. Configure Nav2 for Bipedal Navigation

```bash
# Launch Nav2 with bipedal-specific parameters
ros2 launch nav2_bipedal launch_bipedal_nav2.launch.py
```

### 5. Run the Integrated System

```bash
# Launch the complete AI-Robot Brain system
ros2 launch ai_brain launch_integrated_system.launch.py
```

## Running the Perception Pipeline

### 1. Start Perception Processing

```bash
# Launch perception pipeline with VSLAM and object detection
ros2 launch ai_brain perception_pipeline.launch.py
```

### 2. Monitor Perception Results

```bash
# Listen to perception results
ros2 topic echo /perception_pipeline/results
```

## Running Navigation Tasks

### 1. Send Navigation Goals

```bash
# Send a navigation goal for bipedal locomotion
ros2 run nav2_bipedal send_bipedal_goal --ros-args -p x:=5.0 -p y:=3.0 -p z:=0.0
```

### 2. Monitor Navigation Status

```bash
# Listen to navigation status
ros2 topic echo /navigation/status
```

## Troubleshooting

### Common Issues:

1. **Isaac Sim won't start**:
   - Ensure your NVIDIA GPU has the latest drivers installed
   - Verify CUDA is properly configured (nvidia-smi command)
   - Check that you have sufficient GPU memory (recommended 24GB+)

2. **VSLAM performance issues**:
   - Verify GPU is properly utilized (nvidia-smi to check GPU usage)
   - Ensure Isaac ROS packages are correctly installed
   - Check that camera topics are properly connected

3. **Navigation fails with kinematic constraints**:
   - Verify bipedal robot model is correctly configured
   - Check that Nav2 parameters are tuned for bipedal locomotion
   - Ensure the environment is suitable for bipedal navigation

4. **Synthetic data generation slow**:
   - Reduce the resolution settings in the configuration
   - Limit the number of objects in the scene
   - Use less complex lighting conditions

## Next Steps

1. Explore the Isaac Sim example scenes in the `isaac_sim/assets` directory
2. Review the Nav2 bipedal configuration files for tuning parameters
3. Experiment with different synthetic data generation scenarios
4. Try implementing custom perception models using the generated datasets