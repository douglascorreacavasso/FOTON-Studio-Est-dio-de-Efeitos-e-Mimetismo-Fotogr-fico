"""Ensaios locais e opcionais de motores MOTRIZ. CPU, sem rede, sem escrita em fontes."""
import os,sys,json,hashlib,subprocess,tempfile
from pathlib import Path
import numpy as np,cv2
HASHES={'hatl': {'einops/__init__.py': 'acacaf13ae1b60c38c5c01b811f30c4951b1805674c79d5db7cda946cc389471', 'einops/_backends.py': 'ec10222967412cbbc08abc9f8700dbc318251835bd0e1e4534c4f51114aecf19', 'einops/_torch_specific.py': 'c8c6907aa0198412d647543e26feae4483497f344e84b6feaf328a7afa5e7d45', 'einops/array_api.py': '8ce6fc461c0b4bdc286ff63f7bf2ab9c147a8a140fa01d8bcb4b5fac7afefd99', 'einops/einops.py': 'b17bc3f12585aae7f38b24092913e67c018754dd5c303bd838f36e67c2f55d05', 'einops/experimental/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'einops/experimental/indexing.py': 'c8515f956dfe915ebfe4f3c953bfe3389b090425825a513874696ef60c123d7a', 'einops/layers/__init__.py': 'bc1b6702dd9a7ece1096aa5e154e1d95937106e0bd2179777e68a593ed8ecc73', 'einops/layers/_einmix.py': '90dc96d390441be9a2329bb5bc642a297afc38931efb1c1e4bf68c520b9eaea3', 'einops/layers/flax.py': 'cc5cbcde048b466df570bb8a151bd9f36fc7b1e7e75cf6d1be42998752a40b52', 'einops/layers/keras.py': 'fbb4a8d30f78a61bdff47756d318b6992781834daa54fbc0c9fa7fd57474d8d3', 'einops/layers/oneflow.py': '6043f3cf8c5cec10d141f6fcba50f7b5ea9025d6ceeaa420ed9e0a20f5532f3f', 'einops/layers/paddle.py': 'f1c45943c053f6f60473387ba4d3eba2e4ccff75e32edcb686ddac76f5cd1622', 'einops/layers/tensorflow.py': '4fdba1495c1b5d111a85cdf5011007a0de4afbbcecb92f0d44d3dd63a664d417', 'einops/layers/torch.py': 'e74e06f7d904832edd93550f05b8fd873266664007c1584c0c537ff09fa9dc2f', 'einops/packing.py': 'd7037dbcc6be728ab5462391fcdbb6697aa0224ac37f78fe37543e60dd3ec56a', 'einops/parsing.py': 'c5ba9cbf045e2e244e12e7287a0676d1642210794b834bb1a3fbd8a1ecca07fe', 'einops/tests/__init__.py': '08b2821af1530b0994a14c5f6be2461d040bf5ce37ad38aa89e9d58d3d7c3e17', 'einops/tests/run_tests.py': '57cabbfd8f5d324b272ecaa86ea3476d1d23f1d542be8d6139e07602343cdcda', 'einops/tests/test_einsum.py': '79f4bbca726fc08dd515f4f3a58aee5a72988715b2c5f47375b5ec3276451d63', 'einops/tests/test_examples.py': 'a6c77ffc258e717d89e403d7c6c151bd79692a6f728a84d012711e6c44ad3ca7', 'einops/tests/test_layers.py': 'a1055f5371b3b17abf749577664601246a7c12e98912d3d107479183aa5a2daf', 'einops/tests/test_ops.py': 'a258f327637893be508d2b6168e011e24e7b8f4c812a3b92ac369cec9b991da9', 'einops/tests/test_other.py': '6a0fe1ea8cf780c1fc324778091e505d7c3d92679811e7d4686a1b5c48078cc3', 'einops/tests/test_packing.py': '3dd20ebc7af52bb778179b3532d080388ac892f027889070e709db9e90f1df19', 'einops/tests/test_parsing.py': '5ca1487b5d059696b98131359475de62dd462aba1791423e6f5f0f6adfee41e1', 'hat_arch_inference.py': '3f996226f538e6842d2d34afd7665c158b5a55557a9a161c0380bf7f60fb1360', 'motor.py': '093b944c402e6497fea26ca857d273ee8e8cefac8b0aec78381814f136887963'}, 'depth': {'motor.py': '727b8564a05427113c6ea4d46f9b1739a1094d9462834f54f55e48a5ea02919b', 'source/depth_anything_v2/dinov2.py': 'd22df8d0da44c8525ebed898fd9c33b3acfcda919a84d577cc2a08bfd3d50ac1', 'source/depth_anything_v2/dinov2_layers/__init__.py': 'e3c28c7b775165b6844000eb69f44d104d6c3803ac7da5d59f6ac3ecfb46d9d8', 'source/depth_anything_v2/dinov2_layers/attention.py': '0d2410ce8b8b4499a6b0cdab939ae2bceab8971efd8660d999b0f3088f28cbf7', 'source/depth_anything_v2/dinov2_layers/block.py': '093266ea08084c7cce7b8ddd779ecfaaa13055735faa8a7d68b5924f385b395b', 'source/depth_anything_v2/dinov2_layers/drop_path.py': '949100aac4d9c19c9d65319dbd362886c5d46a72d7586ba4fd500e9f1d51570c', 'source/depth_anything_v2/dinov2_layers/layer_scale.py': '356817b5d1390737128cbcc03a5333fd3060b73beae478772282ccb851d0ef85', 'source/depth_anything_v2/dinov2_layers/mlp.py': 'c18c5b3f021408597a473bb710070ec3fb3b39f5a2e42e88ae83ced425a608b5', 'source/depth_anything_v2/dinov2_layers/patch_embed.py': 'b3f82e19926c9cfb63f10136aca5e8a723bde1ad62dae1d04f90d405f9439baf', 'source/depth_anything_v2/dinov2_layers/swiglu_ffn.py': 'df81d9901240214edc1831ce1b77558dcd6227b29a2f000fc5f546df55d2d09a', 'source/depth_anything_v2/dpt.py': 'ed3eec8740507c528a9560a355c98acfbd46b2bc465337d0e9bd5143d4016757', 'source/depth_anything_v2/util/blocks.py': '351aa24b8af4bef923ebe3bed5e5e8503b08e39bf06ee045d6444a485a2036a8', 'source/depth_anything_v2/util/transform.py': 'a97df1dbb687457a40c387fdc3482edee7ddc5c142c7d2735ca6235a8ae2885f'}}
WEIGHTS={"hatl":(165774123,"5992bd38522f2b8faf11ea4bd8ee08de92465bb66892166576999afc36d60043"),"depth":(99218434,"715fade13be8f229f8a70cc02066f656f2423a59effd0579197bbf57860e1378")}
WORKER="""import sys,os,importlib.util,numpy as np
mode,root,src,dst=sys.argv[1:5]
sys.path.insert(0,root) if mode=='hatl' else None
spec=importlib.util.spec_from_file_location('motor_verificado',os.path.join(root,'motor.py'));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
a=np.load(src,allow_pickle=False)
if mode=='hatl': z=mod.upscale(a,device='cpu')
else: z=mod.infer_rgb(a,device='cpu',input_size=196)
np.save(dst,z,allow_pickle=False)
"""
def _sha(p):
    q=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):q.update(b)
    return q.hexdigest()

def _config(path,mode):
    if mode not in HASHES:raise ValueError('motor externo desconhecido')
    c=json.loads(Path(path).read_text(encoding='utf8'));m=c[mode]
    py=Path(c['python']).resolve();work=Path(c['scratch']).resolve();root=Path(m['dir']).resolve();weight=Path(m['weights']).resolve()
    if py.name.lower()!='python.exe' or not py.is_file() or not work.is_dir() or not root.is_dir():raise ValueError('runtime local ou pasta de ensaio ausente')
    for name,want in HASHES[mode].items():
        p=(root/name).resolve()
        if not p.is_relative_to(root) or not p.is_file() or _sha(p)!=want:raise ValueError('fonte do motor diverge: '+name)
    if mode=='hatl' and {str(p.relative_to(root)).replace('\\','/') for p in root.rglob('*.py')}!=set(HASHES[mode]):raise ValueError('arquivos Python inesperados no motor HAT-L')
    size,want=WEIGHTS[mode]
    if not weight.is_file() or weight.stat().st_size!=size or _sha(weight)!=want:raise ValueError('peso oficial ausente ou SHA incorreto')
    env=dict(os.environ,CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    if mode=='hatl':env['MOTRIZ_HATL_WEIGHTS']=str(weight)
    else:
        source=Path(m['source']).resolve();cvsite=Path(m['cvsite']).resolve()
        if source!=(root/'source').resolve() or not (cvsite/'cv2').is_dir():raise ValueError('fonte Depth ou OpenCV isolado ausente')
        pyfiles={str(p.relative_to(root)).replace('\\','/') for p in (source/'depth_anything_v2').rglob('*.py')}
        if pyfiles!=set(k for k in HASHES[mode] if k.startswith('source/')):raise ValueError('arquivos Python inesperados em Depth')
        env.update(MOTRIZ_DEPTH_V2_SOURCE=str(source),MOTRIZ_DEPTH_V2_WEIGHTS=str(weight),MOTRIZ_CV2_SITE_PACKAGES=str(cvsite))
    return py,work,root,env

def ensaiar(rgb,modo,config):
    if not isinstance(rgb,np.ndarray) or rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3 or min(rgb.shape[:2])<64:raise ValueError('imagem RGB8 com no minimo 64 px por eixo')
    py,work,root,env=_config(config,modo);h,w=rgb.shape[:2]
    if modo=='hatl':
        from .diagnostico_4k import diagnosticar
        n=min(384,h,w)//4*4;y=(h-n)//2;x=(w-n)//2;ref=rgb[y:y+n,x:x+n].copy();diag=diagnosticar(cv2.cvtColor(ref,cv2.COLOR_RGB2BGR))
        if diag['fracao_ensaio']!=.25:raise ValueError('recorte central nao justifica ensaio AREA 25%; escolha uma regiao redundante')
        entrada=cv2.resize(ref,(n//4,n//4),interpolation=cv2.INTER_AREA)
    else:
        escala=min(1,384/max(h,w));ref=cv2.resize(rgb,(max(16,round(w*escala)),max(16,round(h*escala))),interpolation=cv2.INTER_AREA);entrada=ref
        if max(ref.shape[:2])/min(ref.shape[:2])>3:raise ValueError('aspecto acima de 3 para o ensaio Depth')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0);temp=Path(tempfile.mkdtemp(prefix='ensaio-',dir=work));src=temp/'entrada.npy';dst=temp/'resultado.npy'
    try:
        np.save(src,entrada,allow_pickle=False)
        cmd=[str(py),'-B','-I','-c',WORKER,modo,str(root),str(src),str(dst)]
        # PyInstaller on Windows sets its own DLL directory, inherited by a child.
        # Temporarily restore native search during creation of the external Python process.
        if os.name=='nt' and getattr(sys,'frozen',False):
            import ctypes
            frozen_dir=str(getattr(sys,'_MEIPASS',Path(sys.executable).parent))
            env['PATH']=os.pathsep.join(x for x in env.get('PATH','').split(os.pathsep) if not x.lower().startswith(frozen_dir.lower()))
            dll=ctypes.windll.kernel32.SetDllDirectoryW
            if not dll(None):raise ValueError('nao foi possivel isolar a busca DLL do runtime externo')
            try:proc=subprocess.Popen(cmd,env=env,cwd=str(temp),stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=flags)
            finally:dll(frozen_dir)
        else:proc=subprocess.Popen(cmd,env=env,cwd=str(temp),stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=flags)
        try:stdout,stderr=proc.communicate(timeout=150)
        except subprocess.TimeoutExpired:
            proc.kill();proc.communicate();raise ValueError('tempo limite de 150 s no ensaio CPU')
        if proc.returncode or not dst.is_file():raise ValueError('motor local falhou: '+stderr.decode(errors='replace')[-1000:])
        z=np.load(dst,allow_pickle=False)
        if modo=='hatl':
            if z.shape!=ref.shape or z.dtype!=np.uint8:raise ValueError('saida HAT-L incompatível')
            resultado=z;meta={'modo':'HAT-L PSNR, AREA 25% -> x4','cpu':True,'recorte':[x,y,n,n],'tamanho_preservado':True,'nao_recuperacao_optica':True,'psnr_vs_referencia_atual':float(cv2.PSNR(ref,z))}
        else:
            if z.shape!=ref.shape[:2] or z.dtype.kind!='f' or not np.isfinite(z).all():raise ValueError('mapa Depth invalido')
            norm=np.clip((z-z.min())/max(float(z.max()-z.min()),1e-8)*255,0,255).astype(np.uint8);resultado=cv2.cvtColor(cv2.applyColorMap(norm,cv2.COLORMAP_INFERNO),cv2.COLOR_BGR2RGB);meta={'modo':'Depth Anything V2 Small: profundidade inversa relativa','cpu':True,'metrica':False,'arte_abstrata_incerteza_alta':True}
        return ref,resultado,meta
    finally:
        for p in (src,dst):
            if p.exists():p.unlink()
        try:temp.rmdir()
        except OSError:pass
