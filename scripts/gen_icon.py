from PIL import Image, ImageDraw, ImageFont
FONT='/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
PAPER=(247,244,238); RED=(153,68,51)

def draw(size, fg_only=False, mono=False):
    S=size*4
    im=Image.new('RGBA',(S,S),(0,0,0,0) if (fg_only or mono) else PAPER+(255,))
    d=ImageDraw.Draw(im)
    col=(255,255,255,255) if mono else RED+(255,)
    if not fg_only and not mono:
        # 双细框
        m=S*0.10; w=max(2,S//170)
        d.rectangle([m,m,S-m,S-m],outline=col,width=w)
        d.rectangle([m+w*2.2,m+w*2.2,S-m-w*2.2,S-m-w*2.2],outline=col,width=w//2 or 1)
    # 字：毛
    f=ImageFont.truetype(FONT,int(S*(0.40 if not fg_only else 0.34)),index=2)
    t='毛'
    bb=d.textbbox((0,0),t,font=f)
    d.text(((S-(bb[2]-bb[0]))/2-bb[0],(S-(bb[3]-bb[1]))/2-bb[1]+S*0.005),t,font=f,fill=col)
    return im.resize((size,size),Image.LANCZOS)

outs={'mdpi':48,'hdpi':72,'xhdpi':96,'xxhdpi':144,'xxxhdpi':192}
import os
root='dist/apk-maoshi/app/src/main/res'
for k,v in outs.items():
    os.makedirs(f'{root}/mipmap-{k}',exist_ok=True)
    draw(v).save(f'{root}/mipmap-{k}/ic_launcher.png')
draw(432,fg_only=True).save(f'{root}/mipmap-xxxhdpi/ic_launcher_foreground.png')
draw(432,mono=True).save(f'{root}/mipmap-xxxhdpi/ic_launcher_monochrome.png')
os.makedirs(f'{root}/mipmap-anydpi-v26',exist_ok=True)
open(f'{root}/mipmap-anydpi-v26/ic_launcher.xml','w').write('''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background"/>
    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>
    <monochrome android:drawable="@mipmap/ic_launcher_monochrome"/>
</adaptive-icon>''')
open(f'{root}/mipmap-anydpi-v26/ic_launcher_round.xml','w').write(open(f'{root}/mipmap-anydpi-v26/ic_launcher.xml').read())
os.makedirs(f'{root}/values',exist_ok=True)
open(f'{root}/values/colors.xml','w').write('''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="ic_launcher_background">#F7F4EE</color>
</resources>''')
print('icon ok')
