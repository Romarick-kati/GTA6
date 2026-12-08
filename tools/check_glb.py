#!/usr/bin/env python3
"""Inspect a .glb for real-time game use (no dependencies). Usage: python3 tools/check_glb.py models/hero.glb"""
import json, struct, sys, os

def read_glb(path):
    b = open(path, "rb").read()
    if b[:4] != b"glTF":
        sys.exit("NOT a GLB file (bad magic)")
    ver, ln = struct.unpack_from("<II", b, 4)
    off, js, bins = 12, None, b""
    while off < len(b):
        cl, ct = struct.unpack_from("<II", b, off)
        chunk = b[off + 8: off + 8 + cl]
        if ct == 0x4E4F534A: js = json.loads(chunk.decode())
        elif ct == 0x004E4942: bins = chunk
        off += 8 + cl
    return b, js, bins

def img_size(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF: i += 1; continue
            m = data[i + 1]
            if m in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9]); return w, h
            i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    return None

def main(path):
    raw, j, bins = read_glb(path)
    acc = j.get("accessors", [])
    tris = 0; verts = 0; ymin, ymax = 1e9, -1e9
    for m in j.get("meshes", []):
        for p in m["primitives"]:
            a = p["attributes"]
            if "POSITION" in a:
                pa = acc[a["POSITION"]]; verts += pa["count"]
                if "min" in pa: ymin = min(ymin, pa["min"][1]); ymax = max(ymax, pa["max"][1])
            tris += (acc[p["indices"]]["count"] if "indices" in p else acc[a["POSITION"]]["count"]) // 3
    skins = j.get("skins", []); joints = sum(len(s["joints"]) for s in skins)
    anims = []
    for an in j.get("animations", []):
        dur = max((acc[s["input"]].get("max", [0])[0] for s in an["samplers"]), default=0)
        anims.append("%s (%.2fs)" % (an.get("name", "?"), dur))
    imgs = []
    for im in j.get("images", []):
        if "bufferView" in im:
            bv = j["bufferViews"][im["bufferView"]]
            sz = img_size(bins[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]])
            imgs.append(sz or ("?", "?"))
        else:
            imgs.append(("external", im.get("uri", "")))
    mb = os.path.getsize(path) / 1e6
    print("File        : %s  (%.1f MB)" % (path, mb))
    print("Triangles   : %d   Vertices: %d" % (tris, verts))
    print("Skeleton    : %s (%d joints)" % ("YES" if skins else "NO", joints))
    print("Animations  : %s" % (", ".join(anims) if anims else "none in this file"))
    print("Materials   : %d   Textures: %s" % (len(j.get("materials", [])), ", ".join("%sx%s" % t for t in imgs) or "none"))
    if ymax > ymin: print("Raw height  : %.2f units (the game rescales it to about 31 units automatically)" % (ymax - ymin))
    warn = []
    if tris > 40000: warn.append("more than 40k triangles - heavy for phones (aim for 10-25k)")
    if any(isinstance(t[0], int) and max(t) > 2048 for t in imgs): warn.append("a texture is larger than 2048 px - use 2K or less on phones")
    if mb > 20: warn.append("file is over 20 MB - slow to download on mobile data")
    if not skins: warn.append("no skeleton: the game can show it but it will not animate (use the rigged file)")
    print("Verdict     : " + ("OK for real-time use" if not warn else "WARNINGS"))
    for w in warn: print("  - " + w)

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
