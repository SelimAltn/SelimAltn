"""Builds assets/banner.svg. Run by hand when the name or tagline changes."""
import base64
import pathlib

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
font = base64.b64encode((ASSETS / "archivo-subset.woff2").read_bytes()).decode()

# Zebra crossing: stripes converge on a vanishing point above the panel.
VX, VY = 640, -330
stripes = []
for i in range(6):
    x0, x1 = 590 + i * 74, 590 + i * 74 + 42
    at = lambda x, y: VX + (x - VX) * (y - VY) / (300 - VY)
    pts = [(at(x0, 58), 58), (at(x1, 58), 58), (at(x1, 260), 260), (at(x0, 260), 260)]
    stripes.append('<polygon points="%s"/>' % " ".join(f"{x:.1f},{y}" for x, y in pts))

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 260" role="img" aria-labelledby="t">
<title id="t">Selim Altın, computer engineering student at Sakarya University</title>
<style>
@font-face{{font-family:Archivo;src:url(data:font/woff2;base64,{font}) format("woff2");font-weight:400 700}}
text{{font-family:Archivo,Segoe UI,Helvetica,Arial,sans-serif}}
.box{{stroke-dasharray:1;animation:draw 1.1s ease-out both}}
@keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@media (prefers-reduced-motion:reduce){{.box{{animation:none}}}}
</style>
<defs>
<clipPath id="c"><rect width="880" height="260" rx="10"/></clipPath>
<linearGradient id="g" x1="0" x2="1"><stop offset=".5" stop-color="#23323f"/><stop offset=".82" stop-color="#23323f" stop-opacity="0"/></linearGradient>
</defs>
<g clip-path="url(#c)">
<rect width="880" height="260" fill="#23323f"/>
<g fill="#e9eef0" opacity=".9">{"".join(stripes)}</g>
<rect width="880" height="260" fill="url(#g)"/>
<rect x="40" y="40" width="256" height="28" fill="#4fd6e2"/>
<text x="52" y="59" font-size="15.5" font-weight="600" fill="#10222c">computer engineering student</text>
<rect class="box" pathLength="1" x="41.5" y="66.5" width="500" height="112" fill="none" stroke="#4fd6e2" stroke-width="3"/>
<text x="62" y="150" font-size="84" font-weight="700" letter-spacing="-1.5" fill="#fff">Selim Altın</text>
<text x="41" y="217" font-size="19" fill="#d5dfe4">Web platforms, computer vision and embedded devices</text>
</g>
</svg>
"""
(ASSETS / "banner.svg").write_text(svg, encoding="utf-8")
