# QA314.4 — Windows build/self-check real, GUI pendente

Compilação local Windows AMD64 CPython3.14.3 com deps exatas, 33 fontes base/3 overlays, cinco ativos gerados anteriormente reutilizados byte a byte. Apenas CSS estreito difere QA314.3; sem render/gerador. Self-check real do exe 4.0.0-qa.314.4 atesta9 ativos e PIL/NumPy/cv2. Build exit0, CPU1, 59,885s RAM mínima17,681GiB. EXE x64 onedir, setup separado PE x86 contêiner, SHA/bytes no recibo. Os três pares anteriores QA314.1/2/3 foram rechecados e permanecem idênticos. Nenhum binário, mídia, path pessoal, inventário de ambiente publicado.

Sem execução setup/instalação, HTTP smoke posterior ou GUI. Causa do overflow estreito confirmada em QA314.3, correção QA314.4 ainda necessita gate real 320/360/380/390 e cinco botões do header visíveis/hit/nomeados, toolbar/compare/status sem overlap e scroll; escopo restrito sem novo inpaint. Não promover produção.
