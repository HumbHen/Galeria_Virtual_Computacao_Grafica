"""Leitor de relatórios com páginas PDF desenhadas sobre a cena OpenGL."""

from collections import OrderedDict
from contextlib import closing
from math import ceil, isfinite
from time import monotonic

from OpenGL import GL
from PIL import Image, ImageDraw, ImageFont
from pypdfium2 import PdfDocument, PdfiumError

from .render import criar_programa


def carregar_imagem(imagem):
    textura = int(GL.glGenTextures(1))
    GL.glBindTexture(GL.GL_TEXTURE_2D, textura)
    GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, *imagem.size, 0,
                    GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, imagem.convert("RGBA").tobytes())
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)
    return textura


def placa(texto):
    try:
        fonte = ImageFont.truetype("DejaVuSans.ttf", 32)
    except OSError:
        fonte = ImageFont.load_default(size=32)
    largura = ceil(fonte.getlength(texto)) + 64
    imagem = Image.new("RGBA", (largura, 76))
    desenho = ImageDraw.Draw(imagem)
    desenho.rounded_rectangle((1, 1, largura - 2, 74), radius=16, fill="#242c2bee",
                               outline="#ccb78a", width=2)
    desenho.text((largura / 2, 38), texto, anchor="mm", font=fonte, fill="#fff0d3")
    return carregar_imagem(imagem), imagem.size


def icone_fechar():
    imagem = Image.new("RGBA", (96, 96))
    desenho = ImageDraw.Draw(imagem)
    desenho.rounded_rectangle((2, 2, 93, 93), radius=16, fill="#242c2b",
                               outline="#ccb78a", width=2)
    desenho.line((34, 34, 62, 62), fill="#fff0d3", width=6)
    desenho.line((62, 34, 34, 62), fill="#fff0d3", width=6)
    return carregar_imagem(imagem)


class Inspecao:
    def __init__(self):
        self.programa = criar_programa("interface")
        self.vao = GL.glGenVertexArrays(1)
        self.local_retangulo = GL.glGetUniformLocation(self.programa, "uRetangulo")
        self.local_cor = GL.glGetUniformLocation(self.programa, "uCor")
        GL.glUseProgram(self.programa)
        GL.glUniform1i(GL.glGetUniformLocation(self.programa, "uImagem"), 0)
        self.papel = carregar_imagem(Image.new("RGBA", (1, 1), "#ffffff"))
        self.icone = icone_fechar()
        self.sinal = placa("E  ·  Inspecionar")
        self.sem_arquivo = placa("Relatório ainda não adicionado")
        self.erro_arquivo = placa("Não foi possível abrir este PDF")
        self.erro_pagina = placa("Não foi possível mostrar esta página")
        self.max_textura = min(3072, int(GL.glGetIntegerv(GL.GL_MAX_TEXTURE_SIZE)))
        self.aviso = None
        self.aviso_ate = 0
        self.documento = None
        self.paginas = OrderedDict()
        self.tamanhos = ()
        self.rolagem = 0
        self.limite = 0

    @property
    def aberta(self):
        return self.documento is not None

    def abrir(self, arquivo, largura, altura):
        documento = None
        try:
            documento = PdfDocument(arquivo)
            tamanhos = tuple(documento.get_page_size(i) for i in range(len(documento)))
            if not tamanhos or any(not isfinite(d) or d <= 0 for tamanho in tamanhos for d in tamanho):
                raise ValueError("O documento não tem páginas válidas.")
            # A primeira página é testada antes de congelar a visita.
            self.tamanhos = tamanhos
            self.documento = documento
            if not self.textura_pagina(0, self.largura_leitor(largura, altura)):
                raise ValueError("A primeira página não pôde ser renderizada.")
        except (OSError, PdfiumError, ValueError):
            if self.aberta:
                self.fechar()
            elif documento is not None:
                documento.close()
            self.aviso = self.erro_arquivo if arquivo.is_file() else self.sem_arquivo
            self.aviso_ate = monotonic() + 3
            return False

        self.aviso = None
        return True

    def fechar(self):
        if self.paginas:
            GL.glDeleteTextures(list(self.paginas.values()))
            self.paginas.clear()
        if self.aberta:
            self.documento.close()
        self.documento = None
        self.tamanhos = ()
        self.rolagem = 0
        self.limite = 0

    def rolar(self, passos):
        self.rolagem = min(self.limite, max(0, self.rolagem - passos * 105))

    @staticmethod
    def botao_fechar(largura, altura):
        margem = max(6, min(24, round(min(largura, altura) * .035)))
        tamanho = max(12, min(44, round(min(largura, altura) * .10)))
        return largura - margem - tamanho, margem, tamanho, tamanho

    def largura_leitor(self, largura, altura):
        margem, tamanho = self.botao_fechar(largura, altura)[1:3]
        espaco_central = largura - 2 * (margem + tamanho + 8)
        return max(1, min(round(largura * .78), round(altura * 1.16), espaco_central))

    def clicou_fechar(self, x, y, largura, altura):
        bx, by, bw, bh = self.botao_fechar(largura, altura)
        return bx <= x < bx + bw and by <= y < by + bh

    def textura_pagina(self, indice, pixels):
        # O arredondamento evita gerar novas texturas a cada pixel de redimensionamento.
        resolucao = min(2048, ceil(pixels / 128) * 128)
        chave = indice, resolucao
        if chave not in self.paginas:
            largura, altura = self.tamanhos[indice]
            escala = min(resolucao / largura, self.max_textura / max(largura, altura))
            try:
                with closing(self.documento.get_page(indice)) as pagina:
                    with closing(pagina.render(scale=escala)) as bitmap:
                        self.paginas[chave] = carregar_imagem(bitmap.to_pil())
            except (OSError, PdfiumError, ValueError):
                self.paginas[chave] = 0
            if len(self.paginas) > 5:
                _, textura = self.paginas.popitem(last=False)
                GL.glDeleteTextures([textura])
        self.paginas.move_to_end(chave)
        return self.paginas[chave]

    def retangulo(self, tela, caixa, textura, cor=(1, 1, 1, 1)):
        x, y, largura, altura = caixa
        tw, th = tela
        GL.glUniform4f(self.local_retangulo, x / tw, y / th, largura / tw, altura / th)
        GL.glUniform4f(self.local_cor, *cor)
        GL.glBindTexture(GL.GL_TEXTURE_2D, textura)
        GL.glDrawArrays(GL.GL_TRIANGLES, 0, 6)

    def desenhar_leitor(self, largura, altura):
        tela = largura, altura
        self.retangulo(tela, (0, 0, largura, altura), self.papel, (0, 0, 0, .35))
        bx, margem, bw, bh = self.botao_fechar(largura, altura)
        faixa = max(1, altura - 2 * margem)
        largura_pdf = self.largura_leitor(largura, altura)
        esquerda = (largura - largura_pdf) // 2
        alturas = [max(1, round(largura_pdf * h / w)) for w, h in self.tamanhos]
        espaco = 16
        total = sum(alturas) + espaco * (len(alturas) - 1)
        self.limite = max(0, total - faixa)
        self.rolagem = min(self.rolagem, self.limite)
        y = margem + max(0, (faixa - total) // 2) - self.rolagem

        GL.glEnable(GL.GL_SCISSOR_TEST)
        GL.glScissor(esquerda, margem, largura_pdf, faixa)
        try:
            for indice, pagina in enumerate(alturas):
                if y >= margem + faixa:
                    break
                if y + pagina > margem:
                    textura = self.textura_pagina(indice, largura_pdf)
                    self.retangulo(tela, (esquerda, y, largura_pdf, pagina), textura or self.papel)
                    if not textura:
                        erro, (ew, eh) = self.erro_pagina
                        escala = min(.65, largura_pdf / ew, pagina / eh)
                        self.retangulo(tela, ((largura - ew * escala) / 2, max(margem, y),
                                              ew * escala, eh * escala), erro)
                y += pagina + espaco
        finally:
            GL.glDisable(GL.GL_SCISSOR_TEST)
        self.retangulo(tela, (bx, margem, bw, bh), self.icone)

    def desenhar(self, largura, altura, perto):
        aviso = self.aviso if monotonic() < self.aviso_ate else None
        if not self.aberta and not perto and aviso is None:
            return

        GL.glUseProgram(self.programa)
        GL.glBindVertexArray(self.vao)
        GL.glActiveTexture(GL.GL_TEXTURE0)
        GL.glDisable(GL.GL_DEPTH_TEST)
        GL.glDisable(GL.GL_CULL_FACE)
        GL.glEnable(GL.GL_BLEND)
        GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)
        try:
            if self.aberta:
                self.desenhar_leitor(largura, altura)
            else:
                textura, (w, h) = aviso or self.sinal
                escala = min(.65, max(1, largura - 12) / w)
                caixa = ((largura - w * escala) / 2, altura * .87 - h * escala, w * escala, h * escala)
                self.retangulo((largura, altura), caixa, textura)
        finally:
            GL.glDisable(GL.GL_BLEND)
            GL.glEnable(GL.GL_CULL_FACE)
            GL.glEnable(GL.GL_DEPTH_TEST)

    def liberar(self):
        self.fechar()
        GL.glDeleteTextures([self.papel, self.icone, self.sinal[0], self.sem_arquivo[0],
                             self.erro_arquivo[0], self.erro_pagina[0]])
        GL.glDeleteVertexArrays(1, [self.vao])
        GL.glDeleteProgram(self.programa)
