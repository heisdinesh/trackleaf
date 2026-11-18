#pragma once
#include "Arduino.h"
struct HostWire { void begin(int, int, long) {} void beginTransmission(int) {} int endTransmission() { return 0; } };
extern HostWire Wire;
