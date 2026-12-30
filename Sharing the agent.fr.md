# Partager l'agent

[English](Sharing%20the%20agent.md) | **Français**

Un Mac fait fonctionner l'agent, et les personnes de confiance l'ouvrent dans leur navigateur via Tailscale. Elles
n'installent que Tailscale. Faites toutes les étapes sur le Mac qui fera fonctionner l'agent. Il doit rester allumé,
actif et avec la session ouverte.

## 1. Installer l'agent

Si l'agent n'est pas encore sur ce Mac, suivez les étapes 1 à 3 de
[Bien démarrer sur Mac](Getting%20started%20for%20Mac.fr.md). Ouvrez ensuite le Terminal et allez dans le dossier de
l'agent. Modifiez le chemin si le vôtre est différent :

```
cd ~/Developer/Github/A11y_Agent
```

Récupérez la dernière version :

```
git switch main && git pull
```

Lancez l'installation. Quand la page s'ouvre dans votre navigateur, fermez la fenêtre Terminal qui indique que le serveur écoute :

```
open "Start A11y Agent.command"
```

## 2. Indiquer les personnes autorisées

```
open -e a11y_agent.env
```

Ajoutez cette ligne avec l'**identifiant Tailscale** de chaque personne, y compris le vôtre. C'est le compte avec lequel
elle se connecte à Tailscale, qui peut différer de son adresse professionnelle :

```
A11Y_SHARED_USERS=vous@example.com,collegue@example.com
```

WAVE utilise vos crédits payants : il est donc désactivé pour tout le monde. Pour l'autoriser à certaines personnes,
ajoutez leurs identifiants :

```
A11Y_SHARED_WAVE_USERS=vous@example.com
```

Pour les audits RGAA, ajoutez aussi les lignes `ASQATASUN_` (voir `.env.example`). Si Asqatasun fonctionne sur ce même
Mac, utilisez `ASQATASUN_URL=http://127.0.0.1:8080`. Enregistrez le fichier. Les changements ultérieurs de la liste
s'appliquent aussitôt, sans redémarrage.

## 3. Démarrer l'agent, maintenant et à chaque ouverture de session

```
.venv/bin/python shared_service.py install
```

Le message **The shared agent is running.** doit s'afficher.

## 4. Activer l'adresse https

```
/Applications/Tailscale.app/Contents/MacOS/Tailscale serve --bg 5001
```

La première fois, Tailscale affiche un lien pour activer les certificats HTTPS. Ouvrez-le, acceptez, puis relancez la
commande si besoin. Elle affiche alors votre adresse, par exemple `https://votre-mac.tail1234.ts.net`. Le certificat est gratuit et
se renouvelle tout seul.

Les certificats figurent dans un registre public : le nom Tailscale de ce Mac devient donc public. L'agent, lui, ne l'est pas.

## 5. Inviter des personnes

Sur la [page des machines Tailscale](https://login.tailscale.com/admin/machines), partagez ce Mac avec chaque personne,
puis envoyez-lui l'adresse https. Si la page indique qu'une personne n'est pas dans la liste, elle affiche l'identifiant à
ajouter à l'étape 2.

## Ensuite

Installer la dernière version :

```
git pull && .venv/bin/python setup_agent.py && .venv/bin/python shared_service.py restart
```

Vérifier que l'agent fonctionne :

```
.venv/bin/python shared_service.py status
```

Arrêter le partage :

```
.venv/bin/python shared_service.py uninstall
```
```
/Applications/Tailscale.app/Contents/MacOS/Tailscale serve reset
```

`serve reset` supprime tout ce que ce Mac partage avec Tailscale Serve, pas seulement l'agent.

## Bon à savoir

- Les résultats de chacun sont conservés sur ce Mac, dans `~/.a11y_agent/shared/`. Les autres personnes ne peuvent pas
  les ouvrir depuis la page, mais toute personne qui utilise ce Mac peut les lire.
- Les adresses privées, comme les appareils de votre réseau domestique, sont refusées. Une exception pour le RGAA :
  Asqatasun charge les pages lui-même, et une page publique qui redirige vers une adresse privée n'est pas bloquée.
  Ne partagez l'agent qu'avec des personnes de confiance.
- Pendant que l'agent partagé fonctionne, `Start A11y Agent.command` ne peut pas ouvrir une autre copie sur ce Mac.
  Utilisez l'adresse https.
- Les messages et les erreurs sont dans `~/Library/Logs/A11yAgent.log`.
