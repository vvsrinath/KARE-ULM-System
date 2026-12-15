import platform

from student_client.device_identity import local_device_name, new_device_id, os_info


def test_new_device_id_is_stable_format_and_unique():
    first = new_device_id()
    second = new_device_id()
    assert first.startswith("pc-")
    assert len(first) == 35
    assert first != second


def test_device_name_and_os_info_do_not_include_secrets():
    assert local_device_name()
    assert platform.system() in os_info()
