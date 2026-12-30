# Simulateur CDP rue

Simulateur en vue 2,5D, dans le navigateur : deux groupes (B1 et B2) font face à une foule. Chargez, tirez des grenades lacrymogènes et gardez la tension sous contrôle.

**Jouer :** https://test77000-cpu.github.io/CDP-rue/

- `index.html` : redirige vers `src/`, pour que le lien « Jouer » ouvre toujours la dernière version.
- `src/` : le simulateur (index.html + assets/) et `build_standalone.py`, qui fabrique sur demande le fichier unique (images et polices intégrées, utilisable hors ligne, pour WhatsApp) dans `fichier_unique/` (non suivi par Git).
- `blender/` : scripts Blender qui produisent le décor et les personnages.
