"""A silent mathematical voyage. Render with Manim Community Edition.

The astronomy is illustrative. The two-body positions use Kepler's equation;
the spacetime surface and light rays are schematic, not a GR simulation.
Artwork is generated locally from a fixed seed and needs no external images.

Scientific references
https://science.nasa.gov/solar-system/orbits-and-keplers-laws/
https://ntrs.nasa.gov/citations/19950021346
https://science.nasa.gov/mission/hubble/science/science-behind-the-discoveries/hubble-gravitational-lenses/
"""
from pathlib import Path
import math
import io

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
ART = ROOT / "assets" / "generated"
TAU = 2 * math.pi


def starfield():
    """A restrained, deterministic deep-field plate."""
    rng = np.random.default_rng(41)
    w, h = 1920, 1080
    y, x = np.mgrid[0:270, 0:480]
    haze = np.exp(-((y - 145 - 24 * np.sin(x / 105)) / 58) ** 2)
    haze *= (0.35 + 0.65 * np.exp(-((x - 300) / 175) ** 2))
    rgb = np.stack([2 + 3*haze, 3 + 5*haze, 8 + 15*haze], axis=-1)
    plate = Image.fromarray(np.uint8(rgb)).resize((w, h), Image.Resampling.BICUBIC)
    stars = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(stars)
    for _ in range(1800):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        b = int(rng.uniform(45, 170))
        color = (int(b*.78), int(b*.87), b, int(rng.uniform(90, 230)))
        r = rng.choice([.45, .75, 1.2], p=[.65, .30, .05])
        d.ellipse((x-r, y-r, x+r, y+r), fill=color)
    return Image.alpha_composite(plate.convert("RGBA"), stars)


def planet(size, kind):
    """Procedural spherical illumination with projected surface texture."""
    y, x = np.mgrid[-1:1:complex(size), -1:1:complex(size)]
    inside = x*x + y*y < .985**2
    z = np.sqrt(np.maximum(0, 1-x*x-y*y))
    lon = np.arctan2(x, z + 1e-9)
    lat = np.arcsin(np.clip(y, -1, 1))
    noise = np.zeros_like(x)
    for f, a in [(3,.45),(7,.22),(15,.14),(31,.08),(63,.04),(127,.025)]:
        noise += a * np.sin(f*lon + .7*np.cos(f*lat)) * np.cos(f*lat - .4*lon)
    if kind == "gas":
        bands = np.sin(27*lat + 3*noise + 1.7*np.sin(5*lon))
        bands += .35*np.sin(63*lat + 3*noise)
        t = np.clip(.48 + .22*bands + .16*noise, 0, 1)
        low, high = np.array([76,39,28]), np.array([245,191,117])
    else:
        t = np.clip(.48 + .53*noise, 0, 1)
        low, high = np.array([31,52,80]), np.array([157,191,210])
    light = np.clip(-.58*x - .33*y + .72*z, 0, 1)
    shade = .035 + .965*light**.72
    col = (low + (high-low)*t[...,None])*shade[...,None]
    rim = np.maximum(0, 1-z)**4 * np.maximum(0, -.7*x-.3*y)
    col += rim[...,None] * np.array([45,83,125])
    rgba = np.zeros((size,size,4), dtype=np.uint8)
    rgba[...,:3] = np.uint8(np.clip(col, 0, 255))
    rgba[...,3] = np.uint8(inside)*255
    return Image.fromarray(rgba)


def galaxy():
    """An artistic spiral disk built from a seeded stellar distribution."""
    rng = np.random.default_rng(18)
    w, h = 1600, 1000
    dust = Image.new("RGBA", (w,h))
    stars = Image.new("RGBA", (w,h))
    d = ImageDraw.Draw(dust)
    s = ImageDraw.Draw(stars)
    cx, cy = w*.5, h*.5
    angle = -.22
    ca, sa = math.cos(angle), math.sin(angle)
    def project(r, a):
        u, v = r*math.cos(a), .43*r*math.sin(a)
        return cx + ca*u-sa*v, cy + sa*u+ca*v
    for _ in range(42000):
        r = rng.gamma(2.1, 102)
        if r > 740:
            continue
        arm = rng.integers(0, 4)
        a = arm*TAU/4 + 1.9*math.log(1+r/75) + rng.normal(0, .16 + .09*r/700)
        x,y = project(r,a)
        if not (0 <= x < w and 0 <= y < h):
            continue
        c = (68,102,200,75) if r > 210 else (224,151,90,85)
        d.ellipse((x-2,y-2,x+2,y+2), fill=c)
        if rng.random() < .38:
            b = int(rng.uniform(100,230))
            color = (b, int(b*.85), int(b*.72), 220) if r < 180 else (int(b*.72),int(b*.83),b,200)
            rad = rng.choice([.5,1,1.7], p=[.6,.36,.04])
            s.ellipse((x-rad,y-rad,x+rad,y+rad), fill=color)
    for _ in range(14000):
        r = abs(rng.normal(0, 66))
        x,y = project(r, rng.uniform(0,TAU))
        b = int(rng.uniform(125,255))
        s.point((x,y), fill=(b, int(b*.86), int(b*.69), 220))
    glow = dust.filter(ImageFilter.GaussianBlur(12))
    core = Image.new("RGBA",(w,h))
    cd = ImageDraw.Draw(core)
    cd.ellipse((cx-75,cy-29,cx+75,cy+29),fill=(255,208,144,220))
    core = core.filter(ImageFilter.GaussianBlur(24))
    return Image.alpha_composite(Image.alpha_composite(glow,core),stars)


def prepare_art():
    ART.mkdir(parents=True, exist_ok=True)
    for name, factory in [("stars", starfield), ("gas", lambda: planet(720,"gas")),
                          ("rock", lambda: planet(720,"rock")), ("galaxy", galaxy)]:
        path = ART / (name + ".png")
        if not path.exists():
            factory().save(path)


from manim import *  # noqa: E402,F403

config.background_color = BLACK
BLUE_INK = "#638BFF"
VIOLET_INK = "#9B79F4"
GOLD_INK = "#F3BD75"


def equation(tex, width=3.2):
    # MathText avoids an external LaTeX installation.
    from matplotlib import mathtext
    buf = io.BytesIO()
    mathtext.math_to_image("$" + tex + "$", buf, dpi=220, format="png",
                           color="black")
    buf.seek(0)
    image = Image.open(buf).convert("RGBA")
    # Convert the black-on-white raster into a white, antialiased alpha mask.
    arr = np.array(image)
    alpha = 255 - np.min(arr[:,:,:3], axis=2)
    arr[:,:,:3] = [243,245,255]
    arr[:,:,3] = alpha
    mob = ImageMobject(arr)
    mob.set_width(width)
    return mob


def curve(points, color, opacity=.7, stroke=1.5):
    m = VMobject()
    m.set_points_smoothly([np.array(p) for p in points])
    m.set_stroke(color, width=stroke, opacity=opacity)
    return m


def halo(radius, color):
    return VGroup(*[
        Circle(radius=radius*(1 + .055*i), stroke_width=0,
               fill_color=color, fill_opacity=.026*(1-i/10))
        for i in range(9, 0, -1)
    ])


class Universe(Scene):
    def construct(self):
        prepare_art()
        self.plate = ImageMobject(str(ART / "stars.png")).set_width(config.frame_width).set_z_index(-10)
        self.patterns()
        self.orbits()
        self.spacetime()
        self.cosmos()
        self.finale()

    def background(self):
        return self.plate

    def patterns(self):
        bg = self.background()
        self.play(FadeIn(bg), run_time=.7)
        waves = VGroup()
        for k in range(3):
            waves.add(curve([[x, .62*math.sin(1.65*x + k*.65) + (k-1)*.24, 0]
                             for x in np.linspace(-4.3,4.3,140)],
                            [BLUE_INK,VIOLET_INK,GOLD_INK][k], .82, 2))
        wave_eq = equation(r"y=A\sin(kx+\phi)", 2.6).to_edge(DOWN, buff=.48)
        self.play(Create(waves), FadeIn(wave_eq), run_time=1.0)
        self.play(FadeOut(waves), FadeOut(wave_eq), run_time=.4)
        curves = VGroup()
        t = np.linspace(0, TAU, 360)
        for k in range(12):
            phase = TAU*k/12
            pts = []
            for a in t:
                r = 1.42 + .43*math.cos(5*a + phase)
                pts.append([1.12*r*math.cos(a), r*math.sin(a), 0])
            curves.add(curve(pts, interpolate_color(ManimColor(BLUE_INK),
                                                     ManimColor(VIOLET_INK), k/11), .68, 1.5))
        curves.scale(1.43).shift(RIGHT*.55)
        eq = equation(r"r=1.42+0.43\cos(5\theta+\phi)", 3.5).to_edge(DOWN, buff=.48)
        self.play(LaggedStart(*[Create(c) for c in curves], lag_ratio=.055),
                  FadeIn(eq), run_time=2.8)
        self.play(Rotate(curves, angle=.36, about_point=RIGHT*.55), run_time=1.0)
        self.play(FadeOut(Group(curves, eq)), run_time=.5)

    def orbits(self):
        bg = self.background()
        self.add(bg)
        # Relative orbit in an eccentric-anomaly parameterization.
        a, e, mass_ratio = 4.05, .36, .22
        b = a*math.sqrt(1-e*e)
        pts = [[a*(math.cos(u)-e), b*math.sin(u)*.59, 0]
               for u in np.linspace(0, TAU, 240)]
        relative_orbit = curve(pts, BLUE_INK, .52, 1.4)
        orbit = relative_orbit.copy().scale(1/(1+mass_ratio), about_point=ORIGIN)
        orbit2 = relative_orbit.copy().scale(mass_ratio/(1+mass_ratio), about_point=ORIGIN).rotate(PI, about_point=ORIGIN)
        orbit2.set_stroke(GOLD_INK, width=1.2, opacity=.45)
        primary = Group(halo(.82, GOLD_INK), ImageMobject(str(ART/"gas.png")).set_width(1.64))
        secondary = Group(halo(.39, BLUE_INK), ImageMobject(str(ART/"rock.png")).set_width(.78))
        eq = equation(r"F=G\frac{m_1m_2}{r^2}", 2.15).to_edge(DOWN, buff=.45)
        phase = ValueTracker(0)
        def positions(_):
            M = phase.get_value()
            u = M
            for _ in range(7):
                u -= (u-e*math.sin(u)-M)/(1-e*math.cos(u))
            r = np.array([a*(math.cos(u)-e), b*math.sin(u)*.59, 0])
            primary.move_to(-r*mass_ratio/(1+mass_ratio))
            secondary.move_to(r/(1+mass_ratio))
        positions(None)
        driver = Mobject().add_updater(positions)
        self.add(driver)
        self.play(Create(orbit), Create(orbit2), FadeIn(primary), FadeIn(secondary),
                  FadeIn(eq), run_time=.9)
        self.play(phase.animate.set_value(TAU*1.15), run_time=3.5, rate_func=linear)
        self.remove(driver)
        self.play(FadeOut(Group(orbit, orbit2, primary, secondary, eq)), run_time=.5)

    def spacetime(self):
        bg = self.background()
        self.add(bg)
        # A projected height field illustrates curvature. It is not a metric embedding.
        def surface(x,y):
            depth = 1.32*math.exp(-(x*x+y*y)/2.1)
            return np.array([x*.93, y*.32-depth+.30, 0])
        grid = VGroup()
        for q in np.linspace(-4.6,4.6,23):
            grid.add(curve([surface(q,v) for v in np.linspace(-4,4,65)], BLUE_INK, .66, 1.3))
        for q in np.linspace(-4,4,19):
            grid.add(curve([surface(v,q) for v in np.linspace(-4.6,4.6,65)], VIOLET_INK, .65, 1.3))
        mass = Group(halo(.47,GOLD_INK), ImageMobject(str(ART/"gas.png")).set_width(.94))
        mass.move_to([0,.47,0])
        rays = VGroup()
        for offset in [-.65, .65]:
            pts = []
            for x in np.linspace(-4.4,4.4,100):
                y = .90 + offset*1.7 + .46*np.exp(-x*x/2.5)*np.sign(offset)
                pts.append([x,y,0])
            rays.add(curve(pts, GOLD_INK, .88, 2.5))
        eq = equation(r"G_{\mu\nu}+\Lambda g_{\mu\nu}=\frac{8\pi G}{c^4}T_{\mu\nu}", 4.0)
        eq.to_edge(DOWN, buff=.35)
        self.play(Create(grid), FadeIn(mass), FadeIn(eq), run_time=1.5)
        self.play(LaggedStart(*[Create(r) for r in rays], lag_ratio=.2), run_time=1.7)
        self.wait(.6)
        self.play(FadeOut(Group(grid, mass, rays, eq)), run_time=.5)

    def cosmos(self):
        bg = self.background()
        self.add(bg)
        disk = ImageMobject(str(ART/"galaxy.png")).set_width(11.7)
        distant = ImageMobject(str(ART/"galaxy.png")).set_width(2.0).rotate(-.55)
        distant.move_to([4.65,2.0,0]).set_opacity(.65)
        self.play(FadeIn(disk, scale=1.35), FadeIn(distant), run_time=1.4)
        self.play(Rotate(disk, angle=.10), run_time=2.8, rate_func=smooth)
        self.play(FadeOut(Group(disk,distant)), run_time=.6)

    def finale(self):
        title = Text("MATHEMATICS IS THE LANGUAGE\nOF THE UNIVERSE", font="DejaVu Sans",
                     weight="BOLD", line_spacing=.95).scale(.80)
        title.set_color(ManimColor("#F0F3FF"))
        subtitle = Text("We don't just observe the universe. We discover the laws that govern it.",
                        font="DejaVu Sans", color="#AEBBD7").scale(.34)
        subtitle.next_to(title, DOWN, buff=.38)
        self.play(FadeIn(title, shift=UP*.08), run_time=1.1)
        self.play(FadeIn(subtitle), run_time=.7)
        self.wait(1.5)
        self.play(FadeOut(Group(title,subtitle,self.plate)), run_time=1.0)
