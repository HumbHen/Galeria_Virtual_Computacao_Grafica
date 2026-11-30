# Entre Formas

Galeria virtual da disciplina de Computação Gráfica do CEFET-MG. A sala tem cinco quadros com atividades da disciplina, três esculturas giratórias e um refletor por obra. Durante a visita em primeira pessoa, é possível consultar os relatórios dos quadros e das esculturas. Os três refletores dos pedestais projetam sombras e as luminárias emitem pequenos pontos luminosos ao longo dos feixes.

![Vista inicial da galeria Entre Formas](docs/galeria.jpg)

## Executar

Use Python 3.10 ou superior, um driver com OpenGL 3.3 Core e uma sessão gráfica. No terminal, dentro da pasta do projeto:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

No Windows com PowerShell, use `py -m venv .venv` e `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. Execute com `.\.venv\Scripts\python.exe main.py`.

Se o Linux acusar ausência de OpenGL ou do backend de janela, confira as bibliotecas do sistema e o driver gráfico. Em Debian/Ubuntu, os pacotes de runtime normalmente usados são `libgl1` e `libglfw3`.

Após abrir o aplicativo, clique em **Entrar** ou pressione **Enter** na tela inicial.

## Controles

| Controle | Ação |
| --- | --- |
| **W / A / S / D** | Andar pela sala |
| **Mouse** | Olhar ao redor |
| **L** | Alternar os refletores, as sombras e as partículas |
| **P** | Pausar ou retomar as esculturas |
| **R** | Retornar à posição inicial da câmera |
| **E** | Inspecionar o quadro ou a escultura que você está vendo de perto |
| **Roda do mouse** | Rolar as páginas do relatório aberto |
| **X** no canto superior direito | Fechar o relatório e retomar a visita |
| **Esc** | Fechar o relatório aberto ou sair da galeria |

## Relatórios das atividades

O acervo reúne sete PDFs para oito obras. Os cinco quadros usam os arquivos `01.pdf` a `05.pdf`. A Órbita e a Esfera vazada compartilham o relatório `06.pdf`, e a Pirâmide usa `07.pdf`. [Lista dos relatórios](relatorios/README.md)

Aproxime-se de um quadro ou de uma escultura, olhe para a obra e pressione **E** quando aparecer **Inspecionar**. A câmera, as esculturas e as partículas ficam paradas durante a leitura. Use a roda do mouse para percorrer o documento e clique no **X** ou pressione **Esc** para retomar a visita.

Se já tiver uma instalação da galeria, rode `python -m pip install -r requirements.txt` no mesmo ambiente Python para incluir o leitor de PDF.

## Personalizar a tela inicial

Os ajustes estão no começo de [galeria/menu.py](galeria/menu.py).

| Ajuste | Como mudar |
| --- | --- |
| Foto | Aponte `IMAGEM_FUNDO` para outra captura dentro do projeto. |
| Desfoque | Aumente ou diminua `DESFOQUE`. Use `0` para mostrar a foto nítida. |
| Brilho | Diminua `BRILHO_FUNDO` para escurecer a imagem. Use `1.0` para preservar o brilho da foto. |
| Textos e cores | Altere `SUBTITULO`, `TITULO`, `TEXTO_BOTAO` ou as cores em hexadecimal. |
| Botão | Edite `BOTAO` na ordem `(x, y, largura, altura)`, na composição de 1280 × 800. A área clicável acompanha o desenho. |

## Personalizar os quadros

As texturas em `texturas/01.png` a `texturas/05.png` são as capturas das atividades do semestre.

| Arquivo | Obra | Posição |
| --- | --- | --- |
| `01.png` | Casa 3D com textura | Fundo, à esquerda |
| `02.png` | Obra de Arte OpenGL | Fundo, ao centro |
| `03.png` | Desafio do Chroma Key | Fundo, à direita |
| `04.png` | Satélites Espaciais | Parede esquerda |
| `05.png` | Desafio do Braço Robótico | Parede direita |

Para trocar uma captura, substitua o arquivo ou edite a entrada correspondente em `QUADROS`, em [galeria/cena.py](galeria/cena.py). A moldura se adapta à proporção da imagem. Se trocar o título, atualize também o arquivo `legenda-N.png` correspondente.

## Onde estão os conceitos

| Aulas | Arquivo | Aplicação |
| --- | --- | --- |
| 07–14 | [matrizes.py](galeria/matrizes.py), [cena.py](galeria/cena.py) | Cores RGB, translação, rotação, escala e coordenadas homogêneas |
| 15 | [main.py](main.py) | Janela, eventos, teclado e temporização com GLFW |
| 16–17 | [render.py](galeria/render.py), [shaders](shaders) | VAO, VBO, EBO, atributos, GLSL, UV e mipmaps |
| 18–20 | [camera.py](galeria/camera.py), [galeria.vert](shaders/galeria.vert) | Câmera virtual, perspectiva e composição modelo–vista–projeção |
| 22–23 | [malhas.py](galeria/malhas.py) | Anel elíptico, pirâmide triangulada e esfera desenhada com linhas |
| Exercícios de iluminação | [galeria.frag](shaders/galeria.frag), [sombra.vert](shaders/sombra.vert) | Phong por fragmento e um mapa de profundidade por refletor de pedestal |
| 25 | [particulas.py](galeria/particulas.py), [particulas.vert](shaders/particulas.vert) | Emissores com velocidade, tempo de vida e intensidade variável |

A colisão da câmera com paredes e pedestais e o leitor de PDFs são recursos adicionais de interação. O relatório técnico detalha a implementação e os testes. [Relatório técnico](docs/relatorio.md)

## Demonstração de até 10 minutos

| Tempo | O que mostrar |
| --- | --- |
| 0–1 min | Apresente o tema na tela inicial, clique em **Entrar** e mostre a sala. |
| 1–3 min | Aproxime-se de um quadro, explique o mapeamento UV e use **E** para abrir seu relatório. Role o documento e volte à galeria pelo **X**. |
| 3–5 min | Passe pelos pedestais e use **P**. Mostre como a sombra acompanha o anel e a pirâmide ao girarem. Aproxime-se da esfera para ver a sombra das linhas e abrir o relatório que ela compartilha com a Órbita. |
| 5–7 min | Use **L** para comparar com a iluminação ambiente. Religue os refletores, olhe para as lentes e mostre as partículas saindo dos feixes. |
| 7–9 min | Mostre a colisão com um pedestal e relacione as matrizes de modelo, vista e projeção com a navegação. |
| 9–10 min | Informe o link do repositório do grupo e reserve tempo para perguntas. |
