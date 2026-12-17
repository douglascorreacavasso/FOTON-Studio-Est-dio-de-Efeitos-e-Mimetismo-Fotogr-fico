# FOTON Studio

Editor de efeitos e mimetismo fotográfico — fundação V0.1.0. Python 3.10+ e Tkinter. Instale `pip install -r requirements.txt`; execute `python -m app`. Autoteste `python -m app --autoteste`; testes `python -m unittest discover -s tests -v`. Grafo interno adaptativo local, sem tela própria. Ícone gerado ao iniciar e por `python -m ferramentas.gerar_identidade`. Não há instalador homologado nem editor profissional completo. [Arquitetura e botões](documentos/ARQUITETURA.md). Autor: Douglas Corrêa Cavasso.

## Rodada V5 — prova de integração
OpenCV para transferência de cor LAB em pares alinhados, receita reutilizável, intensidade, máscara e Delta E76. Teste sintético em par separado. Não resolve textura, luz espacial ou editor completo.
Executar: `python -m app.mimetismo_v3 --help`. Instalar dependências de desenvolvimento conforme requirements.txt. Arquitetura: [V4 combinada](documentos/ARQUITETURA-COMBINADA-V4-20261217.md). Testes em CI vinculados ao commit; não homologação. Sem alteração da entrada legada, sem release ou instalador novo.
