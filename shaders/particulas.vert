#version 330 core

layout(location = 0) in vec3 aOrigem;
layout(location = 1) in vec3 aVelocidade;
layout(location = 2) in vec3 aCor;
layout(location = 3) in vec2 aVidaFase;

uniform mat4 uVistaProjecao;
uniform float uTempo;

out vec3 vCor;
out float vBrilho;

void main() {
    float idade = mod(uTempo + aVidaFase.y, aVidaFase.x);
    float progresso = idade / aVidaFase.x;
    vec3 posicao = aOrigem + aVelocidade * idade;
    gl_Position = uVistaProjecao * vec4(posicao, 1.0);
    gl_PointSize = clamp(22.0 / max(gl_Position.w, 0.1), 2.4, 5.0);
    vCor = aCor;
    vBrilho = smoothstep(0.0, 0.16, progresso) * (1.0 - smoothstep(0.30, 1.0, progresso));
}
