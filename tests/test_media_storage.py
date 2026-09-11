from pathlib import Path

from app.utils.upload import ensure_upload_directories, media_url_for_path


def test_media_url_for_configured_upload_folder(tmp_path, monkeypatch):
    monkeypatch.setattr("app.utils.upload.settings.UPLOAD.UPLOAD_FOLDER", str(tmp_path))
    saved_file = tmp_path / "images" / "profile" / "avatar.webp"
    saved_file.parent.mkdir(parents=True)
    saved_file.write_bytes(b"image")

    assert media_url_for_path(str(saved_file)) == "/media/images/profile/avatar.webp"


def test_ensure_upload_directories_creates_known_media_tree(tmp_path):
    ensure_upload_directories(str(tmp_path))

    assert (tmp_path / "images" / "profile").is_dir()
    assert (tmp_path / "images" / "projects").is_dir()
    assert (tmp_path / "images" / "blog").is_dir()
    assert (tmp_path / "images" / "testimonials").is_dir()
    assert (tmp_path / "images" / "certifications").is_dir()
    assert (tmp_path / "documents").is_dir()


def test_media_route_serves_configured_upload_folder(client, tmp_path, monkeypatch):
    monkeypatch.setattr("app.routes.resolve_upload_folder", lambda: str(tmp_path))
    media_file = tmp_path / "documents" / "resume.txt"
    media_file.parent.mkdir(parents=True)
    media_file.write_text("resume", encoding="utf-8")

    response = client.get("/media/documents/resume.txt")

    assert response.status_code == 200
    assert response.data == b"resume"


def test_media_route_rejects_path_traversal(client, tmp_path, monkeypatch):
    monkeypatch.setattr("app.routes.resolve_upload_folder", lambda: str(tmp_path))
    secret = Path(tmp_path).parent / "secret.txt"
    secret.write_text("secret", encoding="utf-8")

    response = client.get("/media/../secret.txt")

    assert response.status_code == 404
