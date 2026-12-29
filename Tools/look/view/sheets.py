import sys; from PIL import Image
for c in sys.argv[1:]:
    s = Image.new('RGB', (6144, 2048)); g = '../blender/game/hero_' + c; [s.paste(Image.open(g + e).convert('RGB').resize((2048, 2048), Image.LANCZOS), (i * 2048, 0)) for i, e in enumerate(('.jpg', '_s.jpg', '_m.png'))]; s.save('../blender/game/sheet_%s.jpg' % c, quality=95)
