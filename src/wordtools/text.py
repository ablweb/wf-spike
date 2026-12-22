"""Text helpers."""


def count_words(text):
    """Number of words in the text."""
    return len(text.split())


def truncate(text, n):
    """The first n characters of the text."""
    return text[:n]
