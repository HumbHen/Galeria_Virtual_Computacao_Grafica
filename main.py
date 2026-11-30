"""Entre Formas, galeria 3D de Computação Gráfica."""

import sys

import glfw
from OpenGL import GL

from galeria.camera import Camera
from galeria.cena import Galeria, quadro_proximo
from galeria.inspecao import Inspecao
from galeria.particulas import Particulas
from galeria.render import RAIZ, Renderizador

TITULO = "Entre Formas | WASD + mouse | E: inspecionar | L: luzes | P: rotação | R: retorno | Esc: sair"


def main():
    if not glfw.init():
        raise RuntimeError("GLFW precisa de uma sessão gráfica para abrir a galeria.")

    try:
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, glfw.TRUE)
        glfw.window_hint(glfw.SAMPLES, 4)
        janela = glfw.create_window(1280, 800, TITULO, None, None)
        if not janela:
            raise RuntimeError("Não foi possível abrir uma janela com OpenGL 3.3 Core.")

        glfw.make_context_current(janela)
        glfw.swap_interval(1)
        camera = Camera()
        renderizador = Renderizador()
        galeria = Galeria()
        renderizador.definir_luzes(galeria.luzes, galeria.indices_sombra)
        particulas = Particulas(galeria.luzes)
        inspecao = Inspecao()
        spots_ligados, animando = True, True
        tempo, tempo_particulas = 0.0, 0.0
        mouse_bruto = glfw.raw_mouse_motion_supported()

        def capturar_cursor(capturar):
            camera.ultimo_cursor = None
            if mouse_bruto and not capturar:
                glfw.set_input_mode(janela, glfw.RAW_MOUSE_MOTION, glfw.FALSE)
            modo = glfw.CURSOR_DISABLED if capturar else glfw.CURSOR_NORMAL
            glfw.set_input_mode(janela, glfw.CURSOR, modo)
            if mouse_bruto and capturar:
                glfw.set_input_mode(janela, glfw.RAW_MOUSE_MOTION, glfw.TRUE)

        def fechar_leitor():
            inspecao.fechar()
            capturar_cursor(True)

        def tecla(window, chave, scancode, acao, mods):
            nonlocal spots_ligados, animando
            if acao != glfw.PRESS:
                return
            if inspecao.aberta:
                if chave == glfw.KEY_ESCAPE:
                    fechar_leitor()
                return
            if chave == glfw.KEY_ESCAPE:
                glfw.set_window_should_close(window, True)
            elif chave == glfw.KEY_E:
                quadro = quadro_proximo(camera.posicao, -camera.vista()[2, :3])
                if quadro is not None:
                    arquivo = RAIZ / "relatorios" / f"{quadro:02d}.pdf"
                    if inspecao.abrir(arquivo, *glfw.get_framebuffer_size(janela)):
                        capturar_cursor(False)
            elif chave == glfw.KEY_L:
                spots_ligados = not spots_ligados
            elif chave == glfw.KEY_P:
                animando = not animando
            elif chave == glfw.KEY_R:
                camera.reiniciar()

        def mouse(window, x, y):
            if not inspecao.aberta:
                camera.mover_mouse(window, x, y)

        def rolar(window, dx, dy):
            if inspecao.aberta:
                inspecao.rolar(dy)

        def clique(window, botao, acao, mods):
            if not inspecao.aberta or botao != glfw.MOUSE_BUTTON_LEFT or acao != glfw.PRESS:
                return
            largura, altura = glfw.get_framebuffer_size(window)
            largura_janela, altura_janela = glfw.get_window_size(window)
            if min(largura, altura, largura_janela, altura_janela) == 0:
                return
            x, y = glfw.get_cursor_pos(window)
            if inspecao.clicou_fechar(x * largura / largura_janela, y * altura / altura_janela,
                                       largura, altura):
                fechar_leitor()

        glfw.set_key_callback(janela, tecla)
        glfw.set_cursor_pos_callback(janela, mouse)
        glfw.set_scroll_callback(janela, rolar)
        glfw.set_mouse_button_callback(janela, clique)
        capturar_cursor(True)

        anterior = glfw.get_time()
        while not glfw.window_should_close(janela):
            glfw.poll_events()
            atual = glfw.get_time()
            dt = min(atual - anterior, .05)
            anterior = atual

            largura, altura = glfw.get_framebuffer_size(janela)
            if largura == 0 or altura == 0:
                glfw.wait_events_timeout(.1)
                continue
            if not inspecao.aberta:
                camera.mover_teclado(janela, dt)
                if animando:
                    tempo += dt
                tempo_particulas += dt
            vista = camera.vista()
            projecao = camera.projecao(largura, altura)
            renderizador.iniciar_quadro(largura, altura, camera.posicao, vista, projecao, spots_ligados)
            galeria.desenhar(renderizador, tempo, spots_ligados)
            if spots_ligados:
                particulas.desenhar(vista, projecao, tempo_particulas)
            perto = not inspecao.aberta and quadro_proximo(camera.posicao, -vista[2, :3]) is not None
            inspecao.desenhar(largura, altura, perto)
            glfw.swap_buffers(janela)

        inspecao.liberar()
        particulas.liberar()
        galeria.liberar()
        renderizador.liberar()
    finally:
        glfw.terminate()


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, GL.error.GLError) as erro:
        sys.exit(f"Erro ao iniciar ou executar a galeria: {erro}")
