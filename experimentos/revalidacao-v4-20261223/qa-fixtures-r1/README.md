# FOTON V4 — complemento de ativos sintéticos e pacote candidato R1
 
 Continuação da fonte publicada em 28d80ff9b7ee3fc7dbbdf8b499e08f99fcf74849, sem modificar sua pasta fonte/, a versão principal ou a instalação existente. As três imagens estáticas anteriores ficaram fora da publicação por opção de privacidade. O gerador deste complemento cria três **novos gráficos autorais de QA**, não os reconstrói, não lê fotografias e não substitui a homologação anterior.
 
 ## Preparar uma cópia para uso local
 
 A partir desta pasta, escolha uma cópia nova e isolada das 33 fontes em ../fonte (não a pasta de produção). As rotas do servidor exigem app/studio_web/fixture.png, reference.png e artifact.png. O gerador verifica os hashes de quatro arquivos críticos da candidata publicada e recusa qualquer um dos três arquivos já existente:
 
     python -B gerar_fixtures_qa.py --source /copia/isolada/fonte
 
 Cria charts RGB 320×240 com gradientes, amostras de cor, figuras, inscrição “FOTON QA SINTETICO NOVO” e “SEM FOTO”. Reference é transformação cromática alinhada; artifact tem interferência própria de 12 ciclos horizontais, necessária ao contrato da demonstração sintética. Não é uma marca de terceiros. A identidade e os hashes do gráfico anterior permanecem desconhecidos aqui; não compare o resultado estético com o arquivo anterior. O gerador valida bytes gravados, não sobrescreve e determinismo foi verificado na mesma versão Pillow; versões distintas podem mudar bytes PNG/fontes.
 
 Para o pequeno modo web local com as dependências previamente instaladas em ambiente separado, a partir da cópia fonte:
 
     python -B -m app.studio --no-browser
 
 Abra manualmente apenas o endereço loopback exibido, se desejar. Não exponha a rede nem o editor. O teste desta rodada não abriu o navegador nem alterou o programa instalado. O manifesto package-manifest-v4-qa1.json enumera fontes, ativos, versão de candidata e requisitos. Core smoke e native proposal são ambientes **alternativos**, não instale juntos nem faça alteração na máquina principal. O primeiro usa Pillow 13.0.0 e NumPy 2.3.5 (observados na nuvem); o segundo preserva os pins de visão do instalador existente para futura validação (não foi instalado ou homologado). Tkinter/pyvips e bibliotecas nativas específicas dependem da plataforma e não foram necessários ao smoke web.
 
 ## Prova real nova
 
     python -B test_fixture_routes.py --source ../fonte --manifest ../manifesto-fonte.json
 
 O teste copia para contextos temporários somente 33 arquivos cujos SHA conferem com o manifesto; não lê nem copia imagens originais. Gera novas imagens em dois estágios, verifica igualdade de hashes, recusa sobrescrita, dimensões, origem sintética e conteúdo de frequência da interferência (não executa a limpeza FFT). Executa o Handler real do FOTON via HTTP loopback com um núcleo CPU; fecha servidor ao terminar e não abre navegador.
 
 Resultado: 24/24 verificações, 1,167026 s. Todas oito rotas de recursos reais retornaram HTTP200 com bytes idênticos (/, index, CSS, JS, ícone e três PNGs), rota desconhecida404, Host incorreto403, endpoint de status real, token efêmero não divulgado, POST sem token403. A operação básica nova de edição de exposição .25 aceitou o gráfico e retornou PNG decodificável 320×240 com pixels modificados. Não houve execução externa.
 
 - fixture.png: 6.163 B, SHA 7b819b3ad8474272e8a5d7a5011c23bdbac7f6ef03ad3ff9a0ce2afd5f37a6b0
 - reference.png: 7.765 B, SHA c3b6c80754fccbdb0868a0ebfbbe130b9e87e885f88633c1b8b62ed3121f9aa1
 - artifact.png: 9.470 B, SHA 390cdcb859cca5092508e50fcca75ce95b772eda34f177b8e61429502dc89998
 
 Os três gráficos foram inspecionados localmente; nenhuma imagem binária foi publicada. Recibo proof-fixtures-r1.json sem token ou conteúdo de usuário. OpenCV e scikit-image indisponíveis na nuvem; fallback também indisponível, por depender de OpenCV. Não testamos novamente P3, FFT, óptica, caminhos nativos ou os 31/36 casos anteriores. Esta rodada demonstra servidor, ativos e uma edição básica reais, não homologação visual da UI nem de todas as funções.
 
 ## Proposta de empacotamento Windows (ainda NÃO executada)
 
 Criar candidatura isolada com rótulo V4-QA-fixtures-r1 e sem versão de release definida; identidade proposta separada FotonStudio.Editor.V4.QA, sem substituir FotonStudio.Editor ou usar atualização automática de produção. Preparar a estrutura app/studio_web com os sete ativos listados no manifesto; incluir launcher dedicado/shell local compatível com o servidor V4, empacotar dependências e licenças, construir executável candidato e instalador Inno em CI Windows isolada, então validar abrir, importar, exportar, rodar visão nativa/scikit-image, atualizar e rollback. A CI atual main 0.10.0 usa outros caminhos; não foi disparada, não gerou novo instalador, e não deve ser modificada sem plano específico. O manifesto é proposta de pacote de fontes, não instalador nem aprovação de distribuição.
