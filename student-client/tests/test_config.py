import pytest

from student_client.config import (
    ClientConfig,
    ConfigError,
    build_server_url,
    config_path,
    load_config,
    normalize_server_url,
    save_config,
    split_server_url,
)


def test_normalize_server_url_adds_http_and_removes_slash():
    assert normalize_server_url("  lab-pc:8000/  ") == "http://lab-pc:8000"
    assert normalize_server_url("https://10.0.0.5:8443/api/") == "https://10.0.0.5:8443/api"


def test_normalize_server_url_rejects_bad_values():
    with pytest.raises(ConfigError):
        normalize_server_url("ftp://lab-pc")
    with pytest.raises(ConfigError):
        normalize_server_url("not a server")


def test_build_and_split_server_url_roundtrip():
    url = build_server_url("lab-pc", 8000)
    assert url == "http://lab-pc:8000"
    assert split_server_url(url) == ("lab-pc", 8000, False)


def test_config_roundtrip_with_env_override(tmp_path, monkeypatch):
    target = tmp_path / "nested" / "student-client.json"
    monkeypatch.setenv("KARE_ULM_STUDENT_CONFIG", str(target))

    assert config_path() == target
    config = ClientConfig(
        server_url="lab-pc:8000",
        device_id="pc-test-device-0009",
        device_name="Test Lab PC",
        lab_id="lab-01",
    )
    saved = save_config(config)
    assert saved == target
    assert target.exists()

    loaded = load_config(target)
    assert loaded.server_url == "http://lab-pc:8000"
    assert loaded.device_id == "pc-test-device-0009"
    assert loaded.device_name == "Test Lab PC"
    assert loaded.lab_id == "lab-01"


def test_invalid_json_is_reported(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not-json", encoding="utf-8")
    with pytest.raises(ConfigError, match="not valid JSON"):
        load_config(bad)
