# Machadada 🪓

App de chacoalhar o celular e ouvir pancada de machado (no estilo dos apps de sabre de luz).
Feito em **Expo / React Native**: o mesmo código gera o app de **Android** e de **iOS**.

## O que tem

- **Chacoalhou forte → pancada.** Mexeu de leve → som de "vush" do machado cortando o ar.
- **3 tipos de som**, cada um com 3 variações sorteadas (não fica repetitivo):
  - ⚔️ **Metal**: "tim" agudo, machado batendo em metal
  - 🪵 **Madeira**: "toc" seco, machado cravando na madeira
  - 🛡️ **Escudo**: "clang" grave e pesado
- **Força para bater** (Leve / Média / Forte): define o quanto precisa chacoalhar.
- Vibra a cada pancada, o machado balança na tela e tem um contador de machadadas.
- Tocar no machado também faz o som.
- Toca mesmo com o iPhone no modo silencioso. Não pede microfone nem nenhuma outra permissão.

Todos os sons foram **sintetizados do zero** (`arte/gerar_sons.py`) e o desenho do machado é
um SVG próprio (`arte/machado.svg`), então não há problema de direito autoral na loja.

## Testar no celular agora (sem publicar)

1. Instale o app **Expo Go** no celular (Play Store ou App Store).
2. No computador, dentro desta pasta: `npm install` e depois `npx expo start`.
3. Leia o QR code com o Expo Go. Pronto, é só chacoalhar.

## Publicar nas lojas

Usa o **EAS** (serviço da Expo que compila na nuvem, não precisa de Android Studio nem de Mac).

1. Crie uma conta grátis em expo.dev e rode `npx eas-cli@latest login`.
2. Ajuste o identificador do app em `app.json` (`android.package` e `ios.bundleIdentifier`,
   hoje `br.com.machadada.app`). **Depois de publicado, não dá para trocar.**
3. Android:
   - APK para testar instalando direto: `npx eas-cli@latest build -p android --profile preview`
   - Arquivo para a Play Store: `npx eas-cli@latest build -p android --profile production`
   - Precisa de conta de desenvolvedor Google Play (taxa única de US$ 25).
     Contas pessoais novas precisam fazer um teste fechado com 12 testadores por 14 dias
     antes de liberar para o público.
4. iOS:
   - `npx eas-cli@latest build -p ios --profile production` e depois
     `npx eas-cli@latest submit -p ios`
   - Precisa da conta Apple Developer (US$ 99/ano). Não precisa de Mac, o EAS cuida da assinatura.
5. Nas lojas, a política de privacidade pode dizer que o app **não coleta nenhum dado**.

A cada nova versão, aumente `version` (e `android.versionCode` / `ios.buildNumber`) no `app.json`.

## Arquivos

| Arquivo | O que é |
|---|---|
| `App.js` | A tela e toda a lógica (sensor, sons, animação) |
| `app.json` | Nome, ícone, identificadores e permissões do app |
| `assets/sons/` | Os sons (`metal_*`, `madeira_*`, `guerra_*`, `whoosh_*`) |
| `assets/axe.png`, `icon.png`... | Desenho do machado e ícones |
| `arte/` | Fonte do desenho e scripts que geram os sons e as imagens |

Para trocar um som, é só substituir o `.wav` em `assets/sons/` mantendo o nome.
