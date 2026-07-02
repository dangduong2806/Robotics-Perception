# Hospital Engineering Map

Generated from source files, not by visual tracing.

## Exports

- `hospital_engineering_map.png`
- `hospital_engineering_map.svg`
- `hospital_engineering_map.pdf`
- `hospital_engineering_map.json`

## Source Files

- World/pose source: `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf`
- Semantic pedestrians/signs/obstacles: `unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
- Semantic spawner logic: `unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`
- Robot API spawn default: `src/backend/api.py`
- Launch include: `unified_autonomy_stack/workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`

## Coordinate Convention

- Frame: Gazebo world `map`
- Units: meters and radians
- Pose order in SDF: `x y z roll pitch yaw`
- Pose order in semantic YAML: `x, y, z, roll, pitch, yaw`
- Grid in exported map: 1 meter
- Robot API default spawn for first robot: `(0.0, 15.0, 0.5, yaw=-1.570796)`

## Object Table

| Name | Model | File | x | y | z | roll | pitch | yaw | Collision | Visual | Static/Dynamic | Category |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| aws_robomaker_hospital_floor_01_floor_1 | model://aws_robomaker_hospital_floor_01_floor | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -0.001 | -0.014 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_hospital_floor_01_walls_1 | model://aws_robomaker_hospital_floor_01_walls | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -0.014 | -0.014 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_hospital_nursesstation_01_1 | model://aws_robomaker_hospital_nursesstation_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.000 | 1.500 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_hospital_elevator_01_portal_1 | model://aws_robomaker_hospital_elevator_01_portal | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.507 | 19.481 | 0.190 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_hospital_elevator_01_portal_2 | model://aws_robomaker_hospital_elevator_01_portal | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.511 | 19.487 | 0.190 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_hospital_elevator_01_car_1 | model://aws_robomaker_hospital_elevator_01_car | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.496 | 19.350 | 0.190 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_hospital_elevator_01_car_2 | model://aws_robomaker_hospital_elevator_01_car | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.541 | 19.350 | 0.190 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_hospital_elevator_01_door_1 | model://aws_robomaker_hospital_elevator_01_door | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.510 | 19.350 | 0.190 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_hospital_elevator_01_door_2 | model://aws_robomaker_hospital_elevator_01_door | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.528 | 19.363 | 0.190 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_half_open_01_1 | model://aws_robomaker_hospital_curtain_half_open_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.022 | -13.807 | 0.000 | 0.000 | -0.000 | 1.554 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_closed_01_1 | model://aws_robomaker_hospital_curtain_closed_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.022 | -7.278 | 0.000 | 0.000 | -0.000 | 1.579 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_half_open_01_2 | model://aws_robomaker_hospital_curtain_half_open_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.142 | -21.404 | 0.000 | 0.000 | 0.000 | -1.551 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_half_open_01_3 | model://aws_robomaker_hospital_curtain_half_open_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.107 | -17.847 | 0.000 | 0.000 | 0.000 | -1.551 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_half_open_01_4 | model://aws_robomaker_hospital_curtain_half_open_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.137 | -14.155 | 0.000 | 0.000 | 0.000 | -1.551 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_half_open_01_5 | model://aws_robomaker_hospital_curtain_half_open_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.033 | -17.610 | 0.000 | 0.000 | -0.000 | 1.554 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_half_open_01_6 | model://aws_robomaker_hospital_curtain_half_open_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.009 | -21.757 | 0.000 | 0.000 | -0.000 | 1.554 | yes | yes | static | world_model |
| CGMClassic_1 | model://CGMClassic | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.178 | -18.413 | 0.000 | 0.000 | 0.000 | -3.137 | yes | yes | static | world_model |
| CGMClassic_2 | model://CGMClassic | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.118 | -14.649 | 0.000 | 0.000 | 0.000 | -3.136 | yes | yes | static | world_model |
| Chair_1 | model://Chair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -0.603 | -0.779 | -0.000 | 0.000 | 0.000 | -1.550 | yes | yes | static | world_model |
| Chair_2 | model://Chair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.626 | -0.744 | -0.000 | 0.000 | 0.000 | -1.534 | yes | yes | static | world_model |
| Scrubs_1 | model://Scrubs | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -9.619 | -12.511 | 0.000 | 0.000 | 0.000 | -3.124 | yes | yes | static | world_model |
| Scrubs_2 | model://Scrubs | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.055 | 4.058 | 0.000 | 0.000 | -0.000 | 3.124 | yes | yes | static | world_model |
| PatientWheelChair_1 | model://PatientWheelChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -5.461 | 1.236 | 0.000 | 0.000 | 0.000 | -1.548 | yes | yes | static | world_model |
| Scrubs_3 | model://Scrubs | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -5.385 | 1.825 | 0.000 | 0.000 | 0.000 | -1.638 | yes | yes | static | world_model |
| SurgicalTrolley_1 | model://SurgicalTrolley | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.430 | 3.563 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| CGMClassic_3 | model://CGMClassic | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.230 | -21.113 | 0.000 | 0.000 | 0.000 | -3.118 | yes | yes | static | world_model |
| PotatoChipChair_1 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -7.902 | 6.493 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| PotatoChipChair_2 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -7.895 | 8.020 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| PotatoChipChair_3 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -6.391 | 6.455 | 0.000 | 0.000 | 0.000 | -3.131 | yes | yes | static | world_model |
| PotatoChipChair_4 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -6.414 | 8.007 | 0.000 | 0.000 | 0.000 | -3.131 | yes | yes | static | world_model |
| PotatoChipChair_5 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -6.324 | 6.475 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| PotatoChipChair_6 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -6.324 | 8.033 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| PotatoChipChair_7 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -4.831 | 6.475 | 0.000 | 0.000 | 0.000 | -3.131 | yes | yes | static | world_model |
| PotatoChipChair_8 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -4.857 | 8.033 | 0.000 | 0.000 | 0.000 | -3.131 | yes | yes | static | world_model |
| VisitorKidSit_1 | model://VisitorKidSit | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -7.692 | 6.986 | 0.000 | 0.000 | -0.000 | 1.568 | yes | yes | static | world_model |
| FemaleVisitorSit_1 | model://FemaleVisitorSit | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -7.614 | 7.501 | 0.000 | 0.000 | -0.000 | 1.601 | yes | yes | static | world_model |
| AdjTable_1 | model://AdjTable | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.217 | -5.609 | 0.000 | 0.000 | 0.000 | -0.009 | yes | yes | static | world_model |
| PotatoChipChair_9 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 8.189 | 6.612 | 0.000 | 0.000 | -0.000 | 3.136 | yes | yes | static | world_model |
| PotatoChipChair_10 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 8.189 | 8.168 | 0.000 | 0.000 | -0.000 | 3.136 | yes | yes | static | world_model |
| PotatoChipChair_11 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 6.803 | 6.601 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| PotatoChipChair_12 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 6.803 | 8.154 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| PotatoChipChair_13 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 6.737 | 6.591 | 0.000 | 0.000 | -0.000 | 3.136 | yes | yes | static | world_model |
| PotatoChipChair_14 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 6.750 | 8.155 | 0.000 | 0.000 | -0.000 | 3.136 | yes | yes | static | world_model |
| PotatoChipChair_15 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 5.179 | 6.593 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| PotatoChipChair_16 | model://PotatoChipChair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 5.181 | 8.145 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_CoffeeTable_01_1 | model://aws_robomaker_residential_CoffeeTable_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.238 | -29.914 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_Sofa_01_1 | model://aws_robomaker_residential_Sofa_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.077 | -30.554 | -0.000 | 0.000 | -0.000 | 1.570 | yes | yes | static | world_model |
| aws_robomaker_residential_TV_02_1 | model://aws_robomaker_residential_TV_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -12.412 | -28.459 | 1.532 | 0.000 | -0.000 | 3.140 | yes | yes | static | world_model |
| aws_robomaker_residential_KitchenCabinet_01_1 | model://aws_robomaker_residential_KitchenCabinet_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.138 | -25.694 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_Refrigerator_01_1 | model://aws_robomaker_residential_Refrigerator_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -9.282 | -24.502 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_SofaB_01_1 | model://aws_robomaker_residential_SofaB_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.824 | -28.666 | -0.000 | -0.000 | -0.000 | -1.561 | yes | yes | static | world_model |
| aws_robomaker_residential_SofaB_01_2 | model://aws_robomaker_residential_SofaB_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -9.737 | -28.654 | -0.000 | 0.000 | -0.000 | -1.561 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitA_01_1 | model://aws_robomaker_residential_PortraitA_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.147 | -6.923 | 1.411 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_1 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 2.408 | -3.620 | 1.545 | 0.000 | 0.000 | -1.576 | yes | yes | static | world_model |
| MopCart3_1 | model://MopCart3 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.077 | -8.590 | -0.000 | 0.000 | 0.000 | 0.000 | yes | yes | static | world_model |
| MaleVisitorSit_1 | model://MaleVisitorSit | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 6.413 | 8.187 | 0.000 | 0.001 | -0.000 | -1.566 | yes | yes | static | world_model |
| Drawer_1 | model://Drawer | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 3.185 | -6.542 | 0.000 | 0.000 | 0.000 | -1.559 | yes | yes | static | world_model |
| Drawer_2 | model://Drawer | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 3.191 | -5.948 | 0.000 | 0.000 | 0.000 | -1.559 | yes | yes | static | world_model |
| OfficeChairBlack_1 | model://OfficeChairBlack | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.202 | -6.394 | 0.000 | 0.000 | -0.000 | 3.131 | yes | yes | static | world_model |
| OfficeChairBlack_2 | model://OfficeChairBlack | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.253 | -6.450 | 0.000 | 0.000 | -0.000 | 3.131 | yes | yes | static | world_model |
| AdjTable_2 | model://AdjTable | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.267 | -5.692 | 0.000 | 0.000 | 0.000 | -0.009 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitA_01_2 | model://aws_robomaker_residential_PortraitA_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -0.706 | -6.931 | 1.411 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitA_01_3 | model://aws_robomaker_residential_PortraitA_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.972 | -6.922 | 1.411 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| Drawer_3 | model://Drawer | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -3.020 | -6.543 | 0.000 | 0.000 | -0.000 | 1.566 | yes | yes | static | world_model |
| Drawer_4 | model://Drawer | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -2.998 | -5.948 | 0.000 | 0.000 | -0.000 | 1.566 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_2 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -2.433 | -3.386 | 1.545 | 0.000 | -0.000 | 1.571 | yes | yes | static | world_model |
| ElderLadyPatient_1 | model://ElderLadyPatient | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.997 | 0.231 | 0.002 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| ElderLadyPatient_2 | model://ElderLadyPatient | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.813 | -13.592 | 0.002 | 0.000 | -0.000 | -0.025 | yes | yes | static | world_model |
| CGMClassic_4 | model://CGMClassic | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.088 | -7.010 | 0.000 | 0.000 | -0.000 | 3.135 | yes | yes | static | world_model |
| aws_robomaker_residential_Trash_01_1 | model://aws_robomaker_residential_Trash_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.316 | -6.582 | 0.001 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_Trash_01_2 | model://aws_robomaker_residential_Trash_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -0.437 | -6.578 | 0.001 | -0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_Trash_01_3 | model://aws_robomaker_residential_Trash_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -12.177 | -27.629 | 0.001 | -0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitE_01_1 | model://aws_robomaker_residential_PortraitE_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -9.061 | -31.924 | 1.381 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitE_01_2 | model://aws_robomaker_residential_PortraitE_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.740 | -31.901 | 1.381 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| InstrumentCart1_1 | model://InstrumentCart1 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.807 | -16.183 | 0.000 | 0.000 | -0.000 | 1.567 | yes | yes | static | world_model |
| ElderMalePatient_1 | model://ElderMalePatient | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.117 | -17.238 | 0.002 | 0.000 | 0.000 | 0.000 | yes | yes | static | world_model |
| InstrumentCart2_1 | model://InstrumentCart2 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -12.091 | -1.873 | 0.052 | 0.000 | -0.000 | 1.578 | yes | yes | static | world_model |
| InstrumentCart2_2 | model://InstrumentCart2 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.523 | 1.342 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_Carpet_01_1 | model://aws_robomaker_residential_Carpet_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.734 | -29.924 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| MetalCabinet_1 | model://MetalCabinet | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.113 | 11.655 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| MetalCabinet_2 | model://MetalCabinet | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.188 | 4.289 | 0.000 | 0.000 | -0.000 | 3.139 | yes | yes | static | world_model |
| CGMClassic_5 | model://CGMClassic | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.011 | 8.950 | -0.008 | -0.035 | -0.000 | 3.134 | yes | yes | static | world_model |
| CGMClassic_6 | model://CGMClassic | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.025 | 7.103 | 0.000 | -0.035 | 0.000 | -3.138 | yes | yes | static | world_model |
| BedTable_1 | model://BedTable | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.476 | 1.394 | 0.001 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| BedTable_2 | model://BedTable | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.587 | -12.508 | 0.001 | 0.000 | -0.000 | 3.116 | yes | yes | static | world_model |
| BedsideTable_1 | model://BedsideTable | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -12.150 | -2.631 | 0.000 | 0.000 | -0.000 | -0.009 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_half_open_01_7 | model://aws_robomaker_hospital_curtain_half_open_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.043 | 0.066 | 0.000 | 0.000 | -0.000 | 1.566 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_half_open_01_8 | model://aws_robomaker_hospital_curtain_half_open_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.031 | -3.751 | 0.000 | 0.000 | -0.000 | 1.566 | yes | yes | static | world_model |
| aws_robomaker_hospital_floor_01_ceiling_1 | model://aws_robomaker_hospital_floor_01_ceiling | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.017 | 0.051 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_hospital_ramp_01_1 | model://aws_robomaker_hospital_ramp_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.710 | 16.369 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| AnesthesiaMachine_1 | model://AnesthesiaMachine | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.285 | -21.113 | 0.000 | 0.000 | 0.000 | -3.130 | yes | yes | static | world_model |
| TrolleyBedPatient_1 | model://TrolleyBedPatient | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.832 | -19.261 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| Scrubs_4 | model://Scrubs | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -0.936 | -18.225 | 0.000 | 0.000 | -0.000 | 1.626 | yes | yes | static | world_model |
| Shower_1 | model://Shower | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.074 | -16.133 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| Shower_2 | model://Shower | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.853 | -16.149 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| SurgicalTrolley_2 | model://SurgicalTrolley | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -0.411 | -22.209 | 0.000 | 0.000 | 0.000 | -1.582 | yes | yes | static | world_model |
| SurgicalTrolley_3 | model://SurgicalTrolley | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 3.117 | -19.657 | 0.000 | 0.000 | -0.000 | 1.570 | yes | yes | static | world_model |
| SurgicalTrolleyMed_1 | model://SurgicalTrolleyMed | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.771 | -19.775 | 0.000 | 0.000 | 0.000 | -1.568 | yes | yes | static | world_model |
| Scrubs_5 | model://Scrubs | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -2.667 | -18.373 | 0.000 | -0.002 | -0.007 | -1.240 | yes | yes | static | world_model |
| InstrumentCart1_2 | model://InstrumentCart1 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.807 | -16.183 | 0.000 | 0.000 | -0.000 | 1.567 | yes | yes | static | world_model |
| InstrumentCart2_3 | model://InstrumentCart2 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -0.870 | -17.744 | 0.000 | 0.000 | 0.000 | -0.003 | yes | yes | static | world_model |
| StorageRackCovered_1 | model://StorageRackCovered | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.546 | -18.398 | -0.000 | 0.000 | -0.000 | 1.566 | yes | yes | static | world_model |
| StorageRack_2 | model://StorageRack | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -2.699 | -22.418 | -0.000 | 0.000 | 0.000 | 0.000 | yes | yes | static | world_model |
| KitchenSink_1 | model://KitchenSink | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 3.062 | -11.881 | -0.002 | 0.000 | -0.000 | 3.139 | yes | yes | static | world_model |
| KitchenSink_2 | model://KitchenSink | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -3.093 | -11.899 | -0.002 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| Toilet_1 | model://Toilet | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.465 | -11.802 | 0.005 | 0.000 | 0.017 | 0.000 | yes | yes | static | world_model |
| Toilet_2 | model://Toilet | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -0.546 | -11.803 | 0.000 | 0.000 | 0.000 | -3.139 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_01_1 | model://aws_robomaker_residential_PortraitD_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.147 | -10.143 | 1.573 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_01_2 | model://aws_robomaker_residential_PortraitD_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.170 | -10.133 | 1.573 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_01_3 | model://aws_robomaker_residential_PortraitD_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.270 | -12.908 | 1.573 | 0.000 | 0.000 | -3.141 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_01_4 | model://aws_robomaker_residential_PortraitD_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.061 | -12.915 | 1.573 | 0.000 | 0.000 | -3.141 | yes | yes | static | world_model |
| Toilet_3 | model://Toilet | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 7.484 | 1.430 | 0.000 | 0.000 | -0.000 | -3.136 | yes | yes | static | world_model |
| Toilet_4 | model://Toilet | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -7.012 | 1.418 | 0.000 | 0.000 | 0.000 | -3.136 | yes | yes | static | world_model |
| Toilet_5 | model://Toilet | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -7.029 | -12.773 | 0.000 | 0.000 | 0.000 | -3.136 | yes | yes | static | world_model |
| Toilet_6 | model://Toilet | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 7.487 | -12.617 | 0.000 | 0.000 | 0.000 | -3.136 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_3 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 7.893 | -13.616 | 1.545 | 0.000 | 0.000 | -1.576 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_4 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 7.888 | 0.445 | 1.545 | 0.000 | 0.000 | -1.576 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_5 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -7.921 | 0.843 | 1.545 | 0.000 | -0.000 | 1.571 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_6 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -7.909 | -13.342 | 1.545 | 0.000 | -0.000 | 1.571 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_7 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -12.384 | 6.012 | 1.545 | 0.000 | -0.000 | 1.571 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_8 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -12.428 | 9.988 | 1.545 | 0.000 | -0.000 | 1.571 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitE_02_1 | model://aws_robomaker_residential_PortraitE_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -9.089 | 9.195 | 1.841 | 0.000 | 0.000 | -1.562 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_9 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -8.945 | 7.736 | 1.545 | 0.000 | -0.000 | 1.571 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitE_02_2 | model://aws_robomaker_residential_PortraitE_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -9.083 | 7.041 | 1.841 | 0.000 | 0.000 | -1.562 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_01_5 | model://aws_robomaker_residential_PortraitD_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -9.915 | 11.917 | 1.406 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_01_6 | model://aws_robomaker_residential_PortraitD_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.213 | 7.898 | 1.406 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| CGMClassic_7 | model://CGMClassic | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 10.617 | 9.063 | -0.008 | -0.035 | 0.001 | -3.113 | yes | yes | static | world_model |
| CGMClassic_8 | model://CGMClassic | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 10.601 | 6.910 | -0.008 | -0.035 | 0.001 | -3.106 | yes | yes | static | world_model |
| MetalCabinet_3 | model://MetalCabinet | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.136 | 4.338 | 0.000 | 0.000 | -0.000 | 3.139 | yes | yes | static | world_model |
| MetalCabinet_4 | model://MetalCabinet | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.132 | 11.684 | 0.000 | 0.000 | 0.000 | -0.024 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_10 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 9.065 | 6.787 | 1.545 | 0.000 | -0.000 | 1.571 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_02_11 | model://aws_robomaker_residential_PortraitD_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 9.065 | 9.059 | 1.545 | 0.000 | -0.000 | 1.571 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitE_02_3 | model://aws_robomaker_residential_PortraitE_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 12.397 | 6.988 | 1.841 | 0.000 | 0.000 | -1.562 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitE_02_4 | model://aws_robomaker_residential_PortraitE_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 12.397 | 8.875 | 1.841 | 0.000 | 0.000 | -1.562 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitE_02_5 | model://aws_robomaker_residential_PortraitE_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -3.438 | -6.005 | 1.841 | 0.000 | -0.000 | 1.568 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_01_7 | model://aws_robomaker_residential_PortraitD_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 10.596 | 7.883 | 1.406 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitD_01_8 | model://aws_robomaker_residential_PortraitD_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 9.989 | 11.914 | 1.406 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| ParkingTrolleyMin_1 | model://ParkingTrolleyMin | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.716 | -17.150 | -0.000 | -0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| PatientFSit_1 | model://PatientFSit | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.890 | 9.187 | 0.229 | 0.000 | -0.000 | 1.582 | yes | yes | static | world_model |
| MaleVisitorOnPhone_1 | model://MaleVisitorOnPhone | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -0.760 | 7.585 | 0.000 | 0.000 | 0.000 | -1.150 | yes | yes | static | world_model |
| FemaleVisitor_1 | model://FemaleVisitor | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.417 | 7.444 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| MaleVisitorSit_2 | model://MaleVisitorSit | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -5.986 | 6.413 | 0.000 | 0.000 | -0.000 | 1.588 | yes | yes | static | world_model |
| Scrubs_6 | model://Scrubs | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.295 | -20.409 | 0.000 | 0.000 | 0.000 | -1.511 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_open_01_1 | model://aws_robomaker_hospital_curtain_open_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.005 | -6.910 | 0.000 | 0.000 | 0.000 | -1.587 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_closed_01_2 | model://aws_robomaker_hospital_curtain_closed_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.030 | -3.701 | 0.000 | 0.000 | 0.000 | -1.583 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_closed_01_3 | model://aws_robomaker_hospital_curtain_closed_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 10.959 | 0.159 | 0.000 | 0.000 | 0.000 | -1.583 | yes | yes | static | world_model |
| MalePatientBed_1 | model://MalePatientBed | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.377 | -7.389 | 0.002 | -0.000 | 0.000 | 3.116 | yes | yes | static | world_model |
| CGMClassic_9 | model://CGMClassic | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 11.361 | -21.887 | 0.000 | 0.000 | 0.000 | -3.123 | yes | yes | static | world_model |
| StorageRackCoverOpen_1 | model://StorageRackCoverOpen | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 9.150 | 3.443 | -0.000 | 0.000 | 0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_warehouse_ClutteringC_01_1 | model://aws_robomaker_warehouse_ClutteringC_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.555 | 15.030 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_warehouse_ClutteringA_01_1 | model://aws_robomaker_warehouse_ClutteringA_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 10.823 | 15.215 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| StorageRack_3 | model://StorageRack | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.118 | -10.469 | -0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| StorageRack_4 | model://StorageRack | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -9.916 | 3.564 | -0.000 | 0.000 | 0.000 | -0.000 | yes | yes | static | world_model |
| StorageRackCovered_2 | model://StorageRackCovered | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 10.294 | -10.577 | -0.000 | 0.000 | -0.000 | 3.134 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_closed_01_4 | model://aws_robomaker_hospital_curtain_closed_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 10.982 | -26.215 | 0.000 | 0.000 | 0.000 | -1.583 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_closed_01_5 | model://aws_robomaker_hospital_curtain_closed_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.315 | -30.577 | 0.000 | 0.000 | -0.000 | 3.140 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_closed_01_6 | model://aws_robomaker_hospital_curtain_closed_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 5.497 | -30.536 | 0.000 | 0.000 | -0.000 | 3.140 | yes | yes | static | world_model |
| aws_robomaker_hospital_curtain_closed_01_7 | model://aws_robomaker_hospital_curtain_closed_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 9.800 | -30.592 | 0.000 | 0.000 | -0.000 | 3.140 | yes | yes | static | world_model |
| FemaleVisitorSit_2 | model://FemaleVisitorSit | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 7.850 | 6.598 | 0.000 | 0.000 | 0.000 | -1.562 | yes | yes | static | world_model |
| InstrumentCart1_3 | model://InstrumentCart1 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.835 | -17.588 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| ElderMalePatient_2 | model://ElderMalePatient | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.247 | -3.581 | 0.002 | 0.000 | -0.000 | -0.054 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitE_02_6 | model://aws_robomaker_residential_PortraitE_02 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -3.742 | 14.873 | 1.544 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| aws_robomaker_residential_PortraitE_01_3 | model://aws_robomaker_residential_PortraitE_01 | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 3.857 | 14.878 | 1.697 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| Chair_3 | model://Chair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -1.376 | -0.796 | 0.000 | -0.000 | 0.000 | -1.550 | yes | yes | static | world_model |
| XRayMachine_1 | model://XRayMachine | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.794 | -21.333 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| IVStand_1 | model://IVStand | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.097 | -16.496 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| BloodPressureMonitor_1 | model://BloodPressureMonitor | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -9.963 | -11.936 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| IVStand_2 | model://IVStand | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -2.306 | -20.245 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| BMWCart_1 | model://BMWCart | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.931 | -1.948 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| Scrubs_7 | model://Scrubs | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -9.759 | -2.676 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| BPCart_1 | model://BPCart | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -10.179 | 11.173 | 0.003 | 0.000 | -0.000 | 0.003 | yes | yes | static | world_model |
| BPCart_2 | model://BPCart | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 12.007 | 4.648 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| BPCart_3 | model://BPCart | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.724 | 11.429 | 0.000 | 0.000 | -0.000 | 0.000 | yes | yes | static | world_model |
| BPCart_4 | model://BPCart | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | -11.470 | 5.060 | 0.003 | 0.000 | -0.000 | 0.003 | yes | yes | static | world_model |
| Chair_4 | model://Chair | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 1.310 | -0.727 | -0.000 | 0.000 | 0.000 | -1.534 | yes | yes | static | world_model |
| male_visitor | model://MaleVisitorPhone/meshes/MaleVisitorPhoneWalk.dae | unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf | 0.000 | 10.000 | 0.100 | 0.000 | 0.000 | 1.570 | no | yes | dynamic | world_actor_visual_only |
| sign_reception | generated_sign:Reception | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -0.400 | 3.200 | 1.600 | 0.000 | 0.000 | 3.142 | yes | yes | static | semantic_room_sign |
| sign_ward_a | generated_sign:Ward A | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -10.400 | -13.400 | 1.600 | 0.000 | 0.000 | 1.571 | yes | yes | static | semantic_room_sign |
| sign_ward_b | generated_sign:Ward B | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 10.400 | -17.000 | 1.600 | 0.000 | 0.000 | -1.571 | yes | yes | static | semantic_room_sign |
| sign_icu | generated_sign:ICU | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -6.000 | 8.500 | 1.600 | 0.000 | 0.000 | 0.000 | yes | yes | static | semantic_room_sign |
| sign_pharmacy | generated_sign:Pharmacy | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 6.700 | 5.600 | 1.600 | 0.000 | 0.000 | 0.000 | yes | yes | static | semantic_room_sign |
| semantic_cart_01 | model://InstrumentCart1 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -2.800 | 7.800 | 0.000 | 0.000 | 0.000 | 1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_cart_02 | model://PatientWheelChair | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 3.400 | -2.700 | 0.000 | 0.000 | 0.000 | -1.000 | yes | yes | static | semantic_static_obstacle |
| semantic_chair_01 | model://OfficeChairBlue | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -4.800 | 11.400 | 0.000 | 0.000 | 0.000 | 0.400 | yes | yes | static | semantic_static_obstacle |
| semantic_bed_table_01 | model://BedTable | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 9.100 | -12.800 | 0.000 | 0.000 | 0.000 | 1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_monitor_01 | model://BloodPressureMonitor | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -7.600 | -18.000 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_hall_cart_03 | model://InstrumentCart2 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -8.700 | 2.600 | 0.000 | 0.000 | 0.000 | 1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_hall_cart_04 | model://BMWCart | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 8.500 | 2.400 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_hall_wheelchair_01 | model://PatientWheelChair | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -8.900 | -2.600 | 0.000 | 0.000 | 0.000 | 1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_hall_wheelchair_02 | model://PatientWheelChair | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 8.800 | -2.600 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_hall_ivstand_01 | model://IVStand | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -3.400 | -8.600 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | static | semantic_static_obstacle |
| semantic_hall_ivstand_02 | model://IVStand | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 3.500 | -8.400 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | static | semantic_static_obstacle |
| semantic_hall_chair_02 | model://OfficeChairGrey | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -4.200 | -8.700 | 0.000 | 0.000 | 0.000 | 0.400 | yes | yes | static | semantic_static_obstacle |
| semantic_hall_chair_03 | model://OfficeChairBlue | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 3.100 | -8.700 | 0.000 | 0.000 | 0.000 | -0.400 | yes | yes | static | semantic_static_obstacle |
| semantic_hall_bp_cart_01 | model://BPCart | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -2.900 | 0.800 | 0.000 | 0.000 | 0.000 | 1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_hall_bp_cart_02 | model://BPCart | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 2.900 | 0.800 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_rear_cart_05 | model://InstrumentCart1 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -4.200 | -15.200 | 0.000 | 0.000 | 0.000 | 1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_rear_wheelchair_03 | model://PatientWheelChair | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 4.000 | -23.200 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_rear_monitor_02 | model://BloodPressureMonitor | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 9.600 | -22.200 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | static | semantic_static_obstacle |
| semantic_rear_chair_04 | model://OfficeChairGrey | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -4.300 | -21.800 | 0.000 | 0.000 | 0.000 | 0.200 | yes | yes | static | semantic_static_obstacle |
| semantic_rear_ivstand_03 | model://IVStand | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 1.000 | -26.200 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | static | semantic_static_obstacle |
| ped_doctor_01 | model://Scrubs/meshes/scrubs.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -6.600 | -4.400 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_doctor_02 | model://Scrubs/meshes/scrubs.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 5.500 | -4.400 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_nurse_01 | model://Nurse/meshes/Nurse.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -3.800 | 2.900 | 0.000 | 0.000 | 0.000 | 1.570 | yes | yes | dynamic | semantic_pedestrian |
| ped_nurse_02 | model://Nurse/meshes/Nurse.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 1.800 | 2.900 | 0.000 | 0.000 | 0.000 | 1.570 | yes | yes | dynamic | semantic_pedestrian |
| ped_patient_01 | model://PatientFSit/meshes/PatientFSit.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -8.400 | 4.800 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_patient_02 | model://PatientFSit/meshes/PatientFSit.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 5.500 | 4.800 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_patient_03 | model://PatientFSit/meshes/PatientFSit.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -1.700 | -3.500 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_visitor_01 | model://FemaleVisitor/meshes/FemaleVisitor.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -8.400 | 3.600 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_visitor_02 | model://FemaleVisitor/meshes/FemaleVisitor.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 4.800 | 3.600 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_visitor_03 | model://FemaleVisitor/meshes/FemaleVisitor.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 5.000 | -15.600 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | dynamic | semantic_pedestrian |
| ped_doctor_03 | model://Scrubs/meshes/scrubs.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -9.200 | -13.200 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | dynamic | semantic_pedestrian |
| ped_doctor_04 | model://Scrubs/meshes/scrubs.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 8.200 | -15.200 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | dynamic | semantic_pedestrian |
| ped_nurse_03 | model://Nurse/meshes/Nurse.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -10.000 | -17.000 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | dynamic | semantic_pedestrian |
| ped_nurse_04 | model://Nurse/meshes/Nurse.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 9.200 | -18.800 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_patient_04 | model://PatientFSit/meshes/PatientFSit.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -6.600 | -18.800 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_patient_05 | model://PatientFSit/meshes/PatientFSit.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 6.200 | -21.400 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_patient_06 | model://PatientFSit/meshes/PatientFSit.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -2.800 | 6.000 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_visitor_04 | model://FemaleVisitor/meshes/FemaleVisitor.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | -7.600 | 2.200 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_visitor_05 | model://FemaleVisitor/meshes/FemaleVisitor.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 5.400 | 2.000 | 0.000 | 0.000 | 0.000 | 0.000 | yes | yes | dynamic | semantic_pedestrian |
| ped_visitor_06 | model://FemaleVisitor/meshes/FemaleVisitor.obj | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | 2.200 | -24.200 | 0.000 | 0.000 | 0.000 | -1.570 | yes | yes | dynamic | semantic_pedestrian |
| robot_spawn_smb_arl_1_api_default | model://robots/smb_arl | src/backend/api.py | 0.000 | 15.000 | 0.500 | 0.000 | 0.000 | -1.571 | yes | yes | dynamic | robot_spawn |

## Room Table

Room polygons/bounding boxes are not explicitly defined in the repo. The rows below are semantic room signs from YAML, so center is the sign pose, not a room centroid.

| Room/Sign | Known Coordinate | Bounding Box | Size | Source | Notes |
| --- | --- | --- | --- | --- | --- |
| Reception | (-0.400, 3.200) | not defined | not defined | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | Only semantic sign pose exists; no explicit room polygon/bounding box in repo. |
| Ward A | (-10.400, -13.400) | not defined | not defined | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | Only semantic sign pose exists; no explicit room polygon/bounding box in repo. |
| Ward B | (10.400, -17.000) | not defined | not defined | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | Only semantic sign pose exists; no explicit room polygon/bounding box in repo. |
| ICU | (-6.000, 8.500) | not defined | not defined | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | Only semantic sign pose exists; no explicit room polygon/bounding box in repo. |
| Pharmacy | (6.700, 5.600) | not defined | not defined | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | Only semantic sign pose exists; no explicit room polygon/bounding box in repo. |

## Human Table

| Name | Role | Visual Mesh | Spawn x | Spawn y | Yaw | Trajectory File | Waypoints | Speed m/s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ped_doctor_01 | doctor | model://Scrubs/meshes/scrubs.obj | -6.600 | -4.400 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (-4.40,-4.40) -> (-4.40,-1.70) -> (-6.60,-1.70) | 0.32 |
| ped_doctor_02 | doctor | model://Scrubs/meshes/scrubs.obj | 5.500 | -4.400 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (6.90,-4.40) -> (6.90,-1.70) -> (5.50,-1.70) | 0.30 |
| ped_nurse_01 | nurse | model://Nurse/meshes/Nurse.obj | -3.800 | 2.900 | 1.570 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (-3.80,5.10) -> (-2.20,5.10) -> (-2.20,2.90) | 0.24 |
| ped_nurse_02 | nurse | model://Nurse/meshes/Nurse.obj | 1.800 | 2.900 | 1.570 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (1.80,5.10) -> (3.40,5.10) -> (3.40,2.90) | 0.25 |
| ped_patient_01 | patient | model://PatientFSit/meshes/PatientFSit.obj | -8.400 | 4.800 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (-6.40,4.80) -> (-6.40,5.20) -> (-8.40,5.20) | 0.17 |
| ped_patient_02 | patient | model://PatientFSit/meshes/PatientFSit.obj | 5.500 | 4.800 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (7.30,4.80) -> (7.30,5.20) -> (5.50,5.20) | 0.18 |
| ped_patient_03 | patient | model://PatientFSit/meshes/PatientFSit.obj | -1.700 | -3.500 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (1.70,-3.50) -> (1.70,-2.30) -> (-1.70,-2.30) | 0.15 |
| ped_visitor_01 | visitor | model://FemaleVisitor/meshes/FemaleVisitor.obj | -8.400 | 3.600 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (-6.40,3.60) -> (-5.00,3.60) -> (-5.00,4.20) | 0.26 |
| ped_visitor_02 | visitor | model://FemaleVisitor/meshes/FemaleVisitor.obj | 4.800 | 3.600 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (6.20,3.60) -> (7.00,3.60) -> (7.00,4.00) | 0.28 |
| ped_visitor_03 | visitor | model://FemaleVisitor/meshes/FemaleVisitor.obj | 5.000 | -15.600 | -1.570 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (5.00,-18.40) -> (5.00,-20.60) -> (5.80,-20.60) -> (5.80,-18.40) | 0.22 |
| ped_doctor_03 | doctor | model://Scrubs/meshes/scrubs.obj | -9.200 | -13.200 | -1.570 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (-9.20,-15.60) -> (-7.80,-15.60) -> (-7.80,-13.20) | 0.29 |
| ped_doctor_04 | doctor | model://Scrubs/meshes/scrubs.obj | 8.200 | -15.200 | -1.570 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (8.20,-18.20) -> (6.90,-18.20) -> (6.90,-15.20) | 0.30 |
| ped_nurse_03 | nurse | model://Nurse/meshes/Nurse.obj | -10.000 | -17.000 | -1.570 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (-10.00,-18.50) -> (-8.80,-18.50) -> (-8.80,-17.00) | 0.24 |
| ped_nurse_04 | nurse | model://Nurse/meshes/Nurse.obj | 9.200 | -18.800 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (7.70,-18.80) -> (7.70,-20.10) -> (9.20,-20.10) | 0.25 |
| ped_patient_04 | patient | model://PatientFSit/meshes/PatientFSit.obj | -6.600 | -18.800 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (-5.30,-18.80) -> (-5.30,-20.20) -> (-6.60,-20.20) | 0.14 |
| ped_patient_05 | patient | model://PatientFSit/meshes/PatientFSit.obj | 6.200 | -21.400 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (7.30,-21.40) -> (7.30,-22.60) -> (6.20,-22.60) | 0.15 |
| ped_patient_06 | patient | model://PatientFSit/meshes/PatientFSit.obj | -2.800 | 6.000 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (-1.40,6.00) -> (-1.40,6.70) -> (-2.80,6.70) | 0.13 |
| ped_visitor_04 | visitor | model://FemaleVisitor/meshes/FemaleVisitor.obj | -7.600 | 2.200 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (-6.40,2.20) -> (-6.40,2.80) -> (-7.60,2.80) | 0.23 |
| ped_visitor_05 | visitor | model://FemaleVisitor/meshes/FemaleVisitor.obj | 5.400 | 2.000 | 0.000 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (6.60,2.00) -> (6.60,2.50) -> (5.40,2.50) | 0.24 |
| ped_visitor_06 | visitor | model://FemaleVisitor/meshes/FemaleVisitor.obj | 2.200 | -24.200 | -1.570 | unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml | (2.20,-27.20) -> (3.80,-27.20) -> (3.80,-24.20) | 0.21 |

## Waypoint Map

### ped_doctor_01
Start (-6.60, -4.40, yaw=0.00)
↓
W1 (-4.40, -4.40)
↓
W2 (-4.40, -1.70)
↓
W3 (-6.60, -1.70)
### ped_doctor_02
Start (5.50, -4.40, yaw=0.00)
↓
W1 (6.90, -4.40)
↓
W2 (6.90, -1.70)
↓
W3 (5.50, -1.70)
### ped_nurse_01
Start (-3.80, 2.90, yaw=1.57)
↓
W1 (-3.80, 5.10)
↓
W2 (-2.20, 5.10)
↓
W3 (-2.20, 2.90)
### ped_nurse_02
Start (1.80, 2.90, yaw=1.57)
↓
W1 (1.80, 5.10)
↓
W2 (3.40, 5.10)
↓
W3 (3.40, 2.90)
### ped_patient_01
Start (-8.40, 4.80, yaw=0.00)
↓
W1 (-6.40, 4.80)
↓
W2 (-6.40, 5.20)
↓
W3 (-8.40, 5.20)
### ped_patient_02
Start (5.50, 4.80, yaw=0.00)
↓
W1 (7.30, 4.80)
↓
W2 (7.30, 5.20)
↓
W3 (5.50, 5.20)
### ped_patient_03
Start (-1.70, -3.50, yaw=0.00)
↓
W1 (1.70, -3.50)
↓
W2 (1.70, -2.30)
↓
W3 (-1.70, -2.30)
### ped_visitor_01
Start (-8.40, 3.60, yaw=0.00)
↓
W1 (-6.40, 3.60)
↓
W2 (-5.00, 3.60)
↓
W3 (-5.00, 4.20)
### ped_visitor_02
Start (4.80, 3.60, yaw=0.00)
↓
W1 (6.20, 3.60)
↓
W2 (7.00, 3.60)
↓
W3 (7.00, 4.00)
### ped_visitor_03
Start (5.00, -15.60, yaw=-1.57)
↓
W1 (5.00, -18.40)
↓
W2 (5.00, -20.60)
↓
W3 (5.80, -20.60)
↓
W4 (5.80, -18.40)
### ped_doctor_03
Start (-9.20, -13.20, yaw=-1.57)
↓
W1 (-9.20, -15.60)
↓
W2 (-7.80, -15.60)
↓
W3 (-7.80, -13.20)
### ped_doctor_04
Start (8.20, -15.20, yaw=-1.57)
↓
W1 (8.20, -18.20)
↓
W2 (6.90, -18.20)
↓
W3 (6.90, -15.20)
### ped_nurse_03
Start (-10.00, -17.00, yaw=-1.57)
↓
W1 (-10.00, -18.50)
↓
W2 (-8.80, -18.50)
↓
W3 (-8.80, -17.00)
### ped_nurse_04
Start (9.20, -18.80, yaw=0.00)
↓
W1 (7.70, -18.80)
↓
W2 (7.70, -20.10)
↓
W3 (9.20, -20.10)
### ped_patient_04
Start (-6.60, -18.80, yaw=0.00)
↓
W1 (-5.30, -18.80)
↓
W2 (-5.30, -20.20)
↓
W3 (-6.60, -20.20)
### ped_patient_05
Start (6.20, -21.40, yaw=0.00)
↓
W1 (7.30, -21.40)
↓
W2 (7.30, -22.60)
↓
W3 (6.20, -22.60)
### ped_patient_06
Start (-2.80, 6.00, yaw=0.00)
↓
W1 (-1.40, 6.00)
↓
W2 (-1.40, 6.70)
↓
W3 (-2.80, 6.70)
### ped_visitor_04
Start (-7.60, 2.20, yaw=0.00)
↓
W1 (-6.40, 2.20)
↓
W2 (-6.40, 2.80)
↓
W3 (-7.60, 2.80)
### ped_visitor_05
Start (5.40, 2.00, yaw=0.00)
↓
W1 (6.60, 2.00)
↓
W2 (6.60, 2.50)
↓
W3 (5.40, 2.50)
### ped_visitor_06
Start (2.20, -24.20, yaw=-1.57)
↓
W1 (2.20, -27.20)
↓
W2 (3.80, -27.20)
↓
W3 (3.80, -24.20)

## How To Edit

- Move a world object: edit its `<pose>` in `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf`.
- Move a semantic obstacle/sign/person: edit `unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`.
- Change robot API spawn: edit `x`, `y`, `z`, `yaw` in `src/backend/api.py` inside `api_spawn_robot`.
- Change robot launch defaults only for the commented launch spawn block: edit args `x`, `y`, `z`, `Y` in `unified_autonomy_stack/workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`.
- Add a person: add a new item under `pedestrians:` in `unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`.
- Change pedestrian appearance: edit `role` or add `visual_uri`, `collision_radius`, `collision_height` under that pedestrian item.
