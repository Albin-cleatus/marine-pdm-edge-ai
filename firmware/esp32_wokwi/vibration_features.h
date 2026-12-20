#ifndef MARINE_PDM_VIBRATION_FEATURES_H
#define MARINE_PDM_VIBRATION_FEATURES_H

#include <cmath>
#include <cstdint>
#include <limits>

struct VibrationFeatures {
    double mean;
    double rms;
    double peak;
    double crest_factor;
};

// Fixed-memory streaming block statistics. The accumulated sums use units
// of the largest absolute sample so finite inputs cannot overflow on squaring.
class FeatureAccumulator {
public:
    void reset() {
        count_ = 0;
        scale_ = sum_ = sum_squares_ = 0.0;
    }

    bool push(double sample) {
        if (!std::isfinite(sample) || count_ == std::numeric_limits<std::uint32_t>::max()) {
            return false;
        }
        const double magnitude = std::fabs(sample);
        if (magnitude > scale_) {
            const double ratio = scale_ / magnitude;
            sum_ *= ratio;
            sum_squares_ *= ratio * ratio;
            scale_ = magnitude;
        }
        if (scale_ > 0.0) {
            const double normalized = sample / scale_;
            sum_ += normalized;
            sum_squares_ += normalized * normalized;
        }
        ++count_;
        return true;
    }

    std::uint32_t count() const { return count_; }

    bool finish(VibrationFeatures& output) const {
        if (count_ == 0) {
            return false;
        }
        if (scale_ == 0.0) {
            output = {0.0, 0.0, 0.0, 0.0};
            return true;
        }
        const double normalized_rms = std::sqrt(sum_squares_ / count_);
        output = {scale_ * (sum_ / count_), scale_ * normalized_rms,
                  scale_, 1.0 / normalized_rms};
        return true;
    }

private:
    std::uint32_t count_ = 0;
    double scale_ = 0.0;
    double sum_ = 0.0;
    double sum_squares_ = 0.0;
};

#endif
