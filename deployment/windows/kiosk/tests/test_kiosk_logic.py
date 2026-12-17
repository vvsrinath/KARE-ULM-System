import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kiosk_logic import normalize_edition, plan_kiosk


def test_normalize_edition_variants():
    assert normalize_edition("Windows 11 Education") == "education"
    assert normalize_edition("Microsoft Windows 10 Enterprise") == "enterprise"
    assert normalize_edition("Windows 11 Pro") == "pro"
    assert normalize_edition("Windows 10 Home Single Language") == "home"
    assert normalize_edition("Microsoft Windows Server 2022 Datacenter") == "server"
    assert normalize_edition("") == "unknown"
    assert normalize_edition(None) == "unknown"
    assert normalize_edition("Something Else") == "unknown"


def test_education_and_enterprise_use_shell_launcher():
    for caption in ("Windows 11 Education", "Windows 10 Enterprise", "Microsoft Windows Server 2022"):
        plan = plan_kiosk(caption)
        assert plan["mode"] == "shell_launcher", plan
        assert plan["supported"] is True
        assert plan["requires_admin"] is True
        assert any("student account" in s for s in plan["steps"])
        assert any("rollback" in s.lower() for s in plan["steps"])


def test_allowlist_adds_applocker_step():
    plan = plan_kiosk("Windows 11 Education", allowlist=["C:\\Apps\\MATLAB.exe"])
    assert any("AppLocker" in s for s in plan["steps"])
    assert plan["allowlist"] == ["C:\\Apps\\MATLAB.exe"]


def test_pro_unpackaged_is_app_only_with_warning():
    plan = plan_kiosk("Windows 11 Pro")
    assert plan["mode"] == "app_only"
    assert plan["supported"] is False
    assert plan["requires_admin"] is False
    assert plan["warnings"]
    assert not any("custom shell" in s.lower() for s in plan["steps"])


def test_pro_packaged_with_assigned_access_supported():
    plan = plan_kiosk("Windows 11 Pro", packaged=True, assigned_access_available=True)
    assert plan["mode"] == "shell_launcher"
    assert plan["supported"] is True


def test_home_and_unknown_never_force_kiosk():
    for caption in ("Windows 11 Home", "Mystery OS", ""):
        plan = plan_kiosk(caption)
        assert plan["mode"] == "app_only", plan
        assert plan["supported"] is False
        assert plan["requires_admin"] is False
        assert not any("custom shell" in s.lower() for s in plan["steps"])


def test_shell_launcher_unavailable_adds_fallback_step():
    plan = plan_kiosk("Windows 11 Education", shell_launcher_available=False)
    assert plan["mode"] == "shell_launcher"
    assert any("fall back" in s.lower() for s in plan["steps"])
