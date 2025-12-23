# Utility functions for Bing Image Creator

import re
import random
import string


def remove_text_in_brackets(text: str) -> str:
    """Remove all text within brackets (including the brackets themselves)."""
    return re.sub(r'<[^>]+>', '', text)


def print_colored_text(text: str, color: str, bold: bool = True) -> None:
    """Print colored text to console."""
    color_mapping = {
        'black': '\033[30m',
        'blue': '\033[34m',
        'red': '\033[31m',
        'yellow': '\033[33m',
        'green': '\033[32m',
        'cyan': '\033[36m',
        'magenta': '\033[35m',
        'white': '\033[37m',
    }
    color_code = color_mapping.get(color.lower(), '')
    if bold:
        color_code += '\033[1m'
    reset_code = '\033[0m'
    print(color_code + text + reset_code)


def remove_middle_text(text: str, max_length: int, indicator: str = "___") -> str:
    """Remove excess characters from the middle of the text if its length exceeds the specified maximum."""
    if len(text) > max_length:
        excess_chars = len(text) - max_length
        chars_to_remove_from_middle = (excess_chars + 1) // 2
        start_index = (len(text) - max_length - chars_to_remove_from_middle) // 2
        end_index = start_index + max_length
        text = text[:start_index] + indicator + text[end_index:]
    return text


def sanitize_filename(filename: str, max_length: int = 196) -> str:
    """Sanitize the given filename to make it compatible across different operating systems."""
    valid_chars = set("-_.() %s%s" % (string.ascii_letters, string.digits))
    sanitized_filename = "".join(c if c in valid_chars else "_" for c in filename)
    sanitized_filename = remove_middle_text(sanitized_filename, max_length)
    sanitized_filename = sanitized_filename.strip("_")
    sanitized_filename = (
        sanitized_filename[-max_length:]
        if len(sanitized_filename) > max_length
        else sanitized_filename
    )
    if not sanitized_filename:
        random_string = "".join(
            random.choice(string.ascii_letters + string.digits) for _ in range(8)
        )
        sanitized_filename = f"unnamed_{random_string}"
    return sanitized_filename


def generate_random_string(length: int = 3) -> str:
    """Generate a random string of specified length."""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))
