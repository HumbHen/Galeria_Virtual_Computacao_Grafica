#version 330 core

uniform vec4 uRetangulo;
out vec2 vUV;

const vec2 cantos[6] = vec2[6](
    vec2(0, 0), vec2(0, 1), vec2(1, 1),
    vec2(0, 0), vec2(1, 1), vec2(1, 0)
);

void main() {
    vUV = cantos[gl_VertexID];
    vec2 tela = uRetangulo.xy + vUV * uRetangulo.zw;
    gl_Position = vec4(tela * vec2(2.0, -2.0) + vec2(-1.0, 1.0), 0.0, 1.0);
}
