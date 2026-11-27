"""Partículas luminosas emitidas pelas lentes dos refletores."""

import ctypes

import numpy as np
from OpenGL import GL

from .matrizes import normalizar
from .render import criar_programa


class Particulas:
    POR_REFLETOR = 10

    def __init__(self, luzes):
        self.programa = criar_programa("particulas")
        self.local_vp = GL.glGetUniformLocation(self.programa, "uVistaProjecao")
        self.local_tempo = GL.glGetUniformLocation(self.programa, "uTempo")

        # Cada ponto guarda os dados de emissão. O shader calcula sua idade e sua posição.
        rng = np.random.default_rng(17)
        vertices = []
        for luz in luzes:
            lateral = normalizar(np.cross(luz.direcao, (0, 0, 1)))
            acima = np.cross(lateral, luz.direcao)
            cor = np.asarray(luz.cor) ** (1 / 2.2)
            for _ in range(self.POR_REFLETOR):
                angulo = rng.uniform(0, 2 * np.pi)
                radial = np.cos(angulo) * lateral + np.sin(angulo) * acima
                origem = luz.posicao + .05 * luz.direcao + rng.uniform(0, .055) * radial
                velocidade = rng.uniform(.37, .73) * luz.direcao + rng.uniform(.03, .10) * radial
                vida = rng.uniform(.95, 1.65)
                vertices.append((*origem, *velocidade, *cor, vida, rng.uniform(0, vida)))
        dados = np.array(vertices, dtype=np.float32)
        self.total = len(dados)
        self.vao = GL.glGenVertexArrays(1)
        self.vbo = GL.glGenBuffers(1)
        GL.glBindVertexArray(self.vao)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.vbo)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, dados.nbytes, dados, GL.GL_STATIC_DRAW)
        passo = 11 * dados.itemsize
        for local, tamanho, inicio in ((0, 3, 0), (1, 3, 3), (2, 3, 6), (3, 2, 9)):
            GL.glEnableVertexAttribArray(local)
            GL.glVertexAttribPointer(local, tamanho, GL.GL_FLOAT, GL.GL_FALSE, passo,
                                     ctypes.c_void_p(inicio * dados.itemsize))
        GL.glBindVertexArray(0)

    def desenhar(self, vista, projecao, tempo):
        GL.glUseProgram(self.programa)
        vista_projecao = projecao @ vista
        GL.glUniformMatrix4fv(self.local_vp, 1, GL.GL_FALSE, np.ascontiguousarray(vista_projecao.T))
        GL.glUniform1f(self.local_tempo, tempo)

        # A profundidade das superfícies continua ocultando os pontos atrás delas.
        GL.glDepthMask(GL.GL_FALSE)
        GL.glEnable(GL.GL_PROGRAM_POINT_SIZE)
        GL.glEnable(GL.GL_BLEND)
        GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE)
        GL.glBindVertexArray(self.vao)
        GL.glDrawArrays(GL.GL_POINTS, 0, self.total)
        GL.glDisable(GL.GL_BLEND)
        GL.glDisable(GL.GL_PROGRAM_POINT_SIZE)
        GL.glDepthMask(GL.GL_TRUE)

    def liberar(self):
        GL.glDeleteBuffers(1, [self.vbo])
        GL.glDeleteVertexArrays(1, [self.vao])
        GL.glDeleteProgram(self.programa)
