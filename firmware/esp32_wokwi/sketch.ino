#include "vibration_features.h"

// Synthetic block generator, with virtual sampling times rather than an ADC.
constexpr double kPi = 3.14159265358979323846;
constexpr unsigned kSampleRateHz = 1000;
constexpr unsigned kBlockSamples = 400;
constexpr double kToneHz = 25.0;
FeatureAccumulator accumulator;

void setup() {
    Serial.begin(115200);
}

void emitBlock(const char* scenario, double amplitude) {
    accumulator.reset();
    for (unsigned n = 0; n < kBlockSamples; ++n) {
        const double phase = 2.0 * kPi * kToneHz * n / kSampleRateHz;
        if (!accumulator.push(amplitude * std::sin(phase))) {
            Serial.println("invalid synthetic sample");
            return;
        }
    }
    VibrationFeatures values;
    if (accumulator.finish(values)) {
        Serial.printf("{\"source\":\"synthetic\",\"scenario\":\"%s\","
                      "\"sample_rate_hz\":%u,\"sample_count\":%u,"
                      "\"mean\":%.9g,\"rms\":%.9g,\"peak\":%.9g,"
                      "\"crest_factor\":%.9g}\n",
                      scenario, kSampleRateHz, kBlockSamples, values.mean,
                      values.rms, values.peak, values.crest_factor);
    }
}

void loop() {
    emitBlock("normal", 0.1);
    emitBlock("imbalance", 1.9);
    delay(1000);
}
