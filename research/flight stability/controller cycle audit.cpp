#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <numeric>
#include <string>
#include <vector>

namespace {

std::vector<std::string> split(const std::string& line) {
    std::vector<std::string> fields;
    std::string field;
    for (char value : line) {
        if (value == ',') {
            fields.push_back(field);
            field.clear();
        } else {
            field += value;
        }
    }
    if (!field.empty() && field.back() == '\r') field.pop_back();
    fields.push_back(field);
    return fields;
}

double value(const std::vector<std::string>& row,
             const std::map<std::string, std::size_t>& columns,
             const std::string& name) {
    const auto found = columns.find(name);
    if (found == columns.end() || found->second >= row.size()) return NAN;
    try { return std::stod(row[found->second]); }
    catch (...) { return NAN; }
}

double percentile(std::vector<double> values, double fraction) {
    if (values.empty()) return NAN;
    std::sort(values.begin(), values.end());
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(values.size())) - 1.0);
    return values[std::min(index, values.size() - 1)];
}

struct Result {
    std::size_t rows{};
    std::size_t saturated{};
    std::size_t allocationFailures{};
    std::size_t ageOver50ms{};
    std::size_t ageOver100ms{};
    std::size_t ageOver200ms{};
    double firstTime{NAN};
    double lastTime{NAN};
    double previousTime{NAN};
    double maxRateError{0.0};
    double maxResidual{0.0};
    std::vector<double> wallCycles;
    std::vector<double> simulationCycles;
    std::vector<double> odomAges;
    std::vector<double> imuAges;
    std::vector<double> attitudeErrors;
};

}  // namespace

int main(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "Usage: controllerCycleAudit controller-cycle-directory output.csv\n";
        return 2;
    }
    std::ofstream output(argv[2]);
    if (!output) return 2;
    output << "vehicle,rows,first simulation time s,last simulation time s,median wall cycle s,"
        << "p95 wall cycle s,p99 wall cycle s,max wall cycle s,median simulation cycle s,"
        << "p95 simulation cycle s,max simulation cycle s,cycles over 8 ms sim,"
        << "cycles over 20 ms sim,p95 odometry age s,"
        << "p95 IMU age s,age over 50 ms,age over 100 ms,age over 200 ms,"
        << "allocation saturation rows,allocation failure rows,max attitude error rad,"
        << "max allocation residual\n";
    bool allGood = true;
    for (int vehicle = 0; vehicle < 4; ++vehicle) {
        const std::string id = "uav_" + std::to_string(vehicle);
        std::ifstream input(std::string(argv[1]) + "/" + id + ".csv");
        if (!input) { allGood = false; continue; }
        std::string line;
        if (!std::getline(input, line)) { allGood = false; continue; }
        const auto header = split(line);
        std::map<std::string, std::size_t> columns;
        for (std::size_t i = 0; i < header.size(); ++i) columns.emplace(header[i], i);
        Result result;
        while (std::getline(input, line)) {
            const auto row = split(line);
            const double time = value(row, columns, "simulation_time_s");
            const double cycle = value(row, columns, "wall_cycle_s");
            const double odomAge = value(row, columns, "odom_age_s");
            const double imuAge = value(row, columns, "imu_age_s");
            const double ex = value(row, columns, "attitude_error_x_rad");
            const double ey = value(row, columns, "attitude_error_y_rad");
            const double ez = value(row, columns, "attitude_error_z_rad");
            const double residual = value(row, columns, "residual_norm");
            if (!std::isfinite(time) || !std::isfinite(cycle) ||
                !std::isfinite(odomAge) || !std::isfinite(imuAge)) continue;
            if (result.rows == 0) result.firstTime = time;
            result.lastTime = time;
            if (std::isfinite(result.previousTime) && time > result.previousTime) {
                const double simulationCycle = time - result.previousTime;
                result.simulationCycles.push_back(simulationCycle);
            }
            result.previousTime = time;
            ++result.rows;
            if (cycle > 0.0) result.wallCycles.push_back(cycle);
            result.odomAges.push_back(odomAge);
            result.imuAges.push_back(imuAge);
            const double angleError = std::hypot(std::hypot(ex, ey), ez);
            if (std::isfinite(angleError)) {
                result.attitudeErrors.push_back(angleError);
                result.maxRateError = std::max(result.maxRateError, angleError);
            }
            if (std::isfinite(residual)) result.maxResidual = std::max(result.maxResidual, residual);
            result.ageOver50ms += odomAge > 0.05 || imuAge > 0.05;
            result.ageOver100ms += odomAge > 0.10 || imuAge > 0.10;
            result.ageOver200ms += odomAge > 0.20 || imuAge > 0.20;
            result.saturated += value(row, columns, "allocation_saturated") > 0.5;
            result.allocationFailures += value(row, columns, "allocation_converged") < 0.5;
        }
        if (result.rows == 0) { allGood = false; continue; }
        const double maximumCycle = result.wallCycles.empty() ? NAN :
            *std::max_element(result.wallCycles.begin(), result.wallCycles.end());
        const double maximumSimulationCycle = result.simulationCycles.empty() ? NAN :
            *std::max_element(result.simulationCycles.begin(), result.simulationCycles.end());
        const auto over8ms = std::count_if(result.simulationCycles.begin(),
            result.simulationCycles.end(), [](double cycle) { return cycle > 0.008; });
        const auto over20ms = std::count_if(result.simulationCycles.begin(),
            result.simulationCycles.end(), [](double cycle) { return cycle > 0.020; });
        output << id << ',' << result.rows << ',' << std::setprecision(12)
            << result.firstTime << ',' << result.lastTime << ','
            << percentile(result.wallCycles, 0.50) << ','
            << percentile(result.wallCycles, 0.95) << ','
            << percentile(result.wallCycles, 0.99) << ',' << maximumCycle << ','
            << percentile(result.simulationCycles, 0.50) << ','
            << percentile(result.simulationCycles, 0.95) << ',' << maximumSimulationCycle << ','
            << over8ms << ',' << over20ms << ','
            << percentile(result.odomAges, 0.95) << ','
            << percentile(result.imuAges, 0.95) << ',' << result.ageOver50ms << ','
            << result.ageOver100ms << ',' << result.ageOver200ms << ','
            << result.saturated << ',' << result.allocationFailures << ','
            << result.maxRateError << ',' << result.maxResidual << '\n';
    }
    return allGood ? 0 : 1;
}
