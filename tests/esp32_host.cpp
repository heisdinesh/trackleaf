// Host build of the ESP32 shelf-life code, driven by test_esp32_export.py over stdin/stdout.
//   P <13 features>                  -> "<gas_days> <nogas_days>"
//   T <crop_id> <n> then n lines "temp hum gas"
//                                    -> "<13 features> <physics_days> <ml_days>"
#include <cstdio>
#include "../../esp32/shelflife-usb/shelf_core.h"

int main() {
  char cmd;
  while (scanf(" %c", &cmd) == 1) {
    if (cmd == 'P') {
      double x[13];
      for (double &v : x) scanf("%lf", &v);
      printf("%.10g %.10g\n", shelf::predict_days(SHELF_GAS, x), shelf::predict_days(SHELF_NOGAS, x));
    } else if (cmd == 'T') {
      int crop, n;
      scanf("%d %d", &crop, &n);
      shelf::Tracker tr;
      tr.reset(crop);
      for (int i = 0; i < n; i++) {
        double t, h, g;
        scanf("%lf %lf %lf", &t, &h, &g);
        tr.push_hour(t, h, g);
      }
      shelf::Result r = tr.estimate();
      for (double v : r.feats) printf("%.10g ", v);
      printf("%.10g %.10g\n", r.physics_days, r.ml_days);
    }
    fflush(stdout);
  }
}
