def video_size(width, height):
    """Even video dimensions for the encoder and landmark cache."""
    scale = min(1., 1280 / max(width, height))
    return tuple(2 * int(x * scale / 2) for x in (width, height))
