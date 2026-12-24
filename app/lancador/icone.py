from PIL import Image, ImageDraw
s=1024; im=Image.new("RGBA",(s,s),(0,0,0,0)); d=ImageDraw.Draw(im)
d.rounded_rectangle((0,0,s-1,s-1),230,fill="#151515")
k=5.4; ox=(s-140*k)/2; oy=(s-116*k)/2
P=lambda pts:[(ox+x*k,oy+y*k) for x,y in pts]
d.polygon(P([(10,113),(10,45),(12,42),(39,22),(43,21),(46,23),(112,80),(112,96),(94,110),(91,111),(87,109),(42,70),(42,89)]),fill="#F5F4F0")
d.polygon(P([(82,29),(119,3),(130,3),(130,88),(127,92),(107,108),(107,37),(82,54)]),fill="#D66B42")
d.polygon(P([(10,48),(12,42),(39,22),(43,21),(46,23),(46,62),(14,42)]),fill="#C4C2BE")
im=im.resize((256,256),Image.LANCZOS); im.save("app/web/icone.ico",sizes=[(n,n) for n in (16,24,32,48,64,128,256)])
