#include <Adafruit_NeoPixel.h>

const int LED_PIN   = D6;   // pin name, not a bare number
const int LED_COUNT = 8;

Adafruit_NeoPixel strip(LED_COUNT, LED_PIN, NEO_GRB + NEO_KHZ800);

void setup() {
  strip.begin();
  strip.setBrightness(10);
  strip.clear();
  strip.show();
}

void loop() {
  strip.setPixelColor(0, strip.Color(100, 100, 100));  // soft white
  strip.setPixelColor(2, strip.Color(100, 100, 0)); 
  strip.setPixelColor(4, strip.Color(100, 0, 0));
  strip.setPixelColor(4, strip.Color(100, 0, 0));
  strip.show();                                        // actually send it
  delay(50);
}