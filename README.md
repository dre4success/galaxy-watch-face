# Galaxy Watch faces

Three faces for the first Galaxy Watch Ultra (480×480). Each shows the time as hands and digits,
with steps, battery, heart rate, weather and the date.

- **Duet**: a gold clock on green, with gauges that fill as you walk and as the battery charges
- **Wedge**: big digits, repainted in a new colour each time the hands meet
- **Horizon**: a valley whose sky follows the hour, with the weather beside the sun or moon

They use Watch Face Format version 2, so they need Wear OS 5 or later. There is no app code: each
face is an XML file with pictures and fonts.

## Build

```sh
tools/build-apk.sh duet      # writes duet/build/duet.apk
```

This needs the Android SDK with build-tools 36.1.0 and platform 34.

To change a face, edit its Python files, not the XML or pictures they write:

```sh
python3 duet/make_art.py     # pictures, drawn with Chrome (needs Pillow)
python3 duet/make_face.py    # res/raw/watchface.xml (needs fonttools)
```

`make_face.py --sample STEP_COUNT=28412` writes a test copy with fixed readings to `build/`.
`shared/` holds the icons, fonts and helpers that the faces have in common.

## Install on the watch

The watch and the Mac must be on the same Wi-Fi.

1. On the watch, open **Settings > About watch > Software information** and tap **Software version** until developer mode turns on.
2. In **Settings > Developer options**, turn on **ADB debugging**, then **Wireless debugging**.
3. Tap **Pair new device**. On the Mac, run `adb pair <address shown> <code shown>`.
4. Go back one screen. It shows a different port. Run `adb connect <address shown>`.
5. Run `adb -s <that address> install -r duet/build/duet.apk`.
6. Hold a finger on the current watch face and pick the new one from the list.

Turn wireless debugging off afterwards, because it uses battery.
