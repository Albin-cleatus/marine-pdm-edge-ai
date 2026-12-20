#include "vibration_features.h"

#include <cassert>
#include <iomanip>
#include <iostream>

int main() {
    FeatureAccumulator accumulator;
    VibrationFeatures result;
    assert(!accumulator.finish(result));
    assert(!accumulator.push(std::numeric_limits<double>::quiet_NaN()));
    assert(!accumulator.push(std::numeric_limits<double>::infinity()));
    assert(accumulator.count() == 0);
    assert(accumulator.push(123.0));
    accumulator.reset();
    assert(accumulator.count() == 0);
    double sample;
    while (std::cin >> sample) {
        if (!accumulator.push(sample)) {
            return 2;
        }
    }
    if (!std::cin.eof() || !accumulator.finish(result)) {
        return 2;
    }
    std::cout << std::setprecision(17)
              << "{\"mean\":" << result.mean << ",\"rms\":" << result.rms
              << ",\"peak\":" << result.peak << ",\"crest_factor\":"
              << result.crest_factor << "}\n";
}
