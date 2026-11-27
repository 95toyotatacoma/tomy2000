
"""
TOMY 2000 — V2.0
Absolutely Smitten

Pupil dilation, heart transformation,
color bloom, shimmer, sparkle,
and alternating heartbeat.
"""

import time
import math
import lgpio
from pathlib import Path

from PIL import Image, ImageDraw, ImageChops, ImageFilter

from rgb_dual_eyes import (
    EYES,
    EyeDisplay,
    show_frames,
    gpio,
)


# --------------------------------------------------
# Visual configuration
# --------------------------------------------------

WIDTH = 128
HEIGHT = 128

EYE_COLOR = (218, 218, 218)
PUPIL_COLOR = (0, 0, 0)

HEART_COLOR = (229, 9, 38)  # #E50926

HEART_SIZE = 90
DEFAULT_PUPIL_RADIUS = 45
ENLARGED_PUPIL_RADIUS = 53

SUPERSAMPLE = 3
FRAME_DELAY = 0.025

HEARTBEAT_PERIOD = 2.0

MIN_HEART_SCALE = 1.15
MAX_HEART_SCALE = 1.30

SHIMMER_PERIOD = 2.8
SHIMMER_WIDTH = 8
SHIMMER_STRENGTH = 0.85

HEART_TEMPLATE = Image.open(
    Path(__file__).with_name("heart_outline.png")
).convert("RGBA").getchannel("A")

RECOVERY_START = 12.0

EFFECT_FADE_DURATION = 1.0
FINAL_SWELL_DURATION = 0.4
COLOR_FADE_DURATION = 0.8
REVERSE_MORPH_DURATION = 0.5
PUPIL_RECOVERY_DURATION = 1.4

# --------------------------------------------------
# Animation utilities
# --------------------------------------------------

def clamp(value):
    return max(0.0, min(1.0, value))


def smoothstep(value):

    value = clamp(value)

    return value * value * (3 - 2 * value)


def lerp(start, end, amount):

    return start + (end - start) * amount


def blend_color(start, end, amount):

    return tuple(
        int(lerp(a, b, amount))
        for a, b in zip(start, end)
    )


# --------------------------------------------------
# Alternating heartbeat
# --------------------------------------------------

def heartbeat_scale(elapsed, offset=0.0):

    period = HEARTBEAT_PERIOD
    half_period = period / 2

    phase = (elapsed + offset) % period

    if phase < half_period:

        pulse = math.sin(
            math.pi * phase / half_period
        ) ** 2

        return lerp(
            MIN_HEART_SCALE,
            MAX_HEART_SCALE,
            pulse
        )

    return MIN_HEART_SCALE


# --------------------------------------------------
# Four-point sparkle
# --------------------------------------------------

def draw_sparkle(draw, x, y, radius, brightness):

    if radius < 0.5:
        return

    inner = radius * 0.20

    points = [
        (x, y - radius),
        (x + inner, y - inner),
        (x + radius, y),
        (x + inner, y + inner),
        (x, y + radius),
        (x - inner, y + inner),
        (x - radius, y),
        (x - inner, y - inner),
    ]

    color = blend_color(
        HEART_COLOR,
        (255, 255, 255),
        brightness
    )

    draw.polygon(points, fill=color)


# --------------------------------------------------
# Pupil and heart renderer
# --------------------------------------------------

def draw_eye(
    pupil_radius=DEFAULT_PUPIL_RADIUS,
    morph=0.0,
    color_amount=0.0,
    heart_scale=1.0,
    shimmer_time=None,
    sparkle_time=None,
    eye_index=0,
    effect_strength=1.0,
):

    ss = SUPERSAMPLE

    w = WIDTH * ss
    h = HEIGHT * ss

    image = Image.new("RGB", (w, h), EYE_COLOR)

    mask = Image.new("L", (w, h), 0)
    mask_draw = ImageDraw.Draw(mask)

    cx = WIDTH / 2
    cy = HEIGHT / 2

    heart_size = HEART_SIZE * heart_scale

    # Create the circular pupil mask.
    circle_mask = Image.new("L", (w, h), 0)
    circle_draw = ImageDraw.Draw(circle_mask)

    circle_draw.ellipse(
        (
            (cx - pupil_radius) * ss,
            (cy - pupil_radius) * ss,
            (cx + pupil_radius) * ss,
            (cy + pupil_radius) * ss,
        ),
        fill=255,
    )

    # Resize the original heart silhouette,
    # preserving its aspect ratio.
    heart_width = round(heart_size * ss)

    heart_height = round(
        heart_width
        * HEART_TEMPLATE.height
        / HEART_TEMPLATE.width
    )

    heart = HEART_TEMPLATE.resize(
        (heart_width, heart_height),
        Image.Resampling.LANCZOS
    )

    heart_mask = Image.new("L", (w, h), 0)

    heart_mask.paste(
        heart,
        (
            round(cx * ss - heart_width / 2),
            round(cy * ss - heart_height / 2),
        )
    )

    # Transition from circular pupil to heart.
    mask = Image.blend(
        circle_mask,
        heart_mask,
        morph
    )

    pupil_color = blend_color(
        PUPIL_COLOR,
        HEART_COLOR,
        color_amount
    )

    image.paste(
        pupil_color,
        (0, 0, w, h),
        mask
    )

    # ----------------------------------------------
    # Diagonal shimmer
    # ----------------------------------------------

    if shimmer_time is not None:

        phase = (
            shimmer_time % SHIMMER_PERIOD
        ) / SHIMMER_PERIOD

        sweep = lerp(-110, 110, phase)

        shine_mask = Image.new("L", (w, h), 0)
        shine_draw = ImageDraw.Draw(shine_mask)

        # Soft diagonal band traveling across
        # the heart from left to right.

        shine_draw.line(
            (
                (cx + sweep - 55) * ss,
                (cy + 65) * ss,
                (cx + sweep + 55) * ss,
                (cy - 65) * ss,
            ),
            fill=int(255 * SHIMMER_STRENGTH * effect_strength
            ),
            width=SHIMMER_WIDTH * ss,
        )

        shine_mask = shine_mask.filter(
            ImageFilter.GaussianBlur(4 * ss)
        )

        # Keep the shimmer inside the heart.
        shine_mask = ImageChops.multiply(
            shine_mask,
            mask
        )

        image.paste(
            (255, 255, 255),
            (0, 0, w, h),
            shine_mask
        )

    # ----------------------------------------------
    # Twinkling four-point stars
    # ----------------------------------------------

    if sparkle_time is not None:

        draw = ImageDraw.Draw(image)

        stars = [
            (-0.27, 0.12, 5.5, 0.0),
            (0.26, -0.22, 6.5, 0.7),
            (-0.14, -0.33, 3.0, 1.4),
        ]

        for sx, sy, radius, offset in stars:

            if eye_index == 1:
                sx = -sx

            phase = (
                sparkle_time
                + offset
                + eye_index * 0.4
            )

            twinkle = (
                0.5 + 0.5 * math.sin(
                    phase * math.tau / 1.8
                )
            ) ** 4

            x = (cx + sx * heart_size) * ss
            y = (cy + sy * heart_size) * ss

            draw_sparkle(
                draw,
                x,
                y,
                radius * twinkle * ss * effect_strength,
                1.0,
            )

    image = image.resize(
        (WIDTH, HEIGHT),
        Image.Resampling.LANCZOS
    )

    # Preserve our verified OLED orientation.
    return image.rotate(180)


# --------------------------------------------------
# Expression choreography
# --------------------------------------------------

def render_recovery(eyes, elapsed):

    t = elapsed - RECOVERY_START

    radius = ENLARGED_PUPIL_RADIUS
    morph = 1.0
    color_amount = 1.0

    shimmer_time = None
    sparkle_time = None
    effect_strength = 0.0

    # Preserve the heartbeat phase from
    # the forward animation.

    pulse_time = elapsed - 3.2

    left_scale = heartbeat_scale(pulse_time)

    right_scale = heartbeat_scale(
        pulse_time,
        offset=HEARTBEAT_PERIOD / 2
    )

    fade_end = EFFECT_FADE_DURATION

    swell_end = (
        fade_end + FINAL_SWELL_DURATION
    )

    color_end = (
        swell_end + COLOR_FADE_DURATION
    )

    morph_end = (
        color_end + REVERSE_MORPH_DURATION
    )

    recovery_end = (
        morph_end + PUPIL_RECOVERY_DURATION
    )

    # 1. Gradually withdraw shimmer and sparkles.

    if t < fade_end:

        effect_strength = 1.0 - smoothstep(
            t / EFFECT_FADE_DURATION
        )

        shimmer_time = elapsed - 3.7
        sparkle_time = elapsed - 4.8

    # 2. Both hearts swell together.

    elif t < swell_end:

        progress = smoothstep(
            (t - fade_end)
            / FINAL_SWELL_DURATION
        )

        last_pulse = (
            RECOVERY_START + fade_end - 3.2
        )

        left_start = heartbeat_scale(
            last_pulse
        )

        right_start = heartbeat_scale(
            last_pulse,
            offset=HEARTBEAT_PERIOD / 2
        )

        left_scale = lerp(
            left_start,
            MAX_HEART_SCALE,
            progress
        )

        right_scale = lerp(
            right_start,
            MAX_HEART_SCALE,
            progress
        )

    # 3. Red hearts become black hearts.

    elif t < color_end:

        left_scale = MAX_HEART_SCALE
        right_scale = MAX_HEART_SCALE

        color_amount = 1.0 - smoothstep(
            (t - swell_end)
            / COLOR_FADE_DURATION
        )

    # 4. Black hearts become enlarged pupils.

    elif t < morph_end:

        left_scale = MAX_HEART_SCALE
        right_scale = MAX_HEART_SCALE

        color_amount = 0.0

        morph = 1.0 - smoothstep(
            (t - color_end)
            / REVERSE_MORPH_DURATION
        )

    # 5. Enlarged pupils return to normal.

    elif t < recovery_end:

        morph = 0.0
        color_amount = 0.0

        radius = lerp(
            ENLARGED_PUPIL_RADIUS,
            DEFAULT_PUPIL_RADIUS,
            smoothstep(
                (t - morph_end)
                / PUPIL_RECOVERY_DURATION
            )
        )

    # 6. Normal resting eyes.

    else:

        morph = 0.0
        color_amount = 0.0
        radius = DEFAULT_PUPIL_RADIUS

    left = draw_eye(
        pupil_radius=radius,
        morph=morph,
        color_amount=color_amount,
        heart_scale=left_scale,
        shimmer_time=shimmer_time,
        sparkle_time=sparkle_time,
        eye_index=0,
        effect_strength=effect_strength,
    )

    right = draw_eye(
        pupil_radius=radius,
        morph=morph,
        color_amount=color_amount,
        heart_scale=right_scale,
        shimmer_time=shimmer_time,
        sparkle_time=sparkle_time,
        eye_index=1,
        effect_strength=effect_strength,
    )

    show_frames(eyes, (left, right))


def render_expression(eyes, elapsed):

    if elapsed >= RECOVERY_START:
        render_recovery(eyes, elapsed)
        return
        
    radius = DEFAULT_PUPIL_RADIUS
    morph = 0.0
    color_amount = 0.0

    left_scale = 1.0
    right_scale = 1.0

    shimmer_time = None
    sparkle_time = None

    # 1. Default pupils.

    if elapsed < 0.7:

        pass

    # 2. Slow pupil enlargement.

    elif elapsed < 2.1:

        progress = smoothstep(
            (elapsed - 0.7) / 1.4
        )

        radius = lerp(
            DEFAULT_PUPIL_RADIUS,
            ENLARGED_PUPIL_RADIUS,
            progress
        )

    # 3. Slowly transform into black hearts.

    elif elapsed < 2.6:

        radius = ENLARGED_PUPIL_RADIUS

        morph = smoothstep(
            (elapsed - 2.1) / 0.5
        )

        left_scale = MAX_HEART_SCALE
        right_scale = MAX_HEART_SCALE

    # 4. Alternating heartbeat and color bloom.

    else:

        morph = 1.0

        heartbeat_time = elapsed - 2.6

        heartbeat_time = elapsed - 2.6
        settle_duration = 0.6

        if heartbeat_time < settle_duration:

            progress = smoothstep(
                heartbeat_time / settle_duration
            )

            left_scale = lerp(
                MAX_HEART_SCALE,
                MIN_HEART_SCALE,
                progress
            )

            right_scale = left_scale

        else:

            pulse_time = heartbeat_time - settle_duration

            left_scale = heartbeat_scale(
                pulse_time
            )

            right_scale = heartbeat_scale(
                pulse_time,
                offset=HEARTBEAT_PERIOD / 2
            )

        color_amount = smoothstep(
            (elapsed - 2.9) / 0.8
        )

        # 5. Introduce shimmer.

        if elapsed >= 3.7:

            shimmer_time = elapsed - 3.7

        # 6. Introduce four-point sparkles.

        if elapsed >= 4.8:

            sparkle_time = elapsed - 4.8

    left = draw_eye(
        pupil_radius=radius,
        morph=morph,
        color_amount=color_amount,
        heart_scale=left_scale,
        shimmer_time=shimmer_time,
        sparkle_time=sparkle_time,
        eye_index=0,
    )

    right = draw_eye(
        pupil_radius=radius,
        morph=morph,
        color_amount=color_amount,
        heart_scale=right_scale,
        shimmer_time=shimmer_time,
        sparkle_time=sparkle_time,
        eye_index=1,
    )

    show_frames(eyes, (left, right))



# --------------------------------------------------
# Hardware execution
# --------------------------------------------------

def main():

    eyes = []

    try:

        print("Waking Tomy's RGB eyes...")

        for config in EYES:
            eyes.append(EyeDisplay(config))

        print("V2.0 — Absolutely Smitten")
        print("Press Ctrl+C to stop.")

        start_time = time.monotonic()

        while True:

            frame_start = time.monotonic()

            elapsed = frame_start - start_time

            render_expression(eyes, elapsed)

            processing_time = (
                time.monotonic() - frame_start
            )

            time.sleep(
                max(0, FRAME_DELAY - processing_time)
            )

    except KeyboardInterrupt:

        print("\nTomy is regaining his composure...")

    finally:

        for eye in eyes:
            eye.close()

        lgpio.gpiochip_close(gpio)

        print("Tomy's heart eyes shut down safely.")


if __name__ == "__main__":
    main()
