# Entre Formas
## Relatório técnico de Computação Gráfica

**CEFET-MG · Departamento de Computação**  
**Docente** Prof. Dr. Raulivan Rodrigo  
**Equipe** [Preencher com os nomes dos integrantes]  
**Repositório** [Galeria Virtual Computação Gráfica](https://github.com/HumbHen/Galeria_Virtual_Computacao_Grafica)

### Resumo

Entre Formas é uma galeria virtual que permite explorar, em primeira pessoa, uma sala com cinco quadros com atividades da disciplina e três esculturas giratórias. A aplicação usa Python, GLFW e OpenGL 3.3. A geometria é descrita por código e enviada à GPU como triângulos e segmentos de reta. Cada obra tem um refletor próprio, calculado no fragment shader com iluminação de Phong, decaimento com a distância e transição suave na borda do cone. Os três refletores dos pedestais projetam sombras dinâmicas e as oito luminárias emitem partículas luminosas. A interação permite comparar a iluminação ambiente com a contribuição dos refletores e observar as esculturas em movimento ou paradas.

![Vista inicial da sala](galeria.jpg)

*Figura 1 — Vista da entrada. Ao fundo, três dos cinco quadros de atividades. Em primeiro plano, os três pedestais alinhados, com sombras sobre os pedestais e o piso.*

### 1. Construção da cena

O eixo X percorre a largura da sala, Y representa a altura e Z, a profundidade. Paredes, trilhos, molduras e bases reutilizam a mesma malha de cubo com diferentes matrizes de modelo. A sala tem 11 unidades de largura por 10,4 de profundidade e 3,62 unidades de altura. O piso e as imagens dos quadros são retângulos triangulados. Cada vértice tem posição, normal e coordenadas UV. O VBO armazena os atributos, o EBO armazena os índices e o VAO guarda sua configuração. O teste de profundidade mantém visíveis as superfícies mais próximas.

A escultura **Órbita** é um anel elíptico. Sua malha começa como um toro paramétrico, com posição `((R + r cos v) cos u, (R + r cos v) sin u, r sin v)`. Uma escala não uniforme deixa o anel mais largo no eixo X do que alto no eixo Y. A **Pirâmide** tem base quadrada e quatro faces laterais azuis. O produto vetorial entre as arestas fornece uma normal constante por face, o que destaca as arestas sob a iluminação.

A **Esfera vazada** é construída com coordenadas esféricas. O código amostra 12 meridianos e nove paralelos e liga pontos vizinhos em cada curva com a primitiva `GL_LINES`. Como são desenhadas apenas as linhas, é possível enxergar através da escultura. As três peças giram em torno de Y, com o ângulo proporcional ao tempo em segundos.

### 2. Transformações, câmera e projeção

A matriz de modelo combina translação, rotação e escala. Com vetores-coluna, a composição `M = T · R · S` aplica primeiro a escala local e por último posiciona a obra na sala. O shader calcula `p_clip = P · V · M · (x, y, z, 1)`. A cena usa projeção em perspectiva com campo vertical de 50° e planos de corte a 0,07 e 35 unidades. A razão de aspecto vem do tamanho atual do framebuffer.

O mouse controla a direção horizontal e vertical da câmera. WASD desloca o observador no plano XZ, com velocidade ajustada pelo tempo entre quadros. A matriz de vista usa os vetores frente, direita e acima. A câmera fica a 1,59 unidade do piso e tem uma margem de colisão nas paredes e nos pedestais.

### 3. Cor, textura e iluminação

O projeto usa cores RGB para distinguir materiais e fontes de luz. Imagens PNG ou JPG são lidas com Pillow, orientadas conforme os metadados e enviadas para uma textura OpenGL. A GPU interpola as coordenadas UV entre os vértices. O projeto usa filtro linear na ampliação e interpolação trilinear com mipmaps na redução. Os quadros exibem registros de cinco atividades do semestre, Casa 3D com textura, Obra de Arte OpenGL, Desafio do Chroma Key, Satélites Espaciais e Desafio do Braço Robótico. As capturas são ajustadas à moldura preservando a proporção. O piso reutiliza a mesma textura em toda a superfície. A iluminação é calculada em RGB linear e o resultado é convertido para sRGB na saída.

O shader combina iluminação ambiente, difusa e especular. A matriz normal, inversa transposta da parte linear de M, preserva a direção correta depois de escalas diferentes em cada eixo. Para cada refletor, **L** é o vetor unitário do fragmento até a luz e **D** é a direção unitária da fonte até o alvo. O produto escalar `dot(-L, D)` determina se o fragmento está dentro do cone. A função `smoothstep` interpola entre os cossenos do corte externo e do corte interno. Fora do corte externo, a contribuição do foco é zero. Dentro do cone, a parcela difusa depende de `max(dot(N, L), 0)` e o brilho especular depende do alinhamento entre a reflexão da luz e a direção do observador. Ambas sofrem atenuação com a distância.

Os cinco quadros usam luz levemente quente. Cada pedestal tem um refletor voltado para a escultura. A luz quente realça o bronze de Órbita e os tons mais frios destacam a Pirâmide e a Esfera vazada. A tecla **L** alterna as oito contribuições focais, as sombras e as partículas para comparação com a iluminação ambiente.

### 4. Sombra projetada e sistema de partículas

Para cada refletor de pedestal, a GPU desenha a cena do ponto de vista da luz e grava as profundidades em uma camada de 1024 × 1024 pixels de uma textura. Na vista do visitante, o fragment shader usa a matriz daquele refletor para localizar o fragmento na camada correspondente. Uma profundidade armazenada menor indica que há uma superfície entre a fonte e o fragmento. A comparação de nove amostras suaviza a borda. O resultado modula a contribuição difusa e especular de cada um dos três refletores.

O passe de profundidade usa as mesmas transformações do desenho das esculturas. Assim, a sombra acompanha a rotação e preserva os espaços entre os paralelos e meridianos da esfera. O refletor da Pirâmide fica no trilho atrás dela para projetar a sombra na direção da entrada. Os cinco refletores dos quadros usam iluminação direta.

As oito lentes atuam como emissores. Cada uma mantém dez partículas com posição inicial, velocidade, cor, tempo de vida e fase de emissão. O shader de vértices calcula a posição a partir da idade da partícula, deslocando-a na direção do feixe com uma pequena abertura lateral. Ao completar o ciclo, a partícula volta para perto da lente. Os pontos são desenhados com `GL_POINTS` e mistura aditiva. A intensidade sobe no início e diminui até a partícula desaparecer.

### 5. Verificação

A cena foi renderizada em um contexto OpenGL 3.3 Core da Mesa, sem janela. Os shaders compilaram e os desenhos ocorreram sem erros de OpenGL. Foram comparadas capturas mantendo a mesma câmera e ângulo das esculturas, primeiro com os refletores ativos e depois somente com a iluminação ambiente. Com as luzes ativas e a câmera fixa, duas capturas em instantes diferentes confirmaram o efeito da rotação. As capturas das duas paredes laterais verificaram os quadros de Satélites Espaciais e do Braço Robótico. A geometria da pirâmide e dos segmentos da esfera foi conferida junto com a colisão dos três pedestais. Eventos simulados no laço principal verificaram o movimento, a pausa, o retorno à entrada e a alternância da iluminação. Os três mapas de sombra foram verificados com capturas comparativas. As capturas de perto confirmaram a sombra da pirâmide em diferentes ângulos e as linhas projetadas pela esfera sobre o pedestal. Com a escultura parada, capturas em tempos diferentes verificaram o deslocamento das partículas. A janela e os dispositivos de entrada devem ser conferidos na máquina de apresentação.

| Requisito | Implementação |
| --- | --- |
| RD01–RD03 | Galeria 3D, posições e materiais definidos em Python, com cores RGB. |
| RD04 | Python e shaders GLSL para o processamento na GPU. |
| RD05 | Quadros e piso com imagens mapeadas por UV. |
| RD06 | Iluminação ambiente e oito refletores com difusa, especular e atenuação, mapas de sombra nos três pedestais e emissão de partículas nas lentes. |
| RD07 | Câmera virtual em perspectiva com navegação em primeira pessoa. |
| RD08 | Translação, rotação, escala e animação em Y. |
| RD09 | Construção geométrica por código com GLFW e OpenGL. |

### Referências da disciplina

- RODRIGO, Raulivan. *Computação Gráfica*. CEFET-MG. Aulas 07–20 e 22–23, com ênfase em coordenadas homogêneas, pipeline programável, texturas, câmera e representação por malhas.
- RODRIGO, Raulivan. *Cubo com textura e filtros*. Código da Aula 17. O projeto adapta a matriz de perspectiva e a sequência de upload e filtragem de textura. [Exemplo da aula](https://github.com/raulivan/computacao-grafica-python/blob/main/AULA17/cubo_textura.py).
- Exemplo local de prática de iluminação, `iluminacao_de_phong.py`. A galeria usa as mesmas componentes ambiente, difusa e especular, calculadas por fragmento.
- RODRIGO, Raulivan. *Sistema de Partículas*. Aula 25 de Computação Gráfica, CEFET-MG.
