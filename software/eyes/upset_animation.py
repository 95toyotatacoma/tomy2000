
"""
TOMY 2000 — V1.9
The Little Tantrum

Mildly offended, tantrum, pouting,
and emotional recovery.
"""

import time
import lgpio

from rgb_dual_eyes import (
    EYES,
    EyeDisplay,
    render,
    gpio,
)


FRAME_DELAY = 0.04

# Change to -1 if the angry eyelids
# slope in the wrong direction.
ANGER_DIRECTION = 1


# Keyframe properties:
#
# time
# left openness
# right openness
# left upper tilt
# right upper tilt
# pupil radius
# left lower lid
# right lower lid
# vertical gaze

KEYFRAMES = [

    # Neutral
    (0.00, 1.00, 1.00,   0,  0, 45,  0,  0, 0.00),
    (0.70, 1.00, 1.00,   0,  0, 45,  0,  0, 0.00),

    # Mildly offended
    (1.30, 0.65, 0.90,  -8,  5, 43,  0,  0, 0.00),
    (2.20, 0.65, 0.90,  -8,  5, 43,  0,  0, 0.00),

    # Little tantrum
    (2.60, 0.65, 0.65, -24, 24, 38,  0,  0, 0.00),
    (3.40, 0.65, 0.65, -24, 24, 38,  0,  0, 0.00),

    # Irritated eyelid twitch
    (3.50, 0.57, 0.62, -27, 24, 36,  0,  0, 0.00),
    (3.65, 0.65, 0.65, -24, 24, 38,  0,  0, 0.00),
    (4.10, 0.65, 0.65, -24, 24, 38,  0,  0, 0.00),

    # Soften into a pout
    (5.00, 1.00, 1.00,   0,  0, 50, 39, 39, 0.45),

    # Hold the pout
    (7.50, 1.00, 1.00,   0,  0, 50, 39, 39, 0.45),

    # Relax
    (8.20, 1.00, 1.00,   0,  0, 45,  0,  0, 0.00),

    # Deliberate blink
    (8.32, 0.00, 0.00,   0,  0, 45,  0,  0, 0.00),
    (8.42, 0.00, 0.00,   0,  0, 45,  0,  0, 0.00),

    # Return to neutral
    (8.75, 1.00, 1.00,   0,  0, 45,  0,  0, 0.00),
]


def smoothstep(value):

    value = max(0.0, min(1.0, value))

    return value * value * (3.0 - 2.0 * value)


def lerp(start, end, amount):

    return start + (end - start) * amount


def get_pose(elapsed):

    if elapsed <= KEYFRAMES[0][0]:
        return KEYFRAMES[0][1:]

    if elapsed >= KEYFRAMES[-1][0]:
        return KEYFRAMES[-1][1:]

    for index in range(len(KEYFRAMES) - 1):

        start = KEYFRAMES[index]
        end = KEYFRAMES[index + 1]

        if start[0] <= elapsed <= end[0]:

            duration = end[0] - start[0]

            progress = smoothstep(
                (elapsed - start[0]) / duration
            )

            return tuple(
                lerp(a, b, progress)
                for a, b in zip(start[1:], end[1:])
            )


def render_expression(eyes, elapsed):

    (
        left_open,
        right_open,
        left_tilt,
        right_tilt,
        pupil_radius,
        left_lower,
        right_lower,
        gaze_y,
    ) = get_pose(elapsed)

    render(
        eyes,
        x=0.0,
        y=gaze_y,
        left_openness=left_open,
        right_openness=right_open,
        pupil_radius=round(pupil_radius),
        left_lower_lid=round(left_lower),
        right_lower_lid=round(right_lower),
        left_upper_tilt=left_tilt * ANGER_DIRECTION,
        right_upper_tilt=right_tilt * ANGER_DIRECTION,
    )


def upset_expression(eyes):

    print("Tomy is mildly offended...")

    start_time = time.monotonic()

    duration = KEYFRAMES[-1][0]

    while True:

        frame_start = time.monotonic()

        elapsed = frame_start - start_time

        render_expression(
            eyes,
            min(elapsed, duration)
        )

        if elapsed >= duration:
            break

        processing_time = (
            time.monotonic() - frame_start
        )

        time.sleep(
            max(0.0, FRAME_DELAY - processing_time)
        )

    render(eyes)

    print("Tomy has regained his composure.")


def main():

    eyes = []

    try:

        print("Waking Tomy's RGB eyes...")

        for config in EYES:
            eyes.append(EyeDisplay(config))

        print("V1.9 — The Little Tantrum")

        upset_expression(eyes)

        print("Press Ctrl+C to exit.")

        while True:
            time.sleep(0.1)

    except KeyboardInterrupt:

        print("\nTomy is settling down...")

    finally:

        for eye in eyes:
            eye.close()

        lgpio.gpiochip_close(gpio)

        print("Tomy's RGB eyes shut down safely.")


if __name__ == "__main__":
    main()
