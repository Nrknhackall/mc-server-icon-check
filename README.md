# mc-server-icon-check

Check a Minecraft Java server icon image for basic PNG structure and the required 64×64 dimensions. The checker validates chunk boundaries, CRCs, required IHDR/IDAT/IEND chunks, and trailing bytes. It does not modify the image or send it anywhere.

```powershell
py .\mc_server_icon_check.py C:\minecraft\server\server-icon.png
py .\mc_server_icon_check.py C:\minecraft\server\server-icon.png --format json
```

A server icon is a `server-icon.png` file in the server working directory and is displayed at 64×64 pixels in the Java server list. See the [Minecraft server list reference](https://minecraft.wiki/w/Server_list). This tool checks PNG container integrity and dimensions; it does not decompress or decode pixel data, so it cannot guarantee that every renderer accepts the image payload.

Exit codes: `0` valid PNG structure and 64×64 dimensions, `1` invalid structure or dimensions. Requires Python 3.10+; no third-party dependencies.

Test with:

```powershell
py -m unittest discover -s tests -v
```

MIT License. See [LICENSE](LICENSE).
