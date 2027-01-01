#!/usr/bin/env python3
"""Draws Crema Network's preset avatars (launcher-assets/xmb/avatars/00.png ...), all original art.
The order is CremaNetworkPage::AvatarNames(); the lobby keeps only the number, so never reorder them.
Needs Pillow. make-avatars.py [folder] [--sheet file.png]"""
import math, os, sys
from PIL import Image, ImageDraw

S = 1024          # drawn at, then scaled to
OUT = 256
WHITE, INK = (255, 255, 255), (38, 42, 56)

class Art:
    def __init__(self, top, bottom):
        strip = Image.new("RGB", (1, S))
        for y in range(S):
            f = y / (S - 1)
            strip.putpixel((0, y), tuple(round(a + (b - a) * f) for a, b in zip(top, bottom)))
        self.image = strip.resize((S, S))
        self.d = ImageDraw.Draw(self.image, "RGBA")
    def dot(self, x, y, r, color, ry=None):
        ry = ry or r
        self.d.ellipse([S * (x - r), S * (y - ry), S * (x + r), S * (y + ry)], fill=color)
    def poly(self, points, color): self.d.polygon([(S * x, S * y) for x, y in points], fill=color)
    def box(self, x0, y0, x1, y1, r, color): self.d.rounded_rectangle([S * x0, S * y0, S * x1, S * y1], S * r, fill=color)
    def line(self, points, width, color):
        self.d.line([(S * x, S * y) for x, y in points], fill=color, width=round(S * width), joint="curve")
        for x, y in points: self.dot(x, y, width / 2, color)
    def arc(self, x, y, r, a, b, width, color, ry=None):
        ry = ry or r
        self.line([(x + r * math.cos(math.radians(a + (b - a) * i / 40)), y + ry * math.sin(math.radians(a + (b - a) * i / 40))) for i in range(41)], width, color)
    def eyes(self, x, y, r, color=INK, shine=True):
        for side in (-1, 1):
            self.dot(.5 + side * x, y, r, color, r * 1.12)
            if shine: self.dot(.5 + side * x + r * .3, y - r * .38, r * .3, WHITE)
    def smile(self, y, r=.05, width=.018, color=INK): self.arc(.5, y, r, 20, 160, width, color)

def controller():
    a = Art((92, 124, 250), (56, 74, 190))
    for side in (-1, 1):
        a.poly([(.5 + side * .16, .40), (.5 + side * .31, .40), (.5 + side * .40, .68), (.5 + side * .33, .74), (.5 + side * .17, .60)], WHITE)
        a.dot(.5 + side * .335, .68, .072, WHITE)
    a.box(.2, .33, .8, .62, .13, WHITE)
    a.box(.285, .445, .405, .485, .012, INK); a.box(.325, .405, .365, .525, .012, INK)
    for x, y, c in ((.655, .405, (255, 99, 99)), (.705, .455, (255, 196, 61)), (.655, .505, (61, 196, 107)), (.605, .455, (64, 156, 255))): a.dot(x, y, .028, c)
    for x in (.44, .56): a.dot(x, .55, .042, (70, 78, 104)); a.dot(x, .55, .026, (110, 120, 150))
    return a
def cat():
    a = Art((255, 190, 92), (240, 120, 60)); f = (70, 62, 84)
    for s in (-1, 1): a.poly([(.5 + s * .30, .20), (.5 + s * .33, .52), (.5 + s * .08, .36)], f); a.poly([(.5 + s * .275, .27), (.5 + s * .285, .43), (.5 + s * .15, .36)], (255, 150, 160))
    a.dot(.5, .56, .31, f, .27)
    for s in (-1, 1): a.dot(.5 + s * .13, .53, .062, (255, 224, 102)); a.dot(.5 + s * .13, .53, .022, INK, .052)
    a.poly([(.47, .62), (.53, .62), (.5, .655)], (255, 150, 160))
    for s in (-1, 1):
        a.arc(.5 + s * .04, .665, .04, 10, 170, .012, WHITE)
        for dy in (-.02, .03): a.line([(.5 + s * .17, .65 + dy * .6), (.5 + s * .37, .635 + dy * 1.8)], .008, WHITE)
    return a
def fox():
    a = Art((96, 205, 190), (38, 130, 140)); f = (240, 118, 52)
    for s in (-1, 1): a.poly([(.5 + s * .33, .17), (.5 + s * .34, .52), (.5 + s * .06, .38)], f); a.poly([(.5 + s * .295, .25), (.5 + s * .295, .42), (.5 + s * .16, .36)], INK)
    a.poly([(.16, .47), (.3, .33), (.7, .33), (.84, .47), (.5, .86)], f)
    for s in (-1, 1): a.poly([(.5 + s * .34, .47), (.5 + s * .10, .56), (.5, .86), (.5 + s * .20, .70)], WHITE)
    a.eyes(.14, .52, .036); a.dot(.5, .825, .045, INK, .036)
    return a
def panda():
    a = Art((160, 226, 130), (74, 170, 98))
    for s in (-1, 1): a.dot(.5 + s * .25, .29, .105, INK)
    a.dot(.5, .54, .32, WHITE, .29)
    for s in (-1, 1): a.d.polygon([(S * (.5 + s * .135 + .075 * math.cos(t / 20 * math.pi) * math.cos(s * .6) - .098 * math.sin(t / 20 * math.pi) * math.sin(s * .6)), S * (.53 + .075 * math.cos(t / 20 * math.pi) * math.sin(s * .6) + .098 * math.sin(t / 20 * math.pi) * math.cos(s * .6))) for t in range(40)], fill=INK)
    a.eyes(.125, .52, .03, WHITE, False); a.eyes(.122, .522, .017, INK, False)
    a.dot(.5, .63, .042, INK, .03); a.smile(.65, .05)
    return a
def bear():
    a = Art((255, 214, 130), (226, 158, 84)); f = (136, 86, 58)
    for s in (-1, 1): a.dot(.5 + s * .24, .30, .11, f); a.dot(.5 + s * .24, .30, .06, (206, 150, 116))
    a.dot(.5, .54, .31, f, .29); a.dot(.5, .65, .155, (232, 190, 156), .125)
    a.eyes(.13, .49, .036); a.dot(.5, .60, .048, INK, .036); a.smile(.65, .05)
    return a
def frog():
    a = Art((255, 158, 190), (226, 92, 150)); f = (108, 196, 84)
    for s in (-1, 1): a.dot(.5 + s * .18, .34, .115, f); a.dot(.5 + s * .18, .33, .078, WHITE); a.dot(.5 + s * .175, .335, .042, INK)
    a.dot(.5, .58, .34, f, .25)
    a.arc(.5, .55, .20, 15, 165, .02, (48, 106, 48), .15)
    for s in (-1, 1): a.dot(.5 + s * .25, .60, .045, (255, 158, 160), .032); a.dot(.5 + s * .03, .505, .009, (48, 106, 48))
    return a
def penguin():
    a = Art((174, 224, 255), (92, 168, 236)); f = (44, 54, 86)
    a.dot(.5, .56, .30, f, .36)
    for s in (-1, 1): a.dot(.5 + s * .105, .47, .135, WHITE, .15)
    a.dot(.5, .68, .215, WHITE, .22)
    a.eyes(.105, .46, .036); a.poly([(.435, .54), (.565, .54), (.5, .625)], (255, 176, 46))
    for s in (-1, 1): a.dot(.5 + s * .19, .56, .034, (255, 170, 180), .024); a.dot(.5 + s * .13, .915, .085, (255, 176, 46), .03)
    return a
def owl():
    a = Art((118, 96, 190), (58, 44, 122)); f = (172, 122, 86)
    for s in (-1, 1): a.poly([(.5 + s * .29, .17), (.5 + s * .29, .45), (.5 + s * .07, .31)], f)
    a.dot(.5, .57, .30, f, .33); a.dot(.5, .74, .18, (232, 204, 168), .16)
    for r, y in ((3, .71), (2, .775)):
        for i in range(r): a.arc(.5 + (i - (r - 1) / 2) * .09, y - .02, .032, 20, 160, .012, f)
    for s in (-1, 1): a.dot(.5 + s * .13, .46, .128, (250, 236, 210)); a.dot(.5 + s * .13, .46, .075, (255, 190, 60)); a.dot(.5 + s * .13, .46, .044, INK); a.dot(.5 + s * .13 + .016, .444, .014, WHITE)
    a.poly([(.455, .54), (.545, .54), (.5, .635)], (255, 150, 50))
    return a
def robot():
    a = Art((255, 132, 110), (212, 66, 88)); f = (222, 230, 240)
    a.line([(.5, .17), (.5, .32)], .022, f); a.dot(.5, .165, .04, (255, 220, 90))
    for s in (-1, 1): a.box(.5 + s * .335 - .045, .47, .5 + s * .335 + .045, .63, .03, (150, 162, 184))
    a.box(.2, .3, .8, .78, .1, f); a.box(.265, .385, .735, .60, .07, (44, 54, 78))
    for s in (-1, 1): a.dot(.5 + s * .115, .49, .05, (96, 232, 236)); a.dot(.5 + s * .115 + .015, .475, .015, WHITE)
    a.box(.37, .66, .63, .715, .02, (44, 54, 78))
    for x in (.435, .5, .565): a.box(x - .006, .66, x + .006, .715, .002, f)
    return a
def ghost():
    a = Art((104, 86, 168), (42, 34, 84))
    a.dot(.5, .44, .25, WHITE); a.d.rectangle([S * .25, S * .44, S * .75, S * .76], fill=WHITE)
    for i in range(3): a.dot(.25 + .5 / 6 * (2 * i + 1), .76, .5 / 6, WHITE)
    a.eyes(.095, .45, .046); a.dot(.5, .575, .034, INK, .046)
    for s in (-1, 1): a.dot(.5 + s * .165, .54, .034, (255, 176, 196), .022)
    return a
def alien():
    a = Art((38, 48, 92), (20, 24, 50)); f = (130, 226, 120)
    for x, y, r in ((.14, .2, .01), (.85, .16, .013), (.78, .82, .01), (.18, .77, .014), (.9, .52, .008), (.09, .5, .008)): a.dot(x, y, r, WHITE)
    a.dot(.5, .42, .29, f, .25); a.poly([(.225, .47), (.775, .47), (.56, .81), (.44, .81)], f); a.dot(.5, .775, .072, f)
    for s in (-1, 1):
        a.d.polygon([(S * (.5 + s * .14 + .1 * math.cos(t / 20 * math.pi) * math.cos(s * -.55) - .066 * math.sin(t / 20 * math.pi) * math.sin(s * -.55)), S * (.50 + .1 * math.cos(t / 20 * math.pi) * math.sin(s * -.55) + .066 * math.sin(t / 20 * math.pi) * math.cos(s * -.55))) for t in range(40)], fill=(18, 22, 38))
        a.dot(.5 + s * .14 + .03, .47, .018, WHITE)
    a.smile(.68, .045, .014, (48, 116, 56))
    return a
def ninja():
    a = Art((255, 96, 96), (170, 34, 62)); f = (40, 42, 58)
    a.poly([(.76, .43), (.95, .36), (.93, .47)], f); a.poly([(.76, .46), (.93, .56), (.86, .62)], f)
    a.dot(.5, .52, .31, f, .31); a.box(.225, .425, .775, .585, .08, (255, 214, 176))
    for s in (-1, 1): a.dot(.5 + s * .12, .505, .034, INK, .042); a.line([(.5 + s * .055, .455), (.5 + s * .185, .432)], .02, f)
    a.box(.2, .345, .8, .415, .02, (232, 236, 244)); a.dot(.5, .38, .024, (170, 34, 62))
    return a
def astronaut():
    a = Art((60, 76, 158), (26, 30, 78))
    for x, y, r in ((.13, .17, .012), (.87, .22, .01), (.1, .6, .009), (.92, .62, .012)): a.dot(x, y, r, WHITE)
    a.box(.24, .74, .76, 1.1, .14, (226, 232, 242)); a.dot(.5, .48, .31, (240, 244, 250))
    for s in (-1, 1): a.box(.5 + s * .31 - .04, .41, .5 + s * .31 + .04, .57, .03, (255, 140, 66))
    a.box(.265, .32, .735, .64, .15, (40, 58, 110)); a.poly([(.36, .35), (.46, .35), (.34, .56), (.295, .50)], (120, 170, 240, 150))
    a.dot(.62, .55, .025, (120, 170, 240, 150)); a.box(.40, .85, .60, .93, .02, (255, 140, 66))
    return a
def rocket():
    a = Art((72, 196, 236), (40, 104, 206))
    for x, y, r in ((.18, .25, .016), (.82, .33, .012), (.2, .65, .012), (.84, .7, .016)): a.dot(x, y, r, WHITE)
    a.poly([(.42, .70), (.58, .70), (.5, .93)], (255, 176, 46)); a.poly([(.455, .70), (.545, .70), (.5, .84)], (255, 238, 150))
    for s in (-1, 1): a.poly([(.5 + s * .12, .52), (.5 + s * .25, .74), (.5 + s * .08, .70)], (236, 72, 82))
    body = [(.5 + math.sin(t / 30 * math.pi) * .145 * s, .12 + .59 * t / 30) for s, r in ((1, range(4, 25)), (-1, range(24, 3, -1))) for t in r]
    a.poly([(.5, .1)] + body, WHITE)
    a.poly([(.5, .1)] + [p for p in body if p[1] < .27], (236, 72, 82))
    a.dot(.5, .41, .072, (60, 76, 120)); a.dot(.5, .41, .05, (150, 220, 250))
    return a
def planet():
    a = Art((60, 40, 110), (26, 20, 60))
    for x, y, r in ((.15, .2, .012), (.84, .15, .015), (.88, .8, .01), (.13, .78, .014), (.5, .1, .008)): a.dot(x, y, r, WHITE)
    ring = lambda s0, s1: a.line([(.5 + .40 * math.cos(t) * math.cos(-.35) - .105 * math.sin(t) * math.sin(-.35), .5 + .40 * math.cos(t) * math.sin(-.35) + .105 * math.sin(t) * math.cos(-.35)) for t in [s0 + (s1 - s0) * i / 60 for i in range(61)]], .038, (255, 214, 130))
    ring(math.pi, 2 * math.pi); a.dot(.5, .5, .245, (255, 138, 92))
    mask = Image.new("L", (S, S)); ImageDraw.Draw(mask).ellipse([S * .255, S * .255, S * .745, S * .745], fill=255)
    bands = Image.new("RGB", (S, S), (255, 138, 92)); b = ImageDraw.Draw(bands)
    for y0, y1, c in ((.32, .38, (255, 170, 120)), (.47, .56, (232, 104, 80)), (.63, .67, (255, 170, 120))): b.rectangle([0, S * y0, S, S * y1], fill=c)
    a.image.paste(bands.rotate(20, center=(S / 2, S / 2), fillcolor=(255, 138, 92)), (0, 0), mask); ring(0, math.pi)
    return a
def star():
    a = Art((126, 92, 240), (84, 48, 190))
    pts = lambda k, dy=0: [(.5 + k * (.36 if i % 2 == 0 else .165) * math.sin(i * math.pi / 5), .53 + dy - k * (.36 if i % 2 == 0 else .165) * math.cos(i * math.pi / 5)) for i in range(10)]
    a.line(pts(1) + pts(1)[:1], .07, (255, 206, 64)); a.poly(pts(1), (255, 206, 64)); a.poly(pts(.62, -.01), (255, 226, 122))
    a.eyes(.07, .51, .028); a.smile(.55, .045)
    return a
def moon():
    a = Art((44, 62, 128), (20, 26, 64))
    for x, y, r in ((.75, .25, .02), (.85, .45, .012), (.68, .42, .012), (.8, .72, .016), (.16, .15, .012)): a.dot(x, y, r, (255, 244, 200))
    shape = Image.new("L", (S, S)); m = ImageDraw.Draw(shape); m.ellipse([S * .16, S * .2, S * .78, S * .82], fill=255); m.ellipse([S * .36, S * .12, S * .92, S * .68], fill=0)
    a.image.paste(Image.new("RGB", (S, S), (255, 230, 150)), (0, 0), shape)
    for x, y, r in ((.27, .55, .035), (.38, .70, .045), (.53, .745, .025)): a.dot(x, y, r, (240, 204, 116))
    return a
def sun():
    a = Art((120, 208, 255), (70, 150, 240))
    for i in range(12):
        t = i * math.pi / 6; a.poly([(.5 + .39 * math.cos(t), .5 + .39 * math.sin(t)), (.5 + .25 * math.cos(t + .22), .5 + .25 * math.sin(t + .22)), (.5 + .25 * math.cos(t - .22), .5 + .25 * math.sin(t - .22))], (255, 178, 46))
    a.dot(.5, .5, .25, (255, 214, 76)); a.eyes(.085, .47, .03); a.smile(.52, .07)
    for s in (-1, 1): a.dot(.5 + s * .155, .55, .035, (255, 160, 100), .024)
    return a
def mountain():
    a = Art((255, 196, 140), (255, 122, 122))
    a.dot(.68, .33, .1, (255, 240, 200)); a.poly([(.42, 1), (.74, .43), (1.1, 1)], (122, 92, 150)); a.poly([(-.1, 1), (.38, .26), (.86, 1)], (74, 62, 118))
    a.poly([(.38, .26), (.264, .44), (.33, .42), (.375, .485), (.43, .42), (.50, .445)], WHITE); a.poly([(.74, .43), (.665, .565), (.72, .545), (.77, .59), (.825, .565)], (240, 232, 246))
    a.d.rectangle([0, S * .88, S, S], fill=(52, 44, 90))
    return a
def wave():
    a = Art((255, 226, 168), (255, 188, 132)); a.dot(.72, .3, .12, (255, 108, 92))
    for y, c, o in ((.56, (92, 190, 226), 0), (.68, (48, 142, 204), 1.4), (.81, (30, 92, 162), 2.8)):
        crest = [(i / 60, y + .045 * math.sin(i / 60 * 4 * math.pi + o)) for i in range(61)]
        a.poly(crest + [(1, 1), (0, 1)], c); a.line(crest, .016, WHITE)
    return a
def lightning():
    a = Art((64, 70, 96), (28, 30, 46)); a.dot(.5, .5, .38, (92, 102, 140)); a.dot(.5, .5, .33, (48, 54, 80))
    a.poly([(.585, .13), (.29, .55), (.47, .55), (.405, .87), (.715, .42), (.53, .42)], (255, 214, 64))
    return a
def heart():
    a = Art((255, 206, 222), (255, 150, 184)); c = (236, 60, 96)
    pts = [(.5 + .0195 * 16 * math.sin(t) ** 3, .5 - .0195 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in [i / 80 * 2 * math.pi for i in range(80)]]
    a.poly(pts, c); a.dot(.345, .36, .05, (255, 150, 172), .04)
    return a
def crown():
    a = Art((156, 72, 196), (90, 34, 136)); g = (255, 206, 64)
    a.poly([(.2, .70), (.16, .34), (.345, .50), (.5, .25), (.655, .50), (.84, .34), (.8, .70)], g); a.box(.2, .69, .8, .78, .02, (238, 170, 40))
    for x, y in ((.16, .33), (.5, .24), (.84, .33)): a.dot(x, y, .04, (255, 232, 150))
    for x, c in ((.32, (236, 72, 96)), (.5, (72, 180, 250)), (.68, (80, 206, 126))): a.dot(x, .61, .036, c)
    return a
def music():
    a = Art((80, 222, 172), (22, 150, 140))
    a.line([(.40, .70), (.40, .28)], .04, WHITE); a.line([(.70, .62), (.70, .20)], .04, WHITE)
    a.poly([(.38, .25), (.72, .17), (.72, .29), (.38, .37)], WHITE); a.dot(.325, .71, .095, WHITE, .075); a.dot(.625, .63, .095, WHITE, .075)
    return a

AVATARS = [controller, cat, fox, panda, bear, frog, penguin, owl, robot, ghost, alien, ninja, astronaut, rocket, planet, star, moon, sun,
           mountain, wave, lightning, heart, crown, music]

if __name__ == "__main__":
    args = sys.argv[1:]
    sheet = args[args.index("--sheet") + 1] if "--sheet" in args else None
    if sheet: del args[args.index("--sheet"):args.index("--sheet") + 2]
    folder = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "launcher-assets", "xmb", "avatars")
    os.makedirs(folder, exist_ok=True)
    pictures = [make().image.resize((OUT, OUT), Image.LANCZOS) for make in AVATARS]
    for i, picture in enumerate(pictures): picture.save(os.path.join(folder, f"{i:02}.png"), optimize=True)
    if sheet:
        page = Image.new("RGB", (6 * 180, 4 * 180), (24, 26, 34))
        for i, picture in enumerate(pictures): page.paste(picture.resize((164, 164), Image.LANCZOS), (i % 6 * 180 + 8, i // 6 * 180 + 8))
        page.save(sheet)
    print(len(pictures), "avatars,", sum(os.path.getsize(os.path.join(folder, f"{i:02}.png")) for i in range(len(pictures))) // 1024, "KB")
