# QA314.2 — Windows build/self-check realizado, visual pendente

A execução em Windows AMD64 CPython 3.14.3 usou os 33 fontes pinados e três arquivos overlay, reusou os cinco ativos QA314.1 já gerados (bytes exatos), sem gerador. PyInstaller onedir x64 e Inno Setup x86 contêiner foram compilados em saída nova; self-check real comprovou a versão 4.0.0-qa.314.2, nove ativos e importações PIL/NumPy/cv2 exatas. Exit0 59,831s com CPU1 e RAM livre mínima 17,793 GiB. Os EXE/setup QA314.1 foram rechegados por tamanho/SHA e permaneceram idênticos. O recibo conserva somente metadados técnicos e hashes; ambiente integral, caminhos, binários e mídia não são publicados.

Nenhuma instalação, HTTP smoke posterior, GUI ou aprovação visual atual. QA314.1 visual 12/13 reprovada continua histórica. Antes de promover, validar o divisor, teclas, cancelamento, inpaint, acessibilidade e mobile no produto efetivamente compilado; depois gate de instalação/rollback/update. Este pacote QA não é produção.
