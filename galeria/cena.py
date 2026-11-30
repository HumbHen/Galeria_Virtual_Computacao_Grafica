"""Planta da sala, obras, materiais e posicionamento dos refletores."""

from dataclasses import dataclass

import numpy as np
from OpenGL import GL

from . import malhas
from .matrizes import escala, normalizar, rotacao_x, rotacao_y, rotacao_z, translacao
from .render import Malha, Material, RAIZ, carregar_textura, rgb

METADE_LARGURA = 5.5
METADE_PROFUNDIDADE = 5.2
ALTURA = 3.62
PEDESTAIS = ((-2.42, -.55), (0.00, -.55), (2.42, -.55))
RELATORIOS_ESCULTURAS = (6, 7, 6)
TOPO_PEDESTAL = .91
MEIA_LARGURA_PEDESTAL = .47


@dataclass(frozen=True)
class Quadro:
    arquivo: str
    posicao: tuple
    giro: float = 0.0


QUADROS = (
    Quadro("01.png", (-3.39, 1.77, -5.13)),
    Quadro("02.png", (0.00, 1.77, -5.13)),
    Quadro("03.png", (3.39, 1.77, -5.13)),
    Quadro("04.png", (-5.43, 1.64, -1.78), np.pi / 2),
    Quadro("05.png", (5.43, 1.64, -1.78), -np.pi / 2),
)


def quadro_proximo(posicao, frente):
    alvos = [
        (numero, quadro.posicao)
        for numero, quadro in enumerate(QUADROS, 1)
    ]

    for numero, (x, z) in zip(RELATORIOS_ESCULTURAS, PEDESTAIS):
        alvos.append((numero, (x, 1.30, z)))

    candidato, menor_distancia = None, 1.85
    for numero, ponto in alvos:
        direcao = np.asarray(ponto) - posicao
        distancia = np.linalg.norm(direcao)
        if distancia < menor_distancia and np.dot(direcao, frente) >= .65 * distancia:
            candidato, menor_distancia = numero, distancia

    return candidato


@dataclass(frozen=True)
class Spot:
    posicao: np.ndarray
    direcao: np.ndarray
    cor: tuple
    cos_interno: float
    cos_externo: float
    intensidade: float


class Galeria:
    def __init__(self):
        self.cubo = Malha(*malhas.cubo())
        self.plano = Malha(*malhas.quadrado())
        self.toro = Malha(*malhas.toro())
        self.piramide = Malha(*malhas.piramide())
        self.esfera = Malha(*malhas.esfera_vazada(), modo=GL.GL_LINES)
        self.objetos = []
        self.texturas = []
        self.luzes = []
        self.moldura = Material(rgb("282522"), especular=.14)
        self.lampada = Material(rgb("343b3d"), especular=.10)
        self.lente = Material(rgb("ffddab"), emissao=.75, especular=0)
        self.bronze = Material(rgb("c88049"), especular=.95, brilho=46)
        self.azul = Material(rgb("345efe"), especular=.11, brilho=38)
        self.ciano = Material(rgb("39dcff"), especular=.19, brilho=28, emissao=.18)
        self.montar_sala()
        for indice, quadro in enumerate(QUADROS, 1):
            self.montar_quadro(indice, quadro)
        primeiro_pedestal = len(self.luzes)
        self.montar_pedestais()
        self.indices_sombra = range(primeiro_pedestal, len(self.luzes))
        self.objetos_sombra = tuple(objeto for objeto in self.objetos if objeto[0] is self.cubo)

    def textura(self, nome, repetir=False):
        identificador, proporcao = carregar_textura(RAIZ / "texturas" / nome, repetir)
        self.texturas.append(identificador)
        return identificador, proporcao

    def caixa(self, posicao, dimensoes, material):
        self.objetos.append((self.cubo, translacao(*posicao) @ escala(*dimensoes), material))

    def montar_sala(self):
        l, p, a = METADE_LARGURA, METADE_PROFUNDIDADE, ALTURA
        cal = Material(rgb("bcb4a4"), especular=0)
        fundo = Material(rgb("354b4a"), especular=.015)
        teto = Material(rgb("a7a093"), especular=0)
        rodape = Material(rgb("605b51"), especular=0)
        piso, _ = self.textura("piso.png", repetir=True)

        self.caixa((0, a / 2, -p - .10), (2 * l, a, .20), fundo)
        self.caixa((0, a / 2, p + .10), (2 * l, a, .20), cal)
        for lado in (-1, 1):
            self.caixa((lado * (l + .10), a / 2, 0), (.20, a, 2 * p + .40), cal)
            self.caixa((lado * (l - .015), .055, 0), (.03, .11, 2 * p), rodape)
        self.caixa((0, .055, -p + .015), (2 * l, .11, .03), rodape)
        self.caixa((0, .055, p - .015), (2 * l, .11, .03), rodape)
        piso_modelo = rotacao_x(-np.pi / 2) @ escala(2 * l, 2 * p, 1)
        self.objetos.append((self.plano, piso_modelo, Material(textura=piso, repeticao=(10, 10))))
        self.caixa((0, a + .06, 0), (2 * l, .12, 2 * p), teto)

        # Trilhos do teto alinham as luminárias às três áreas da sala.
        for z in (-3.46, -.20):
            self.caixa((0, a - .04, z), (9.7, .08, .08), self.lampada)
        self.caixa((0, a - .04, -1.78), (8.3, .08, .08), self.lampada)

        titulo, proporcao = self.textura("titulo.png")
        modelo = translacao(0, 2.90, -p + .008) @ escala(3.80, 3.80 / proporcao, 1)
        self.objetos.append((self.plano, modelo, Material(textura=titulo, emissao=.55, especular=0)))

    def montar_quadro(self, indice, quadro):
        textura, proporcao = self.textura(quadro.arquivo)
        # Encaixe preserva a proporção para fotos horizontais ou verticais.
        largura = min(2.05, 1.34 * proporcao)
        altura = largura / proporcao
        ancora = translacao(*quadro.posicao) @ rotacao_y(quadro.giro)
        self.objetos.extend([
            (self.cubo, ancora @ escala(largura + .13, altura + .13, .065), self.moldura),
            (self.plano, ancora @ translacao(0, 0, .034) @ escala(largura, altura, 1),
             Material(textura=textura, especular=.025, brilho=28)),
        ])
        legenda, proporcao_legenda = self.textura(f"legenda-{indice}.png")
        modelo = ancora @ translacao(0, -altura / 2 - .185, .012) @ escala(.86, .86 / proporcao_legenda, 1)
        self.objetos.append((self.plano, modelo, Material(textura=legenda, emissao=.60, especular=0)))

        frente = np.array([np.sin(quadro.giro), 0, np.cos(quadro.giro)])
        alvo = np.array(quadro.posicao)
        fixacao = alvo + 1.67 * frente
        fixacao[1] = ALTURA - .09
        self.adicionar_spot(fixacao, alvo, 18, 30, 4.1, rgb("ffead5"))

    def montar_pedestais(self):
        plinto = Material(rgb("b5a692"), especular=.03)
        friso = Material(rgb("655344"), especular=.18)
        cores = ("ffdeb2", "d8e6ff", "d7f7ff")
        deslocamentos = (-.38, 0, .38)
        # O trilho de trás faz a sombra da pirâmide aparecer à frente do pedestal.
        trilhos = (-.20, -1.78, -.20)
        for i, ((x, z), cor, deslocamento, z_trilho) in enumerate(
            zip(PEDESTAIS, cores, deslocamentos, trilhos)
        ):
            self.caixa((x, .04, z), (.94, .08, .94), friso)
            self.caixa((x, .46, z), (.85, .76, .85), plinto)
            self.caixa((x, TOPO_PEDESTAL - .035, z), (.94, .07, .94), plinto)
            legenda, proporcao = self.textura(f"legenda-{6 + i}.png")
            modelo = translacao(x, .71, z + .427) @ escala(.53, .53 / proporcao, 1)
            self.objetos.append((self.plano, modelo, Material(textura=legenda, emissao=.55, especular=0)))
            self.adicionar_spot((x + deslocamento, ALTURA - .09, z_trilho), (x, 1.31, z),
                                12, 23, 4.7, rgb(cor))

    def adicionar_spot(self, fixacao, alvo, interno, externo, intensidade, cor):
        fixacao = np.array(fixacao)
        direcao = normalizar(np.array(alvo) - fixacao)
        posicao = fixacao + .26 * direcao
        self.luzes.append(Spot(posicao, direcao, cor, np.cos(np.radians(interno)),
                               np.cos(np.radians(externo)), intensidade))

        # O eixo Y local da luminária acompanha o eixo do cone.
        lateral = normalizar(np.cross(direcao, [0, 0, 1]))
        base = np.eye(4, dtype=np.float32)
        base[:3, :3] = np.column_stack((lateral, direcao, np.cross(lateral, direcao)))
        corpo = translacao(*(fixacao + .13 * direcao)) @ base @ escala(.20, .26, .20)
        lente = translacao(*(fixacao + .25 * direcao)) @ base @ escala(.155, .035, .155)
        self.objetos.extend([(self.cubo, corpo, self.lampada), (self.cubo, lente, self.lente)])

    def esculturas(self, tempo):
        (x_elipse, z_elipse), (x_piramide, z_piramide), (x_esfera, z_esfera) = PEDESTAIS

        # Escala não uniforme transforma o toro circular em um anel elíptico.
        elipse = (translacao(x_elipse, TOPO_PEDESTAL + .333, z_elipse)
                  @ rotacao_y(.26 + tempo * .72) @ escala(.96, .70, .70))

        piramide = translacao(x_piramide, TOPO_PEDESTAL, z_piramide) @ rotacao_y(.64 + tempo * .86)

        esfera = (translacao(x_esfera, TOPO_PEDESTAL + .40, z_esfera)
                  @ rotacao_y(-.25 + tempo * .65) @ rotacao_z(.24))
        return (
            (self.toro, elipse, self.bronze),
            (self.piramide, piramide, self.azul),
            (self.esfera, esfera, self.ciano),
        )

    def desenhar(self, renderizador, tempo, spots_ligados):
        esculturas = self.esculturas(tempo)
        if spots_ligados:
            renderizador.gravar_sombra(self.objetos_sombra + esculturas)

        for malha, modelo, material in self.objetos:
            # O visor da luminária apaga junto com a contribuição do cone.
            if material is self.lente and not spots_ligados:
                material = self.lampada
            renderizador.desenhar(malha, modelo, material)

        for malha, modelo, material in esculturas:
            renderizador.desenhar(malha, modelo, material)

    def liberar(self):
        for malha in (self.cubo, self.plano, self.toro, self.piramide, self.esfera):
            malha.liberar()
        GL.glDeleteTextures(self.texturas)
