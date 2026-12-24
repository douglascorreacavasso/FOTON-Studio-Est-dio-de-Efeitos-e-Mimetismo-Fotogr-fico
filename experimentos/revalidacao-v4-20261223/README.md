# FOTON V4 — revalidação e recuperação de projeto (candidata isolada)
 
 Reconciliação de fonte de uma revalidação Windows já executada, não novo teste ou entrega de instalador. A versão preexistente do GitHub está preservada. Branch base revisao/reconstrucao-v2-20261217, commit b508d3465faf7673a95a8933803cc597304aabae. Das 33 fontes textuais, apenas 2 tinham bytes idênticos na raiz dessa branch; 11 diferiam e 20 estavam ausentes. Por isso a cópia está em subpasta separada, não substitui a aplicação existente.
 
 ## Fonte e escopo
 
 A pasta fonte/ contém 33 arquivos de código e testes exatamente como na candidata validada, incluindo NumPy/OpenCV fallback, ICC, interface studio_web e correção JS de recuperação de receita/histórico. O manifesto lista os hashes originais. O ZIP anterior de correções SHA256 87e810bcddca3431f0e3949be830369abe17351c307b97b9d3015135ba322595 continha o mesmo studio.js e patch. O SHA do studio.js corrigido é 41756d649b3cc25b66a005d3dbfa43d802b4f048b3f40a9cb8b61c23d008852f.
 
 Não estão incluídos PNGs, ICC binários, projetos, arquivos de imagens, backups, perfis de navegador ou executáveis. Apenas o ícone SVG simples de código e as fontes. Nenhuma biblioteca de terceiros é redistribuída; Pillow, Tkinter, NumPy, OpenCV, scikit-image, Little CMS e pyvips são dependências externas apropriadas às plataformas. Não foi encontrado arquivo LICENSE na raiz verificada; esta publicação autorizada de fonte não implica concessão de licença de terceiros.
 
 ## Evidência histórica (23/12, não repetida nesta publicação)
 
 - 31/36 regressões padrão passaram; 5 não executadas por ausência de scikit-image. Separadamente os 5 contratos equivalentes passaram usando fallback NumPy/OpenCV. Não equivale a validação nativa scikit-image.
 - API 4/4: LUT sintético MAE 25→0; máscara 9.216 pixels protegidos; FFT/inpaint somente artefato sintético autorizado, recusa sem autorização e não-fixture; óptica fallback SSIM 0,968595 e ΔE00 9,558 no par alinhado.
 - Edge 5/5, zero erros JS: clonagem/exportação, edição/restauração, limpeza, óptica e reabertura.
 - ICC Display P3 sintético com Little CMS/D65, primárias P3 e curva sRGB: perfil exato incorporado na imagem API e UI; retorno sRGB MAE 0,104167. Perfil não P3 recusado. Lote 2/2 PNG 128×96.
 - A versão anterior descartava LUT e histórico após reabrir. O patch project-roundtrip.patch corrige isso: LUT reaberto idêntico byte por byte, receita inválida recusada sem alterar estado, desfazer e modo restaurados, rótulo não confiável ignorado; ICC e lote preservados. Os recibos distinguem antes e depois. Nenhuma fotografia real ou calibração de monitor homologada por esta prova.
 
 evidencia-revalidacao-sanitizada.json consolida os quatro JSONs originais com SHA; remove somente a localização privada da cópia analisada. Nenhuma verificação foi repetida durante a publicação. Os scripts validate.py, test_extended.py e test_p3.py mantêm a lógica original do ensaio, requerem o mesmo ambiente e arquivos autorizados. Os dois primeiros têm apenas a localização padrão do Edge Windows, não perfil do usuário.
 
 ## Dependências, execução e pendências
 
 Os módulos Python podem ser importados em ambiente adequado (Python 3.12 de referência; Pillow, NumPy, OpenCV e Tkinter; caminho scikit-image opcional; Little CMS para a prova P3; Playwright/Edge para QA). O servidor web é python -m app.studio --no-browser a partir de fonte/, em endereço loopback. **Não é pacote web executável completo nesta publicação**: requer os três PNGs sintéticos originais autorizados em fonte/app/studio_web/ (fixture.png, reference.png e artifact.png), que foram deixados privados na QA local. Não foi localizado gerador exato destes três arquivos nesta cópia. validate.py cria suas próprias amostras de API fixture-original.png/fixture-reference.png, mas isso não substitui as três amostras estáticas do servidor nem reproduz sua prova. Não use imagens de terceiros para construir o fixture de limpeza. 
     
 O instalador permanece pendente para esta candidata. O fluxo existente no main (commit 2bafbb919d19bc0ca5bde178f5cbbccb7c8e9eef) é 0.10.0, Windows-latest/Python3.12, requirements-visao.txt (NumPy 2.2.6, OpenCV 4.12.0.88 e scikit-image 0.25.2), Inno Setup e instalação/autoteste/desinstalação, mas empacota o aplicativo-raiz e dados identidade_visual, não esta candidata isolada. Não foi disparado nem modificado: ainda é necessário manifesto de empacotamento específico com ativos autorais autorizados, regressão nativa scikit-image e teste de instalação/atualização separado. Não há promessa de instalador V4, execução nativa não comprovada ou homologação de todas as telas. A versão instalada permanece intacta.
