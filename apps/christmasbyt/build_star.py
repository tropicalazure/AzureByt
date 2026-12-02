#!/usr/bin/env python3
"""Build self-contained christmasbyt.star with embedded animated WebP assets."""
import base64
import os
import shutil
import subprocess
import textwrap

from generate_art import SANTA_HOLD, SANTA_INTRO

ROOT = os.path.dirname(os.path.abspath(__file__))

assets = {}
for style in ["tree", "snowman", "rudolph", "santa"]:
    path = os.path.join(ROOT, f"christmas_{style}.webp")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing {path}, run generate_art.py first!")
    b64 = base64.b64encode(open(path, "rb").read()).decode("ascii")
    assets[style] = "\n".join(textwrap.wrap(b64, 76))

santa_intro, santa_hold = SANTA_INTRO, SANTA_HOLD

star_code = f'''"""
Applet: ChristmasByt
Summary: Christmas countdown
Description: Christmas countdown for the kids that rotates between a twinkling
tree, a waving snowman, and Rudolph, with chasing lights and falling snow.
Santa makes a dramatic entrance on Christmas Day. Rolls over to next
Christmas automatically.
Author: marka
"""

load("encoding/base64.star", "base64")
load("render.star", "render")
load("schema.star", "schema")
load("time.star", "time")

ANIM_TREE = base64.decode("""
{assets["tree"]}
""")

ANIM_SNOWMAN = base64.decode("""
{assets["snowman"]}
""")

ANIM_RUDOLPH = base64.decode("""
{assets["rudolph"]}
""")

# Christmas Day only: sleigh fly-by, flash, and Santa rising out of the snow.
ANIM_SANTA = base64.decode("""
{assets["santa"]}
""")

ASSETS = {{
    "tree": ANIM_TREE,
    "snowman": ANIM_SNOWMAN,
    "rudolph": ANIM_RUDOLPH,
}}
ROTATION = ["tree", "snowman", "rudolph"]

# Frame counts of ANIM_SANTA (see generate_art.py): the text stays hidden
# while the sleigh crosses the panel and Santa makes his entrance.
SANTA_INTRO = {santa_intro}
SANTA_HOLD = {santa_hold}

# The Christmas scene owns x=0..25; the countdown panel starts after a 1px gap.
PANEL_X = 27
PANEL_W = 64 - PANEL_X

NUM_COLOR = "#ff5252"
LABEL_COLOR = "#ffffff"
ACCENT_COLOR = "#81c784"
HEADER_COLOR = "#ffd54f"
BADGE_BG = "#b71c1c"
BADGE_FG = "#fff8e1"

def parse_target(target_str, now, tz):
    # Safe validation before parse_time: YYYY-MM-DD (10 chars with hyphens)
    if len(target_str) == 10 and target_str[4] == "-" and target_str[7] == "-":
        return time.parse_time(target_str, "2006-01-02", location = tz)

    # Default: the next Christmas. Stay on this year's through Dec 26 so the
    # "Merry Christmas" and "see you next year" screens get their day.
    year = now.year
    if now.month == 12 and now.day > 26:
        year += 1
    return time.time(year = year, month = 12, day = 25, hour = 0, minute = 0, second = 0, location = tz)

def count_row(number, top, bottom):
    return render.Row(
        cross_align = "center",
        children = [
            render.Text(str(number), font = "tb-8", color = NUM_COLOR),
            render.Box(width = 2, height = 1),
            render.Column(
                children = [
                    render.Text(top, font = "tom-thumb", color = LABEL_COLOR),
                    render.Text(bottom, font = "tom-thumb", color = ACCENT_COLOR),
                ],
            ),
        ],
    )

def two_lines(big, small, big_font = "tb-8"):
    return render.Column(
        cross_align = "center",
        children = [
            render.Text(big, font = big_font, color = NUM_COLOR),
            render.Text(small, font = "tom-thumb", color = ACCENT_COLOR),
        ],
    )

def panel(header_text, center_widget, badge_text):
    # Right column for countdown information. It sits between the lights
    # (y=0) and the snow bank (y=29..31) baked into the art, so the text and
    # the scene share one picture.
    return render.Padding(
        pad = (PANEL_X, 2, 0, 3),
        child = render.Column(
            expanded = True,
            main_align = "space_between",
            cross_align = "center",
            children = [
                # Title; scrolls when too long
                render.Marquee(
                    width = PANEL_W,
                    align = "center",
                    child = render.Text(header_text, font = "tom-thumb", color = HEADER_COLOR),
                ),

                # Countdown / milestone display
                center_widget,

                # Bottom date / status badge
                render.Box(
                    color = BADGE_BG,
                    width = PANEL_W,
                    height = 7,
                    child = render.Padding(
                        pad = (0, 1, 0, 0),
                        child = render.Text(badge_text, font = "tom-thumb", color = BADGE_FG),
                    ),
                ),
            ],
        ),
    )

def santa_day():
    greeting = panel("MERRY", two_lines("XMAS!", "HOORAY!"), "HO HO HO!")
    blank = render.Box(width = 1, height = 1)
    return render.Root(
        delay = 120,
        child = render.Stack(
            children = [
                render.Image(src = ANIM_SANTA, width = 64, height = 32),
                render.Animation(
                    children = [blank] * SANTA_INTRO + [greeting] * SANTA_HOLD,
                ),
            ],
        ),
    )

def main(config):
    tz = config.get("timezone") or config.get("$tz") or "America/New_York"
    now = time.now().in_location(tz)

    target = parse_target(config.get("target_date") or "", now, tz)

    title = (config.get("title") or "CHRISTMAS").strip().upper()
    if len(title) > 20:
        title = title[:20]

    use_sleeps = config.bool("sleeps", False)
    scene_choice = config.get("scene") or "rotate"
    if scene_choice not in ASSETS:
        # Rotate through the scenes, switching every 15 seconds of wall time
        # so each pass through the Tidbyt app loop tends to show a new one.
        scene_choice = ROTATION[(now.unix // 15) % len(ROTATION)]
    scene = ASSETS[scene_choice]

    diff_hours = (target - now).hours
    header_text = title

    if diff_hours <= -24:
        # The day after: friendly sign-off until the countdown rolls over
        header_text = "HO HO HO"
        center_widget = two_lines("SEE YOU", "NEXT YEAR", big_font = "tom-thumb")
        badge_text = "THANKS!"
    elif diff_hours <= 0:
        # Christmas Day! Santa makes his entrance, then the greeting appears.
        return santa_day()
    elif diff_hours <= 24 and not use_sleeps:
        # Christmas Eve: count the final hours
        hrs = int(diff_hours)
        if hrs < 1:
            hrs = 1
        center_widget = count_row(hrs, "HRS", "LEFT")
        badge_text = "TONIGHT!"
    else:
        # Days (or sleeps) countdown
        days = int((diff_hours + 23.9) / 24)
        if use_sleeps and days < 100:
            label = "SLEEP" if days == 1 else "SLEEPS"
        else:
            label = "DAYS"
        center_widget = count_row(days, label, "LEFT")
        if diff_hours <= 24:
            badge_text = "TONIGHT!"
        else:
            badge_text = target.format("Jan 02").upper()

    return render.Root(
        delay = 120,
        child = render.Stack(
            children = [
                # Background animated scene, lights, and snow bank
                render.Image(src = scene, width = 64, height = 32),

                panel(header_text, center_widget, badge_text),
            ],
        ),
    )

def get_schema():
    scene_options = [
        schema.Option(display = "Rotate Tree / Snowman / Rudolph", value = "rotate"),
        schema.Option(display = "Christmas Tree & Presents", value = "tree"),
        schema.Option(display = "Waving Snowman", value = "snowman"),
        schema.Option(display = "Rudolph", value = "rudolph"),
    ]
    return schema.Schema(
        version = "1",
        fields = [
            schema.Text(
                id = "title",
                name = "Title",
                desc = "Text at the top (e.g. Christmas, or the kids' names).",
                icon = "gift",
                default = "Christmas",
            ),
            schema.Dropdown(
                id = "scene",
                name = "Scene",
                desc = "Picture next to the countdown. Santa always visits on Christmas Day.",
                icon = "tree",
                default = "rotate",
                options = scene_options,
            ),
            schema.Toggle(
                id = "sleeps",
                name = "Count Sleeps",
                desc = "Show sleeps left instead of days (and no hours on Christmas Eve).",
                icon = "moon",
                default = False,
            ),
            schema.Text(
                id = "target_date",
                name = "Target Date (YYYY-MM-DD)",
                desc = "Leave blank to count down to the next Christmas.",
                icon = "calendar",
                default = "",
            ),
        ],
    )
'''

out_path = os.path.join(ROOT, "christmasbyt.star")
with open(out_path, "w", newline="\n") as f:
    f.write(star_code)

if shutil.which("pixlet"):
    subprocess.run(["pixlet", "format", out_path], check=True)
    print("Formatted with pixlet format.")

print(f"Successfully generated {out_path} ({len(star_code)} characters)")
