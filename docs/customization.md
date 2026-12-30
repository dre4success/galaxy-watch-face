# Customization: a plan for later

Status: nothing is built, and nobody is working on it. Dre called it "just a nice to have" on 30 December 2026.
Start only when Dre asks.

The wearer would touch and hold a face and edit it on the watch. A new installation should look exactly as the
faces do today.

## Order of work

### 1. One colour setting on each face

| Face | Now | Possible additions | How |
|---|---|---|---|
| Wedge | Orange and black | Lime, electric blue, red | A colour setting. The watch draws these colours itself. |
| Duet | Green dial with gold | Burgundy, navy, black | A list setting that picks the dial picture. Each colour needs a day and a night picture from `make_art.py`. Gold, hands and the always-on view stay. |
| Horizon | Peach accents | Two or three other accents | A colour setting for the icons and the date. The seconds dot and the centre cap need checking: the cap is a picture. |

Start with Wedge, because it needs no new pictures.

### 2. One swappable spot on Horizon

The middle spot shows our heart rate unless the wearer picks something else, such as sunset or the next calendar event.
Steps, battery, weather and date stay fixed. Our own heart rate goes in the slot's `EMPTY` version, so the default
keeps our icon and its tap.

### Not planned

- **Other landscapes for Horizon.** That is a new set of pictures for every time of day, so treat it as a design project.
- **Photo backgrounds.** They need Wear OS 6, and these faces also support Wear OS 5.
- **Moving or resizing readings.** Dre chose these layouts.

## What we know

Checked on 30 December 2026 with Google's format checker, on scratch copies of the three faces:

- Version 2 of the format accepts a colour setting on Wedge (gradient included) and on Horizon, a list setting that
  picks Duet's dial, and Horizon's swappable spot with our heart rate as its `EMPTY` version.
- A face can have 20 settings, with 100 options each. A colour option holds at most **5 colours**. Wedge has exactly
  5 that would change: two for the orange gradient, two for night, one for the always-on digits. Its near-black ink
  has to stay fixed.
- Built-in sources for a spot include sunrise and sunset, next event, world clock, date, steps, heart rate, battery and
  unread notifications. **Weather isn't one of them**, so ours stays.
- Memory isn't a concern: the faces use 0.5 to 10.5 MB of the 100 MB allowed while awake.

## What we don't know

**Passing the checker doesn't prove that a face works.** Earlier faces passed it and then failed to load, or showed
the wrong thing, on a real system. Test these first, on Wear OS 5 and on Dre's watch:

1. Does a changed setting show at once inside Wedge's colour sets? On Wear OS 5, a `Condition` in there wasn't checked
   again after the face loaded.
2. Does Samsung's editor show our settings, on the watch and in the phone app?
3. Does a chosen setting survive an update of the face?
4. In Horizon's spot, does the right app open for both our heart rate and a swapped-in reading? Does the pale disc
   under the finger come back? Does long text fit?
5. Do the colours stay readable at night and in the always-on view?

## How to run it

1. Test the unknowns above on a scratch copy of Wedge.
2. Draw the colours for all three faces, day, night and always-on. **Dre picks before anything is built.**
3. Build one face per branch, each with its own review: Wedge, Duet, Horizon's colours, then Horizon's spot.
4. For each face, set `Editable` to `true` in `watch_face_info.xml` and check that the default is unchanged: compare
   captures with the version before.
