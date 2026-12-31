# Customization: a plan for later

Nothing here is built, and nobody is working on it. Dre called it "just a nice to have" on 30 December 2026, so start
only when Dre asks.

The wearer would touch and hold a face and edit it on the watch. Today's designs stay the defaults.

## Order of work

| Step | Face | Setting | Choices to draw for Dre |
|---|---|---|---|
| 1 | Horizon | The seconds dot. A small first test of Samsung's editor, on the face Dre wears every day. | Orange (now), one other colour, off |
| 2 | Wedge | The paint colour. No new pictures needed. | Orange (now), lime, electric blue, red |
| 3 | Duet | The dial. Each colour needs a day and a night picture. | Green (now), navy, burgundy, all with the same gold |
| 4 | Horizon | The icons. | Peach (now), ice blue, mint |

The dot stays orange by default, because Dre likes it. Another dot colour has to be visible against every sky. The centre
cap matches the dot today, but it's a picture, so decide in step 1 whether it changes too.

**Only if Dre asks:** a swappable reading on Horizon (notes below), other landscapes, or a choice of what the taps open.

## For each face

1. Test the risky part on a scratch copy (see below).
2. Draw the colours for day, night and always-on. **Dre picks before the design is built.**
3. Build it on its own branch, with its own review. Set `Editable` to `true` in `watch_face_info.xml`.
4. Check all of this on Wear OS 5 and on Dre's watch:
   - The default looks the same as the version before.
   - Samsung's editor shows the setting. Choosing, cancelling and going back to the default all work.
   - The choice survives an update of the face. Never rename or reuse a setting's or option's `id` after release.
   - Everything is readable by day, at night and in the always-on view.
   - Taps still open the right apps.
   - The format checker passes, and memory stays under 10 MB in the always-on view and 100 MB awake.

**Passing the format checker doesn't prove that a face works.** Earlier faces passed it, then failed to load or showed
the wrong thing on a real system. The emulator doesn't prove it either: it runs Google's software and the watch runs
Samsung's. Run `tools/check-overlap.py` too. It looks for rules that overlap, which only go wrong on the watch. It samples
the date, steps, heart rate and temperature, so a pass isn't proof for those.

### The risky part of each

- **Horizon's dot:** Samsung's editor, and whether a choice is saved. Both are untested with our faces. "Off" could be a
  fully transparent colour, but if that looks like a missing choice in the editor, use a named list with an "Off" label.
- **Wedge:** try one extra colour first. The colour must change at once on both sides of the moving edge, and both
  sides must stay readable. On Wear OS 5, a `Condition` inside the colour sets wasn't checked again after the face loaded.
- **Duet:** memory, because of the extra pictures.
- **Horizon's icons:** the shoe and the heart are on the dark ground, so most colours will be readable there. The date and
  the battery have drawings of their own, so decide whether those should change with the icons.

## What we checked

On 30 December 2026, on scratch copies and with Google's format checker only:

- Version 2 of the format accepts a colour setting on Wedge (gradient included), on Horizon's icons and date, and on its
  dot (with a transparent "off"), and a list setting that picks Duet's dial.
- A face can have 20 settings, with 100 options each. A colour option holds at most 5 colours.
- Wedge would use all 5: two for the orange gradient, two for night and one for the always-on digits. That leaves its
  near-black ink fixed, which is our choice and not a limit of the format.
- Before any of this, the most memory a face used was 4.0 MB in the always-on view (Wedge) and 10.5 MB awake (Horizon).

## Notes for a swappable reading on Horizon

- Use the spot at 4 o'clock, where heart rate is. Everything else stays.
- Never use 12 o'clock. The watch covers it with its own badges for charging and Do Not Disturb.
- Proposed: a complication slot whose `EMPTY` version draws our own heart rate. The checker accepts it, but it hasn't
  been run.
- Built-in sources include sunrise and sunset, next event, world clock and unread notifications. Weather isn't one.
- Start with short readings.
- Test a new installation, clearing the choice, and a source that has no data. These are three different cases.
- The heart's tap area at (335, 288, 125, 92) must go away while another reading is there, so only one app opens.
- If clearing, long text or taps don't work properly, keep today's heart rate and its tap.
