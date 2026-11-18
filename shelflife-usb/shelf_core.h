// On-device shelf life: hourly tracking since harvest, physics (kinetics.py) and the LightGBM models.
// Plain C++ (no Arduino calls) so it can be tested on a computer against the Python code:
//   shelflife/tests/test_esp32_export.py
//
// Mirrors shelflife/synthetic.py::_features and shelflife/kinetics.py. Without internet the conditions
// ahead are assumed to repeat the mean of the last 24 hours (same as `shelflife estimate` with no forecast).
#pragma once
#include <math.h>
#include <string.h>
#include <stdint.h>
#include "shelf_model.h"

namespace shelf {

const int FORECAST_H = 16 * 24;
const double MAX_DAYS = 365;
const int ML_MIN_HOURS = 24;           // ML needs a day of history (and the gas baseline)
const uint32_t STATE_MAGIC = 0x53484C46; // "SHLF"
const uint8_t STATE_VERSION = 1;

inline double rate_per_hour(const ShelfCrop &c, double T, double H, double gas_rise = 0.0) {
  if (!(gas_rise > 0)) gas_rise = 0;   // also catches NaN
  double base = 1.0 / ((double)c.shelf_ref_days * 24.0);
  double f_t = pow((double)c.q10, (T - c.t_ref) / 10.0);
  double f_chill = 1 + c.chill_rate * fmax((double)c.chill_t - T, 0.0);
  double f_rh = 1 + c.dry_rate * fmax((double)c.rh_low - H, 0.0) / 10.0
                  + c.wet_rate * fmax(H - (double)c.rh_high, 0.0) / 10.0;
  double f_gas = 1 + c.gas_rate * gas_rise;
  return base * f_t * f_chill * f_rh * f_gas;
}

// kinetics._project with constant conditions ahead (FORECAST_H hours, then the same rate)
inline double project_days(const ShelfCrop &c, double used, double T, double H, double rise) {
  double left = 1 - used;
  if (left <= 0) return 0.0;
  double r = rate_per_hour(c, T, H, rise), cum = 0;
  for (int i = 0; i < FORECAST_H; i++) {
    cum += r;
    if (cum >= left) return (i + 1) / 24.0;
  }
  return fmin(MAX_DAYS, (FORECAST_H + (left - cum) / r) / 24.0);
}

// LightGBM raw score (sum of leaves). Thresholds are float32: float(x) <= float(thr) keeps the
// comparison monotone, so it only differs from LightGBM when x rounds onto the threshold.
inline double predict_raw(const ShelfTrees &m, const double *x) {
  double s = 0;
  for (int t = 0; t < m.n_trees; t++) {
    int n = m.root[t];
    while (n >= 0) {
      uint8_t f = m.feat[n];
      bool go_left;
      if (m.cat[n]) {
        int v = (int)x[f];
        go_left = v >= 0 && v < 8 && ((m.cat[n] >> v) & 1);
      } else {
        go_left = (float)x[f] <= m.thr[n];
      }
      n = go_left ? m.left[n] : m.right[n];
    }
    s += m.leaf[~n];
  }
  return s;
}

inline double predict_days(const ShelfTrees &m, const double *x) {
  double d = expm1(predict_raw(m, x));
  return d > 0 ? d : 0;
}

inline double median(const float *v, int n) {   // n <= 6
  float s[6];
  memcpy(s, v, n * sizeof(float));
  for (int i = 1; i < n; i++)
    for (int j = i; j > 0 && s[j - 1] > s[j]; j--) { float t = s[j]; s[j] = s[j - 1]; s[j - 1] = t; }
  return n % 2 ? s[n / 2] : 0.5 * ((double)s[n / 2 - 1] + s[n / 2]);
}

inline double quantile(const float *v, int n, double q) {   // numpy 'linear', n <= 24
  float s[24];
  memcpy(s, v, n * sizeof(float));
  for (int i = 1; i < n; i++)
    for (int j = i; j > 0 && s[j - 1] > s[j]; j--) { float t = s[j]; s[j] = s[j - 1]; s[j - 1] = t; }
  double pos = q * (n - 1);
  int lo = (int)floor(pos), hi = lo + 1 < n ? lo + 1 : lo;
  return s[lo] + (pos - lo) * ((double)s[hi] - s[lo]);
}

// Everything needed to resume after a power cut; saved to flash once an hour (~800 bytes).
struct State {
  uint32_t magic;
  uint8_t version, crop;
  uint16_t _pad;
  uint32_t hours;                 // hours since harvest with readings
  double sum_temp, max_temp, sum_hum, used, used_g;
  uint32_t chill_hours;
  float base;                     // gas baseline (10th pct of first 24 h), 0 = not yet / unusable
  float first_temp[24], first_hum[24], first_gas[24], first_sm[24];
  float gas6[6];                  // last 6 hourly gas values (for the 6 h rolling median)
  float sm25[25];                 // smoothed gas, ring by hour % 25 (24 h slope)
  float last_temp[24], last_hum[24];  // ring by hour % 24 (conditions assumed ahead)
};

struct Result {
  bool ready;                     // at least one hour logged
  bool ml;                        // ML estimate (else physics only)
  bool with_gas;
  double days;                    // remaining days shown to the user
  double physics_days, ml_days;
  double quality_left;            // physics, 0..1
  double gas_rise;                // NaN if unknown
  uint32_t hours;
  double feats[13];
};

class Tracker {
 public:
  State s;

  void reset(int crop) {
    memset(&s, 0, sizeof s);
    s.magic = STATE_MAGIC;
    s.version = STATE_VERSION;
    s.crop = (uint8_t)crop;
    s.max_temp = -1e9;
  }

  bool valid() const {
    return s.magic == STATE_MAGIC && s.version == STATE_VERSION && s.crop < SHELF_N_CROPS;
  }

  const ShelfCrop &crop() const { return SHELF_CROPS[s.crop]; }

  // One hour of storage conditions (hourly means of the readings).
  void push_hour(double temp, double hum, double gas) {
    const ShelfCrop &c = crop();
    uint32_t i = s.hours;
    for (int k = 0; k < 5; k++) s.gas6[k] = s.gas6[k + 1];
    s.gas6[5] = (float)gas;
    int nwin = i + 1 < 6 ? (int)i + 1 : 6;
    float sm = (float)median(s.gas6 + 6 - nwin, nwin);

    s.used += rate_per_hour(c, temp, hum);
    s.sum_temp += temp;
    s.sum_hum += hum;
    if (temp > s.max_temp) s.max_temp = temp;
    if (temp < c.chill_t) s.chill_hours++;
    if (i < 24) {
      s.first_temp[i] = temp; s.first_hum[i] = hum; s.first_gas[i] = gas; s.first_sm[i] = sm;
    }
    s.sm25[i % 25] = sm;
    s.last_temp[i % 24] = temp;
    s.last_hum[i % 24] = hum;
    s.hours = i + 1;

    if (s.hours == 24) {
      s.base = (float)quantile(s.first_gas, 24, 0.1);
      s.used_g = 0;
      if (s.base > 0)
        for (int k = 0; k < 24; k++)
          s.used_g += rate_per_hour(c, s.first_temp[k], s.first_hum[k], s.first_sm[k] / (double)s.base - 1);
    } else if (s.hours > 24 && s.base > 0) {
      s.used_g += rate_per_hour(c, temp, hum, sm / (double)s.base - 1);
    }
  }

  Result estimate(bool allow_ml = true) const {
    Result r;
    memset(&r, 0, sizeof r);
    r.gas_rise = NAN;
    r.hours = s.hours;
    if (s.hours == 0) return r;
    r.ready = true;
    const ShelfCrop &c = crop();
    uint32_t t = s.hours, n24 = t < 24 ? t : 24;
    double fT = 0, fH = 0;
    for (uint32_t k = 0; k < n24; k++) { fT += s.last_temp[(t - 1 - k) % 24]; fH += s.last_hum[(t - 1 - k) % 24]; }
    fT /= n24; fH /= n24;

    r.physics_days = project_days(c, s.used, fT, fH, 0.0);
    r.quality_left = fmax(1 - s.used, 0.0);
    r.days = r.physics_days;
    if (!allow_ml || t < (uint32_t)ML_MIN_HOURS) return r;

    double *x = r.feats;
    x[0] = s.crop; x[1] = t; x[2] = s.sum_temp / t; x[3] = s.max_temp; x[4] = s.sum_hum / t;
    x[5] = s.chill_hours; x[6] = s.used; x[7] = fT; x[8] = fH; x[9] = r.physics_days;
    r.with_gas = s.base > 0;
    if (r.with_gas) {
      double rise_now = s.sm25[(t - 1) % 25] / (double)s.base - 1;
      uint32_t j = t >= 25 ? t - 25 : 0;
      double rise_then = s.sm25[j % 25] / (double)s.base - 1;
      x[10] = rise_now; x[11] = rise_now - rise_then;
      x[12] = project_days(c, s.used_g, fT, fH, rise_now);
      r.gas_rise = rise_now;
      r.ml_days = predict_days(SHELF_GAS, x);
    } else {
      r.ml_days = predict_days(SHELF_NOGAS, x);
    }
    r.ml = true;
    r.days = r.ml_days;
    return r;
  }
};

}  // namespace shelf
