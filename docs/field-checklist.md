# Field Checklist

Use this checklist before hiding a beacon for an amateur radio fox hunt.

## Bench Test

- Build the firmware for the exact ESP32 board environment.
- Set the callsign, fox ID, transmit time, idle time, and startup delay.
- For a multi-fox event, confirm `fox_sync on` and verify the auto startup
  delay shown by `show` matches the fox slot (MOE=0 s, MOI=60 s, etc.).
- For a finish beacon, set `mode beacon` and confirm the beacon ID interval.
- Run `show` in Serial Monitor and confirm the saved configuration.
- Connect to the `BricoHams-Fox-XXXX` WiFi AP from a phone and verify the web UI
  loads at `http://10.0.0.8/`. Confirm settings are editable and save.
- Verify the AP auto-off timeout is configured (default 10 min). Disconnect from
  the AP and wait for the timeout — confirm the AP disappears. Turn it back on
  via the on-screen menu or `set wifi_ap on`.
- If the board has a display, confirm the startup screen shows "CALLSIGN Fox"
  and the firmware version for 3 seconds, then transitions to the status screen.
- Verify the status screen shows callsign, fox ID, mode, state, timing, and
  AP IP (if WiFi AP is on).
- Double-click the button to open the settings menu. Verify you can navigate
  (single click) and toggle items (double click). Toggle WiFi AP off and back
  on to confirm the AP restarts. Long-hold or wait 30s to exit the menu.
- Run `ptt_test` with no radio connected and confirm the PTT output releases.
- Run `test` into a dummy load or very low-power setup.
- Listen on a second receiver and confirm the CW ID is readable.
- Reduce audio level if the received tone sounds distorted or too wide.
- Confirm the radio returns to receive after each transmission.

## Radio Setup

- Program the radio frequency, tone/squelch settings, bandwidth, and power.
- Lock the radio keypad if the model supports it.
- Use the lowest power level that fits the event area.
- Use a known-good antenna or dummy load for testing.
- Confirm the event frequency and ID requirements are allowed by local rules.

## Power Setup

- Fully charge the radio battery and ESP32 battery or power bank.
- Confirm regulators do not overheat during a full transmit cycle.
- If battery monitoring is enabled, confirm the ADC reading with a multimeter.
- Carry a simple way to power off the beacon quickly.

## Field Deployment

- Use a startup delay long enough to hide the beacon safely.
- Keep audio/PTT cables strain-relieved inside the enclosure.
- Keep the ESP32 and audio wiring away from the radio antenna feed.
- Weatherproof the enclosure if rain or wet grass is possible.
- Label the beacon with owner contact details.
- Record the hidden location so the beacon can be recovered.

## Bearing Reports For A Search Exercise

- Give the hunters and base station an event channel and reporting format before deployment.
- From each observation point, record the team ID, fix time in UTC, observer latitude and longitude, and bearing in degrees true. Mark which fox was heard and repeat the observation if the signal is intermittent or the bearing is uncertain.
- At base, plot rays from at least three separated observation points. Check that their intersections cluster before directing a search team. Repeat a bearing from a new point if the lines are nearly parallel or disagree.
- Log these observations separately from NFC checkpoint events. The competition network's elapsed time is relative to the master boot. Use the observer's GNSS or other verified UTC time for the bearing record.

This procedure adapts the reporting and triangulation workflow in the [SARCNET ARDF Telemetry Unit](https://www.sarcnet.org/ardf-telemetry-unit.html).

### Decode Bearing Reports At Base

1. In FLDIGI, select BPSK31 and save the decoded RX text as UTF-8. Keep reports for each fox in a separate file because the SARCNET frame has no fox ID.
2. From the repository root, convert the log with Python 3:

   ```sh
   python3 tools/ardf_telemetry.py rx.txt > bearings.geojson
   ```

3. Open `bearings.geojson` in QGIS. It contains the observer positions and true bearing rays. A target estimate is included when the rays from at least three distinct positions support a forward intersection.

The converter checks CRC-16 and preserves UTC fix time, altitude and elevation. It estimates the horizontal position over local distances. The drawn rays are 2 km long by default. Set `--ray-meters` to change their display length.

## Recovery

- Power off the beacon before disconnecting radio cables.
- Check the radio and ESP32 batteries after the hunt.
- Inspect cables and connectors for damage.
- Save any timing or audio-level lessons back into `include/beacon_config.h`.
