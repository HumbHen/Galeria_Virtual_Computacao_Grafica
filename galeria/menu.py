"""Tela inicial estática da galeria."""

from OpenGL import GL
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from .inspecao import carregar_imagem
from .render import RAIZ, criar_programa

IMAGEM_FUNDO = RAIZ / "docs" / "galeria.jpg"
DESFOQUE = 17
BRILHO_FUNDO = .55

SUBTITULO = "Galeria Virtual"
TITULO = "Entre Formas"
TEXTO_BOTAO = "Entrar"
COR_SUBTITULO = "#dcc492"
COR_TITULO = "#fff3d7"
COR_BOTAO = "#e8cb97"
COR_TEXTO_BOTAO = "#233230"

TAMANHO = (1280, 800)
BOTAO = (480, 360, 320, 80)  # x, y, largura, altura na composição de referência


def fonte(nome, tamanho):
    try:
        return ImageFont.truetype(nome, tamanho)
    except OSError:
        return ImageFont.load_default(size=tamanho)


def imagem_fundo():
    with Image.open(IMAGEM_FUNDO) as foto:
        imagem = ImageOps.fit(foto.convert("RGB"), TAMANHO)
    imagem = imagem.filter(ImageFilter.GaussianBlur(DESFOQUE))
    return ImageEnhance.Brightness(imagem).enhance(BRILHO_FUNDO)


def imagem_interface():
    imagem = Image.new("RGBA", TAMANHO)
    desenho = ImageDraw.Draw(imagem)
    desenho.text((640, 207), SUBTITULO, anchor="mm",
                 font=fonte("DejaVuSans.ttf", 28), fill=COR_SUBTITULO)
    desenho.text((640, 280), TITULO, anchor="mm",
                 font=fonte("DejaVuSerif.ttf", 84), fill=COR_TITULO)
    x, y, w, h = BOTAO
    desenho.rounded_rectangle((x, y, x + w, y + h), radius=16, fill=COR_BOTAO)
    desenho.text((x + w / 2, y + h / 2), TEXTO_BOTAO, anchor="mm",
                 font=fonte("DejaVuSans-Bold.ttf", 30), fill=COR_TEXTO_BOTAO)
    return imagem


class MenuInicial:
    def __init__(self):
        self.programa = criar_programa("interface")
        self.vao = GL.glGenVertexArrays(1)
        self.fundo = carregar_imagem(imagem_fundo())
        self.interface = carregar_imagem(imagem_interface())
        self.local_retangulo = GL.glGetUniformLocation(self.programa, "uRetangulo")
        GL.glUseProgram(self.programa)
        GL.glUniform1i(GL.glGetUniformLocation(self.programa, "uImagem"), 0)
        GL.glUniform4f(GL.glGetUniformLocation(self.programa, "uCor"), 1, 1, 1, 1)

    @staticmethod
    def area(largura, altura, ajustar):
        escala = ajustar(largura / TAMANHO[0], altura / TAMANHO[1])
        w, h = TAMANHO[0] * escala, TAMANHO[1] * escala
        return (largura - w) / 2, (altura - h) / 2, escala

    def clicou(self, x, y, largura, altura):
        esquerda, topo, escala = self.area(largura, altura, min)
        x, y = (x - esquerda) / escala, (y - topo) / escala
        bx, by, bw, bh = BOTAO
        return bx <= x < bx + bw and by <= y < by + bh

    def desenhar_textura(self, largura, altura, textura, ajustar):
        x, y, escala = self.area(largura, altura, ajustar)
        GL.glUniform4f(self.local_retangulo, x / largura, y / altura,
                       TAMANHO[0] * escala / largura, TAMANHO[1] * escala / altura)
        GL.glBindTexture(GL.GL_TEXTURE_2D, textura)
        GL.glDrawArrays(GL.GL_TRIANGLES, 0, 6)

    def desenhar(self, largura, altura):
        GL.glViewport(0, 0, largura, altura)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT)
        GL.glDisable(GL.GL_DEPTH_TEST)
        GL.glDisable(GL.GL_CULL_FACE)
        GL.glUseProgram(self.programa)
        GL.glBindVertexArray(self.vao)
        GL.glActiveTexture(GL.GL_TEXTURE0)
        # O fundo preenche a janela. A interface cabe inteira sem distorção.
        self.desenhar_textura(largura, altura, self.fundo, max)
        GL.glEnable(GL.GL_BLEND)
        GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)
        self.desenhar_textura(largura, altura, self.interface, min)
        GL.glDisable(GL.GL_BLEND)
        GL.glEnable(GL.GL_CULL_FACE)
        GL.glEnable(GL.GL_DEPTH_TEST)

    def liberar(self):
        GL.glDeleteTextures([self.fundo, self.interface])
        GL.glDeleteVertexArrays(1, [self.vao])
        GL.glDeleteProgram(self.programa)
