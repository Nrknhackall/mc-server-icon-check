from __future__ import annotations
import json,struct,sys,tempfile,unittest,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mc_server_icon_check import PNGError,inspect_png

def chunk(kind:bytes,data:bytes)->bytes:
 return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
def png(width=64,height=64)->bytes:
 ihdr=struct.pack(">IIBBBBB",width,height,8,6,0,0,0)
 return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IDAT",b"synthetic image payload")+chunk(b"IEND",b"")
class PNGTests(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory(prefix="server icon "); self.path=Path(self.tmp.name)/"server-icon.png"
 def tearDown(self): self.tmp.cleanup()
 def put(self,data): self.path.write_bytes(data)
 def test_valid_64_icon(self):
  self.put(png()); r=inspect_png(self.path); self.assertTrue(r["minecraft_icon_size"]); self.assertEqual((r["width"],r["height"]),(64,64))
 def test_wrong_dimensions_are_structurally_valid_but_not_icon(self):
  self.put(png(128,64)); r=inspect_png(self.path); self.assertTrue(r["valid_png_structure"]); self.assertFalse(r["minecraft_icon_size"])
 def test_bad_signature(self):
  self.put(b"not png")
  with self.assertRaisesRegex(PNGError,"signature"): inspect_png(self.path)
 def test_crc_mismatch(self):
  data=bytearray(png()); data[29]^=1; self.put(data)
  with self.assertRaisesRegex(PNGError,"CRC"): inspect_png(self.path)
 def test_missing_iend_or_truncated(self):
  self.put(png()[:-12])
  with self.assertRaises(PNGError): inspect_png(self.path)
 def test_trailing_bytes(self):
  self.put(png()+b"tail")
  with self.assertRaisesRegex(PNGError,"trailing"): inspect_png(self.path)
 def test_missing_idat(self):
  ihdr=struct.pack(">IIBBBBB",64,64,8,6,0,0,0)
  self.put(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IEND",b""))
  with self.assertRaisesRegex(PNGError,"IDAT"): inspect_png(self.path)
 def test_duplicate_ihdr(self):
  ihdr=struct.pack(">IIBBBBB",64,64,8,6,0,0,0)
  self.put(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IHDR",ihdr))
  with self.assertRaisesRegex(PNGError,"IHDR"): inspect_png(self.path)
 def test_cli_json_failure_exit_one(self):
  self.put(png(32,32)); script=str(Path(__file__).resolve().parents[1]/"mc_server_icon_check.py")
  p=__import__("subprocess").run([sys.executable,script,str(self.path),"--format","json"],capture_output=True,text=True,encoding="utf-8")
  self.assertEqual(p.returncode,1); self.assertFalse(json.loads(p.stdout)["minecraft_icon_size"])
 def test_cli_corrupt_file_json_exit_one(self):
  self.put(b"bad"); script=str(Path(__file__).resolve().parents[1]/"mc_server_icon_check.py")
  p=__import__("subprocess").run([sys.executable,script,str(self.path),"--format","json"],capture_output=True,text=True,encoding="utf-8")
  self.assertEqual(p.returncode,1); self.assertFalse(json.loads(p.stdout)["valid_png_structure"])
 def test_read_only(self):
  data=png(); self.put(data); inspect_png(self.path); self.assertEqual(self.path.read_bytes(),data)
