# Gizmo, the desktop cat

Gizmo is a retro pixel-art orange and white kitten who lives on your desktop.
Gizmo walks the bottom of your screens, climbs onto windows, travels between
displays, eats, naps, plays with toys, asks for pets, gets a bit naughty, and
reacts to your typing, your apps and the time of day.

120 animations, each drawn from 6 angles. Everything about Gizmo's personality
lives in [`desktop_cat/gizmo.json`](desktop_cat/gizmo.json).

Works on X11 desktops (tested on Ubuntu GNOME on Xorg, three monitors).

## Install

**Option A: Debian package (recommended)**

```bash
sudo apt install ./dist/desktop-cat_1.0.0_all.deb
```

This adds Gizmo to your app menu, installs a `desktop-cat` command and starts Gizmo
automatically when you log in.

**Option B: just for you, no sudo**

```bash
./install.sh
```

This installs Gizmo into `~/.local`. If some system packages are missing, the script
tells you which ones to install.

Start Gizmo from the app menu, or by running `desktop-cat`. Running it again while Gizmo
is already up calls Gizmo over to your cursor.

## Playing with Gizmo

| Do this | Gizmo does |
| --- | --- |
| Wiggle the mouse over Gizmo | Purrs and leans into the pets, hearts float up. Asleep, Gizmo purrs without waking. |
| Click | Chirps, flicks an ear, or hops. Poke three times quickly and Gizmo swats your cursor. |
| Double-click | Nose boop: Gizmo squints happily. |
| Drag | Picks Gizmo up, paws dangling. Throw and Gizmo lands on its feet. |
| Right-click | Opens Gizmo's menu. |

**The menu**
- **Needs:** food, energy, love and fun, shown at the top.
- **Feed:** fills the bowl. Double-click the bowl to refill it, or drag it somewhere else.
- **Give a treat:** a fish treat, chicken bite, creamy treat or catnip biscuit. The treat follows your cursor. Bring it close to Gizmo's face, or wait and it drops to the floor. The limit is 6 treats an hour.
- **Toys:**
  - **Yarn ball, toy mouse, jingle ball:** throw them around.
  - **Laser pointer** (30 s) and **feather wand** (25 s): follow your cursor.
  - **Cardboard box** and **cushion bed:** favourite nap spots.
- **Call Gizmo, Nap time / Wake up**
- **Size** (2×, 3×, 4×), **Sounds**, **Start on login**, **Hide for 30 minutes**, **Quit**

## Voice commands

Gizmo understands spoken instructions, transcribed offline on your computer with Whisper.

Set it up once. This downloads about 550 MB, into `~/.local/share/desktop-cat`:

```bash
desktop-cat voice-setup
```

You can also use "Set up voice commands…" in the menu.

**Talking to Gizmo:**
- **Push-to-talk:** middle-click Gizmo, use Voice → "Listen now" in the menu, or bind `desktop-cat listen` to a key.
  - A chime plays and a bubble with a pulsing ear appears while the microphone is on.
  - The words Gizmo hears appear in that bubble as you speak.
- **Wake word:** tick Voice → "Always listen for "Gizmo, …"". The microphone stays on while this is ticked.
  - Optional ear tag: Voice → "Show ear tag" puts a small tag beside Gizmo whose bars move whenever it hears speech. It's off by default.
  - Say "Gizmo, climb up", or just "Gizmo", pause, then the command.
  - As soon as it catches its name, even asleep, Gizmo wakes, chimes, turns to you and opens the live bubble.
  - Near-misses like "Gismo" or "hey Gizmo" also work.
- **Captions:** after every command, a caption shows what Gizmo heard and what it's doing. Turn them off with Voice → "Show captions", or `desktop-cat captions off`.

  ```text
  heard: "go to the left screen"
  → going to the left display
  ```

**Things to say:**
- **Moving:** climb up / climb down / hang from the window / follow me / come here / stop / go explore
- **Displays:** go to the left (top, bottom, other) screen / go left / go right
- **Tricks:**
  - sit, act pretty, high five, wave, shake paw, beg, roll over
  - play dead, take a bow, spin, jump, chase your tail
  - blep, make biscuits, give me a kiss
  - do a trick (Gizmo picks one)
- **Food, toys and play:** dinner / treat (fish, chicken, creamy, catnip) / laser / feather / yarn / mouse / zoomies / get it / fetch
- **Everyday:** go to sleep / go to your bed / wake up / how are you / be quiet / good girl / no!

Gizmo is a cat, so about one trick in eight gets ignored with a flick of the ear. Say it again within 30 seconds and Gizmo does it. Practical requests (food, treats, toys, stop, quiet, hide) always work. Speaking to a sleeping Gizmo wakes it up.

Tricks and climbing are also in the right-click menu, under **Tricks** and **Climb**. Climb only lists moves that are possible from where Gizmo is.

To give an instruction by typing instead:

```bash
desktop-cat say climb up
```

## What Gizmo does on its own

- **Needs:**
  - hungry about every 3 hours
  - wants attention about every hour
  - bored after 40 minutes
  - naps until rested
- **Time of day:**
  - zoomies at dawn
  - perky mornings
  - asks for food at lunch
  - naps in the afternoon
  - playful at dusk
  - cuddly in the evening
  - quiet nights, with no sounds after 23:00
- **You:**
  - Steady typing: Gizmo watches and paws at the keys.
  - Very fast typing: Gizmo startles.
  - 20 minutes of non-stop typing: Gizmo gets jealous.
  - Away for 5 minutes: Gizmo naps.
  - When you come back: Gizmo greets you.
- **Windows:**
  - Climbs onto window tops and naps there. Falls off if the window closes or moves fast.
  - Hangs off the top edge of maximised or fullscreen windows.
  - Climbs down window sides.
  - Sniffs newly opened windows.
- **Displays:** wanders across your monitors. Hops to a display beside it, climbs up to one above, climbs down to one below.
- **Per app:**
  - **Code and terminals:** a calm buddy.
  - **Video and music:** chill, head-bobbing.
  - **Meetings:** silent and well-behaved.
  - **Browsers:** curious, and swats a still cursor.
- **Needy:** this escalates from following you and pleading, to pawing and meowing, to belly flops, to sulking with its back turned.
- **Naughty:**
  - swats or bites the cursor
  - pushes toys off window edges while staring at you
  - tips the bowl
  - scratches windows
  - fake-sleeps, then ambushes
  - peeks up from the screen edge

## Commands

```text
desktop-cat                      start Gizmo (or call Gizmo over)
desktop-cat feed                 fill the bowl
desktop-cat treat fish|chicken|creamy|catnip
desktop-cat toy yarn|mouse|jingle|laser|feather|box|bed
desktop-cat call [here]          call Gizmo (here = pounce in at the cursor)
desktop-cat nap | wake
desktop-cat pet [seconds] | poke | boop
desktop-cat clear                put away bowl, treats and toys
desktop-cat travel [up|down|side] wander to a neighbouring display
desktop-cat listen | say <words> | wake-word on|off | captions on|off | ear-tag on|off | voice-setup
desktop-cat hide [minutes] | show | quit
```

These work well as keyboard shortcuts. In GNOME, go to Settings → Keyboard → Custom
Shortcuts and add a command such as `desktop-cat feed`.

## Files

- **Saved state** (needs, position, settings): `~/.config/desktop-cat/state.json`
- **Sounds**, generated on first run: `~/.cache/desktop-cat/`

## Uninstall

The Debian package:

```bash
sudo apt remove desktop-cat
```

The user install:

```bash
./install.sh --uninstall
```

## Building from source

```bash
python3 -m desktop_cat
```

This runs Gizmo straight from the source tree.

```bash
python3 tools/build_sprites.py
```

This re-renders every animation into `desktop_cat/sprites/` and takes a few seconds.

```bash
tools/build_deb.sh
```

This builds `dist/desktop-cat_<version>_all.deb`.

Gizmo's behaviour lives in `desktop_cat/brain/`, one module per feature:
- `core`: animation, the task runner, walking, jumping, physics and needs
- `decide`: choosing what to do next
- `idle`, `sleep`, `food`, `play`, `moods`
- `reactions`: responses to petting, pokes, typing and greetings
- `windows`: window tops and maximised windows
- `displays`: screen edges and travelling between monitors
- `events`: entry points the app calls

Each behaviour is a small generator script that runs one step per frame.

When Gizmo moves between stacked displays, it uses their real widths in millimetres
and assumes they are centred on each other. So climbing up the edge of a smaller
laptop screen comes out part-way across the bigger monitor above it.

The art comes from a small 3D pixel rig. `desktop_cat/kitten.py` holds the model,
`poses.py` the body positions, `anims.py` the animations and `props.py` the toys
and furniture. That rig renders each frame from 6 angles, with outlines and cel
shading, into 48×48 sprites.
