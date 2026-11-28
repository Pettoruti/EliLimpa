import { useEffect, useRef, useState } from 'react';
import { Animated, Easing, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { Accelerometer } from 'expo-sensors';
import { createAudioPlayer, setAudioModeAsync } from 'expo-audio';
import * as Haptics from 'expo-haptics';

// Cada modo tem 3 variações de pancada, sorteadas para não ficar repetitivo.
const MODOS = {
  metal: {
    nome: 'Metal',
    emoji: '⚔️',
    cor: '#9fb3c8',
    sons: [
      require('./assets/sons/metal_1.wav'),
      require('./assets/sons/metal_2.wav'),
      require('./assets/sons/metal_3.wav'),
    ],
  },
  madeira: {
    nome: 'Madeira',
    emoji: '🪵',
    cor: '#d39a5c',
    sons: [
      require('./assets/sons/madeira_1.wav'),
      require('./assets/sons/madeira_2.wav'),
      require('./assets/sons/madeira_3.wav'),
    ],
  },
  guerra: {
    nome: 'Escudo',
    emoji: '🛡️',
    cor: '#e0b44c',
    sons: [
      require('./assets/sons/guerra_1.wav'),
      require('./assets/sons/guerra_2.wav'),
      require('./assets/sons/guerra_3.wav'),
    ],
  },
};
const WHOOSH = [require('./assets/sons/whoosh_1.wav'), require('./assets/sons/whoosh_2.wav')];

// Sensibilidade: força (em "g", além da gravidade) para disparar a pancada.
const SENSIBILIDADE = { leve: 0.9, media: 1.5, forte: 2.3 };
const INTERVALO_PANCADA_MS = 350; // tempo mínimo entre duas pancadas
const CALMA_MS = 60; // quanto tempo o celular precisa "acalmar" para liberar a próxima
const DESTRAVA_MS = 700; // libera de qualquer jeito se o chacoalhar não parar
const INTERVALO_WHOOSH_MS = 450;

// Vários players por som, para as pancadas poderem se sobrepor quando chacoalha rápido.
function criarPool(fonte, quantidade = 2) {
  const players = Array.from({ length: quantidade }, () => createAudioPlayer(fonte));
  let i = 0;
  return {
    tocar(volume = 1) {
      const p = players[i];
      i = (i + 1) % players.length;
      p.volume = volume;
      p.seekTo(0);
      p.play();
    },
    liberar() {
      players.forEach((p) => p.remove());
    },
  };
}

export default function App() {
  const [modo, setModo] = useState('metal');
  const [sens, setSens] = useState('media');
  const [contador, setContador] = useState(0);

  const pools = useRef(null);
  const ultimaPancada = useRef(0);
  const ultimoWhoosh = useRef(0);
  const modoRef = useRef(modo);
  const sensRef = useRef(sens);
  modoRef.current = modo;
  sensRef.current = sens;

  const giro = useRef(new Animated.Value(0)).current;
  const flash = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    setAudioModeAsync({ playsInSilentMode: true, interruptionMode: 'mixWithOthers' }).catch(() => {});
    const p = { whoosh: WHOOSH.map((s) => criarPool(s, 1)) };
    for (const [chave, m] of Object.entries(MODOS)) p[chave] = m.sons.map((s) => criarPool(s));
    pools.current = p;
    return () => {
      Object.values(p).flat().forEach((pool) => pool.liberar());
    };
  }, []);

  function animarGolpe() {
    giro.setValue(0);
    flash.setValue(0.35);
    Animated.parallel([
      Animated.sequence([
        Animated.timing(giro, { toValue: 1, duration: 70, easing: Easing.out(Easing.quad), useNativeDriver: true }),
        Animated.spring(giro, { toValue: 0, friction: 3, tension: 120, useNativeDriver: true }),
      ]),
      Animated.timing(flash, { toValue: 0, duration: 350, useNativeDriver: true }),
    ]).start();
  }

  function pancada(forca = 1) {
    const lista = pools.current?.[modoRef.current];
    if (!lista) return;
    const volume = Math.min(1, 0.55 + forca * 0.25);
    lista[Math.floor(Math.random() * lista.length)].tocar(volume);
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy).catch(() => {});
    animarGolpe();
    setContador((c) => c + 1);
  }

  function whoosh() {
    const lista = pools.current?.whoosh;
    if (!lista) return;
    lista[Math.floor(Math.random() * lista.length)].tocar(0.6);
  }

  useEffect(() => {
    if (Platform.OS === 'web') return; // sensor só existe no celular
    Accelerometer.setUpdateInterval(16);

    // Um chacoalhão tem DOIS picos de força: o arranque e a freada. Antes cada pico
    // virava uma pancada ("tim, tim"). Agora, depois de uma pancada o detector fica
    // travado até o celular "acalmar" e passar um tempo mínimo: um golpe = um som.
    let travado = false;
    let calmoDesde = 0;
    let whooshPendente = null;

    const sub = Accelerometer.addListener(({ x, y, z }) => {
      // Força total menos a gravidade (1g) = quanto o celular está sendo sacudido.
      const forca = Math.abs(Math.sqrt(x * x + y * y + z * z) - 1);
      const agora = Date.now();
      const limite = SENSIBILIDADE[sensRef.current];

      if (travado) {
        if (forca < limite * 0.4) {
          if (!calmoDesde) calmoDesde = agora;
        } else {
          calmoDesde = 0;
        }
        const desdePancada = agora - ultimaPancada.current;
        const acalmou = calmoDesde && agora - calmoDesde >= CALMA_MS;
        if ((acalmou && desdePancada >= INTERVALO_PANCADA_MS) || desdePancada >= DESTRAVA_MS) {
          travado = false;
        }
        return;
      }

      if (forca > limite) {
        travado = true;
        calmoDesde = 0;
        ultimaPancada.current = agora;
        if (whooshPendente) {
          clearTimeout(whooshPendente); // o movimento virou pancada: sem "vush" junto
          whooshPendente = null;
        }
        pancada(forca / limite);
      } else if (
        forca > limite * 0.5 &&
        !whooshPendente &&
        agora - ultimoWhoosh.current > INTERVALO_WHOOSH_MS &&
        agora - ultimaPancada.current > INTERVALO_WHOOSH_MS
      ) {
        // Espera um instante: se o movimento crescer e virar pancada, o "vush" é cancelado.
        ultimoWhoosh.current = agora;
        whooshPendente = setTimeout(() => {
          whooshPendente = null;
          whoosh();
        }, 120);
      }
    });
    return () => {
      sub.remove();
      if (whooshPendente) clearTimeout(whooshPendente);
    };
  }, []);

  const rotacao = giro.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '-28deg'] });
  const cor = MODOS[modo].cor;

  return (
    <View style={styles.tela}>
      <StatusBar style="light" />
      <Text style={styles.titulo}>MACHADADA</Text>
      <Text style={styles.dica}>Chacoalhe o celular ou toque no machado</Text>

      <Pressable style={styles.palco} onPress={() => pancada(1)}>
        <Animated.View style={[styles.brilho, { backgroundColor: cor, opacity: flash }]} />
        <Animated.Image
          source={require('./assets/axe.png')}
          style={[styles.machado, { transform: [{ rotate: rotacao }] }]}
          resizeMode="contain"
        />
      </Pressable>

      <Text style={styles.contador}>{contador} {contador === 1 ? 'machadada' : 'machadadas'}</Text>

      <View style={styles.linha}>
        {Object.entries(MODOS).map(([chave, m]) => (
          <Pressable
            key={chave}
            onPress={() => setModo(chave)}
            style={[styles.botao, modo === chave && { borderColor: m.cor, backgroundColor: '#ffffff14' }]}
          >
            <Text style={styles.emoji}>{m.emoji}</Text>
            <Text style={[styles.textoBotao, modo === chave && { color: m.cor }]}>{m.nome}</Text>
          </Pressable>
        ))}
      </View>

      <Text style={styles.rotulo}>Força para bater</Text>
      <View style={styles.linha}>
        {[
          ['leve', 'Leve'],
          ['media', 'Média'],
          ['forte', 'Forte'],
        ].map(([chave, nome]) => (
          <Pressable
            key={chave}
            onPress={() => setSens(chave)}
            style={[styles.botaoPequeno, sens === chave && { borderColor: cor }]}
          >
            <Text style={[styles.textoBotao, sens === chave && { color: cor }]}>{nome}</Text>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  tela: {
    flex: 1,
    backgroundColor: '#140e0a',
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 16,
    paddingVertical: 40,
  },
  titulo: { color: '#f3e3cf', fontSize: 34, fontWeight: '900', letterSpacing: 4 },
  dica: { color: '#b49a80', fontSize: 15, marginTop: 6 },
  palco: { width: 320, height: 320, alignItems: 'center', justifyContent: 'center', marginVertical: 12 },
  brilho: { position: 'absolute', width: 260, height: 260, borderRadius: 130 },
  machado: { width: 320, height: 320 },
  contador: { color: '#f3e3cf', fontSize: 18, fontWeight: '700', marginBottom: 20 },
  linha: { flexDirection: 'row', gap: 10, marginBottom: 14 },
  botao: {
    width: 96,
    paddingVertical: 12,
    borderRadius: 16,
    borderWidth: 2,
    borderColor: '#3a2c22',
    alignItems: 'center',
  },
  botaoPequeno: {
    paddingVertical: 8,
    paddingHorizontal: 18,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#3a2c22',
  },
  emoji: { fontSize: 26 },
  textoBotao: { color: '#cbb59d', fontSize: 15, fontWeight: '700', marginTop: 2 },
  rotulo: { color: '#8a735e', fontSize: 13, marginBottom: 8, textTransform: 'uppercase', letterSpacing: 1 },
});
