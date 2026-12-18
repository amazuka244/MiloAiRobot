"""MODULE ota — phát hành firmware cho robot tự nâng cấp.
Đặt firmware.bin + firmware_version.txt cạnh run.py.
Version trong file phải khớp FIRMWARE_VERSION trong code của .bin đó,
và chỉ robot có bản CŨ HƠN mới tự cập nhật.
"""
import os

from . import config


def version():
    vf = os.path.join(config.HERE, "firmware_version.txt")
    bf = os.path.join(config.HERE, "firmware.bin")
    if not (os.path.exists(vf) and os.path.exists(bf)):
        return None
    return open(vf).read().strip()


def binary():
    bf = os.path.join(config.HERE, "firmware.bin")
    if not os.path.exists(bf):
        return None
    return open(bf, "rb").read()
