#version 330 core

layout(location = 0) in vec3 aPosicao;
uniform mat4 uMvpLuz;

void main() {
    gl_Position = uMvpLuz * vec4(aPosicao, 1.0);
}
