"""FOTON semantic-recreation laboratory: opt-in, independent preview/export.
No automatic scene inference, source pixel replacement or active database write.
A validated scene may be authored from user-confirmed semantics, not retrieved remotely.
"""
import hashlib,json,queue,threading
from pathlib import Path
import numpy as np
from PIL import Image,ImageTk

def abrir_laboratorio_semantico(root,imagem,origem=None):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    from .triagem_necessidade import diagnosticar
    from .interpretacao_semantica import observar
    from .motor_semantico import render_scene,validate_scene,detect_peaks
    from .emissao_discreta import avaliar_recriacao_emissiva
    if imagem is None:return messagebox.showinfo('Laboratório semântico','Abra uma imagem primeiro.')
    im=imagem.convert('RGBA').copy()
    if min(im.size)<384:return messagebox.showinfo('Laboratório semântico','O renderizador experimental requer região nativa de 384 × 384, sem ampliar.')
    win=tk.Toplevel(root);win.title('Laboratório semântico — recriação assistida');win.geometry('1100x820');win.transient(root)
    win.columnconfigure(0,weight=1);win.rowconfigure(4,weight=1)
    status=tk.StringVar(value='Diagnostique a região primeiro. Recriação não é recuperação óptica.')
    ttk.Label(win,text='Recriação semântica assistida: hipóteses de objetos, materiais e geometria; exportação independente da imagem original.',wraplength=1050).grid(row=0,column=0,sticky='ew',padx=10,pady=(10,4))
    fields=ttk.Frame(win);fields.grid(row=1,column=0,sticky='ew',padx=10)
    vx=tk.StringVar(value=str(max(0,(im.width-384)//2)));vy=tk.StringVar(value=str(max(0,(im.height-384)//2)))
    ttk.Label(fields,text='Recorte nativo 384×384; X').pack(side='left');ttk.Entry(fields,width=8,textvariable=vx).pack(side='left',padx=4);ttk.Label(fields,text='Y').pack(side='left');ttk.Entry(fields,width=8,textvariable=vy).pack(side='left',padx=4)
    intencao=tk.StringVar(value='desconhecida');ttk.Combobox(fields,state='readonly',values=('desconhecida','preservar_desfoque','nitidez_estrutura'),textvariable=intencao,width=22).pack(side='left',padx=4)
    opt=tk.BooleanVar(value=False);override=tk.BooleanVar(value=False);aceitar_gate=tk.BooleanVar(value=False)
    state={'roi':None,'diagnostico':None,'observacao':None,'scene':None,'result':None,'photos':[],'busy':False,'coord':None,'sha':None,'render_token':None,'gate':False};q=queue.Queue()
    detail=tk.Text(win,height=11,wrap='word');detail.grid(row=3,column=0,sticky='ew',padx=10,pady=4);detail.configure(state='disabled')
    panel=ttk.Frame(win);panel.grid(row=4,column=0,sticky='nsew',padx=10,pady=4);panel.columnconfigure((0,1),weight=1);panel.rowconfigure(1,weight=1)
    ttk.Label(panel,text='REFERÊNCIA DA REGIÃO').grid(row=0,column=0);ttk.Label(panel,text='RECRIAÇÃO ESTIMADA — não original recuperado').grid(row=0,column=1)
    panes=[ttk.Label(panel),ttk.Label(panel)];panes[0].grid(row=1,column=0,sticky='nsew');panes[1].grid(row=1,column=1,sticky='nsew')
    def show(a,b=None):
        state['photos']=[]
        for i,z in enumerate((a,b)):
            if z is None:panes[i].configure(image='');continue
            ph=ImageTk.PhotoImage(Image.fromarray(z));state['photos'].append(ph);panes[i].configure(image=ph)
    def report(t):
        detail.configure(state='normal');detail.delete('1.0','end');detail.insert('end',t);detail.configure(state='disabled')
    def disable_export(*_):
        state['result']=None;state['gate']=False;aceitar_gate.set(False)
        export.configure(state='disabled')
    def invalidate(*_):
        if state['busy']:return
        disable_export();state.update(roi=None,scene=None,diagnostico=None,observacao=None,coord=None,sha=None);opt.set(False);override.set(False);scene_btn.configure(state='disabled');render_btn.configure(state='disabled');status.set('Região ou intenção modificada; refaça o diagnóstico.')
    def diagnose():
        if state['busy']:return
        try:
            x,y=int(vx.get()),int(vy.get());
            if not 0<=x<=im.width-384 or not 0<=y<=im.height-384:raise ValueError('Recorte fora da imagem.')
            roi=np.array(im.crop((x,y,x+384,y+384)))
            if np.any(roi[...,3]!=255):raise ValueError('Região deve ser opaca; não inferir pixels invisíveis.')
            rgb=np.ascontiguousarray(roi[...,:3]);bgr=np.ascontiguousarray(rgb[...,::-1]);diag=diagnosticar(bgr,nominal_px=max(im.size),intencao=intencao.get());ob=observar(rgb)
            state.update(roi=rgb,diagnostico=diag,observacao=ob,scene=None,result=None,coord=(x,y),sha=ob['roi_sha256']);disable_export();show(rgb);opt.set(False);override.set(False)
            lines=[f"DECISÃO: {diag['decisao']} — {diag['hipotese']}",f"ROI SHA256 RGB: {ob['roi_sha256']}","Hipóteses de classe (não probabilidades, não autorização):"]
            for z in ob['objetos_observados'][:20]:
                hs=', '.join(j['classe']+': '+str(j['suporte_heuristico']) for j in z['hipoteses'][:3]);lines.append(f"{z['id']} — {hs}; classe confirmada: nenhuma; ambíguo: {z['ambiguidade']}")
            report('\n'.join(lines));scene_btn.configure(state='normal');render_btn.configure(state='disabled');status.set('Diagnóstico somente leitura. Para recriar, importe uma cena de hipóteses explicitamente confirmadas para esta ROI.')
        except Exception as e:messagebox.showerror('Diagnóstico semântico',str(e),parent=win)
    def load_scene():
        if state['busy'] or state['roi'] is None:return
        path=filedialog.askopenfilename(parent=win,title='Cena JSON com hipóteses confirmadas',filetypes=[('Cena JSON','*.json')]);
        if not path:return
        try:
            src=Path(path)
            if src.stat().st_size>200_000:raise ValueError('Cena JSON muito grande.')
            scene=json.loads(src.read_text(encoding='utf-8-sig'))
            if scene.get('roi_sha256_rgb')!=state['sha']:raise ValueError('Cena não corresponde à região diagnosticada (SHA diferente).')
            if scene.get('requires_explicit_opt_in') is not True:raise ValueError('Cena sem contrato explícito.')
            state.update(scene=scene);disable_export();opt.set(False);override.set(False);render_btn.configure(state='normal');status.set('Cena vinculada à ROI. Reveja as hipóteses/material/geometria e confirme antes de renderizar.')
            summary='\nCena importada (hipóteses):\n'+json.dumps(scene.get('objects',[]),ensure_ascii=False,indent=2)[:6000];detail.configure(state='normal');detail.insert('end',summary);detail.configure(state='disabled')
        except Exception as e:state['scene']=None;render_btn.configure(state='disabled');messagebox.showerror('Cena',str(e),parent=win)
    def receive():
        if not win.winfo_exists():return
        try:kind,result=q.get_nowait()
        except queue.Empty:win.after(150,receive);return
        state['busy']=False;diag_btn.configure(state='normal');scene_btn.configure(state='normal');render_btn.configure(state='normal')
        if kind=='erro':status.set('Render não realizado.');messagebox.showerror('Render',str(result),parent=win);return
        if state['render_token']!=(vx.get(),vy.get(),intencao.get(),bool(opt.get()),bool(override.get())):
            invalidate();return
        candidate,mask,info,auditoria=result;state['result']=candidate;state['gate']=all(z['gate_independente'] for z in auditoria);show(state['roi'],candidate)
        detail.configure(state='normal');detail.insert('end','\nAUDITORIA EMISSIVA (não fotorealismo):\n'+json.dumps(auditoria,ensure_ascii=False,indent=2));detail.configure(state='disabled')
        export.configure(state='normal' if state['gate'] else 'disabled');status.set(f"Recriação estimada: {int(mask.sum())} pixels de máscara. Gate independente: {'aprovado' if state['gate'] else 'não aprovado; aceite experimental para exportar'}. Nenhum original alterado.")
    def render():
        if state['scene'] is None or state['busy']:return
        if not opt.get():return messagebox.showinfo('Confirmação','Confirme explicitamente as hipóteses e aceite recriação, não recuperação óptica.',parent=win)
        if state['diagnostico']['decisao']!='reconstrucao_semantica_candidata' and not override.get():return messagebox.showinfo('Revisão humana','O detector não recomendou recriação. Só prossiga se confirmar intervenção humana assistida.',parent=win)
        if (int(vx.get()),int(vy.get()))!=state['coord']:return invalidate()
        disable_export();state['render_token']=(vx.get(),vy.get(),intencao.get(),bool(opt.get()),bool(override.get()));state['busy']=True;diag_btn.configure(state='disabled');scene_btn.configure(state='disabled');render_btn.configure(state='disabled');status.set('Renderizando cena semântica em CPU…');roi=state['roi'].copy();scene=state['scene']
        def work():
            try:
                candidate,mask,info=render_scene(roi,scene,accept_semantic=True)
                val=validate_scene(scene,accept_semantic=True);auditoria=[]
                for srcobj in scene['objects']:
                    if srcobj.get('primitive')!='cylinder':continue
                    rod=next(z for z in val['rods'] if z['id']==srcobj['id']);p0,_=detect_peaks(roi,rod);p1,_=detect_peaks(candidate,rod);g=avaliar_recriacao_emissiva(roi,candidate,srcobj['a'],srcobj['b'],srcobj['radius']);auditoria.append({'id':rod['id'],'picos_originais_px':[z['axial_px'] for z in p0],'picos_recriados_px':[z['axial_px'] for z in p1],'gate_independente':g['gate'],'recall_picos':g['recall_picos'],'precisao_picos':g['precisao_picos'],'gaps_preservados':[z['preservado'] for z in g['gaps']]})
                q.put(('ok',(candidate,mask,info,auditoria)))
            except Exception as e:q.put(('erro',str(e)))
        threading.Thread(target=work,daemon=True).start();win.after(150,receive)
    def save():
        if state['result'] is None or state['busy'] or (not state['gate'] and not aceitar_gate.get()):return
        path=filedialog.asksaveasfilename(parent=win,defaultextension='.png',filetypes=[('PNG','*.png')]);
        if not path:return
        try:
            target=Path(path).resolve()
            if target.suffix.lower()!='.png' or (origem is not None and target==Path(origem).resolve()):raise ValueError('Exporte PNG novo; preserve o original.')
            import io
            buf=io.BytesIO();Image.fromarray(state['result']).save(buf,format='PNG')
            with target.open('xb') as f:f.write(buf.getvalue())
            status.set('PNG independente exportado; não representa recuperação original.')
        except Exception as e:messagebox.showerror('Exportação',str(e),parent=win)
    diag_btn=ttk.Button(fields,text='Diagnosticar região',command=diagnose);diag_btn.pack(side='left',padx=4)
    scene_btn=ttk.Button(fields,text='Importar cena JSON',command=load_scene,state='disabled');scene_btn.pack(side='left',padx=4)
    checks=ttk.Frame(win);checks.grid(row=2,column=0,sticky='ew',padx=10)
    ttk.Checkbutton(checks,text='Confirmo hipóteses e aceito recriação estimada',variable=opt,command=disable_export).pack(side='left')
    ttk.Checkbutton(checks,text='Intervenção humana se diagnóstico abstiver',variable=override,command=disable_export).pack(side='left',padx=4)
    render_btn=ttk.Button(checks,text='Renderizar cena confirmada',command=render,state='disabled');render_btn.pack(side='left',padx=4)
    def aceitar_experimental():
        export.configure(state='normal' if state['result'] is not None and (state['gate'] or aceitar_gate.get()) and not state['busy'] else 'disabled')
    ttk.Checkbutton(win,text='Aceito exportar como experimento mesmo se o gate emissivo não aprovar',variable=aceitar_gate,command=aceitar_experimental).grid(row=5,column=0,sticky='w',padx=10,pady=2)
    export=ttk.Button(win,text='Exportar PNG da recriação (novo arquivo)',command=save,state='disabled');export.grid(row=6,column=0,sticky='ew',padx=10,pady=4)
    ttk.Label(win,textvariable=status,wraplength=1040).grid(row=7,column=0,sticky='ew',padx=10,pady=(2,8))
    for v in (vx,vy,intencao):v.trace_add('write',invalidate)
    return win
