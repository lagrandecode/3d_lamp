# 3D Studio Lamps

![Adjustable phone stand on a desk](print/phone_stand/amazon_full_desk.jpg)

## PS5 controller mount

A small PLA plate with two grip slots. It prints flat on a Bambu Lab P2S, 30 × 85 × 12.5 mm. The file is `print/ps5_controller_mount/PS5_Controller_Mount_flat.stl`.

![PS5 controller held in a desk mount](print/ps5_controller_mount/ps5_mount_desk.jpg)

## Under-desk headphone holder

A PLA hook that clamps under a desk and holds a pair of headphones. It prints on a Bambu Lab P2S in black PLA, 90 × 55 × 60 mm. The file is `print/headphone_holder/headphone_holder_underdesk.stl`.

## MagSafe charger stand concepts

Eight printed iPhone charger stands, each with its own parts list and build steps. The images are concept renders and none of the stands is modeled yet, so the sizes below are targets. They live in `assets/magsafe_charger/`.

Every stand is built from scratch around bare charging boards and runs on one USB-C cable. A USB-C PD trigger board asks the wall adapter for 12V. The 12V feeds the phone charger board directly, and a step-down board turns it into 5V for the lights and the smaller chargers. Use 12V rather than 9V: a USB-C adapter gives at most 3A, so 9V tops out at 27W while 12V gives 36W. Many phone chargers cannot give 12V, so these designs list an adapter that can. The landscape cradle needs only about 15W, so it runs on 9V from a phone charger you already own.

Prices are approximate AliExpress prices from December 2026; check the listing before buying. Every link is collected under [Parts links](#parts-links) at the end of this section.

### 1. Desk stand

![Desk stand](assets/magsafe_charger/magsafe_stand_desk.jpg)

A plain upright stand with the charger set flush in the face and no lights. It is the simplest build and a good first test of the charging board.

**Requirements**

| Part | Qty | Approx. price |
| --- | --- | --- |
| [15W magnetic charger board with coil][mag15], 12V input | 1 | $2–3 |
| [CH224K USB-C PD trigger board][pd] (3-pack), left on 12V | 1 | $3.45 per pack |
| [Baseus 45W USB-C adapter][adapter] | 1 | $15–22 |
| [Magnet ring sticker][ring], only for a phone or case without MagSafe | 1–2 | $1.50 |
| [Silicone wire, 22 AWG][wire] | 1 m | $2 |
| [Rubber feet][feet] | 4 | $1 |
| Black PLA (A4 in the AMS) | about 80 g | |

Target size: 80 × 90 × 130 mm, with the face tilted back 15°.

**Build steps**

1. Print the stand face down on the plate so the front comes out smooth. The coil pocket is 1.5 mm behind the face.
2. Plug the PD trigger board into the adapter and measure its output with a multimeter. It must read 12V before anything else is connected.
3. Solder the PD trigger output (+ and −) to the charger board's input pads with 22 AWG wire.
4. Press the coil into the pocket with its flat side facing the front, and hold it with a drop of hot glue or Kapton tape.
5. Push the PD trigger board into the slot at the back so its USB-C port sits flush with the outside.
6. Put the phone on and check that it shows the charging icon and snaps into place. If it doesn't, the coil is too far from the face; reprint with a thinner front wall.
7. Stick the rubber feet under the base.

### 2. Landscape cradle

![Landscape cradle](assets/magsafe_charger/magsafe_cradle_landscape.jpg)

A low curved cradle that holds the phone sideways for a bedside clock, with a warm glow along the bottom edge.

**Requirements**

Five small parts, about $14 in total:

1. [Diymore 15W charger board with coil][diymore], about $2–4. Pick the Type-C 15W version: a green board with a USB-C port and two solder pads marked + and −, rated 5V/9V/12V input. Do not buy boards with five pads (CC, D+, D−, −, +); they expect USB data lines. This board is not magnetic: the cradle holds the phone in place, and an iPhone charges at 7.5W on it.
2. [LED strip][ws], about $3. Choose 1m, 60 LEDs/m, white PCB, IP30.
3. [ESP32-C3 SuperMini][esp], about $3. Controls the lights from your phone.
4. [Mini560 5V power board][buck], about $2. Choose the 5V output option.
5. [CH224K USB-C power board][pd], about $3.45 for a pack of 3. The one cable plugs in here. If the listing offers a voltage choice, pick 9V.

Already owned: a USB-C phone charger of 20W or more, and black PLA (A4 in the AMS), about 120 g.

Tools: the soldering station, solder with flux, a multimeter (about $8 if you don't have one; it is the one tool that stops you frying a board), wire strippers, heat-shrink tube or Kapton tape, and a hot glue gun. About 1 m each of red and black wire, plus one short wire for the LED signal.

Target size: 190 × 80 × 75 mm, with the phone leaning back 20°.

**Why 9V:** many phone chargers, including Apple's 20W and 30W, cannot give 12V. Every USB-C fast charger can give 9V, and the charger board runs at full power on 9V. The whole stand draws about 15W, so a 20W charger is enough.

**Wiring: nine wires**

![Landscape cradle wiring on the real boards](assets/magsafe_charger/cradle_wiring.png)

```
 Wall charger (USB-C, 20W+)
          │ one USB-C cable
 ┌────────▼────────┐
 │ CH224K USB-C    │  set to 9V
 │ power board     │
 └───┬─────────┬───┘
    +│         │−
     ├─────────┼──────► Charger board  +  pad      (wire 1)
     │         ├──────► Charger board  −  pad      (wire 2)
     └─────────┼──────► Mini560  IN+               (wire 3)
               └──────► Mini560  IN− / GND         (wire 4)

 Mini560 OUT+ ──┬─────► ESP32-C3  "5V"             (wire 5)
                └─────► LED strip "+5V"            (wire 7)
 Mini560 OUT− ──┬─────► ESP32-C3  "G"              (wire 6)
                └─────► LED strip "GND"            (wire 8)
 ESP32-C3 "10" ───────► LED strip "Din"            (wire 9)
```

| Wire | From | To | Wire to use |
| --- | --- | --- | --- |
| 1 | USB-C power board + | Charger board + pad | Red, thick (22 AWG) |
| 2 | USB-C power board − | Charger board − pad | Black, thick |
| 3 | USB-C power board + | Mini560 IN+ | Red, thick |
| 4 | USB-C power board − | Mini560 IN− (GND) | Black, thick |
| 5 | Mini560 OUT+ | ESP32-C3 pin "5V" | Red, thin (26 AWG) |
| 6 | Mini560 OUT− | ESP32-C3 pin "G" | Black, thin |
| 7 | Mini560 OUT+ | LED strip "+5V" | Red, thick |
| 8 | Mini560 OUT− | LED strip "GND" | Black, thick |
| 9 | ESP32-C3 pin "10" | LED strip "Din" | Any colour, thin, under 10 cm |

Wires 1 and 3 share the USB-C power board's + pad: twist them together and solder them as one. Do the same with wires 2 and 4 on the − pad, wires 5 and 7 on Mini560 OUT+, and wires 6 and 8 on Mini560 OUT−. Leave the Mini560 EN pad and the charger board's indicator-LED pads unconnected.

**Build steps: test after each stage so a mistake can't damage the next board**

1. **Set up the ESP32 on its own.** Plug it into your computer and open [install.wled.me](https://install.wled.me) in Chrome. Install WLED, connect your phone to the `WLED-AP` Wi-Fi network (password `wled1234`), and add your home Wi-Fi. In LED Preferences set: LED type WS281x, colour order GRB, data pin 10, length 15, and maximum current 800 mA. Unplug it from the computer.
2. **Set the USB-C power board to 9V.** The TENSTAR board has three small switches marked 1, 2, 3 with "ON" printed at one end. Push all three to the ON side.
3. **Test the USB-C power board.** Plug it into your charger and measure the big VCC and GND holes with the multimeter. It must read 8.8 to 9.2V. Unplug it.
4. **Add the Mini560.** The input side has 2 capacitors; the output side has the small LED and 4 capacitors, and the arrow on the back points from input to output. Solder wires 3 and 4 to the input side, plug in, and measure OUT+ to OUT−. It must read 4.9 to 5.2V. If it reads about 9V you have the 9V version; stop there. Unplug.
5. **Add the lights.** Cut the strip after the 15th LED, on the copper line between pads. The strip's arrows must point away from the end you solder to. Solder wires 5 to 9. Plug in: the LEDs light up within a few seconds, and the WLED app on your phone changes their colour. Unplug.
6. **Add the charger board.** Solder wires 1 and 2. Plug in, lay the phone straight on the coil without a case, and check for the charging sign. Unplug.
7. **Insulate.** Cover every bare solder joint with heat-shrink or Kapton tape, and wrap each board so no two boards can touch.
8. **Print and fit.** Print the body and the snap-on bottom plate in black PLA. Stick the coil into its pocket behind the back rest with the flat side facing the phone, centred where the Apple logo sits. Hot-glue the boards into the base, keeping the USB-C port flush with the back and leaving the charger board next to the vent. Stick the LED strip in the channel along the bottom edge.
9. **Final test.** Snap on the bottom plate, plug in, put the phone in the cradle, and check that it charges and the lights respond to the app.

**Mistakes that kill parts**

- Never plug a USB cable into the ESP32 while the stand is powered. Its USB port and its 5V pin connect to each other, so two power sources would fight. To update WLED later, do it over Wi-Fi from the app.
- Never plug anything into the charger board's own USB-C port. It gets power only from its pads.
- Check + and − with the multimeter before every new connection. A reversed wire kills the Mini560 or the ESP32 instantly.
- Keep metal away from the coil. Only plastic and the phone case can sit between the coil and the phone, about 2–6 mm in total.
- The coil wires are about 50 mm long and can be lengthened to 250 mm at most. Any longer and charging becomes unreliable.

**Upgrade idea: fire screen**

![Landscape cradle with a fire screen](assets/magsafe_charger/magsafe_cradle_fire_stages.jpg)

A small screen in the front of the stand shows a flame that grows as the phone charges: a tiny ember when the phone is placed, a growing flame while it charges, a tall flame when it is almost full, and a big fire with "FULL" at the end. The stand works this out on its own by measuring how much power the phone draws, with an INA219 current sensor between the USB-C board and the charger board; nothing is set up on the phone. It cannot show the phone's exact battery percentage, because the iPhone does not send that to a charger. Not designed yet.

### 3. Vertical LED tower

![Vertical LED tower](assets/magsafe_charger/magsafe_tower_vertical_led.jpg)

A curved spine that holds the phone upright, with a glowing line up the spine and a ring of light around the round base.

**Requirements**

| Part | Qty | Approx. price |
| --- | --- | --- |
| [15W magnetic charger board with coil][mag15], 12V input | 1 | $2–3 |
| [CH224K USB-C PD trigger board][pd] (3-pack), left on 12V | 1 | $3.45 per pack |
| [Mini560 step-down board, 5V output][buck] | 1 | $1.94 |
| [ESP32-C3 SuperMini][esp] | 1 | $2.50–3 |
| [WS2812B strip, 1 m, 60 LEDs/m, white PCB, IP30][ws] (uses about 50 cm, 30 LEDs) | 1 | $3 |
| [TTP223 touch pad][ttp] | 1 | $0.50 |
| [Baseus 45W USB-C adapter][adapter] | 1 | $15–22 |
| [Magnet ring sticker][ring], only if needed | 1 | $1.50 |
| [Silicone wire, 22 and 26 AWG][wire] | 1 m each | $2–3 |
| [M3 heat-set inserts and screws][inserts] | 4 | $2–3 |
| [Rubber feet][feet] | 4 | $1 |
| Steel washers or coins to weigh down the base | about 200 g | |
| Black PLA for the spine and base, white PETG for the light inlays | about 180 g + 20 g | |

Target size: base 120 mm across, total height 210 mm.

**Build steps**

1. Print the spine in two halves split down the middle so the LED and coil wires can run inside it. Print the base, the base lid, and the white PETG inlays for the spine line and the base ring.
2. Load WLED onto the ESP32-C3 from [install.wled.me](https://install.wled.me). Set GPIO 10 as the LED output, 30 LEDs, a 1000 mA limit, and a button on GPIO 3.
3. Check that the PD trigger board reads 12V.
4. Wire 12V from the PD trigger to the charger board and to the Mini560. Wire 5V from the Mini560 to the ESP32, the strip and the TTP223, with all grounds joined.
5. Wire ESP32 GPIO 10 to the strip's DIN pad and TTP223 OUT to GPIO 3.
6. Cut the strip into a ring piece for the base and a piece for the spine. Chain them with short 26 AWG wires (5V to 5V, GND to GND, DO to DIN).
7. Run the coil wires and the spine strip up through the channel inside the spine, then glue the two halves together.
8. Fit the coil into the head of the spine, 1.5 mm behind the face.
9. Put the weight, the electronics and the touch pad in the base, press the inlays into their grooves, then screw on the lid and add the feet.
10. Test the charging, the tap to change modes, and the WLED app.

### 4. Crescent moon

![Crescent moon](assets/magsafe_charger/magsafe_crescent_moon.jpg)

A white crescent arch that holds the phone sideways inside the curve, with a warm light along the inner edge.

**Requirements**

| Part | Qty | Approx. price |
| --- | --- | --- |
| [15W magnetic charger board with coil][mag15], 12V input | 1 | $2–3 |
| [CH224K USB-C PD trigger board][pd] (3-pack), left on 12V | 1 | $3.45 per pack |
| [Mini560 step-down board, 5V output][buck] | 1 | $1.94 |
| [ESP32-C3 SuperMini][esp] | 1 | $2.50–3 |
| [WS2812B strip, 1 m, 60 LEDs/m, white PCB, IP30][ws] (uses about 35 cm, 21 LEDs) | 1 | $3 |
| [TTP223 touch pad][ttp] | 1 | $0.50 |
| [Baseus 45W USB-C adapter][adapter] | 1 | $15–22 |
| [Magnet ring sticker][ring], only if needed | 1 | $1.50 |
| [Silicone wire, 22 and 26 AWG][wire] | 1 m each | $2–3 |
| [M3 heat-set inserts and screws][inserts] | 4 | $2–3 |
| [Rubber feet][feet] | 4 | $1 |
| [White matte PLA][white_pla] for the moon, white PETG for the inner light cover | about 200 g + 20 g | |

Target size: 220 × 90 × 170 mm.

**Build steps**

1. Print the crescent in two halves (front and back) so the LED channel can be reached inside. Print the base plate and the curved white PETG diffuser for the inner edge.
2. Load WLED onto the ESP32-C3 from [install.wled.me](https://install.wled.me). Set GPIO 10 as the LED output, 21 LEDs, a 1000 mA limit, and a button on GPIO 3. Choose a warm white colour, around 2700K, as the default.
3. Check that the PD trigger board reads 12V.
4. Wire 12V from the PD trigger to the charger board and to the Mini560. Wire 5V from the Mini560 to the ESP32, the strip and the TTP223, with all grounds joined.
5. Wire ESP32 GPIO 10 to the strip's DIN pad and TTP223 OUT to GPIO 3.
6. Stick the strip along the inner curve channel. The strip bends sideways poorly, so cut it into 5–6 short pieces and chain them with 26 AWG wires around the curve.
7. Fit the coil 1.5 mm behind the back wall where the phone rests.
8. Glue the halves together, snap the diffuser into the inner edge, put the electronics and touch pad in the base, then screw on the base plate and add the feet.
9. Test the charging, the touch modes and the WLED app.

### 5. Honeycomb RGB tower

![Honeycomb RGB tower](assets/magsafe_charger/magsafe_honeycomb_rgb.jpg)

A black hexagon lattice tower lit from inside in shifting purple and blue, with the phone held upright on top. It suits a gaming desk.

**Requirements**

| Part | Qty | Approx. price |
| --- | --- | --- |
| [15W magnetic charger board with coil][mag15], 12V input | 1 | $2–3 |
| [CH224K USB-C PD trigger board][pd] (3-pack), left on 12V | 1 | $3.45 per pack |
| [Mini560 step-down board, 5V output][buck] | 1 | $1.94 |
| [ESP32-C3 SuperMini][esp] | 1 | $2.50–3 |
| [WS2812B strip, 1 m, 60 LEDs/m, white PCB, IP30][ws] (uses about 50 cm, 30 LEDs) | 1 | $3 |
| [TTP223 touch pad][ttp] | 1 | $0.50 |
| [Baseus 45W USB-C adapter][adapter] | 1 | $15–22 |
| [Magnet ring sticker][ring], only if needed | 1 | $1.50 |
| [Silicone wire, 22 and 26 AWG][wire] | 1 m each | $2–3 |
| [M3 heat-set inserts and screws][inserts] | 4 | $2–3 |
| [Rubber feet][feet] | 4 | $1 |
| Steel washers or coins to weigh down the base | about 150 g | |
| Black PLA for the lattice and base, white PETG for the inner glow tube | about 160 g + 40 g | |

Target size: 100 × 100 × 200 mm.

**Build steps**

1. Print the hexagon lattice shell, the base, and a white PETG tube that sits inside the lattice to spread the light evenly.
2. Load WLED onto the ESP32-C3 from [install.wled.me](https://install.wled.me). Set GPIO 10 as the LED output, 30 LEDs, a 1000 mA limit, and a button on GPIO 3. Save a purple-to-cyan colour wave as the default preset.
3. Check that the PD trigger board reads 12V.
4. Wire 12V from the PD trigger to the charger board and to the Mini560. Wire 5V from the Mini560 to the ESP32, the strip and the TTP223, with all grounds joined.
5. Wire ESP32 GPIO 10 to the strip's DIN pad and TTP223 OUT to GPIO 3.
6. Cut the strip into four pieces of about 12 cm and stick them up the four sides of the central post. Chain them top to bottom with 26 AWG wires.
7. Run the coil wires up through the post and fix the coil in the top cap, 1.5 mm below the surface the phone rests on.
8. Slide the glow tube over the post and the lattice shell over the tube. Put the weight, electronics and touch pad in the base, then screw it closed and add the feet.
9. Test the charging, the touch modes and the WLED app.

### 6. Organizer dock

![Organizer dock](assets/magsafe_charger/magsafe_organizer_dock.jpg)

A desk dock that charges the iPhone sideways, the AirPods and an Apple Watch, with a pen cup and a warm glow above the wood-look base. It has three chargers, so it uses two step-down boards and needs the full 45W adapter.

**Requirements**

| Part | Qty | Approx. price |
| --- | --- | --- |
| [15W magnetic charger board with coil][mag15], 12V input | 1 | $2–3 |
| [Apple Watch 3W magnetic charger board][watch], 5V | 1 | $1.64 |
| [5V Qi charger board with coil][qi5] for the AirPods | 1 | $1.79 |
| [CH224K USB-C PD trigger board][pd] (3-pack), left on 12V | 1 | $3.45 per pack |
| [Mini560 step-down board, 5V output][buck] | 2 | $1.94 each |
| [ESP32-C3 SuperMini][esp] | 1 | $2.50–3 |
| [WS2812B strip, 1 m, 60 LEDs/m, white PCB, IP30][ws] (uses about 45 cm, 27 LEDs) | 1 | $3 |
| [TTP223 touch pad][ttp] | 1 | $0.50 |
| [INA219 current sensor][ina], optional, so the light reacts to the phone | 1 | $0.87 |
| [Baseus 45W USB-C adapter][adapter] (required: about 33W is used) | 1 | $15–22 |
| [Magnet ring sticker][ring], only if needed | 1 | $1.50 |
| [Silicone wire, 22 and 26 AWG][wire] | 1 m each | $2–3 |
| [M3 heat-set inserts and screws][inserts] | 6 | $2–3 |
| [Rubber feet][feet] | 4 | $1 |
| [Sand or beige PLA][beige_pla] for the body, [wood-fill or brown PLA][wood_pla] for the base, white PETG for the light ring | about 250 g + 120 g + 25 g | |

Target size: 220 × 90 × 95 mm, which fits on the 256 mm P2S bed.

The AirPods case must support wireless charging; a wired-only case will not charge in the dock.

**Build steps**

1. Print the beige body, the brown base tray, and the white PETG ring that sits between them and makes the glowing line.
2. Load WLED onto the ESP32-C3 from [install.wled.me](https://install.wled.me). Set GPIO 10 as the LED output, 27 LEDs, a 1000 mA limit, and a button on GPIO 3.
3. Check that the PD trigger board reads 12V.
4. Wire 12V from the PD trigger to the phone charger board and to the inputs of both Mini560 boards.
5. Wire the first Mini560 to the Apple Watch board and the AirPods Qi board.
6. Wire the second Mini560 to the ESP32, the LED strip and the TTP223. Join every ground together.
7. Wire ESP32 GPIO 10 to the strip's DIN pad and TTP223 OUT to GPIO 3. If you fit the INA219, put it in the 12V line to the phone board and connect SDA to GPIO 6 and SCL to GPIO 7. Reacting to the phone needs a custom WLED build, which is a later step.
8. Fit the three coils: the phone coil 1.5 mm behind the cradle back, the AirPods coil 1.5 mm under the pocket floor, and the watch puck in the top mount.
9. Stick the strip inside the light ring with the arrows running one way around, put the touch pad under the pen cup, and screw the body onto the base.
10. Test each charger one at a time, then all three together, then the lights.

### 7. Retro TV

![Retro TV](assets/magsafe_charger/magsafe_retro_tv.jpg)

A small vintage TV where the phone, held sideways, becomes the screen. Orange light glows from the vents, and tapping the knob changes the light mode.

**Requirements**

| Part | Qty | Approx. price |
| --- | --- | --- |
| [15W magnetic charger board with coil][mag15], 12V input | 1 | $2–3 |
| [CH224K USB-C PD trigger board][pd] (3-pack), left on 12V | 1 | $3.45 per pack |
| [Mini560 step-down board, 5V output][buck] | 1 | $1.94 |
| [ESP32-C3 SuperMini][esp] | 1 | $2.50–3 |
| [WS2812B strip, 1 m, 60 LEDs/m, white PCB, IP30][ws] (uses about 20 cm, 12 LEDs) | 1 | $3 |
| [TTP223 touch pad][ttp], hidden behind a knob | 1 | $0.50 |
| [Baseus 45W USB-C adapter][adapter] | 1 | $15–22 |
| [Magnet ring sticker][ring], only if needed | 1 | $1.50 |
| [Silicone wire, 22 and 26 AWG][wire] | 1 m each | $2–3 |
| [M3 heat-set inserts and screws][inserts] | 4 | $2–3 |
| [Rubber feet][feet] | 4 | $1 |
| [Cream PLA][beige_pla] for the body, orange PETG (A1 in the AMS) for the knobs and legs, white PETG for the vent covers | about 220 g + 20 g + 10 g | |

Target size: 190 × 110 × 150 mm.

**Build steps**

1. Print the TV body, the back panel, the knobs, the legs and the white PETG vent covers.
2. Load WLED onto the ESP32-C3 from [install.wled.me](https://install.wled.me). Set GPIO 10 as the LED output, 12 LEDs, a 1000 mA limit, and a button on GPIO 3. Save an orange glow as the default preset.
3. Check that the PD trigger board reads 12V.
4. Wire 12V from the PD trigger to the charger board and to the Mini560. Wire 5V from the Mini560 to the ESP32, the strip and the TTP223, with all grounds joined.
5. Wire ESP32 GPIO 10 to the strip's DIN pad and TTP223 OUT to GPIO 3.
6. Cut the strip into two pieces, one behind each vent, and chain them with 26 AWG wires.
7. Fix the coil 1.5 mm behind the back of the screen recess, and fit the touch pad behind the top knob so tapping the knob changes mode.
8. Press in the vent covers, glue on the knobs and legs, then screw on the back panel and add the feet.
9. Test the charging, a tap on the knob, and the WLED app.

### 8. Infinity glow

![Infinity glow](assets/magsafe_charger/magsafe_infinity_glow.jpg)

A smoky see-through PETG figure-eight that glows from inside, with the phone held upright on top. It is the hardest of the eight: it needs translucent filament and supports under the loop.

**Requirements**

| Part | Qty | Approx. price |
| --- | --- | --- |
| [15W magnetic charger board with coil][mag15], 12V input | 1 | $2–3 |
| [CH224K USB-C PD trigger board][pd] (3-pack), left on 12V | 1 | $3.45 per pack |
| [Mini560 step-down board, 5V output][buck] | 1 | $1.94 |
| [ESP32-C3 SuperMini][esp] | 1 | $2.50–3 |
| [WS2812B strip, 1 m, 60 LEDs/m, white PCB, IP30][ws] (uses about 50 cm, 30 LEDs) | 1 | $3 |
| [TTP223 touch pad][ttp] | 1 | $0.50 |
| [Baseus 45W USB-C adapter][adapter] | 1 | $15–22 |
| [Magnet ring sticker][ring], only if needed | 1 | $1.50 |
| [Silicone wire, 22 and 26 AWG][wire] | 1 m each | $2–3 |
| [M3 heat-set inserts and screws][inserts] | 4 | $2–3 |
| [Rubber feet][feet] | 4 | $1 |
| Steel washers or coins to weigh down the base | about 200 g | |
| [Translucent smoke-grey PETG][smoke_petg] for the loop, black PLA for the base and phone cap | about 150 g + 100 g | |

Target size: base 110 mm across, total height 200 mm.

**Build steps**

1. Print the loop in two halves (front and back) in translucent PETG, with tree supports under the curves. Print the black base and the phone cap.
2. Load WLED onto the ESP32-C3 from [install.wled.me](https://install.wled.me). Set GPIO 10 as the LED output, 30 LEDs, a 1000 mA limit, and a button on GPIO 3.
3. Check that the PD trigger board reads 12V.
4. Wire 12V from the PD trigger to the charger board and to the Mini560. Wire 5V from the Mini560 to the ESP32, the strip and the TTP223, with all grounds joined.
5. Wire ESP32 GPIO 10 to the strip's DIN pad and TTP223 OUT to GPIO 3.
6. Cut the strip into short pieces of 3–4 LEDs so they can follow the loop, stick them in the groove inside one half, and chain them with 26 AWG wires.
7. Run the coil wires up through the loop and fix the coil in the phone cap, 1.5 mm below the surface.
8. Glue the two loop halves together, put the weight, electronics and touch pad in the base, then screw it closed and add the feet.
9. Test the charging, the touch modes and the WLED app.

### Parts links

| Part | Link |
| --- | --- |
| 15W magnetic charger board with coil | [AliExpress item 1005010806359645][mag15] |
| Diymore 15W charger board, Type-C version (landscape cradle) | [AliExpress search][diymore] |
| Apple Watch 3W magnetic charger board | [AliExpress search][watch] |
| 5V Qi charger board with coil | [AliExpress item 33061774295][qi5] |
| CH224K USB-C PD trigger board, 3-pack | [AliExpress item 1005007889747084][pd] |
| Mini560 step-down board, 5V | [AliExpress item 1005012462207466][buck] |
| Baseus 45W USB-C adapter | [AliExpress item 1005007694286164][adapter] |
| ESP32-C3 SuperMini | [AliExpress item 1005005969274031][esp] |
| WS2812B strip, 60 LEDs/m | [AliExpress item 32742461421][ws] |
| TTP223 touch pad | [AliExpress item 1005001402074696][ttp] |
| INA219 current sensor | [AliExpress item 33047166203][ina] |
| Magnet ring sticker | [AliExpress item 1005006996788265][ring] |
| Silicone wire | [AliExpress search][wire] |
| M3 heat-set inserts | [AliExpress search][inserts] |
| Rubber feet | [AliExpress search][feet] |
| White matte PLA | [AliExpress search][white_pla] |
| Sand or beige PLA | [AliExpress search][beige_pla] |
| Wood-fill PLA | [AliExpress search][wood_pla] |
| Translucent smoke PETG | [AliExpress search][smoke_petg] |

[mag15]: https://www.aliexpress.com/item/1005010806359645.html
[diymore]: https://www.aliexpress.com/w/wholesale-diymore-15w-wireless-charging-module-type-c.html
[watch]: https://www.aliexpress.com/w/wholesale-apple-watch-wireless-charging-module.html
[qi5]: https://www.aliexpress.com/item/33061774295.html
[pd]: https://www.aliexpress.com/item/1005007889747084.html
[buck]: https://www.aliexpress.com/item/1005012462207466.html
[adapter]: https://www.aliexpress.com/item/1005007694286164.html
[esp]: https://www.aliexpress.com/item/1005005969274031.html
[ws]: https://www.aliexpress.com/item/32742461421.html
[ttp]: https://www.aliexpress.com/item/1005001402074696.html
[ina]: https://www.aliexpress.com/item/33047166203.html
[ring]: https://www.aliexpress.com/item/1005006996788265.html
[wire]: https://www.aliexpress.com/w/wholesale-silicone-wire-22awg.html
[inserts]: https://www.aliexpress.com/w/wholesale-m3-heat-set-insert-kit.html
[feet]: https://www.aliexpress.com/w/wholesale-adhesive-rubber-feet.html
[white_pla]: https://www.aliexpress.com/w/wholesale-white-matte-pla-filament.html
[beige_pla]: https://www.aliexpress.com/w/wholesale-beige-pla-filament.html
[wood_pla]: https://www.aliexpress.com/w/wholesale-wood-pla-filament.html
[smoke_petg]: https://www.aliexpress.com/w/wholesale-translucent-petg-filament.html

## Studio lamps

Printable LED lights for a studio. The housing, yoke, and mounts are 3D-printed. The light itself is a bought high-CRI LED, a matched driver, and an aluminum heatsink.

These ten shots are the build options: each one is a housing you can print in PETG and wire in a real room.

## 1. Barn-door panel

Rectangular daylight key light on a tilt yoke, with four barn doors. Print the frame, yoke, and doors. Bolt a high-CRI panel to an aluminum heatsink that stays open at the back.

![Barn-door panel in a studio](images/lamp-01-tilt-panel.jpg)

## 2. Slot column

Warm table lantern. A sand-colored sleeve with vertical slots sits over an LED tube on a round base.

![Slot column lantern on a side table](images/lamp-02-column-lantern.jpg)

## 3. Desk ring

Cool-white ring on a three-leg stand for face and product shots. Print the ring in two halves, with a channel for an LED strip and a frosted cover.

![Desk ring light on a studio desk](images/lamp-03-halo-ring.jpg)

## 4. Honeycomb hex

Small tilting panel that throws a hex pattern on the wall. One frame, one grid, a round base, and a pivot.

![Honeycomb hex lamp in a workshop](images/lamp-04-honeycomb.jpg)

## 5. Faceted task lamp

Angular shade that pools light on a desk. The LED and its aluminum puck sit inside the shade, with air gaps so the printed plastic stays off the heat.

![Faceted task lamp on a desk](images/lamp-05-faceted-desk.jpg)

## 6. Edge bar

Tall narrow strip for rim light beside a subject. The column and foot are printed. The light is an aluminum LED channel with a frosted cover.

![Edge bar light beside a stool](images/lamp-06-edge-bar.jpg)

## 7. Cube lantern

White frame with glowing faces for a corner of the room. Printed corner rails hold frosted acrylic, with a short LED strip hidden in the top and bottom edges.

![Cube lantern on a bench](images/lamp-07-cube-lantern.jpg)

## 8. Brim dome

Wide shade for a controlled pool of light on a tabletop. Print the dome, stem, and a heavy base. Keep the LED and driver in a vented cap under the dome.

![Brim dome lamp on a product table](images/lamp-08-brim-dome.jpg)

## 9. Clamp bar

Long arm clamped to the desk, lighting the work surface. Print the clamp and the two-link arm. The head is an aluminum channel, a high-CRI strip, and a snap-in diffuser.

![Clamp bar lamp on an oak desk](images/lamp-09-clamp-bar.jpg)

## 10. Grid softbox

Deep square head with an egg-crate grid, aimed at a product. Same idea as the barn-door panel, with a deeper bezel and a printed grid clipped on the front.

![Grid softbox lighting a ceramic vase](images/lamp-10-grid-softbox.jpg)

## Luminous Muse lamp: parts to buy

The figure lamp is printed in PLA on a Bambu Lab P2S. The head is a translucent PLA shade, and the light sits in the neck.

| Part | Where to buy |
|---|---|
| Round warm-white LED light kit (cable, button and USB plug included) | [AliExpress listing 1005012059230515](https://www.aliexpress.com/item/1005012059230515.html). Choose the warm-white version. Check the listing's diameter and thickness against the head opening before you buy. |

![Luminous Muse lamp on a bedside table in a modern bedroom](images/luminous-muse-bedside.jpg)

Print files for this lamp are in `print/`:

- `print/02_figure_2colour_black_red.3mf`: figure (black matte PLA body, red PLA bra and pants). Back groove closed; neck has a small capsule clip for the mount.
- `print/04_light_mount_ready.3mf`: print next. Mount with side wire notch and rounded key clip that locks into the neck.
- `print/03_head_17cm.stl`: translucent shade with a single center-back collar wire opening. Print last, crown-down. Prefer translucent/clear PETG or PLA.

The figure and mount 3MFs have P2S print settings built in: 0.16 mm layers, 3 walls, tree supports, 8% gyroid infill (0% for the head).

Cable path: LED kit cable exits the mount side notch, then through the head collar opening — it does not run down the spine. No back cover part.
