// Slice_SOLR: a sketch for the bench, for steps 4 to 17 of docs/testing.md.
//
// Serial, 115200 baud, one line per second:
//   D2=1 D6=0 D7=1 A0=568 A1=324
// D2 is the e-stop input, 0 = stop. D6 is 0 while the charger charges, D7 when the charge is
// complete. A0 (panel) and A1 (battery) are one raw reading each in ADC counts, 1023 at the
// Nano's +5V.
#include <Arduino.h>
#include <avr/wdt.h>
#include <bread_slice_core.h>
#include <bsc_status_led.h>

static const uint8_t ESTOP_PIN = 2;
static const uint8_t INT_PIN = 3;
static const uint8_t SYNC_PIN = 4;
static const uint8_t STAT1_PIN = 6;
static const uint8_t STAT2_PIN = 7;
static const unsigned long PRINT_MS = 1000;

// No internal pull-up, as on every Slice. The Nano switches nothing on this board: the
// stop line stops the charger without it, so here a stop only shows.
static bsc::EStop estop(ESTOP_PIN, bsc::EStop::NoPullUp);
static bsc::StatusLed statusLed;

void setup()
{
    // The flag of a watchdog reset keeps the watchdog on, at 16 ms, whatever
    // wdt_disable() does. Without a bootloader nothing else clears it.
    MCUSR = 0;
    wdt_disable();
    // Both go straight to the slot bus, which other Slices share.
    pinMode(INT_PIN, INPUT);
    pinMode(SYNC_PIN, INPUT);
    pinMode(STAT1_PIN, INPUT);
    pinMode(STAT2_PIN, INPUT);
    estop.begin();
    statusLed.begin();
    statusLed.set(bsc::StatusLed::Boot);
    Serial.begin(115200);
    bsc::bootWait(estop, 1000, nullptr);
    wdt_enable(WDTO_1S);
}

void loop()
{
    wdt_reset();
    const unsigned long now = millis();
    estop.poll(now);
    statusLed.set(bsc::StatusLed::stateFor(estop.asserted(), false));

    static unsigned long lastPrint = 0;
    if (now - lastPrint < PRINT_MS)
        return;
    lastPrint = now;
    // At most 34 characters: the transmit buffer, empty after a second, takes them at once.
    Serial.print(F("D2="));
    Serial.print(digitalRead(ESTOP_PIN));
    Serial.print(F(" D6="));
    Serial.print(digitalRead(STAT1_PIN));
    Serial.print(F(" D7="));
    Serial.print(digitalRead(STAT2_PIN));
    Serial.print(F(" A0="));
    Serial.print(analogRead(A0));
    Serial.print(F(" A1="));
    Serial.println(analogRead(A1));
}
