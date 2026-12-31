# Galaxy Watch faces

![Horizon, a valley under a blue sky; Wedge, big digits split between orange and black; and Duet, a gold clock on green](docs/faces.png)

Three faces for the first Galaxy Watch Ultra (480×480), by [dre4success](https://dre4success.com). Each shows the time as hands and digits,
with steps, battery, heart rate, weather and the date.

- **Horizon** (left): a valley whose sky follows the hour and the seasons, with the weather on the sun or the moon as it crosses, and the date in a window
- **Wedge** (middle): big digits, repainted in a new colour each time the hands meet
- **Duet** (right): a gold clock on green, with gauges that fill as you walk and as the battery charges

They're made for one watch and tested on it. Other round Wear OS watches may show them, but nobody has tried.

Tap a reading to open its app, or the digital time to open Alarms. The taps open Samsung's own apps, so they suit a Galaxy Watch; `OPENS` in
`shared/wff.py` lists them. Taps don't work while the always-on view is showing.

Horizon's sun rises and sets with the real one in London, usually to within about 10 minutes. A face can't tell where it is, so far from there its sky
will be off. To move it, refit `NOON` and `HALF` in `horizon/make_face.py`.

They use Watch Face Format version 2, so they need Wear OS 5 or later. There is no app code: each
face is an XML file with pictures and fonts.

## Build

You need:

- The Android SDK with build-tools 36.1.0, platform 34 and platform-tools (for `adb`). The script looks in
  `~/Library/Android/sdk`; set `ANDROID_HOME` if yours is somewhere else.
- A JDK, because the signing tool runs on Java.
- Android's usual debug key. Android Studio makes one the first time it builds an app. This makes one only if it's missing:

```sh
mkdir -p ~/.android
[ -f ~/.android/debug.keystore ] || keytool -genkeypair -keystore ~/.android/debug.keystore \
  -storepass android -keypass android -alias androiddebugkey \
  -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug,O=Android,C=US"
```

Keep that key. The watch only accepts an update signed with the same key as the copy it already has.

```sh
tools/build-apk.sh duet      # writes duet/build/duet.apk
tools/build-apk.sh wedge     # writes wedge/build/wedge.apk
tools/build-apk.sh horizon   # writes horizon/build/horizon.apk
```

## Change a face

Edit a face's Python files, not the XML or pictures they write. This needs Python 3 with the `pillow` and
`fonttools` packages, and Google Chrome for drawing the pictures. For Duet:

```sh
python3 duet/make_art.py     # pictures
python3 duet/make_face.py    # duet/res/raw/watchface.xml
python3 duet/make_face.py --sample STEP_COUNT=28412   # a test copy with fixed readings: build/duet-sample.xml
tools/check-overlap.py       # all faces: looks for rules that work on the emulator but not on the watch
```

`shared/` holds the icons, fonts and helpers that the faces have in common.

**The watch and the emulator can disagree.** On the Wear OS emulator we tested, the first matching rule won when two rules in a `<Condition>`
overlapped. On our Galaxy Watch Ultra running Wear OS 6, the weather switched to the default position when the morning rule ended at noon,
even though the afternoon rule was true. Giving each rule its own time range fixed it. Run `tools/check-overlap.py` to look for overlapping
rules in these faces.

Ideas for letting the wearer change colours are in [the customization plan](docs/customization.md). None are built yet.

## Install on the watch

Menu names can differ a little between software versions.

1. Put the watch on the same Wi-Fi as the computer: **Settings > Connection > Wi-Fi**.
2. Open **Settings > About watch > Software** and tap **Software version** 5 times. **Developer options** now appears in Settings.
3. In **Developer options**, turn on **ADB debugging**, **Wireless debugging** and **Turn off automatic Wi-Fi**. Allow debugging on this network if the watch asks.
4. Open **Wireless debugging > Pair new device**. It shows a code, and an address with the **pairing port**. On the computer:

   ```sh
   adb pair IP:PAIRING_PORT CODE
   ```

5. Go back to the main **Wireless debugging** screen. It shows the same address with a different port, the **connection port**. Use that one from here on:

   ```sh
   adb connect IP:CONNECTION_PORT
   adb -s IP:CONNECTION_PORT install -r duet/build/duet.apk
   ```

6. On the watch, touch and hold the current face. If the new one isn't there, swipe left to the end, tap **Add watch face** and pick it.

**If `adb pair` says "protocol fault (couldn't read status message)"**, macOS may be blocking `adb` from the local network.
In **System Settings > Privacy & Security > Local Network** on the Mac, turn on your terminal app and reopen it. Then run
`adb kill-server` and pair again with a new code. Keep the watch's screen on, because its Wi-Fi sleeps with it.

If `adb` isn't found, it's in `platform-tools` inside the SDK folder. When you're done, turn off **Wireless debugging** and
**Turn off automatic Wi-Fi** again, because they use battery.

Pairing steps are from [Samsung's guide](https://developer.samsung.com/health/sensor/guide/connect-watch.html).

## Licence

The code, layouts and drawings use the [MIT licence](LICENSE), copyright dre4success. Keep the copyright and permission notices in copies or
substantial portions of the work. The fonts belong to their own authors and are under the [SIL Open Font License](shared/fonts/OFL.txt).

This is a personal project. It isn't connected to Samsung or Google.
