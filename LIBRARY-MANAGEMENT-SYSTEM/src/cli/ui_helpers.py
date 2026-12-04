import os
import sys
from datetime import datetime
from typing import List, Dict, Any, Callable, Optional


class Colors:
    """ANSI color codes with automatic terminal detection."""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"

    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    GRAY = "\033[90m"

    _enabled = True

    @classmethod
    def disable(cls):
        cls.RESET = ""
        cls.BOLD = ""
        cls.UNDERLINE = ""
        cls.RED = ""
        cls.GREEN = ""
        cls.YELLOW = ""
        cls.BLUE = ""
        cls.MAGENTA = ""
        cls.CYAN = ""
        cls.WHITE = ""
        cls.GRAY = ""
        cls._enabled = False


if os.name == "nt":
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        kernel32.GetConsoleMode(handle, ctypes.byref(mode))
        kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


def colorize(text: str, color: str) -> str:
    """Return text wrapped in color code if enabled."""
    return f"{color}{text}{Colors.RESET}"


def clear_screen() -> None:
    """Clear terminal screen cross-platform."""
    os.system("cls" if os.name == "nt" else "clear")


def print_header(title: str, subtitle: Optional[str] = None) -> None:
    """Print an eye-catching branded banner."""
    width = 76
    print("\n" + colorize("═" * width, Colors.CYAN))
    print(colorize(f"   🏛  CAMPUSSOLVE - {title.upper()}", Colors.BOLD + Colors.CYAN))
    if subtitle:
        print(colorize(f"   {subtitle}", Colors.GRAY))
    print(colorize("═" * width, Colors.CYAN) + "\n")


def print_section(title: str) -> None:
    """Print section divider."""
    print("\n" + colorize(f"► {title.upper()}", Colors.BOLD + Colors.YELLOW))
    print(colorize("─" * (len(title) + 4), Colors.GRAY))


def print_success(message: str) -> None:
    print(f"\n{colorize(' ✔ SUCCESS: ', Colors.BOLD + Colors.GREEN)} {message}")


def print_error(message: str) -> None:
    print(f"\n{colorize(' ✖ ERROR: ', Colors.BOLD + Colors.RED)} {message}")


def print_warning(message: str) -> None:
    print(f"\n{colorize(' ⚠ WARNING: ', Colors.BOLD + Colors.YELLOW)} {message}")


def print_info(message: str) -> None:
    print(f"{colorize(' ℹ INFO: ', Colors.CYAN)} {message}")


def prompt_str(
    prompt_text: str,
    validator: Optional[Callable[[str], Any]] = None,
    default: Optional[str] = None,
    allow_empty: bool = False,
) -> str:
    """Defensively prompt user for string until valid."""
    suffix = f" [{default}]" if default is not None else ""
    while True:
        try:
            raw = input(f"{colorize(prompt_text + suffix + ': ', Colors.BOLD + Colors.WHITE)}").strip()
            if not raw and default is not None:
                return default
            if not raw and allow_empty:
                return ""
            if not raw and not allow_empty:
                print_error("Input cannot be empty. Please provide a value.")
                continue

            if validator:
                return validator(raw)
            return raw
        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled by user.")
            raise
        except Exception as e:
            print_error(str(e))


def prompt_int(
    prompt_text: str,
    min_val: int = 1,
    max_val: int = 10000,
    default: Optional[int] = None,
) -> int:
    """Prompt user for integer within range."""
    suffix = f" [{default}]" if default is not None else ""
    while True:
        try:
            raw = input(f"{colorize(prompt_text + suffix + ': ', Colors.BOLD + Colors.WHITE)}").strip()
            if not raw and default is not None:
                return default
            val = int(raw)
            if val < min_val or val > max_val:
                print_error(f"Value must be between {min_val} and {max_val}.")
                continue
            return val
        except ValueError:
            print_error("Please enter a valid whole number.")
        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled by user.")
            raise


def prompt_choice(
    prompt_text: str,
    options: List[str],
    default_idx: Optional[int] = None,
) -> str:
    """Display numbered list of choices and prompt user for selection."""
    print(f"\n{colorize(prompt_text, Colors.BOLD + Colors.WHITE)}")
    for idx, opt in enumerate(options, start=1):
        def_tag = " (default)" if default_idx == idx else ""
        print(f"  {colorize(f'[{idx}]', Colors.CYAN)} {opt}{def_tag}")

    while True:
        try:
            raw = input(f"{colorize('Enter selection (1-' + str(len(options)) + '): ', Colors.BOLD)}").strip()
            if not raw and default_idx is not None:
                return options[default_idx - 1]
            if raw.isdigit():
                choice = int(raw)
                if 1 <= choice <= len(options):
                    return options[choice - 1]
            print_error(f"Please enter a number between 1 and {len(options)}.")
        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled by user.")
            raise


def prompt_confirm(prompt_text: str, default: bool = True) -> bool:
    """Prompt user for Yes/No confirmation."""
    def_str = "Y/n" if default else "y/N"
    while True:
        try:
            raw = input(f"{colorize(prompt_text + f' ({def_str}): ', Colors.YELLOW)}").strip().lower()
            if not raw:
                return default
            if raw in ["y", "yes"]:
                return True
            if raw in ["n", "no"]:
                return False
            print_error("Please enter 'y' for Yes or 'n' for No.")
        except (KeyboardInterrupt, EOFError):
            return False


def print_paginated_table(
    headers: List[str],
    rows: List[List[str]],
    page_size: int = 8,
    title: Optional[str] = None,
) -> None:
    """
    Renders formatted ASCII table with fixed widths, column separators,
    and interactive pagination breaks.
    """
    if not rows:
        print_info("No records found matching criteria.")
        return

    col_widths = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            col_widths[idx] = max(col_widths[idx], len(str(cell)))

    col_widths = [w + 2 for w in col_widths]

    def format_row(cells: List[str], fill_char: str = " ", sep: str = "│") -> str:
        formatted_cells = [f"{str(cell):<{col_widths[i]}}" for i, cell in enumerate(cells)]
        return f"{sep}" + f"{sep}".join(formatted_cells) + f"{sep}"

    def get_divider(left: str, mid: str, right: str, cross: str) -> str:
        segments = [cross * w for w in col_widths]
        return f"{left}" + f"{mid}".join(segments) + f"{right}"

    top_border = get_divider("┌", "┬", "┐", "─")
    header_sep = get_divider("├", "┼", "┤", "─")
    bot_border = get_divider("└", "┴", "┘", "─")

    total_pages = (len(rows) + page_size - 1) // page_size
    current_page = 0

    while True:
        if title:
            print_section(f"{title} (Page {current_page + 1}/{total_pages} - Total: {len(rows)})")

        print(colorize(top_border, Colors.CYAN))
        print(colorize(format_row(headers), Colors.BOLD + Colors.CYAN))
        print(colorize(header_sep, Colors.CYAN))

        start_idx = current_page * page_size
        end_idx = min(start_idx + page_size, len(rows))
        page_rows = rows[start_idx:end_idx]

        for r in page_rows:
            print(format_row(r))

        print(colorize(bot_border, Colors.CYAN))

        if total_pages <= 1:
            break

        print(
            colorize(
                f"[N]ext Page | [P]revious Page | [A]ll Records | [E]xit Table View",
                Colors.GRAY,
            )
        )
        choice = input(colorize("Navigation choice: ", Colors.BOLD)).strip().lower()

        if choice in ["n", "next"] and current_page < total_pages - 1:
            current_page += 1
        elif choice in ["p", "prev"] and current_page > 0:
            current_page -= 1
        elif choice in ["a", "all"]:
            for r in rows[end_idx:]:
                print(format_row(r))
            print(colorize(bot_border, Colors.CYAN))
            break
        elif choice in ["e", "q", "exit", "quit", ""]:
            break
