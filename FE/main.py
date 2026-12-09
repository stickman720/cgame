from ursina import *

from PIL import Image, ImageDraw



# ساخت تصویر 512 در 512
img = Image.new("RGB", (512, 512), "white")

# ابزار نقاشی
draw = ImageDraw.Draw(img)



R = 20
p = (200,200)
p1 = (200+R*1.5,200+R*(3**0.5)/2)

sin  = (3**(0.5)/2)
cos  = 0.5




# مختصات شش ضلعی
hex_points = [
    (cos*R+p[0], sin*R+p[1]),
    (R+p[0], p[1]),
    (cos*R+p[0], -1*sin*R+p[1]),
    (-1*cos*R+p[0], -1*sin*R+p[1]),
    (-1*R+p[0], p[1]),
    (-1*cos*R+p[0], sin*R+p[1]),
]
hex_points1 = [
    (cos*R+p1[0], sin*R+p1[1]),
    (R+p1[0], p1[1]),
    (cos*R+p1[0], -1*sin*R+p1[1]),
    (-1*cos*R+p1[0], -1*sin*R+p1[1]),
    (-1*R+p1[0], p1[1]),
    (-1*cos*R+p1[0], sin*R+p1[1]),
]
# رنگ کردن شش ضلعی
draw.polygon(hex_points, fill="blue")
draw.polygon(hex_points1, fill="red")

# ذخیره تصویر
img.save("map.png")

app = Ursina()


mp = Entity(model = "quad" , scale = 512 , texture="map.png" , x=256,y=-256)
mp = Entity(model = "quad" , scale = 10 , x= 200 , y = -200 , z=-1, color=color.black)
mp = Entity(model = "quad" , scale = 1)

def update():
    if held_keys["w"]:
        camera.z -= 10
    if held_keys["s"]:
        camera.z += 10





app.run(
)