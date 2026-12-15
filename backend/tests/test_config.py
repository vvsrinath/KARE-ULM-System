from app.core.config import Settings


def test_cors_origin_list_parses_csv():
    s = Settings(cors_origins="http://localhost:5173, http://127.0.0.1:5173")
    assert s.cors_origin_list == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_default_settings_are_local_safe():
    s = Settings(secret_key="test-secret")
    assert s.api_port == 8000
    assert s.database_url.startswith("sqlite")
