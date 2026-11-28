"""Validate Minecraft Java server-icon.png dimensions and PNG chunk integrity."""
from __future__ import annotations
import argparse, json, struct, sys, zlib
from pathlib import Path
from typing import Any
SIGNATURE=b"\x89PNG\r\n\x1a\n"
CRITICAL={b"IHDR",b"PLTE",b"IDAT",b"IEND"}
class PNGError(ValueError): pass

def inspect_png(path:str|Path)->dict[str,Any]:
    p=Path(path); file_size=p.stat().st_size
    try: f=p.open("rb")
    except OSError: raise
    with f:
        if f.read(8)!=SIGNATURE: raise PNGError("invalid PNG signature")
        offset=8; width=height=None; seen_ihdr=False; seen_idat=False; idat_ended=False; seen_iend=False; chunks=0
        while True:
            raw=f.read(8)
            if len(raw)!=8: raise PNGError("truncated chunk header or missing IEND")
            length,kind=struct.unpack(">I4s",raw); chunks+=1
            if kind==b"IHDR":
                if seen_ihdr or chunks!=1: raise PNGError("IHDR must appear exactly once as the first chunk")
                if length!=13: raise PNGError("IHDR chunk must contain 13 bytes")
                data=f.read(length)
                if len(data)!=length: raise PNGError("truncated IHDR data")
                width,height,depth,color,compression,filter_method,interlace=struct.unpack(">IIBBBBB",data)
                seen_ihdr=True
                crc=zlib.crc32(kind); crc=zlib.crc32(data,crc)&0xffffffff
            else:
                if not seen_ihdr: raise PNGError("IHDR is missing")
                if kind==b"IDAT":
                    if idat_ended: raise PNGError("IDAT chunks must be consecutive")
                    seen_idat=True
                elif seen_idat: idat_ended=True
                if kind==b"IEND" and length!=0: raise PNGError("IEND chunk must be empty")
                crc=zlib.crc32(kind); remaining=length
                while remaining:
                    block=f.read(min(65536,remaining))
                    if not block: raise PNGError(f"truncated {kind.decode('ascii','replace')} chunk data")
                    crc=zlib.crc32(block,crc); remaining-=len(block)
                crc &= 0xffffffff
            stored=f.read(4)
            if len(stored)!=4: raise PNGError("truncated chunk CRC")
            expected=struct.unpack(">I",stored)[0]
            if crc!=expected: raise PNGError(f"CRC mismatch in {kind.decode('ascii','replace')} chunk")
            offset+=12+length
            if kind not in CRITICAL and kind[:1].isupper(): raise PNGError(f"unknown critical chunk {kind!r}")
            if kind==b"IDAT" and not seen_ihdr: raise PNGError("IDAT appeared before IHDR")
            if kind==b"IEND":
                if not seen_idat: raise PNGError("PNG has no IDAT image data")
                seen_iend=True
                if f.read(1): raise PNGError("trailing bytes after IEND")
                break
        if not seen_iend: raise PNGError("IEND is missing")
        if width!=64 or height!=64:
            return {"path":str(p),"size_bytes":file_size,"width":width,"height":height,"chunks":chunks,"valid_png_structure":True,"minecraft_icon_size":False,"issues":[f"dimensions are {width}x{height}; expected 64x64"]}
        return {"path":str(p),"size_bytes":file_size,"width":width,"height":height,"chunks":chunks,"valid_png_structure":True,"minecraft_icon_size":True,"issues":[]}

def main(argv:list[str]|None=None)->int:
    p=argparse.ArgumentParser(description="Check a Minecraft server-icon.png without modifying it.")
    p.add_argument("image",help="PNG file to validate")
    p.add_argument("--format",choices=("text","json"),default="text")
    a=p.parse_args(argv)
    try: result=inspect_png(a.image)
    except (OSError,PNGError) as e:
        if a.format=="json": print(json.dumps({"path":a.image,"valid_png_structure":False,"minecraft_icon_size":False,"issues":[str(e)]},ensure_ascii=True,indent=2))
        else: print(f"invalid: {e}",file=sys.stderr)
        return 1
    if a.format=="json": print(json.dumps(result,ensure_ascii=True,indent=2))
    else:
        print(f"PNG {result['width']}x{result['height']}; {result['size_bytes']} bytes; {result['chunks']} chunks")
        print("Minecraft server icon size: " + ("valid" if result["minecraft_icon_size"] else "invalid (expected 64x64)"))
        for issue in result["issues"]: print("issue: "+issue)
    return 0 if result["minecraft_icon_size"] else 1
if __name__=="__main__": raise SystemExit(main())
