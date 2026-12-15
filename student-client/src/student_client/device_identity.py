import platform
import uuid


def new_device_id() -> str:
    return f"pc-{uuid.uuid4().hex}"


def local_device_name() -> str:
    return (platform.node() or "Student PC").strip()[:200]


def os_info() -> str:
    return f"{platform.system()} {platform.release()} ({platform.machine()})"[:255]
