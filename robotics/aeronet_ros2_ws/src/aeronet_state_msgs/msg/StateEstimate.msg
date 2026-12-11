# State vector order for covariance: [position_ENU_m, velocity_ENU_mps].
# All estimates describe target_vehicle_id in header.frame_id at header.stamp.
uint8 OWN_STATE=0
uint8 REMOTE_STATE=1
uint8 RELATIVE_STATE=2
uint8 FUSED_STATE=3

std_msgs/Header header
uint64 sequence_number
string source_vehicle_id
string target_vehicle_id
string estimator_id
uint8 estimate_kind
bool valid
float64 valid_for_s
float64 data_age_s
geometry_msgs/Vector3 position_enu_m
geometry_msgs/Vector3 velocity_enu_mps
float64[36] covariance_position_velocity
string[] provenance
string[] source_estimator_ids
