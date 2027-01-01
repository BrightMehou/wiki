"""Bannière d'une page : aléatoire, mais toujours identique pour un même ID."""

import random
from io import BytesIO

from fastapi import APIRouter, Response
from PIL import Image, ImageDraw

WIDTH, HEIGHT = 800, 300
PALETTE = [
    (255, 89, 94),
    (255, 202, 58),
    (138, 201, 38),
    (25, 130, 196),
    (106, 76, 147),
    (255, 146, 76),
]


def draw_banner(seed: int) -> bytes:
    """Dessine des cercles colorés sur un fond sombre et retourne un PNG."""
    rng = random.Random(seed)

    background = (rng.randint(15, 45), rng.randint(15, 45), rng.randint(30, 65))
    image = Image.new("RGB", (WIDTH, HEIGHT), background)
    # Le mode RGBA sur une image RGB mélange les couleurs au lieu de les remplacer.
    draw = ImageDraw.Draw(image, "RGBA")

    for _ in range(15):
        color = (*rng.choice(PALETTE), rng.randint(50, 160))
        x = rng.randint(-100, WIDTH)
        y = rng.randint(-100, HEIGHT)
        size = rng.randint(40, 220)
        draw.ellipse([x, y, x + size, y + size], fill=color)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


image_router = APIRouter(prefix="/page", tags=["page"])


@image_router.get("/{page_id}/image", response_class=Response)
def get_page_image(page_id: int) -> Response:
    """Route générative : dessine une bannière décorative à partir de l'ID."""
    # Volontairement sans accès à la base : l'ID sert seulement de graine, donc
    # une page inexistante reçoit aussi une bannière au lieu d'une 404.
    return Response(
        content=draw_banner(page_id),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )
