
"""TOMY V2.1 — Interactive Expression Controller."""

import sys
import time
import random
import select
import termios
import tty

import rgb_dual_eyes as rgb
import dizzy_animation as dizzy
import trance_animation as trance
import heart_animation as heart

from sleepy_animation import sleepy_sequence
from upset_animation import upset_expression
from blink_animations import full_blink


# ==================================================
# CONTROLLER CONFIGURATION
# ==================================================

HEART_DURATION = 16.1
DIZZY_DURATION = 2.5
TRANCE_DURATION = 6.0

CENTER = (0.0, 0.0)

GAZE_POSITIONS = [
    (-0.8, 0.0),
    (0.8, 0.0),
    (0.0, -0.7),
    (0.0, 0.7),
    (-0.6, -0.4),
    (0.6, -0.4),
    (-0.6, 0.4),
    (0.6, 0.4),
]


# ==================================================
# KEYBOARD INPUT
# ==================================================

def read_key(timeout=0.0):
    ready, _, _ = select.select(
        [sys.stdin], [], [], timeout
    )

    if ready:
        return sys.stdin.read(1).lower()

    return None


def show_menu():
    print("""
========================================
 TOMY V2.1 — EXPRESSION CONTROLLER
========================================

  0     Curious Idle
  1     Suspicious Double Take
  2     Unimpressed Side-Eye
  3     Exasperated Eye Roll
  4     Startled Surprise
  5     Dizzy
  6     Dazzled Trance
  7     Sleepy
  8     The Little Tantrum
  9     Absolutely Smitten

  B     Blink
  SPACE Neutral / Pause Idle
  M     Show Menu
  Q     Quit

  Ctrl+C  Interrupt and shut down

========================================
""")


# ==================================================
# REUSABLE EXPRESSION WRAPPERS
# ==================================================

def dizzy_expression(eyes):
    dizzy.overload_intro(eyes)
    dizzy.spiral_emergence(eyes)

    start = time.monotonic()

    while time.monotonic() - start < DIZZY_DURATION:
        elapsed = time.monotonic() - start

        dizzy.render_dizzy(eyes, elapsed)
        time.sleep(dizzy.FRAME_DELAY)

    dizzy.dizzy_outro(
        eyes,
        time.monotonic() - start
    )


def trance_expression(eyes):
    strands = trance.prepare_strands()
    transition = trance.TranceTransition(strands)

    def frozen_eyes(index, pupil_scale):
        return rgb.draw_eye(
            x=0,
            y=0,
            pupil_radius=max(
                1, round(45 * pupil_scale)
            )
        )

    start = time.monotonic()
    transition.enter(start, frozen_eyes)

    intro_duration = (
        trance.CONTRACT_END
        + trance.SMALL_PUPIL_HOLD
        + trance.EXPANSION_DURATION
        + trance.STRAND_INTERVAL * 6
        + trance.POINT_HOLD
        + trance.TRACE_DURATION
    )

    try:
        while time.monotonic() - start < intro_duration:
            frame_start = time.monotonic()

            rgb.show_frames(
                eyes,
                [
                    transition.render(frame_start, index)
                    for index in range(len(eyes))
                ]
            )

            time.sleep(max(
                0,
                1 / trance.FPS
                - (time.monotonic() - frame_start)
            ))

    finally:
        transition.leave()

    spin_start = time.monotonic()

    while time.monotonic() - spin_start < TRANCE_DURATION:
        frame_start = time.monotonic()
        elapsed = frame_start - spin_start

        rgb.show_frames(
            eyes,
            [
                trance.render_trance(
                    strands, elapsed, index
                )
                for index in range(len(eyes))
            ]
        )

        time.sleep(max(
            0,
            1 / trance.FPS
            - (time.monotonic() - frame_start)
        ))

    trance.trance_outro(
        eyes,
        strands,
        time.monotonic() - spin_start
    )


def heart_expression(eyes):
    start = time.monotonic()

    while True:
        frame_start = time.monotonic()
        elapsed = frame_start - start

        heart.render_expression(
            eyes,
            min(elapsed, HEART_DURATION)
        )

        if elapsed >= HEART_DURATION:
            break

        time.sleep(max(
            0,
            heart.FRAME_DELAY
            - (time.monotonic() - frame_start)
        ))


# ==================================================
# EXPRESSION REGISTRY
# ==================================================

EXPRESSIONS = {
    "1": (
        "Suspicious Double Take",
        lambda eyes: rgb.suspicious_double_take(
            eyes, CENTER
        )
    ),

    "2": (
        "Unimpressed Side-Eye",
        lambda eyes: rgb.unimpressed_side_eye(
            eyes, direction=random.choice([-1, 1])
        )
    ),

    "3": (
        "Exasperated Eye Roll",
        rgb.exasperated_eye_roll
    ),

    "4": (
        "Startled Surprise",
        rgb.startled_surprise
    ),

    "5": (
        "Dizzy",
        dizzy_expression
    ),

    "6": (
        "Dazzled Trance",
        trance_expression
    ),

    "7": (
        "Sleepy",
        sleepy_sequence
    ),

    "8": (
        "The Little Tantrum",
        upset_expression
    ),

    "9": (
        "Absolutely Smitten",
        heart_expression
    ),
}


# ==================================================
# AUTONOMOUS CURIOUS IDLE
# ==================================================

def curious_gaze(eyes, current):
    if random.random() < 0.40:
        target = CENTER
    else:
        target = random.choice(GAZE_POSITIONS)

    style = random.random()

    if style < 0.70:
        duration = random.uniform(0.35, 0.65)
    elif style < 0.95:
        duration = random.uniform(0.15, 0.28)
    else:
        duration = random.uniform(0.75, 1.10)

    rgb.move_gaze(
        eyes,
        current,
        target,
        duration
    )

    return target


# ==================================================
# MAIN CONTROLLER
# ==================================================

def main():
    eyes = []
    terminal_settings = None

    try:
        terminal_settings = termios.tcgetattr(sys.stdin)
        tty.setcbreak(sys.stdin.fileno())

        for config in rgb.EYES:
            eyes.append(rgb.EyeDisplay(config))

        current = CENTER
        idle_enabled = True

        rgb.render(eyes)
        show_menu()

        print("Tomy is awake!")

        next_gaze = time.monotonic() + 1.0
        next_blink = (
            time.monotonic()
            + random.uniform(2.5, 5.0)
        )

        while True:

            key = read_key(timeout=0.05)

            # --------------------------------------
            # CONTROLLER COMMANDS
            # --------------------------------------

            if key == "q":
                break

            elif key == "m":
                show_menu()

            elif key == "0":
                idle_enabled = True
                next_gaze = time.monotonic()
                print("Curious idle enabled.")

            elif key == " ":
                idle_enabled = False

                rgb.move_gaze(
                    eyes, current, CENTER, 0.35
                )

                current = CENTER
                print("Neutral — idle paused.")

            elif key == "b":
                full_blink(eyes, *current)

                next_blink = (
                    time.monotonic()
                    + random.uniform(3.0, 6.0)
                )

            # --------------------------------------
            # PERFORM REQUESTED EXPRESSION
            # --------------------------------------

            elif key in EXPRESSIONS:
                name, expression = EXPRESSIONS[key]

                print(f"\nTomy: {name}")

                if current != CENTER:
                    rgb.move_gaze(
                        eyes, current, CENTER, 0.30
                    )

                current = CENTER

                expression(eyes)

                rgb.render(eyes)
                current = CENTER

                # Discard keys entered during performance.
                termios.tcflush(
                    sys.stdin,
                    termios.TCIFLUSH
                )

                idle_enabled = True

                next_gaze = (
                    time.monotonic()
                    + random.uniform(1.0, 3.0)
                )

                next_blink = (
                    time.monotonic()
                    + random.uniform(3.0, 6.0)
                )

                print("Tomy is observing again.")

            # --------------------------------------
            # BACKGROUND IDLE
            # --------------------------------------

            if idle_enabled:
                now = time.monotonic()

                if now >= next_blink:
                    rgb.blink(eyes, *current)

                    next_blink = (
                        time.monotonic()
                        + random.uniform(3.0, 6.0)
                    )

                if now >= next_gaze:
                    current = curious_gaze(
                        eyes, current
                    )

                    next_gaze = (
                        time.monotonic()
                        + random.uniform(1.0, 3.0)
                    )

    except KeyboardInterrupt:
        print("\nTomy is going to sleep...")

    finally:
        try:
            for eye in eyes:
                eye.close()

        finally:
            try:
                rgb.lgpio.gpiochip_close(rgb.gpio)

            finally:
                if terminal_settings is not None:
                    termios.tcsetattr(
                        sys.stdin,
                        termios.TCSADRAIN,
                        terminal_settings
                    )

        print("Tomy has shut down safely.")


if __name__ == "__main__":
    main()
