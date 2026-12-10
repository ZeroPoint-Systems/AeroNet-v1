"""Parametric Gazebo Harmonic SDF generator for realistic multi-part UAVs.

Generates x500-class quadrotors and heavy hexacopter/relay airframes with:
  - Upper/lower carbon-fibre chassis plates, battery pack, landing gear legs & skids
  - 4 angled carbon arms, motor bells, spinning 2-blade propellers
  - GPS/IMU mast + forward sensor pod
  - Gazebo Harmonic MulticopterMotorModel, Imu, and OdometryPublisher plugins
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DetailedUavConfig:
    name: str
    pose: str
    mass_hub: float
    ixx: float
    iyy: float
    izz: float
    tau_m: float
    body_rgba: str
    arm_length: float = 0.22


def build_detailed_quadrotor_sdf(cfg: DetailedUavConfig) -> str:
    l_xy = cfg.arm_length / (2.0 ** 0.5)
    # 4 rotors: (idx, x, y, z, turning_dir, blade_rgba)
    rotors = [
        (0, l_xy, -l_xy, 0.032, "ccw", "0.10 0.45 0.95 1"),
        (1, -l_xy, l_xy, 0.032, "ccw", "0.10 0.45 0.95 1"),
        (2, l_xy, l_xy, 0.032, "cw", "0.92 0.22 0.18 1"),
        (3, -l_xy, -l_xy, 0.032, "cw", "0.92 0.22 0.18 1"),
    ]

    arm_visuals = []
    motor_visuals = []
    rotor_links = []
    motor_plugins = []

    for idx, rx, ry, rz, tdir, bcol in rotors:
        yaw = -0.785398 if (rx * ry < 0) else 0.785398
        ax = 0.5 * rx
        ay = 0.5 * ry
        arm_visuals.append(f"""
        <visual name="arm_{idx}">
          <pose>{ax:.4f} {ay:.4f} 0.005 0 0 {yaw:.4f}</pose>
          <geometry><box><size>{cfg.arm_length:.4f} 0.022 0.014</size></box></geometry>
          <material><ambient>0.12 0.13 0.15 1</ambient><diffuse>0.15 0.16 0.18 1</diffuse></material>
        </visual>""")
        motor_visuals.append(f"""
        <visual name="motor_bell_{idx}">
          <pose>{rx:.4f} {ry:.4f} 0.018 0 0 0</pose>
          <geometry><cylinder><radius>0.018</radius><length>0.024</length></cylinder></geometry>
          <material><ambient>0.22 0.24 0.26 1</ambient><diffuse>0.28 0.30 0.32 1</diffuse></material>
        </visual>""")
        rotor_links.append(f"""
      <link name="rotor_{idx}">
        <pose>{rx:.4f} {ry:.4f} {rz:.4f} 0 0 0</pose>
        <inertial><mass>0.005</mass><inertia><ixx>1e-5</ixx><iyy>1e-5</iyy><izz>2e-5</izz></inertia></inertial>
        <visual name="hub_cap">
          <geometry><cylinder><radius>0.010</radius><length>0.012</length></cylinder></geometry>
          <material><ambient>{bcol}</ambient><diffuse>{bcol}</diffuse></material>
        </visual>
        <visual name="blade_a">
          <geometry><box><size>0.21 0.020 0.003</size></box></geometry>
          <material><ambient>{bcol}</ambient><diffuse>{bcol}</diffuse></material>
        </visual>
        <visual name="blade_b">
          <pose>0 0 0 0 0 1.5708</pose>
          <geometry><box><size>0.21 0.020 0.003</size></box></geometry>
          <material><ambient>0.15 0.15 0.15 0.85</ambient><diffuse>0.15 0.15 0.15 0.85</diffuse></material>
        </visual>
      </link>
      <joint name="rotor_{idx}_joint" type="revolute">
        <parent>base_link</parent><child>rotor_{idx}</child>
        <axis><xyz>0 0 1</xyz><limit><lower>-1e16</lower><upper>1e16</upper></limit></axis>
      </joint>""")
        motor_plugins.append(f"""
      <plugin filename="gz-sim-multicopter-motor-model-system" name="gz::sim::systems::MulticopterMotorModel">
        <robotNamespace>{cfg.name}</robotNamespace>
        <jointName>rotor_{idx}_joint</jointName><linkName>rotor_{idx}</linkName>
        <turningDirection>{tdir}</turningDirection>
        <timeConstantUp>{cfg.tau_m}</timeConstantUp><timeConstantDown>{cfg.tau_m}</timeConstantDown>
        <maxRotVelocity>1100.0</maxRotVelocity><motorType>velocity</motorType>
        <motorConstant>8.54858e-06</motorConstant><momentConstant>0.016</momentConstant>
        <commandSubTopic>command/motor_speed</commandSubTopic><actuator_number>{idx}</actuator_number>
        <rotorDragCoefficient>8.0e-05</rotorDragCoefficient><rollingMomentCoefficient>1e-06</rollingMomentCoefficient>
        <motorSpeedPubTopic>motor_speed/{idx}</motorSpeedPubTopic><rotorVelocitySlowdownSim>10</rotorVelocitySlowdownSim>
      </plugin>""")

    return f"""
    <model name="{cfg.name}">
      <pose>{cfg.pose}</pose>
      <link name="base_link">
        <inertial>
          <mass>{cfg.mass_hub}</mass>
          <inertia><ixx>{cfg.ixx}</ixx><ixy>0</ixy><ixz>0</ixz><iyy>{cfg.iyy}</iyy><iyz>0</iyz><izz>{cfg.izz}</izz></inertia>
        </inertial>
        <collision name="collision">
          <pose>0 0 -0.02 0 0 0</pose>
          <geometry><box><size>0.38 0.38 0.14</size></box></geometry>
        </collision>
        <visual name="top_plate">
          <pose>0 0 0.018 0 0 0</pose>
          <geometry><box><size>0.16 0.13 0.012</size></box></geometry>
          <material><ambient>{cfg.body_rgba}</ambient><diffuse>{cfg.body_rgba}</diffuse></material>
        </visual>
        <visual name="bottom_plate">
          <pose>0 0 -0.010 0 0 0</pose>
          <geometry><box><size>0.16 0.13 0.010</size></box></geometry>
          <material><ambient>0.12 0.12 0.14 1</ambient><diffuse>0.12 0.12 0.14 1</diffuse></material>
        </visual>
        <visual name="lipo_battery">
          <pose>0 0 -0.032 0 0 0</pose>
          <geometry><box><size>0.11 0.045 0.032</size></box></geometry>
          <material><ambient>0.90 0.72 0.10 1</ambient><diffuse>0.90 0.72 0.10 1</diffuse></material>
        </visual>
        <visual name="gps_mast">
          <pose>-0.03 0 0.050 0 0 0</pose>
          <geometry><cylinder><radius>0.005</radius><length>0.055</length></cylinder></geometry>
          <material><ambient>0.2 0.2 0.2 1</ambient><diffuse>0.2 0.2 0.2 1</diffuse></material>
        </visual>
        <visual name="gps_puck">
          <pose>-0.03 0 0.080 0 0 0</pose>
          <geometry><cylinder><radius>0.026</radius><length>0.010</length></cylinder></geometry>
          <material><ambient>0.18 0.18 0.20 1</ambient><diffuse>0.18 0.18 0.20 1</diffuse></material>
        </visual>
        <visual name="cam_pod">
          <pose>0.085 0 0.004 0 0 0</pose>
          <geometry><box><size>0.024 0.055 0.022</size></box></geometry>
          <material><ambient>0.08 0.08 0.10 1</ambient><diffuse>0.08 0.08 0.10 1</diffuse></material>
        </visual>
        <visual name="skid_leg_l1">
          <pose>0.06 0.08 -0.055 -0.25 0 0</pose>
          <geometry><cylinder><radius>0.006</radius><length>0.095</length></cylinder></geometry>
          <material><ambient>0.14 0.14 0.16 1</ambient><diffuse>0.14 0.14 0.16 1</diffuse></material>
        </visual>
        <visual name="skid_leg_l2">
          <pose>-0.06 0.08 -0.055 -0.25 0 0</pose>
          <geometry><cylinder><radius>0.006</radius><length>0.095</length></cylinder></geometry>
          <material><ambient>0.14 0.14 0.16 1</ambient><diffuse>0.14 0.14 0.16 1</diffuse></material>
        </visual>
        <visual name="skid_leg_r1">
          <pose>0.06 -0.08 -0.055 0.25 0 0</pose>
          <geometry><cylinder><radius>0.006</radius><length>0.095</length></cylinder></geometry>
          <material><ambient>0.14 0.14 0.16 1</ambient><diffuse>0.14 0.14 0.16 1</diffuse></material>
        </visual>
        <visual name="skid_leg_r2">
          <pose>-0.06 -0.08 -0.055 0.25 0 0</pose>
          <geometry><cylinder><radius>0.006</radius><length>0.095</length></cylinder></geometry>
          <material><ambient>0.14 0.14 0.16 1</ambient><diffuse>0.14 0.14 0.16 1</diffuse></material>
        </visual>
        <visual name="skid_rail_l">
          <pose>0 0.095 -0.095 0 1.5708 0</pose>
          <geometry><cylinder><radius>0.007</radius><length>0.22</length></cylinder></geometry>
          <material><ambient>0.22 0.22 0.25 1</ambient><diffuse>0.22 0.22 0.25 1</diffuse></material>
        </visual>
        <visual name="skid_rail_r">
          <pose>0 -0.095 -0.095 0 1.5708 0</pose>
          <geometry><cylinder><radius>0.007</radius><length>0.22</length></cylinder></geometry>
          <material><ambient>0.22 0.22 0.25 1</ambient><diffuse>0.22 0.22 0.25 1</diffuse></material>
        </visual>
        {''.join(arm_visuals)}
        {''.join(motor_visuals)}
        <sensor name="imu_sensor" type="imu">
          <always_on>1</always_on><update_rate>250</update_rate><topic>/{cfg.name}/imu</topic>
        </sensor>
      </link>
      {''.join(rotor_links)}
      {''.join(motor_plugins)}
      <plugin filename="gz-sim-odometry-publisher-system" name="gz::sim::systems::OdometryPublisher">
        <odom_frame>odom</odom_frame><robot_base_frame>base_link</robot_base_frame>
        <odom_publish_frequency>150</odom_publish_frequency><odom_topic>/{cfg.name}/odom</odom_topic><dimensions>3</dimensions>
      </plugin>
    </model>"""


def write_detailed_multi_uav_world(out_sdf: Path) -> None:
    uavs = [
        DetailedUavConfig("uav_0", "-2.5 0.0 0.11 0 0 0", 0.772, 0.0025, 0.0021, 0.0043, 0.020, "0.10 0.35 0.88 1"),
        DetailedUavConfig("uav_1", "2.5 0.0 0.11 0 0 0", 1.250, 0.0055, 0.0050, 0.0090, 0.040, "0.90 0.38 0.10 1"),
        DetailedUavConfig("uav_2", "0.0 -2.5 0.11 0 0 0", 0.772, 0.0025, 0.0021, 0.0043, 0.020, "0.10 0.76 0.36 1"),
        DetailedUavConfig("uav_3", "0.0 2.5 0.11 0 0 0", 1.250, 0.0055, 0.0050, 0.0090, 0.040, "0.72 0.20 0.85 1"),
    ]
    models_xml = "".join(build_detailed_quadrotor_sdf(u) for u in uavs)
    sdf = f"""<?xml version="1.0" ?>
<sdf version="1.8">
  <world name="aeronet_multi_arena">
    <physics name="2ms" type="ignored">
      <max_step_size>0.002</max_step_size>
      <real_time_factor>1.0</real_time_factor>
    </physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
    <gravity>0 0 -9.81</gravity>
    <scene><ambient>0.55 0.58 0.62 1</ambient><background>0.72 0.80 0.88 1</background><shadows>true</shadows></scene>
    <light type="directional" name="sun"><cast_shadows>true</cast_shadows><pose>0 0 14 0 0 0</pose>
      <diffuse>0.95 0.95 0.95 1</diffuse><specular>0.3 0.3 0.3 1</specular><direction>-0.35 0.25 -0.9</direction></light>
    <model name="ground_plane"><static>true</static><link name="link">
      <collision name="c"><geometry><plane><normal>0 0 1</normal><size>120 120</size></plane></geometry></collision>
      <visual name="v"><geometry><plane><normal>0 0 1</normal><size>120 120</size></plane></geometry>
        <material><ambient>0.48 0.52 0.55 1</ambient><diffuse>0.52 0.56 0.58 1</diffuse></material></visual>
    </link></model>
    <!-- Arena perimeter pylons for spatial depth reference -->
    <model name="pylon_ne"><static>true</static><pose>3.6 3.6 0.75 0 0 0</pose><link name="l">
      <visual name="v"><geometry><cylinder><radius>0.12</radius><length>1.5</length></cylinder></geometry>
        <material><ambient>0.85 0.25 0.15 1</ambient><diffuse>0.85 0.25 0.15 1</diffuse></material></visual></link></model>
    <model name="pylon_nw"><static>true</static><pose>-3.6 3.6 0.75 0 0 0</pose><link name="l">
      <visual name="v"><geometry><cylinder><radius>0.12</radius><length>1.5</length></cylinder></geometry>
        <material><ambient>0.85 0.65 0.15 1</ambient><diffuse>0.85 0.65 0.15 1</diffuse></material></visual></link></model>
    <model name="pylon_se"><static>true</static><pose>3.6 -3.6 0.75 0 0 0</pose><link name="l">
      <visual name="v"><geometry><cylinder><radius>0.12</radius><length>1.5</length></cylinder></geometry>
        <material><ambient>0.15 0.55 0.85 1</ambient><diffuse>0.15 0.55 0.85 1</diffuse></material></visual></link></model>
    <model name="pylon_sw"><static>true</static><pose>-3.6 -3.6 0.75 0 0 0</pose><link name="l">
      <visual name="v"><geometry><cylinder><radius>0.12</radius><length>1.5</length></cylinder></geometry>
        <material><ambient>0.20 0.75 0.35 1</ambient><diffuse>0.20 0.75 0.35 1</diffuse></material></visual></link></model>
    <!-- Overhead overview camera -->
    <model name="arena_camera_rig"><static>true</static><pose>-4.8 -4.8 4.2 0 0.54 0.785</pose>
      <link name="cam_link"><sensor name="arena_cam" type="camera"><always_on>1</always_on><update_rate>20</update_rate>
        <topic>/aeronet/arena_cam/image</topic><camera><horizontal_fov>1.08</horizontal_fov>
          <image><width>960</width><height>540</height><format>R8G8B8</format></image>
          <clip><near>0.1</near><far>120</far></clip></camera></sensor></link></model>
    {models_xml}
  </world>
</sdf>
"""
    out_sdf.parent.mkdir(parents=True, exist_ok=True)
    out_sdf.write_text(sdf, encoding="utf-8")
