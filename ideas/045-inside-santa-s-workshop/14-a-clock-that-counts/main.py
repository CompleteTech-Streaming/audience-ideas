#!/usr/bin/env python3
"""A little clock in Santa's workshop, counting down to Christmas Eve."""

import argparse
from datetime import datetime
import math
import sys
import time

RESET = "\033[0m"
GOLD = "\033[38;5;221m"
RED = "\033[38;5;167m"
GREEN = "\033[38;5;108m"
CREAM = "\033[38;5;230m"
DIM = "\033[38;5;137m"


def hours_until_christmas_eve(now):
    """Whole hours remaining, rounded up, to the next December 24."""
    target = datetime(now.year, 12, 24, tzinfo=now.tzinfo)
    if now >= target:
        target = datetime(now.year + 1, 12, 24, tzinfo=now.tzinfo)
    return math.ceil((target - now).total_seconds() / 3600)


def picture(now, tick=0):
    hours = hours_until_christmas_eve(now)
    sparkle = "✦" if tick % 2 == 0 else "✧"
    return "\n".join([
        f"{DIM}  ·  ✧       S A N T A ' S   W O R K S H O P       ·{RESET}",
        f"{GREEN}  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{RESET}",
        f"{CREAM}       {sparkle}                           ✧{RESET}",
        f"{GOLD}                  ╭──────────────╮{RESET}     {RED}  /\\{RESET}",
        f"{GOLD}                  │  NORTH POLE  │{RESET}     {GREEN} /  \\{RESET}",
        f"{GOLD}              ╭───┴──────────────┴───╮{RESET}  {GREEN}/ ✦  \\{RESET}",
        f"{GOLD}              │   CHRISTMAS EVE      │{RESET} {GREEN}/______\\{RESET}",
        f"{GOLD}              │                      │{RESET}    {DIM}││{RESET}",
        f"{GOLD}              │{CREAM}     {hours:>5} HOURS      {GOLD}│{RESET}    {DIM}││{RESET}",
        f"{GOLD}              │{CREAM}       to go          {GOLD}│{RESET}",
        f"{GOLD}              ╰──────────┬───────────╯{RESET}  {RED}╭─┼─╮{RESET}",
        f"{DIM}                         │              {RED}│ + │{RESET}",
        f"{DIM}                    ─────┴─────         {RED}╰───╯{RESET}",
        f"{GREEN}  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{RESET}",
        f"{CREAM}    The elves are getting everything ready!  {sparkle}{RESET}",
        f"{DIM}            Countdown to December 24 at midnight{RESET}",
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one picture and exit")
    args = parser.parse_args()
    if args.once:
        print(picture(datetime.now()))
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        tick = 0
        while True:
            sys.stdout.write("\033[H" + picture(datetime.now(), tick) + "\n")
            sys.stdout.flush()
            tick += 1
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h\033[0m\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
