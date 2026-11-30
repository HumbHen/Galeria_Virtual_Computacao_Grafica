#version 330 core

uniform sampler2D uImagem;
uniform vec4 uCor;
in vec2 vUV;
out vec4 corFinal;

void main() {
    corFinal = texture(uImagem, vUV) * uCor;
}
