from pathlib import Path
from PIL import Image, ImageDraw
def garantir(pasta):
    pasta=Path(pasta);pasta.mkdir(parents=True,exist_ok=True)
    png,ico=pasta/"logo.png",pasta/"app.ico"
    im=Image.new("RGBA",(512,512));d=ImageDraw.Draw(im)
    def xy(seq):return [(x*4,y*4) for x,y in seq]
    d.rounded_rectangle((16,16,496,496),radius=96,fill="#0A1428",outline="#22D3EE",width=12)
    d.line(xy([(12,64),(42,64)]),fill="#F8FAFC",width=24)
    d.polygon(xy([(64,27),(100,94),(28,94)]),fill="#15334C")
    d.line(xy([(64,27),(100,94),(28,94),(64,27)]),fill="#A5F3FC",width=20,joint="curve")
    for end,col in [((115,41),"#FBBF24"),((116,64),"#22D3EE"),((115,87),"#C084FC")]:
        d.line(xy([(73,64),end]),fill=col,width=20)
    im=im.resize((256,256),Image.Resampling.LANCZOS)
    im.save(png);im.save(ico,sizes=[(n,n) for n in (16,24,32,48,64,128,256)])
    return png,ico
if __name__=="__main__":garantir(Path(__file__).resolve().parent.parent/"identidade_visual")
