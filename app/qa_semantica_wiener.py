"""QA sintético do binário congelado — sem arquivos, imagens ou banco do usuário."""
from pathlib import Path
import json,hashlib,cv2,numpy as np
from PIL import Image
from .motor_semantico import render_scene
from .triagem_necessidade import diagnosticar
from .interpretacao_semantica import observar
from .emissao_discreta import avaliar_recriacao_emissiva
from .mesa_wiener import analisar_regioes,gerar_candidato
def fixture():
    img=np.zeros((384,384,3),np.uint8);img[:]=[65,21,18]
    # Arbitrary test geometry, explicitly not user's scene.
    rod1=[[18,195],[355,31]]
    rod2=[[22,205],[350,356]]
    for a,b in (rod1,rod2): cv2.line(img,tuple(a),tuple(b),(82,82,100),14,cv2.LINE_AA)
    # exactly two points in each rod
    for a,b in (rod1,rod2):
        for t in (.28,.69):
            pos=tuple(np.rint(np.array(a)+(np.array(b)-a)*t).astype(int))
            cv2.circle(img,pos,5,(95,205,255),-1,cv2.LINE_AA)
    cv2.line(img,(147,147),(147,251),(255,207,66),9,cv2.LINE_AA)
    def pt(x):return [a/384 for a in x]
    raw={"schema_version":"1.0","requires_explicit_opt_in":True,"source":{"semantic_materials":"confirmado_usuario","geometry":"fixture_sintetica_nao_cliente"},"roi_sha256_rgb":hashlib.sha256(img.tobytes()).hexdigest(),"objects":[
        {"id":"lamp","primitive":"capsule","a":pt([147,147]),"b":pt([147,251]),"radius":4.5/384,"material":"metal_neon_orange","emission_rgb_linear":[1.05,.52,.10],"occlusion_order":0},
        {"id":"a","primitive":"cylinder","a":pt(rod1[0]),"b":pt(rod1[1]),"radius":7/384,"material":"cristal_plasma_azul","emission_rgb_linear":[.025,.32,.72],"phase":.3,"collars_axial":[],"occlusion_order":1},
        {"id":"b","primitive":"cylinder","a":pt(rod2[0]),"b":pt(rod2[1]),"radius":7/384,"material":"cristal_plasma_azul","emission_rgb_linear":[.025,.32,.72],"phase":1.2,"collars_axial":[],"occlusion_order":2}],
    "wall":{"material":"concreto_vermelho_indireto","seams_x":[.50,.84],"relief_segments":[[pt([20,150]),pt([35,165])]]},"intersections":[{"objects":["a","b"],"classification":"projected_overlap","depth_order":"b_front","origin":"synthetic"}]}
    return img,raw


def executar(destino):
    a,scene=fixture();before=a.copy();diag=diagnosticar(np.ascontiguousarray(a[...,::-1]),nominal_px=3840);obs=observar(a)
    assert not diag['aplicar_automaticamente'] and not obs['reconstrucao_autorizada']
    out,mask,info=render_scene(a,scene,accept_semantic=True)
    counts=[len(x['peaks']) for x in info['peak_evidence']]
    assert counts==[2,2] and out.shape==a.shape and np.array_equal(a,before) and np.array_equal(a[~mask],out[~mask])
    for src,ok in [(a,False),(np.bitwise_xor(a,1),True)]:
        try:render_scene(src,scene,accept_semantic=ok)
        except ValueError:pass
        else:raise RuntimeError('guard semantico falhou')
    x=np.full((384,384,3),25,np.uint8);cv2.line(x,(40,180),(340,180),(90,90,90),15);y=x.copy()
    for xx in [70,140,210,290]:cv2.circle(x,(xx,180),8,(50,150,250),-1)
    cv2.line(y,(40,180),(340,180),(50,150,250),9);x=cv2.GaussianBlur(x,(0,0),2);y=cv2.GaussianBlur(y,(0,0),2);ax=([40/384,180/384],[340/384,180/384],10/384)
    assert avaliar_recriacao_emissiva(x,x,*ax)['gate'] and not avaliar_recriacao_emissiva(x,y,*ax)['gate']
    w=np.full((507,704,3),25,np.uint8);cv2.rectangle(w,(65,50),(291,196),(160,190,210),-1);cv2.rectangle(w,(390,45),(636,185),(240,170,65),7);cv2.line(w,(55,270),(305,270),(220,210,150),5);cv2.line(w,(55,310),(305,420),(80,210,240),5);cv2.circle(w,(525,370),70,(220,200,85),7);cv2.circle(w,(525,370),31,(120,190,220),-1)
    im=Image.fromarray(cv2.GaussianBlur(w,(0,0),1.6)).convert('RGBA');res=analisar_regioes(im);roi=next(r['roi_px'] for r in res['regioes'] if r['elegivel_diagnostico']);candidate,meta=gerar_candidato(im,roi,1.6,.04,1.6,.03,0.,'fixture PSF medido');rejected,rej=gerar_candidato(im,roi,1.6,.04,.7,.03,0.,'fixture mismatch')
    ps0=float(cv2.PSNR(w,np.asarray(im)[...,:3]));ps1=float(cv2.PSNR(w,np.asarray(candidate)[...,:3]));assert meta['status']=='candidato' and rej['status']=='abstido' and ps1>ps0 and np.array_equal(np.asarray(rejected),np.asarray(im))
    with Path(destino).open('x',encoding='utf8') as f:json.dump({'ok':True,'semantico':True,'picos_sinteticos':counts,'roi_guard':True,'opt_in_guard':True,'outside_mask_exact':True,'no_auto_apply':True,'reject_continuous':True,'wiener_calibrado':True,'wiener_reject_mismatch':True,'wiener_psnr_before':ps0,'wiener_psnr_after':ps1,'optical_reconstruction':False},f,indent=2)
