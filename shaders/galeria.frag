#version 330 core

const int TOTAL_SPOTS = 8;

struct Spotlight {
    vec3 posicao;
    vec3 direcao;
    vec3 cor;
    float cosInterno;
    float cosExterno;
    float intensidade;
    int camadaSombra;
};

uniform Spotlight uSpots[TOTAL_SPOTS];
uniform bool uSpotsLigados;
uniform mat4 uMatrizesSombra[TOTAL_SPOTS];
uniform sampler2DArray uMapaSombra;
uniform vec3 uCamera;
uniform vec3 uCor;
uniform vec2 uRepeticao;
uniform bool uTemTextura;
uniform sampler2D uTextura;
uniform float uEspecular;
uniform float uBrilho;
uniform float uEmissao;

in vec3 vPosicao;
in vec3 vNormal;
in vec2 vUV;
out vec4 corFinal;

vec3 paraSRGB(vec3 cor) {
    vec3 baixa = cor * 12.92;
    vec3 alta = 1.055 * pow(max(cor, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055;
    return mix(alta, baixa, lessThanEqual(cor, vec3(0.0031308)));
}

float visibilidadeDaLuz(int camada, vec3 mundo, float difusa) {
    vec4 clip = uMatrizesSombra[camada] * vec4(mundo, 1.0);
    if (clip.w <= 0.0) {
        return 1.0;
    }
    vec3 uvz = clip.xyz / clip.w * 0.5 + 0.5;
    if (any(lessThan(uvz, vec3(0.0))) || any(greaterThan(uvz, vec3(1.0)))) {
        return 1.0;
    }

    // Uma margem pequena evita comparar a superfície contra ela mesma.
    float margem = max(0.00012, 0.0006 * (1.0 - difusa));
    vec2 texel = 1.0 / vec2(textureSize(uMapaSombra, 0).xy);
    float visivel = 0.0;
    for (int x = -1; x <= 1; x++) {
        for (int y = -1; y <= 1; y++) {
            float profundidade = texture(uMapaSombra, vec3(uvz.xy + vec2(x, y) * texel, camada)).r;
            visivel += step(uvz.z - margem, profundidade);
        }
    }
    return visivel / 9.0;
}

void main() {
    vec4 amostra = uTemTextura ? texture(uTextura, vUV * uRepeticao) : vec4(1.0);
    if (amostra.a < 0.5) {
        discard;
    }

    // A textura sRGB chega convertida para RGB linear pelo OpenGL.
    vec3 base = uCor * amostra.rgb;
    vec3 normal = normalize(vNormal);
    vec3 observador = normalize(uCamera - vPosicao);
    vec3 acumulada = base * (0.35 + uEmissao);

    if (uSpotsLigados) {
        for (int i = 0; i < TOTAL_SPOTS; i++) {
            Spotlight luz = uSpots[i];
            vec3 paraLuz = luz.posicao - vPosicao;
            float distancia = max(length(paraLuz), 0.001);
            vec3 L = paraLuz / distancia;
            // A direção do cone aponta da fonte para a obra.
            float cosseno = dot(-L, luz.direcao);
            float cone = smoothstep(luz.cosExterno, luz.cosInterno, cosseno);
            if (cone <= 0.0) {
                continue;
            }
            float difusa = max(dot(normal, L), 0.0);
            float especular = 0.0;
            if (difusa > 0.0) {
                vec3 reflexo = reflect(-L, normal);
                especular = uEspecular * pow(max(dot(reflexo, observador), 0.0), uBrilho);
            }
            float atenuacao = luz.intensidade / (1.0 + 0.12 * distancia + 0.23 * distancia * distancia);
            float visibilidade = 1.0;
            if (luz.camadaSombra >= 0 && difusa > 0.0) {
                visibilidade = visibilidadeDaLuz(luz.camadaSombra, vPosicao, difusa);
            }
            acumulada += visibilidade * cone * atenuacao * luz.cor * (base * difusa + vec3(especular));
        }
    }
    corFinal = vec4(paraSRGB(clamp(acumulada, 0.0, 1.0)), 1.0);
}
