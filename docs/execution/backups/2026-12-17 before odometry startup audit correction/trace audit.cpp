#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <numbers>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::vector<std::string> split(const std::string& line) {
    std::vector<std::string> fields;
    std::string field;
    bool quoted = false;
    for (std::size_t i = 0; i < line.size(); ++i) {
        const char c = line[i];
        if (c == '"') {
            if (quoted && i + 1 < line.size() && line[i + 1] == '"') {
                field += '"';
                ++i;
            } else {
                quoted = !quoted;
            }
        } else if (c == ',' && !quoted) {
            fields.push_back(field);
            field.clear();
        } else {
            field += c;
        }
    }
    if (!field.empty() && field.back() == '\r') field.pop_back();
    fields.push_back(field);
    return fields;
}

double number(const std::vector<std::string>& row,
              const std::map<std::string, std::size_t>& columns,
              const std::string& name) {
    const auto it = columns.find(name);
    if (it == columns.end() || it->second >= row.size() || row[it->second].empty()) {
        return std::numeric_limits<double>::quiet_NaN();
    }
    try {
        return std::stod(row[it->second]);
    } catch (...) {
        return std::numeric_limits<double>::quiet_NaN();
    }
}

int integer(const std::vector<std::string>& row,
            const std::map<std::string, std::size_t>& columns,
            const std::string& name) {
    return static_cast<int>(number(row, columns, name));
}

struct Quaternion {
    double x, y, z, w;
};

double angle_between(Quaternion a, Quaternion b) {
    const auto normalise = [](Quaternion& q) {
        const double n = std::sqrt(q.x*q.x + q.y*q.y + q.z*q.z + q.w*q.w);
        if (!std::isfinite(n) || n < 1e-12) return false;
        q.x /= n; q.y /= n; q.z /= n; q.w /= n;
        return true;
    };
    if (!normalise(a) || !normalise(b)) return std::numeric_limits<double>::quiet_NaN();
    const double dot = std::abs(a.x*b.x + a.y*b.y + a.z*b.z + a.w*b.w);
    return 2.0 * std::acos(std::clamp(dot, 0.0, 1.0));
}

struct Sample {
    double time{};
    double altitude{};
    double speed{};
    double tilt{};
    double estimate_error{};
    double position_error{};
    double mocap_error{};
    double gyro_norm{};
    double max_motor{};
    double min_motor{};
};

struct Summary {
    int rows{};
    double min_altitude{std::numeric_limits<double>::infinity()};
    double max_altitude{-std::numeric_limits<double>::infinity()};
    double max_speed{};
    double max_tilt{};
    double max_estimate_error{};
    double sum_squared_position_error{};
    double sum_squared_attitude_error{};
    std::size_t estimate_comparison_rows{};
    double max_mocap_error{};
    double max_gyro{};
    double first_tilt{std::numeric_limits<double>::quiet_NaN()};
    double first_estimator_error{std::numeric_limits<double>::quiet_NaN()};
    double first_mocap_error{std::numeric_limits<double>::quiet_NaN()};
    double first_saturation{std::numeric_limits<double>::quiet_NaN()};
    double first_low_altitude{std::numeric_limits<double>::quiet_NaN()};
    bool reached_hover_height{};
    std::vector<Sample> samples;
};

void set_first(double& destination, double time) {
    if (!std::isfinite(destination)) destination = time;
}

}  // namespace

int main(int argc, char** argv) {
    if (argc != 4) {
        std::cerr << "Usage: traceAudit telemetry.csv controller-wrench.csv analysis-directory\n";
        return 2;
    }
    const std::string input = argv[1];
    const std::string wrenchInput = argv[2];
    const std::string output = argv[3];
    std::ifstream stream(input);
    if (!stream) throw std::runtime_error("cannot open telemetry file: " + input);
    std::string line;
    if (!std::getline(stream, line)) throw std::runtime_error("telemetry file is empty");
    const auto names = split(line);
    std::map<std::string, std::size_t> columns;
    for (std::size_t i = 0; i < names.size(); ++i) columns.emplace(names[i], i);

    std::array<Summary, 4> agents;
    while (std::getline(stream, line)) {
        const auto row = split(line);
        const int id = integer(row, columns, "agent_id");
        if (id < 0 || id >= static_cast<int>(agents.size())) continue;
        Sample s;
        s.time = number(row, columns, "time_sim_s");
        s.altitude = number(row, columns, "truth_z_m");
        const double vx = number(row, columns, "truth_vx_mps");
        const double vy = number(row, columns, "truth_vy_mps");
        const double vz = number(row, columns, "truth_vz_mps");
        s.speed = std::hypot(std::hypot(vx, vy), vz);
        const Quaternion truth{
            number(row, columns, "truth_qx"), number(row, columns, "truth_qy"),
            number(row, columns, "truth_qz"), number(row, columns, "truth_qw")};
        const Quaternion estimate{
            number(row, columns, "estimate_qx"), number(row, columns, "estimate_qy"),
            number(row, columns, "estimate_qz"), number(row, columns, "estimate_qw")};
        const Quaternion mocap{
            number(row, columns, "mocap_qx"), number(row, columns, "mocap_qy"),
            number(row, columns, "mocap_qz"), number(row, columns, "mocap_qw")};
        Quaternion unit_truth = truth;
        const double truth_norm = std::sqrt(truth.x*truth.x + truth.y*truth.y +
                                            truth.z*truth.z + truth.w*truth.w);
        if (std::isfinite(truth_norm) && truth_norm > 1e-12) {
            unit_truth.x /= truth_norm; unit_truth.y /= truth_norm;
            unit_truth.z /= truth_norm; unit_truth.w /= truth_norm;
            s.tilt = std::acos(std::clamp(1.0 - 2.0 *
                (unit_truth.x*unit_truth.x + unit_truth.y*unit_truth.y), -1.0, 1.0));
        } else {
            s.tilt = std::numeric_limits<double>::quiet_NaN();
        }
        s.estimate_error = angle_between(truth, estimate);
        const double positionDx = number(row, columns, "truth_x_m") -
            number(row, columns, "estimate_x_m");
        const double positionDy = number(row, columns, "truth_y_m") -
            number(row, columns, "estimate_y_m");
        const double positionDz = number(row, columns, "truth_z_m") -
            number(row, columns, "estimate_z_m");
        s.position_error = std::hypot(std::hypot(positionDx, positionDy), positionDz);
        s.mocap_error = angle_between(mocap, estimate);
        const double gx = number(row, columns, "gyro_x_radps");
        const double gy = number(row, columns, "gyro_y_radps");
        const double gz = number(row, columns, "gyro_z_radps");
        s.gyro_norm = std::hypot(std::hypot(gx, gy), gz);
        const std::array<double, 4> motors{
            number(row, columns, "motor_0_radps"), number(row, columns, "motor_1_radps"),
            number(row, columns, "motor_2_radps"), number(row, columns, "motor_3_radps")};
        s.max_motor = -std::numeric_limits<double>::infinity();
        s.min_motor = std::numeric_limits<double>::infinity();
        bool any_motor = false;
        for (double v : motors) if (std::isfinite(v)) {
            s.max_motor = std::max(s.max_motor, v);
            s.min_motor = std::min(s.min_motor, v);
            any_motor = true;
        }
        if (!any_motor) s.max_motor = s.min_motor = std::numeric_limits<double>::quiet_NaN();

        auto& a = agents[id];
        ++a.rows;
        if (std::isfinite(s.altitude)) {
            a.min_altitude = std::min(a.min_altitude, s.altitude);
            a.max_altitude = std::max(a.max_altitude, s.altitude);
            if (s.altitude >= 0.8) a.reached_hover_height = true;
            if (a.reached_hover_height && s.altitude < 0.8)
                set_first(a.first_low_altitude, s.time);
        }
        if (std::isfinite(s.speed) && s.time >= 0.05)
            a.max_speed = std::max(a.max_speed, s.speed);
        if (std::isfinite(s.tilt)) {
            a.max_tilt = std::max(a.max_tilt, s.tilt);
            if (s.tilt > 0.2617993877991494) set_first(a.first_tilt, s.time);
        }
        if (std::isfinite(s.estimate_error)) {
            a.max_estimate_error = std::max(a.max_estimate_error, s.estimate_error);
            if (std::isfinite(s.position_error)) {
                a.sum_squared_position_error += s.position_error * s.position_error;
                a.sum_squared_attitude_error += s.estimate_error * s.estimate_error;
                ++a.estimate_comparison_rows;
            }
            if (s.estimate_error > 0.08726646259971647)
                set_first(a.first_estimator_error, s.time);
        }
        if (std::isfinite(s.mocap_error)) {
            a.max_mocap_error = std::max(a.max_mocap_error, s.mocap_error);
            if (s.mocap_error > 0.08726646259971647)
                set_first(a.first_mocap_error, s.time);
        }
        if (std::isfinite(s.gyro_norm)) a.max_gyro = std::max(a.max_gyro, s.gyro_norm);
        if (std::isfinite(s.min_motor) && (s.min_motor < 1.0 || s.max_motor > 1099.0))
            set_first(a.first_saturation, s.time);
        a.samples.push_back(s);
    }

    std::ofstream summary(output + "/first divergence.csv");
    if (!summary) throw std::runtime_error("cannot create analysis directory or output file");
    summary << "vehicle,rows,min altitude m,max altitude m,max speed after 0.05 s mps,max body tilt deg,max truth estimate attitude error deg,max estimate mocap attitude error deg,rms truth estimate position error m,rms truth estimate attitude error deg,estimate comparison rows,max gyro radps,first body tilt over 15 deg s,first truth estimate error over 5 deg s,first estimate mocap error over 5 deg s,first motor bound s,first descent below 0.8 m s\n";
    for (std::size_t i = 0; i < agents.size(); ++i) {
        const auto& a = agents[i];
        summary << "uav " << i << ',' << a.rows << ',' << std::setprecision(12)
                << a.min_altitude << ',' << a.max_altitude << ',' << a.max_speed << ','
                << a.max_tilt * 180.0 / std::numbers::pi << ','
                << a.max_estimate_error * 180.0 / std::numbers::pi
                << ',' << a.max_mocap_error * 180.0 / std::numbers::pi << ','
                << (a.estimate_comparison_rows ? std::sqrt(
                    a.sum_squared_position_error / a.estimate_comparison_rows) : NAN) << ','
                << (a.estimate_comparison_rows ? std::sqrt(
                    a.sum_squared_attitude_error / a.estimate_comparison_rows) *
                    180.0 / std::numbers::pi : NAN) << ',' << a.estimate_comparison_rows
                << ',' << a.max_gyro
                << ',' << a.first_tilt << ',' << a.first_estimator_error << ',' << a.first_mocap_error
                << ',' << a.first_saturation << ',' << a.first_low_altitude << '\n';
    }

    std::ofstream timeline(output + "/state timeline.csv");
    timeline << "simulation time s,vehicle,altitude m,speed mps,truth body tilt deg,truth estimate position error m,truth estimate attitude error deg,mocap estimate attitude error deg,gyro norm radps,minimum motor command radps,maximum motor command radps\n";
    for (std::size_t i = 0; i < agents.size(); ++i) {
        for (const auto& s : agents[i].samples) {
            timeline << std::setprecision(12) << s.time << ",uav " << i << ',' << s.altitude
                     << ',' << s.speed << ',' << s.tilt * 180.0 / std::numbers::pi << ','
                     << s.position_error << ','
                     << s.estimate_error * 180.0 / std::numbers::pi << ','
                     << s.mocap_error * 180.0 / std::numbers::pi << ',' << s.gyro_norm << ','
                     << s.min_motor << ',' << s.max_motor << '\n';
        }
    }

    std::ifstream wrenchStream(wrenchInput);
    if (!wrenchStream) throw std::runtime_error("cannot open controller wrench file: " + wrenchInput);
    if (!std::getline(wrenchStream, line)) throw std::runtime_error("controller wrench file is empty");
    const auto wrenchNames = split(line);
    std::map<std::string, std::size_t> wrenchColumns;
    for (std::size_t i = 0; i < wrenchNames.size(); ++i) wrenchColumns.emplace(wrenchNames[i], i);
    std::size_t wrenchRows = 0;
    std::size_t invalidWrenchRows = 0;
    std::string firstInvalidWrench;
    double maximumLateralForce = 0.0;
    for (; std::getline(wrenchStream, line);) {
        const auto row = split(line);
        const auto frameColumn = wrenchColumns.find("frame_id");
        if (frameColumn == wrenchColumns.end() || frameColumn->second >= row.size() ||
            row[frameColumn->second] != "base_link") {
            throw std::runtime_error("wrench frame is missing or is not base_link");
        }
        const double fx = number(row, wrenchColumns, "force_x_n");
        const double fy = number(row, wrenchColumns, "force_y_n");
        const double fz = number(row, wrenchColumns, "force_z_n");
        const double tx = number(row, wrenchColumns, "torque_x_nm");
        const double ty = number(row, wrenchColumns, "torque_y_nm");
        const double tz = number(row, wrenchColumns, "torque_z_nm");
        if (!std::isfinite(fx) || !std::isfinite(fy) || !std::isfinite(fz) ||
            !std::isfinite(tx) || !std::isfinite(ty) || !std::isfinite(tz) || fz < 0.0) {
            ++invalidWrenchRows;
            if (firstInvalidWrench.empty()) {
                std::ostringstream detail;
                detail << "row " << (wrenchRows + invalidWrenchRows + 1)
                       << ": fx=" << fx << ", fy=" << fy << ", fz=" << fz
                       << ", tx=" << tx << ", ty=" << ty << ", tz=" << tz;
                firstInvalidWrench = detail.str();
            }
            continue;
        }
        maximumLateralForce = std::max({maximumLateralForce, std::abs(fx), std::abs(fy)});
        if (std::abs(fx) > 1e-12 || std::abs(fy) > 1e-12)
            throw std::runtime_error("body-frame lateral command is non-zero for a rotor-only actuator");
        ++wrenchRows;
    }
    std::ofstream wrenchReport(output + "/wrench validation.txt");
    const bool wrenchPass = invalidWrenchRows == 0 && wrenchRows != 0;
    wrenchReport << "Result: " << (wrenchPass ? "PASS" : "FAIL")
                 << "\nValid samples: " << wrenchRows
                 << "\nInvalid samples: " << invalidWrenchRows
                 << "\nFrame: base_link\nMaximum lateral force: "
                 << std::setprecision(12) << maximumLateralForce << " N\n"
                 << "Vertical thrust and all three body torques must be finite; thrust must be non-negative.\n";
    if (invalidWrenchRows != 0) wrenchReport << "First invalid sample: " << firstInvalidWrench << '\n';
    if (!wrenchPass) return 1;
    return 0;
}
