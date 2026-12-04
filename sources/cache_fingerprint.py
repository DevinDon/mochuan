#!/usr/bin/env python3
"""构建缓存指纹戳：产物旁挂 {out}.stamp，内容为输入与生成源码的 sha256。

判据 = sha256(排序后的 inputs 文件内容 + sources 文件内容 + salt 字符串)。
改源码、换上游资产或调子集参数都会让指纹变化，下一步自动重建，
不必再靠人工删 targets/cache 中间产物。

字体文件的 head 表带 created/modified 时间戳（fontTools 每次 save 都刷新），
与派生的 checkSumAdjustment 一起在算摘要前归零，否则幂等的原地重写会让指纹失效。
指纹只决定"跳不跳"，不写进产物本身，所以不改变任何交付文件的字节内容。

整批产出（如第 6 步交付 7 个文件）用一个戳覆盖多枚产物：out 传该批的代表产物，
stamp 显式传戳的落盘位置（一般放 cache 目录，免得交付目录多出旁挂文件）。
"""
import hashlib
import os
from pathlib import Path

_DIGESTS = {}                       # 绝对路径 -> ((mtime_ns, 大小), sha256)，复用避免重复读
# TrueType/OpenType 单字体 sfnt 签名；字体集合(ttcf)不解析，按原字节哈希。
_SFNT_TAGS = (b"\x00\x01\x00\x00", b"OTTO", b"true")


def _canonical(data):
    """把 head 表的 created/modified/checkSumAdjustment 归零后再参与哈希。

    head 布局：version@0, fontRevision@4, checkSumAdjustment@8, magicNumber@12,
    flags@16, unitsPerEm@18, created@20(8 字节), modified@28(8 字节)。
    """
    if len(data) < 36 or data[:4] not in _SFNT_TAGS:
        return data
    buf = bytearray(data)
    for i in range(int.from_bytes(buf[4:6], "big")):
        record = 12 + 16 * i
        if record + 16 > len(buf):
            break
        if bytes(buf[record:record + 4]) != b"head":
            continue
        offset = int.from_bytes(buf[record + 8:record + 12], "big")
        if offset + 36 > len(buf):
            break
        buf[record + 4:record + 8] = bytes(4)       # head 在表目录里的校验和（含时间戳）
        buf[offset + 8:offset + 12] = bytes(4)      # checkSumAdjustment
        buf[offset + 20:offset + 36] = bytes(16)    # created + modified
        break
    return bytes(buf)


def _digest(path):
    key = str(Path(path).resolve())
    st = os.stat(key)
    signature = (st.st_mtime_ns, st.st_size)
    cached = _DIGESTS.get(key)
    if cached is not None and cached[0] == signature:
        return cached[1]
    with open(key, "rb") as fp:
        data = fp.read()
    digest = hashlib.sha256(_canonical(data)).hexdigest()
    _DIGESTS[key] = (signature, digest)
    return digest


def fingerprint(inputs, sources, salt):
    """inputs 排序后参与哈希（集合语义）；sources 按声明顺序参与哈希。"""
    h = hashlib.sha256()
    for path in sorted(str(p) for p in inputs):
        h.update(b"in\0")
        h.update(Path(path).name.encode())
        h.update(b"\0")
        h.update(_digest(path).encode())
    for path in sources:
        h.update(b"src\0")
        h.update(Path(path).name.encode())
        h.update(b"\0")
        h.update(_digest(path).encode())
    h.update(b"salt\0")
    h.update(str(salt).encode())
    return h.hexdigest()


def stamp_path(out):
    return Path(f"{out}.stamp")


def _record_path(out, stamp):
    """戳缺省旁挂在产物边上；整批产出的戳位置由调用方显式给出。"""
    return Path(stamp) if stamp is not None else stamp_path(out)


def is_fresh(out, inputs, sources, salt, stamp=None):
    """产物与戳都在位，且戳记录的指纹等于当前指纹，才算可跳过。

    批量产出时 out 传该批的代表产物、stamp 传戳的落盘位置；
    整批产物是否齐全由调用方另行确认（单看戳判不出来）。
    """
    out = Path(out)
    record = _record_path(out, stamp)
    if not out.exists() or not record.exists():
        return False
    return record.read_text(encoding="utf-8").strip() == fingerprint(inputs, sources, salt)


def write_stamp(out, inputs, sources, salt, stamp=None):
    """产物生成成功后落戳，记录当时的输入/源码指纹。"""
    out = Path(out)
    record = _record_path(out, stamp)
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(fingerprint(inputs, sources, salt) + "\n", encoding="utf-8")
