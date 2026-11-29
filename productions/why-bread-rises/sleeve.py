"""Continue an edge-cropped sleeve with fabric from the same photographed arm."""
import numpy as np
from PIL import Image


def extend_sleeve(image, reach_pixels):
    """Return a right-entering arm and its new top inset, before any mirroring."""
    rgba = np.asarray(image.convert("RGBA"))
    height, width = rgba.shape[:2]
    # Join inside the photographed cloth, ahead of any antialiasing at the crop.
    join = int(width * 0.975)
    swatch = max(8, int(width * 0.09))
    padding = round(height * 0.18)
    out = Image.new("RGBA", (join + reach_pixels, height + 2 * padding))
    out.paste(image.crop((0, 0, join, height)), (0, padding))
    band = rgba[:, join - swatch:join + 1]
    solid = band[:, :, 3] >= 128
    if not solid.any(axis=0).all():
        raise ValueError("Use an arm asset with sleeve fabric crossing its outer edge.")
    top = solid.argmax(axis=0) - 1
    bottom = height - solid[::-1].argmax(axis=0) + 1
    # Reflect only the fabric swatch. Keep the arm's silhouette widening gently
    # toward the body regardless of the folds in the sampled source column.
    for offset in range(reach_pixels):
        col = abs((offset % (2 * swatch)) - swatch)
        widen = 1.0 - np.exp(-offset / (height * 0.9))
        y1 = padding + round(top[-1] - height * 0.07 * widen)
        y2 = padding + round(bottom[-1] + height * 0.09 * widen)
        strip = image.crop((join - swatch + col, int(top[col]), join - swatch + col + 1, int(bottom[col])))
        out.paste(strip.resize((1, y2 - y1), Image.Resampling.BILINEAR), (join + offset, y1))
    return out, padding
