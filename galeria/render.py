"""Envia malhas, matrizes, materiais e luzes para o pipeline OpenGL."""

import ctypes
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from OpenGL import GL
from OpenGL.GL.shaders import compileProgram, compileShader
from PIL import Image, ImageOps

from .matrizes import olhar_de, perspectiva

RAIZ = Path(__file__).resolve().parent.parent


def criar_programa(nome, validar=True):
    pasta = RAIZ / "shaders"
    return compileProgram(
        compileShader((pasta / f"{nome}.vert").read_text(encoding="utf-8"), GL.GL_VERTEX_SHADER),
        compileShader((pasta / f"{nome}.frag").read_text(encoding="utf-8"), GL.GL_FRAGMENT_SHADER),
        validate=validar,
    )


def rgb(hexadecimal):
    """Converte uma cor de projeto sRGB para RGB linear."""
    canais = [int(hexadecimal[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in canais)


class Malha:
    def __init__(self, vertices, indices, modo=GL.GL_TRIANGLES):
        vertices = np.array(vertices, dtype=np.float32)
        indices = np.array(indices, dtype=np.uint32)
        self.total_indices = len(indices)
        self.modo = modo

        self.vao = GL.glGenVertexArrays(1)
        self.vbo = GL.glGenBuffers(1)
        self.ebo = GL.glGenBuffers(1)

        GL.glBindVertexArray(self.vao)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.vbo)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL.GL_STATIC_DRAW)
        GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, self.ebo)
        GL.glBufferData(GL.GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL.GL_STATIC_DRAW)

        passo = 8 * vertices.itemsize
        for local, tamanho, inicio in [(0, 3, 0), (1, 3, 3), (2, 2, 6)]:
            GL.glEnableVertexAttribArray(local)
            GL.glVertexAttribPointer(local, tamanho, GL.GL_FLOAT, GL.GL_FALSE, passo,
                                     ctypes.c_void_p(inicio * vertices.itemsize))
        GL.glBindVertexArray(0)

    def desenhar(self):
        GL.glBindVertexArray(self.vao)
        GL.glDrawElements(self.modo, self.total_indices, GL.GL_UNSIGNED_INT, None)

    def liberar(self):
        GL.glDeleteBuffers(2, [self.vbo, self.ebo])
        GL.glDeleteVertexArrays(1, [self.vao])


def carregar_textura(arquivo, repetir=False):
    # Sequência de upload e filtros trilineares do cubo_textura.py (Aula 17).
    with Image.open(arquivo) as original:
        orientada = ImageOps.exif_transpose(original).convert("RGBA")
    largura, altura = orientada.size
    pixels = orientada.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()

    textura = GL.glGenTextures(1)
    GL.glBindTexture(GL.GL_TEXTURE_2D, textura)
    GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_SRGB8_ALPHA8, largura, altura, 0,
                    GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, pixels)
    borda = GL.GL_REPEAT if repetir else GL.GL_CLAMP_TO_EDGE
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, borda)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, borda)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR_MIPMAP_LINEAR)
    GL.glGenerateMipmap(GL.GL_TEXTURE_2D)
    GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
    return int(textura), largura / altura


@dataclass(frozen=True)
class Material:
    cor: tuple = (1.0, 1.0, 1.0)
    textura: int = 0
    repeticao: tuple = (1.0, 1.0)
    especular: float = .05
    brilho: float = 20.0
    emissao: float = 0.0


class MapasSombra:
    """Profundidades da cena, com uma camada de textura por refletor."""

    RESOLUCAO = 1024

    def __init__(self, luzes):
        # Nos refletores quase verticais, Z define a referência de cima da vista.
        self.matrizes = [
            perspectiva(2 * np.arccos(luz.cos_externo), 1.0, .12, 12.0)
            @ olhar_de(luz.posicao, luz.direcao, cima=(0, 0, 1))
            for luz in luzes
        ]
        self.programa = criar_programa("sombra")
        self.local_mvp = GL.glGetUniformLocation(self.programa, "uMvpLuz")
        self.textura = GL.glGenTextures(1)
        self.framebuffer = GL.glGenFramebuffers(1)

        tamanho = self.RESOLUCAO
        alvo = GL.GL_TEXTURE_2D_ARRAY
        GL.glBindTexture(alvo, self.textura)
        GL.glTexImage3D(alvo, 0, GL.GL_DEPTH_COMPONENT24, tamanho, tamanho, len(luzes), 0,
                        GL.GL_DEPTH_COMPONENT, GL.GL_UNSIGNED_INT, None)
        GL.glTexParameteri(alvo, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
        GL.glTexParameteri(alvo, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)
        GL.glTexParameteri(alvo, GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE)
        GL.glTexParameteri(alvo, GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)
        GL.glBindTexture(alvo, 0)

        desenho_anterior = GL.glGetIntegerv(GL.GL_DRAW_FRAMEBUFFER_BINDING)
        leitura_anterior = GL.glGetIntegerv(GL.GL_READ_FRAMEBUFFER_BINDING)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.framebuffer)
        GL.glFramebufferTextureLayer(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, self.textura, 0, 0)
        GL.glDrawBuffer(GL.GL_NONE)
        GL.glReadBuffer(GL.GL_NONE)
        estado = GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER)
        GL.glBindFramebuffer(GL.GL_DRAW_FRAMEBUFFER, desenho_anterior)
        GL.glBindFramebuffer(GL.GL_READ_FRAMEBUFFER, leitura_anterior)
        if estado != GL.GL_FRAMEBUFFER_COMPLETE:
            self.liberar()
            raise RuntimeError("Não foi possível criar o mapa de sombras.")

    def gravar(self, objetos):
        framebuffer_anterior = GL.glGetIntegerv(GL.GL_DRAW_FRAMEBUFFER_BINDING)
        viewport_anterior = GL.glGetIntegerv(GL.GL_VIEWPORT)
        GL.glBindFramebuffer(GL.GL_DRAW_FRAMEBUFFER, self.framebuffer)
        GL.glViewport(0, 0, self.RESOLUCAO, self.RESOLUCAO)
        GL.glUseProgram(self.programa)
        GL.glEnable(GL.GL_POLYGON_OFFSET_FILL)
        GL.glPolygonOffset(1.0, 1.0)
        for camada, matriz in enumerate(self.matrizes):
            GL.glFramebufferTextureLayer(GL.GL_DRAW_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT,
                                         self.textura, 0, camada)
            GL.glClear(GL.GL_DEPTH_BUFFER_BIT)
            for malha, modelo, _ in objetos:
                mvp = matriz @ modelo
                GL.glUniformMatrix4fv(self.local_mvp, 1, GL.GL_FALSE, np.ascontiguousarray(mvp.T))
                malha.desenhar()
        GL.glDisable(GL.GL_POLYGON_OFFSET_FILL)
        GL.glBindFramebuffer(GL.GL_DRAW_FRAMEBUFFER, framebuffer_anterior)
        GL.glViewport(*viewport_anterior)

    def liberar(self):
        GL.glDeleteTextures([self.textura])
        GL.glDeleteFramebuffers(1, [self.framebuffer])
        GL.glDeleteProgram(self.programa)


class Renderizador:
    def __init__(self):
        # Os dois tipos de sampler recebem unidades distintas depois da vinculação.
        self.programa = criar_programa("galeria", validar=False)
        self.locais = {}
        self.mapas_sombra = None
        GL.glEnable(GL.GL_DEPTH_TEST)
        GL.glEnable(GL.GL_CULL_FACE)
        GL.glEnable(GL.GL_MULTISAMPLE)
        GL.glClearColor(.08, .10, .11, 1)

    def local(self, nome):
        if nome not in self.locais:
            self.locais[nome] = GL.glGetUniformLocation(self.programa, nome)
        return self.locais[nome]

    def definir_luzes(self, luzes, indices_sombra=()):
        if self.mapas_sombra is not None:
            self.mapas_sombra.liberar()
            self.mapas_sombra = None
        camadas_por_luz = {indice: camada for camada, indice in enumerate(indices_sombra)}
        if camadas_por_luz:
            self.mapas_sombra = MapasSombra([luzes[i] for i in camadas_por_luz])

        GL.glUseProgram(self.programa)
        GL.glUniform1i(self.local("uMapaSombra"), 1)
        if self.mapas_sombra is not None:
            matrizes = np.asarray(self.mapas_sombra.matrizes, dtype=np.float32)
            GL.glUniformMatrix4fv(self.local("uMatrizesSombra[0]"), len(matrizes), GL.GL_FALSE,
                                  np.ascontiguousarray(matrizes.transpose(0, 2, 1)))
        for i, luz in enumerate(luzes):
            prefixo = f"uSpots[{i}]."
            GL.glUniform1i(self.local(prefixo + "camadaSombra"), camadas_por_luz.get(i, -1))
            GL.glUniform3f(self.local(prefixo + "posicao"), *luz.posicao)
            GL.glUniform3f(self.local(prefixo + "direcao"), *luz.direcao)
            GL.glUniform3f(self.local(prefixo + "cor"), *luz.cor)
            GL.glUniform1f(self.local(prefixo + "cosInterno"), luz.cos_interno)
            GL.glUniform1f(self.local(prefixo + "cosExterno"), luz.cos_externo)
            GL.glUniform1f(self.local(prefixo + "intensidade"), luz.intensidade)

    def iniciar_quadro(self, largura, altura, camera, vista, projecao, spots_ligados):
        GL.glViewport(0, 0, largura, altura)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
        GL.glUseProgram(self.programa)
        GL.glUniformMatrix4fv(self.local("uVista"), 1, GL.GL_FALSE, np.ascontiguousarray(vista.T))
        GL.glUniformMatrix4fv(self.local("uProjecao"), 1, GL.GL_FALSE, np.ascontiguousarray(projecao.T))
        GL.glUniform3f(self.local("uCamera"), *camera)
        GL.glUniform1i(self.local("uSpotsLigados"), spots_ligados)
        GL.glUniform1i(self.local("uTextura"), 0)
        GL.glActiveTexture(GL.GL_TEXTURE0)

    def gravar_sombra(self, objetos):
        if self.mapas_sombra is not None:
            self.mapas_sombra.gravar(objetos)
            GL.glUseProgram(self.programa)
            GL.glActiveTexture(GL.GL_TEXTURE1)
            GL.glBindTexture(GL.GL_TEXTURE_2D_ARRAY, self.mapas_sombra.textura)
            GL.glActiveTexture(GL.GL_TEXTURE0)

    def desenhar(self, malha, modelo, material):
        # Inversa transposta mantém a normal perpendicular sob escala não uniforme.
        normal = np.linalg.inv(modelo[:3, :3]).T
        GL.glUniformMatrix4fv(self.local("uModelo"), 1, GL.GL_FALSE, np.ascontiguousarray(modelo.T))
        GL.glUniformMatrix3fv(self.local("uNormal"), 1, GL.GL_FALSE, np.ascontiguousarray(normal.T))
        GL.glUniform3f(self.local("uCor"), *material.cor)
        GL.glUniform2f(self.local("uRepeticao"), *material.repeticao)
        GL.glUniform1f(self.local("uEspecular"), material.especular)
        GL.glUniform1f(self.local("uBrilho"), material.brilho)
        GL.glUniform1f(self.local("uEmissao"), material.emissao)
        GL.glUniform1i(self.local("uTemTextura"), material.textura != 0)
        GL.glBindTexture(GL.GL_TEXTURE_2D, material.textura)
        malha.desenhar()

    def liberar(self):
        if self.mapas_sombra is not None:
            self.mapas_sombra.liberar()
        GL.glDeleteProgram(self.programa)
