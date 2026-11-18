// Minimal Arduino API so the real sketch compiles on a computer for OLED previews.
#pragma once
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <string>
#include <algorithm>
using std::min; using std::max;
#define HIGH 1
#define LOW 0
#define INPUT_PULLUP 2
#define ADC_11db 3
extern unsigned long host_millis;
extern int host_button;
inline unsigned long millis() { return host_millis; }
inline void delay(unsigned long) {}
inline int analogRead(int) { return 0; }
inline void analogReadResolution(int) {}
inline void analogSetPinAttenuation(int, int) {}
inline void pinMode(int, int) {}
inline int digitalRead(int) { return host_button; }
template <class T> T constrain(T x, T a, T b) { return x < a ? a : x > b ? b : x; }
inline long map(long x, long a, long b, long c, long d) { return (x - a) * (d - c) / (b - a) + c; }
class String {
 public:
  std::string s;
  String(const char *c = "") : s(c) {}
  String(const std::string &x) : s(x) {}
  String(double v, int dec) { char b[32]; snprintf(b, sizeof b, "%.*f", dec, v); s = b; }
  const char *c_str() const { return s.c_str(); }
  unsigned length() const { return s.size(); }
  bool startsWith(const char *p) const { return s.rfind(p, 0) == 0; }
  int indexOf(char c, unsigned from = 0) const { auto i = s.find(c, from); return i == std::string::npos ? -1 : (int)i; }
  String substring(unsigned a) const { return a >= s.size() ? String("") : String(s.substr(a)); }
  String substring(unsigned a, unsigned b) const { return String(s.substr(a, b - a)); }
  void trim() { while (!s.empty() && isspace((unsigned char)s.back())) s.pop_back(); while (!s.empty() && isspace((unsigned char)s[0])) s.erase(0, 1); }
  long toInt() const { return atol(s.c_str()); }
  bool equalsIgnoreCase(const String &o) const { if (s.size() != o.s.size()) return false; for (size_t i = 0; i < s.size(); i++) if (tolower(s[i]) != tolower(o.s[i])) return false; return true; }
  bool operator==(const char *o) const { return s == o; }
  String &operator+=(char c) { s += c; return *this; }
};
struct HostSerial {
  void begin(long) {}
  int available() { return 0; }
  int read() { return -1; }
  void println(const char *t) { fprintf(stderr, "%s\n", t); }
  void printf(const char *f, ...) { va_list a; va_start(a, f); vfprintf(stderr, f, a); va_end(a); }
};
extern HostSerial Serial;
