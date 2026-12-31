// Turns an Arduino Uno R3 into a programming cable for two hunting radios, the Hunter F5 and the Biltema 49-260.
// 9600 baud, both to the computer and to the radio. The wiring is in docs/, and you only need the wires for your own radio.
//
// The Uno restarts when a program opens the port, and the first letter it then gets shows which radio the program is for:
// S (SXOGZAO) is the F5, B (BONLINE) is the 49-260. The pins of the other radio are never used.
//
// The Uno only pulls the lines to ground, and never drives them to 5 V, because both radios use 3.3 V.
// F5: one line for both directions, held up by the radio.
// 49-260: the line to the radio is also its transmit button. A 470 ohm resistor to 3.3 V holds it up.
#include <Arduino.h>

#ifndef __AVR_ATmega328P__
#error "Made for the Uno R3 with an ATmega328P"
#endif

const uint8_t BILTEMA_IN = 1 << 0;       // A0 on PORTC, the tip of the 2.5 mm plug
const uint8_t BILTEMA_OUT = 1 << 1;      // A1, the ring of the 2.5 mm plug
const uint8_t F5 = 1 << 2;               // A2, the ring of the 3.5 mm plug
const uint16_t BIT_TIME = F_CPU / 9600;  // clock cycles per bit

static uint8_t toRadio = 0, fromRadio = 0;  // 0 until we know which radio it is

static void waitUntil(uint16_t t) { while ((int16_t)(TCNT1 - t) < 0) {} }

static void sendByte(uint8_t b) {
  uint16_t frame = (uint16_t)b << 1 | 0x200, t = TCNT1;  // start bit 0, eight bits, stop bit 1
  for (uint8_t i = 0; i < 10; i++, frame >>= 1) {
    if (frame & 1) DDRC &= ~toRadio; else DDRC |= toRadio;
    waitUntil(t += BIT_TIME);
  }
}

static uint8_t receiveByte() {  // called once the start bit has begun
  uint16_t t = TCNT1 + BIT_TIME / 2;
  uint8_t b = 0;
  for (uint8_t i = 0; i < 8; i++) {
    waitUntil(t += BIT_TIME);
    b = b >> 1 | (PINC & fromRadio ? 0x80 : 0);
  }
  waitUntil(t + BIT_TIME);  // middle of the stop bit
  return b;
}

void setup() {
  DDRC &= ~(BILTEMA_IN | BILTEMA_OUT | F5);
  PORTC = (PORTC & ~(BILTEMA_IN | F5)) | BILTEMA_OUT;  // a weak pull-up keeps that line quiet when the plug is out
  TCCR1A = 0;
  TCCR1B = 1;  // counts every clock cycle
  Serial.begin(9600);
}

void loop() {
  if (Serial.available()) {
    uint8_t b = Serial.read();
    if (!toRadio && b == 'S') toRadio = fromRadio = F5;
    if (!toRadio && b == 'B') toRadio = BILTEMA_IN, fromRadio = BILTEMA_OUT;
    if (toRadio) sendByte(b);
  } else if (fromRadio && !(PINC & fromRadio)) {
    Serial.write(receiveByte());
  }
}
