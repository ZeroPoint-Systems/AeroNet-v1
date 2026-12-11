# Noisy observation of target state relative to observer, expressed in ENU.
# Covariance order: [relative_position_ENU_m, relative_velocity_ENU_mps].
std_msgs/Header header
uint64 sequence_number
string observer_vehicle_id
string target_vehicle_id
string sensor_id
bool valid
float64 valid_for_s
float64 data_age_s
geometry_msgs/Vector3 relative_position_enu_m
geometry_msgs/Vector3 relative_velocity_enu_mps
float64[36] covariance_position_velocity
string measurement_model
