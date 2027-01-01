from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image


def test_page_image_is_a_png(client: TestClient) -> None:
    response = client.get("/page/3/image")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    image = Image.open(BytesIO(response.content))
    assert (image.format, image.size) == ("PNG", (800, 300))


def test_page_image_depends_only_on_id(client: TestClient) -> None:
    first = client.get("/page/3/image").content

    assert client.get("/page/3/image").content == first
    assert client.get("/page/4/image").content != first


def test_page_image_rejects_invalid_id(client: TestClient) -> None:
    assert client.get("/page/abc/image").status_code == 422
