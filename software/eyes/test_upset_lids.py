
"""TOMY V1.9 — Upper eyelid geometry diagnostic."""

import time
import lgpio

from rgb_dual_eyes import (
    EYES,
    EyeDisplay,
    render,
    gpio,
)


def main():
    eyes = []

    try:
        for config in EYES:
            eyes.append(EyeDisplay(config))

        print("1. Default eyes")
        render(eyes)
        time.sleep(2)

        print("2. Upper eyelids — mild angle")
        render(
            eyes,
            openness=0.80,
            left_upper_tilt=-12,
            right_upper_tilt=12,
        )
        time.sleep(4)

        print("3. Upper eyelids — pronounced angle")
        render(
            eyes,
            openness=0.65,
            left_upper_tilt=-24,
            right_upper_tilt=24,
            pupil_radius=38,
        )
        time.sleep(4)

        print("4. Opposite upper eyelid angles")
        render(
            eyes,
            openness=0.65,
            left_upper_tilt=24,
            right_upper_tilt=-24,
            pupil_radius=38,
        )
        time.sleep(4)

        print("5. Lower eyelids only")
        render(
            eyes,
            left_lower_lid=25,
            right_lower_lid=25,
        )
        time.sleep(4)

        print("6. Pouting...")
        render(
            eyes,
            x=0.0,
            y=0.45,
            openness=1.0,
            pupil_radius=50,
            left_lower_lid=39,
            right_lower_lid=39,
            left_upper_tilt=0,
            right_upper_tilt=0,
        )
        time.sleep(5)

        print("7. Return to default")
        render(eyes)
        time.sleep(2)

    except KeyboardInterrupt:
        pass

    finally:
        for eye in eyes:
            eye.close()

        lgpio.gpiochip_close(gpio)


if __name__ == "__main__":
    main()
