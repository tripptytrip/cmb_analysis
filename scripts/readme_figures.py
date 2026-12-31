"""Run python -m scripts.readme_figures with Pillow and Lato installed.

Reads the published Stage 7 and H2 records. The sky uses demonstration seed
42 on the base grid. No observation maps, tuning, or registered seeds needed.
"""
import json
from math import cos, pi, sin, radians
from pathlib import Path

import cmb_analysis  # Set numerical thread counts before importing healpy and numpy.
import healpy as hp
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cmb_analysis import hawking, inputs, shapes, skies

DOC = Path(__file__).resolve().parents[1] / "docs"
OUT = DOC / "figures"
OUT.mkdir(exist_ok=True)
INK, TEAL, CORAL = "#112a3d", "#00756e", "#b7432a"
STONE, MUTED = "#d5deda", "#42596a"
NIGHT, PALE, GOLD = "#081727", "#bfd6dc", "#ffc981"
WHITE = "#ffffff"


def data(name):
    return json.loads((DOC / "data" / name).read_text())


def text(draw, xy, msg, size, color=INK, weight="Regular", anchor="lm"):
    font = ImageFont.truetype(f"Lato-{weight}.ttf", size)
    draw.text(xy, msg, fill=color, font=font, anchor=anchor)


def colors(field):
    # The same diverging scale on all three views, clipped at +/- 240 microkelvin.
    stops = np.array([[20, 58, 130], [15, 130, 186], [105, 203, 214], [255, 245, 212],
                      [252, 181, 83], [219, 78, 36], [132, 14, 53]])
    return np.stack([np.interp(field, np.linspace(-240, 240, 7), band)
                     for band in stops.T], axis=-1).astype(np.uint8)


def sky():
    image = Image.new("RGB", (1680, 846), NIGHT)
    draw = ImageDraw.Draw(image)
    text(draw, (54, 64), "A simulated microwave sky", 47, WHITE, "Heavy")
    text(draw, (54, 121), "Temperature relative to the mean", 32, PALE)
    m = skies.empty_sky(42)
    keep = inputs.masks()["base"]["keep"]
    nside = hp.npix2nside(m.size)

    def put(x, y, valid, lon, lat, extra=0):
        theta = pi/2 - np.clip(lat, -pi/2, pi/2)
        visible = valid & keep[hp.ang2pix(nside, theta, lon)]
        values = hp.get_interp_val(m, theta, lon) + extra
        rgb = colors(values)
        rgb[~visible] = (8, 23, 39)
        image.paste(Image.fromarray(rgb), (x, y))

    # Invert a Mollweide projection, longitude increasing to the left.
    h = 562
    x, y = np.meshgrid((np.arange(2*h)+0.5)/h-1, 1-(np.arange(h)+0.5)*2/h)
    a = np.arcsin(y)
    lat = np.arcsin((2*a + np.sin(2*a))/pi)
    lon = -pi*x/np.cos(a)
    put(45, 170, x*x+y*y <= 1, lon, lat)
    draw.ellipse((45, 170, 45+2*h, 170+h), outline="#496476", width=2)

    # The orange outline encloses the same 25-degree cap as each inset.
    l0, b0, reach = map(radians, (-76, 47, 25))
    def rotate(angle, north, east):
        lat = np.arcsin(np.sin(angle)*north*cos(b0) + np.cos(angle)*sin(b0))
        lon = l0 + np.arctan2(np.sin(angle)*east,
                              np.cos(angle)*cos(b0) - np.sin(angle)*north*sin(b0))
        return lon, lat

    az = np.linspace(0, 2*pi, 361)
    lo, la = rotate(reach, np.cos(az), np.sin(az))
    t = la.copy()
    for _ in range(10):
        t -= (2*t + np.sin(2*t) - pi*np.sin(la))/(2 + 2*np.cos(2*t))
    cap = list(zip(45+h*(1-lo*np.cos(t)/pi), 170+h*(1-np.sin(t))/2))
    draw.line(cap, fill=NIGHT, width=11)
    draw.line(cap, fill=GOLD, width=5)
    draw.line([(1202,44),(1202,800)],fill="#31485a",width=2)

    side = 306
    x, y = np.meshgrid((np.arange(side)+0.5)*2/side-1, 1-(np.arange(side)+0.5)*2/side)
    r = np.hypot(x,y)
    angle = reach*r
    lo, la = rotate(angle, y/r, -x/r)
    # Evaluate the radial profile once on a dense grid, then interpolate.
    deg = np.linspace(0, 36, 3601)
    signal = 207 * np.interp(np.degrees(angle), deg, shapes.profile("ramp1",15,deg))
    for top, addition, label in [(96, 0, "Original patch"), (498, signal, "With a 15° imprint")]:
        text(draw, (1435,top-44), label, 35, WHITE, "Bold","mm")
        put(1282, top, r<=1, lo, la, addition)
        draw.ellipse((1282,top,1588,top+side),outline=GOLD,width=4)
    image.paste(Image.fromarray(colors(np.tile(np.linspace(-240,240,402),(21,1)))),(169,779))
    text(draw, (45,788), "−240", 31, WHITE)
    text(draw, (595,788), "+240 µK", 31, WHITE)
    text(draw, (1169,788), "Dark regions are masked", 29, PALE, anchor="rm")
    image.save(OUT / "simulated-sky.png", optimize=True)


def sensitivity():
    measurement = data("stage7/run1/result.json")
    assert measurement["hits"] == 0 and not measurement["candidates"]
    limits = measurement["limits"]
    pairs = zip(limits["kinds"], limits["95% found, uK"], strict=True)
    values = {tuple(key): value for key, value in pairs}
    image = Image.new("RGB", (1580, 738), "#f6f9f8")
    draw = ImageDraw.Draw(image)
    text(draw, (59,56), "How strong must an imprint be to stand out?", 48, INK, "Heavy")
    text(draw, (60,119), "Strength in µK for 95% detection in simulations", 34, MUTED)
    x = lambda v: 146 + 1050*np.log(v/2)/np.log(45)
    y = lambda v: 598 - v*0.91
    for v in range(0,401,100):
        draw.line((x(2),y(v),x(90),y(v)), fill=STONE, width=3)
        text(draw, (117,y(v)), str(v), 31, MUTED, anchor="rm")
    for v in (2,3,5,10,20,30,60,90):
        text(draw, (x(v),641), f"{v}°", 31, MUTED, anchor="mm")
    text(draw, (675,702), "Angular radius  ·  logarithmic scale", 31, MUTED, anchor="mm")
    for kind, name, color in [("ramp1","Rounded ramp",CORAL),("disk","Sharp disk",TEAL)]:
        points = [(x(r),y(values[kind,r])) for r in shapes.RADII]
        draw.line(points, fill=color, width=7, joint="curve")
        for px, py in points:
            draw.ellipse((px-10,py-10,px+10,py+10), fill=color)
        text(draw, (1233,points[-1][1]), name, 39, color, "Bold")
        for r in (2, 20, 90):
            text(draw, (x(r),y(values[kind,r])-37), str(round(values[kind,r])),
                 32, color, "Heavy", "mm")
    image.save(OUT / "detection-limits.png")


def hot_spots():
    h2 = DOC / "data/hawking/h2"
    observed = data("hawking/h2/result.json")["the decision"]["marginalised A-"]
    with np.load(h2 / "null-statistics.npz") as z:
        assert z["minus"].shape == (699,52)
        scores = hawking.marginalised(z["minus"])
    n = np.count_nonzero(scores >= observed)
    # D32 records a duplicate JSON key. Use the primary statistic and the null directly.
    assert n == 3 and f"{(n+1)/(len(scores)+1):.4f}" == "0.0057"
    counts, edges = np.histogram(scores, bins=np.arange(2,17.51,0.5))
    assert sum(counts) == len(scores)
    image = Image.new("RGB", (1580, 660), "#f6f9f8")
    draw = ImageDraw.Draw(image)
    text(draw, (59,55), "Where does the Planck sky fall?", 48, INK, "Heavy")
    text(draw, (60,119), "Hot-spot statistic across 699 simulated skies", 34, MUTED)
    x = lambda v: 135 + (v-2)*89
    ymax = 30*int(np.ceil(counts.max()/30))
    y = lambda v: 515 - v*310/ymax
    for v in range(0,ymax+1,30):
        draw.line((x(2),y(v),x(17.5),y(v)),fill=STONE,width=3)
        text(draw, (109,y(v)),str(v),30,MUTED,anchor="rm")
    for k,c in enumerate(counts):
        if c:
            draw.rectangle((x(edges[k])+2,y(c),x(edges[k+1])-2,515),fill=TEAL)
    for v in range(2,18,2):
        text(draw,(x(v),561),str(v),30,MUTED,anchor="mm")
    text(draw,(820,616),"Highest score across 52 ring sizes",32,MUTED,anchor="mm")
    draw.line((x(observed),178,x(observed),524),fill=CORAL,width=6)
    text(draw,(x(observed)+24,240),f"Planck    {observed:.2f}",42,CORAL,"Heavy")
    text(draw,(x(observed)+26,310),"3 simulated skies",35,INK,"Bold")
    text(draw,(x(observed)+26,357),"scored this high or higher.",32,INK)
    draw.line((x(observed)+24,419,x(16.45),419),fill=CORAL,width=4)
    draw.polygon([(x(16.45),409),(x(16.7),419),(x(16.45),429)],fill=CORAL)
    image.save(OUT / "hot-spots.png")


if __name__ == "__main__":
    sky()
    sensitivity()
    hot_spots()
