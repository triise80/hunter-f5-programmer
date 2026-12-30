// Turns an Arduino Uno R3 into a programming cable for the Hunter F5: 115200 baud to the computer, 9600 to the radio.
// The wiring is in docs/wiring.svg.
//
// The F5 uses one data line for both directions, the ring of its 3.5 mm socket (A2). The Uno only pulls it
// to ground and never drives it to 5 V, because the radio itself holds the line at 3.3 V.
#include <Arduino.h>

#ifndef __AVR_ATmega328P__
#error "Made for the Uno R3 and the 5 V Nano with an ATmega328P"
#endif

const uint8_t LINE = 1 << 2;             // A2 on PORTC
const uint16_t BIT_TIME = F_CPU / 9600;  // clock cycles per bit

static void waitUntil(uint16_t t) { while ((int16_t)(TCNT1 - t) < 0) {} }

static void sendByte(uint8_t b) {
  uint16_t frame = (uint16_t)b << 1 | 0x200, t = TCNT1;  // start bit 0, eight bits, stop bit 1
  for (uint8_t i = 0; i < 10; i++, frame >>= 1) {
    if (frame & 1) DDRC &= ~LINE; else DDRC |= LINE;
    waitUntil(t += BIT_TIME);
  }
}

static uint8_t receiveByte() {  // called once the start bit has begun
  uint16_t t = TCNT1 + BIT_TIME / 2;
  uint8_t b = 0;
  for (uint8_t i = 0; i < 8; i++) {
    waitUntil(t += BIT_TIME);
    b = b >> 1 | (PINC & LINE ? 0x80 : 0);
  }
  waitUntil(t + BIT_TIME);  // middle of the stop bit
  return b;
}

void setup() {
  PORTC &= ~LINE;
  DDRC &= ~LINE;
  TCCR1A = 0;
  TCCR1B = 1;  // counts every clock cycle
  Serial.begin(115200);
}

void loop() {
  if (Serial.available()) sendByte(Serial.read());
  else if (!(PINC & LINE)) Serial.write(receiveByte());
}
