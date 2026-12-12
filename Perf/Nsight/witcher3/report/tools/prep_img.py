from PIL import Image, ImageDraw, ImageFont, ImageOps
import numpy as np, shutil, os
S='img/'; O='D:/unity/3D/Perf/Nsight/witcher3/report/img/'
FONT=ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc',22)
def stretch(name,out=None,lo=1,hi=99.5,gamma=0.8):
    im=np.asarray(Image.open(S+name+'.png').convert('RGB')).astype(np.float32)
    l=np.percentile(im,lo); h=np.percentile(im,hi); h=max(h,l+1)
    im=np.clip((im-l)/(h-l),0,1)**gamma
    Image.fromarray((im*255).astype(np.uint8)).save(O+(out or name)+'.png')
plain=['final','csm0','csm1','csm2','csm3','gb0','gb1','gb2','depth','stencil','local_shadow_atlas','shadow_2048','ao','shadow_mask']
for n in plain: shutil.copy(S+n+'.png',O+n+'.png')
for n in ['terrain_shadow','lit_tiled','lit_all','scene_forward','scene_ssr','fsr_in','fsr_out','pre_lut','post_lut','bloom640']: stretch(n)
stretch('ssr_raw',hi=99.0,gamma=0.6); stretch('ssr_denoised',hi=99.0,gamma=0.6); stretch('motion',gamma=0.7)
# FSR crop compare: same normalized region
def crop(name,box):
    im=Image.open(O+name+'.png'); w,h=im.size
    return im.crop((int(box[0]*w),int(box[1]*h),int(box[2]*w),int(box[3]*h)))
box=(0.55,0.25,0.95,0.75)
a=crop('fsr_in',box).resize((480,375),Image.NEAREST); b=crop('fsr_out',box).resize((480,375),Image.LANCZOS)
c=Image.new('RGB',(980,410),'white'); c.paste(a,(0,35)); c.paste(b,(500,35)); d=ImageDraw.Draw(c)
d.text((5,3),'FSR 前：853×533（放大顯示）',fill='black',font=FONT); d.text((505,3),'FSR 後：1280×800',fill='black',font=FONT)
c.save(O+'fsr_compare.png')
# annotated UI
ui=Image.open('ui_trace.png').convert('RGB'); d=ImageDraw.Draw(ui)
F2=ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc',30)
boxes=[(1,(246,313,780,716),'事件清單'),(2,(782,228,1432,628),'時間軸'),(3,(1448,228,1912,600),'吞吐量摘要'),(4,(1346,652,1912,876),'Shader 取樣')]
for n,(x0,y0,x1,y1),lab in boxes:
    d.rectangle((x0,y0,x1,y1),outline=(236,70,71),width=4)
    d.rounded_rectangle((x0+6,y0+6,x0+46,y0+46),radius=8,fill=(236,70,71)); d.text((x0+17,y0+6),str(n),fill='white',font=F2)
ui.save(O+'nsight_ui.png')
print(sorted(os.listdir(O)))
