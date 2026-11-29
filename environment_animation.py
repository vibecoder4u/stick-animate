from __future__ import annotations

"""Procedural 2D environment plates and time-based environmental motion."""
import math
from typing import Any
from PIL import Image, ImageDraw

W, H = 1280, 720

def render_environment_background(base: Image.Image, kind: str, scene: dict[str, Any]) -> Image.Image:
    if kind in {"city", "skyline", "rooftop", "roof_garden", "clocktower", "clock_tower", "mechanical_room"}:
        # City plates are authored in the main renderer; preserve their RGB layers.
        return base
    if kind not in {"beach", "ocean", "sea", "underwater"}:
        return base
    image = Image.new("RGB", (W,H), (0,0,0))
    d = ImageDraw.Draw(image)
    if kind == "underwater":
        for y in range(H):
            p=y/H
            c=(int(16-8*p),int(105-65*p),int(151-78*p))
            d.line((0,y,W,y),fill=c)
        d.polygon([(0,620),(140,560),(250,630),(390,570),(530,650),(720,590),(900,650),(1080,570),(1280,630),(1280,720),(0,720)],fill=(20,91,77))
    else:
        # Sky, distant horizon, sea and warm sand create a clear layered beach plate.
        for y in range(H):
            if y < 270:
                p=y/270
                c=(int(104+75*p),int(174+43*p),int(220+20*p))
            elif y < 525:
                p=(y-270)/255
                c=(int(25+8*p),int(133-12*p),int(177-18*p))
            else:
                p=(y-525)/195
                c=(int(224-9*p),int(196-17*p),int(139-13*p))
            d.line((0,y,W,y),fill=c)
        d.ellipse((930,72,1060,202),fill=(255,226,151))
        d.polygon([(0,525),(250,508),(520,530),(800,512),(1040,528),(1280,510),(1280,720),(0,720)],fill=(220,190,135))
    return image

def animate_environment(image: Image.Image, kind: str, scene: dict[str, Any], t: float) -> Image.Image:
    if kind in {"clocktower", "clock_tower", "mechanical_room"}:
        layer=Image.new("RGBA",(W,H),(0,0,0,0))
        d=ImageDraw.Draw(layer)
        for cx,cy,r,speed in ((390,310,145,0.18),(785,245,105,-0.24),(1000,430,78,0.31)):
            angle=t*speed
            for tooth in range(12):
                a=angle+tooth*math.tau/12
                x0=cx+math.cos(a)*r*.78
                y0=cy+math.sin(a)*r*.78
                x1=cx+math.cos(a)*r*1.08
                y1=cy+math.sin(a)*r*1.08
                d.line((x0,y0,x1,y1),fill=(225,183,105,210),width=9)
            d.ellipse((cx-r*.55,cy-r*.55,cx+r*.55,cy+r*.55),outline=(211,165,91,115),width=3)
        swing=math.sin(t*1.35)*22
        d.line((640,75,640+swing,500),fill=(220,184,119,190),width=7)
        d.ellipse((610+swing,480,670+swing,540),fill=(204,160,83,230),outline=(65,48,31,240),width=4)
        return Image.alpha_composite(image.convert("RGBA"),layer).convert("RGB")
    if kind in {"city", "skyline", "rooftop", "roof_garden"}:
        layer=Image.new("RGBA",(W,H),(0,0,0,0))
        d=ImageDraw.Draw(layer)
        # Slow cloud drift and animated traffic provide scale without distracting
        # from the foreground actors. Frozen-time shots deliberately stop traffic.
        for i in range(4):
            x=(i*365+int(t*(7+i*2)))%(W+180)-90
            y=92+i%2*62
            d.ellipse((x,y,x+105,y+20),fill=(116,160,185,35))
            d.ellipse((x+35,y-9,x+132,y+17),fill=(116,160,185,28))
        if not scene.get("time_frozen", False):
            for i in range(6):
                x=(i*233+int(t*(32+i*3)))%(W+80)-40
                y=600+(i%2)*34
                d.rounded_rectangle((x,y,x+42,y+13),radius=5,fill=(255,190,104,150))
                d.line((x-8,y+7,x+48,y+7),fill=(115,222,238,90),width=2)
        if kind in {"rooftop", "roof_garden"}:
            # Wind-driven leaf flutter in the raised beds; each stem has a
            # different phase so the garden does not move as one rigid sheet.
            for i in range(9):
                x = 92 + i*30
                sway = math.sin(t*2.0 + i*0.83) * (5 + (i%3)*2)
                y = 455 + (i%2)*10
                d.line((x, y+22, x+sway, y-8), fill=(82,184,105,210), width=4)
                d.ellipse((x+sway-11, y-19, x+sway+12, y+1), fill=(91,192,105,215))
            # Small wind streaks around the collector signal gusts without
            # obscuring the character or the mechanical silhouette.
            if scene.get("weather") == "wind":
                for i in range(8):
                    x = (i*173 + int(t*105)) % (W+100) - 50
                    y = 270 + (i*47)%250
                    d.arc((x, y, x+55, y+14), 185, 345, fill=(210,231,225,105), width=2)
        return Image.alpha_composite(image.convert("RGBA"),layer).convert("RGB")
    if kind not in {"beach", "ocean", "sea", "underwater"}:
        return image
    layer=Image.new("RGBA",(W,H),(0,0,0,0))
    d=ImageDraw.Draw(layer)
    if kind == "underwater":
        for i in range(22):
            x=(i*71+int(t*(9+i%4)))%W
            y=H-((i*97+int(t*(20+i%5)))%650)
            r=2+(i%4)
            d.ellipse((x-r,y-r,x+r,y+r),outline=(190,235,240,130),width=2)
        for i in range(8):
            x=80+i*160
            d.line((x,650,x+math.sin(t*1.4+i)*18,540),fill=(57,151,112,140),width=5)
    else:
        # Independent wave bands move at different speeds to create depth.
        for band,(y,amp,speed,alpha) in enumerate(((292,7,1.7,115),(350,11,1.25,125),(420,15,.85,145),(490,8,.6,110))):
            pts=[]
            for x in range(-20,W+21,20):
                yy=y+math.sin(x*.018+t*speed+band)*amp+math.sin(x*.007-t*speed*.6)*amp*.45
                pts.append((x,int(yy)))
            d.line(pts,fill=(205,239,244,alpha),width=3 if band<2 else 4)
            for j in range(7):
                x=(j*193+int(t*(24+band*9)))%W
                yy=y+24+j%3*12+math.sin(t*2+j)*3
                d.ellipse((x,yy,x+30,yy+3),fill=(225,245,239,65))
        # Shore foam pulses gently at the waterline.
        shore=520+math.sin(t*1.5)*5
        d.line([(0,int(shore)),(W//2,int(shore+math.sin(t)*4)),(W,int(shore-3))],fill=(245,249,231,180),width=5)
    return Image.alpha_composite(image.convert("RGBA"),layer).convert("RGB")
