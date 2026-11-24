"""Malhas criadas por código. Cada vértice tem posição, normal e UV."""

import numpy as np

from .matrizes import normalizar

UV_QUAD = [(0, 0), (1, 0), (1, 1), (0, 1)]


def quadrado():
    vertices = [
        (*ponto, 0, 0, 1, *uv)
        for ponto, uv in zip(
            [(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], UV_QUAD
        )
    ]
    return vertices, [0, 1, 2, 0, 2, 3]


def cubo():
    vertices, indices = [], []
    for normal, eixo_u, eixo_v in [
        ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
        ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
        ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
        ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
        ((0, 1, 0), (1, 0, 0), (0, 0, -1)),
        ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
    ]:
        base = len(vertices)
        for u, v in UV_QUAD:
            ponto = 0.5 * np.array(normal) + (u - 0.5) * np.array(eixo_u) + (v - 0.5) * np.array(eixo_v)
            vertices.append((*ponto, *normal, u, v))
        indices.extend(base + i for i in (0, 1, 2, 0, 2, 3))
    return vertices, indices


def toro(fatias=64, lados=24, raio=0.39, tubo=0.086):
    """Superfície de dois parâmetros, com o anel no plano XY."""
    vertices, indices = [], []
    for i in range(fatias + 1):
        u = i / fatias
        cu, su = np.cos(2 * np.pi * u), np.sin(2 * np.pi * u)
        for j in range(lados + 1):
            v = j / lados
            cv, sv = np.cos(2 * np.pi * v), np.sin(2 * np.pi * v)
            normal = (cu * cv, su * cv, sv)
            posicao = (raio * cu + tubo * normal[0], raio * su + tubo * normal[1], tubo * sv)
            vertices.append((*posicao, *normal, u, v))
            if i < fatias and j < lados:
                a = i * (lados + 1) + j
                b = a + lados + 1
                indices.extend((a, b, b + 1, a, b + 1, a + 1))
    return vertices, indices


def piramide():
    """Base quadrada e quatro faces laterais com normais planas."""
    m = .33
    base = [(-m, 0, m), (m, 0, m), (m, 0, -m), (-m, 0, -m)]
    topo = (0, .76, 0)
    triangulos = [(base[i], base[(i + 1) % 4], topo) for i in range(4)]
    triangulos.extend([(base[0], base[2], base[1]), (base[0], base[3], base[2])])

    vertices, indices = [], []
    for pontos in triangulos:
        a, b, c = np.array(pontos)
        normal = normalizar(np.cross(b - a, c - a))
        for ponto in pontos:
            indices.append(len(vertices))
            vertices.append((*ponto, *normal, 0, 0))
    return vertices, indices


def esfera_vazada(raio=.40, meridianos=12, paralelos=9):
    """Meridianos e paralelos independentes, desenhados como segmentos."""
    vertices, indices = [], []

    def curva(pontos, fechar=False):
        inicio = len(vertices)
        for ponto in pontos:
            # Em uma esfera, a normal radial é a posição dividida pelo raio.
            vertices.append((*ponto, *(ponto / raio), 0, 0))
        fim = len(vertices) - 1
        for i in range(inicio, fim):
            indices.extend((i, i + 1))
        if fechar:
            indices.extend((fim, inicio))

    latitudes = np.linspace(-np.pi / 2, np.pi / 2, 33)
    for u in np.linspace(0, 2 * np.pi, meridianos, endpoint=False):
        curva(raio * np.column_stack((
            np.cos(latitudes) * np.cos(u),
            np.sin(latitudes),
            np.cos(latitudes) * np.sin(u),
        )))

    longitudes = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    for v in np.linspace(-np.pi / 2, np.pi / 2, paralelos + 2)[1:-1]:
        curva(raio * np.column_stack((
            np.cos(v) * np.cos(longitudes),
            np.full_like(longitudes, np.sin(v)),
            np.cos(v) * np.sin(longitudes),
        )), fechar=True)
    return vertices, indices
