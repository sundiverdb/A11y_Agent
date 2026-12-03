# Bien démarrer avec A11y Agent sur Mac

[English](Getting%20started%20for%20Mac.md) | **Français**

A11y Agent vérifie l'accessibilité des pages web. Vous saisissez une adresse, vous choisissez quelques
options, et il vous montre ce qu'il a trouvé. Tout se passe sur votre ordinateur.

**Vous n'avez pas besoin de Claude** pour l'utiliser ainsi. (Claude peut aussi lancer l'agent pour vous,
mais cette installation s'adresse aux utilisateurs techniques. Voir le [README](README.fr.md).)

Ce guide est pour un Mac. Sur un PC Windows, suivez [Getting started for PC](Getting%20started%20for%20PC.md) (en anglais pour l'instant). L'installation prend environ 15 minutes,
et vous ne la faites qu'une fois.

## Ce qu'il vous faut

- Un Mac connecté à Internet
- Le dossier A11y Agent (étape 2)
- Facultatif : une clé WAVE de WebAIM, si vous voulez les résultats de WAVE (étape 5)
- Facultatif : Google Chrome et Node.js, si vous voulez les résultats de Lighthouse (étape 6)
- Facultatif : Java et veraPDF, si vous voulez vérifier des PDF (après l'étape 6)

Tout le reste, y compris le navigateur qu'utilise axe (Playwright avec Chromium), s'installe à l'étape 4.

## Étape 1 : installer Python

Python est le logiciel gratuit qui fait tourner l'agent.

1. Allez sur [python.org/downloads](https://www.python.org/downloads/) et cliquez sur le bouton jaune **Download Python**.
2. Ouvrez le fichier téléchargé et suivez l'installation. Cliquez sur **Continuer** et **Accepter** jusqu'à la fin.
3. Ensuite, ouvrez **Applications**, puis le dossier **Python 3** (par exemple **Python 3.13**), et
   double-cliquez sur **Install Certificates.command**. Une fenêtre s'ouvre, travaille un instant et indique
   que c'est terminé. Vous pouvez la fermer. (L'installation ouvre parfois ce dossier pour vous.)

Il faut Python 3.11 ou plus récent. Le bouton de téléchargement donne toujours la dernière version.

## Étape 2 : récupérer le dossier A11y Agent

1. Allez sur la page du projet sur GitHub : [github.com/sundiverdb/A11y_Agent](https://github.com/sundiverdb/A11y_Agent).
   Si la page est introuvable, demandez l'accès à Dave ou une copie du dossier.
2. Cliquez sur le bouton vert **Code**, puis sur **Download ZIP**.
3. Ouvrez votre dossier **Téléchargements** et double-cliquez sur le fichier ZIP pour le décompresser.
4. Renommez le nouveau dossier **A11y_Agent** (il s'appelle peut-être `A11y_Agent-main`).
5. Déplacez le dossier **A11y_Agent** dans votre dossier **Documents**.

**Si vous utilisez VS Code et que Dave vous a donné accès à GitHub,** clonez le projet au lieu de télécharger le ZIP.
Vous pourrez ainsi récupérer les mises à jour de Dave en un clic.

1. Ouvrez VS Code. Appuyez sur **Commande + Maj + P**, tapez **Git: Clone**, puis appuyez sur **Retour**.
2. Choisissez **Clone from GitHub**. Si VS Code vous demande de vous connecter à GitHub, acceptez.
3. Choisissez **sundiverdb/A11y_Agent**. (Ou collez `https://github.com/sundiverdb/A11y_Agent.git`.)
4. Quand VS Code demande où l'enregistrer, choisissez le dossier où vous rangez vos projets de code, hors iCloud. Si
   vous n'en avez pas, créez-le d'abord : dans le Finder, choisissez **Aller > Départ**, créez un dossier **developer**,
   puis dedans un dossier **GitHub**. Sélectionnez-le, puis **Open** une fois le clonage terminé.

Si votre Mac propose d'installer les **outils de développement en ligne de commande** (Git en a besoin), choisissez
**Installer**, attendez la fin, puis réessayez.

Votre dossier est maintenant **~/developer/GitHub/A11y_Agent** (ou l'endroit choisi), et non Documents. Partout où ce
guide indique `cd ~/Documents/A11y_Agent`, utilisez `cd ~/developer/GitHub/A11y_Agent`. Plus simple encore : utilisez
le Terminal intégré de VS Code (**Terminal > New Terminal**), qui s'ouvre dans le dossier du projet, et sautez les lignes `cd`.

## Étape 3 : ouvrir le Terminal

Le Terminal est une application du Mac où l'on tape des commandes. Vous l'utiliserez à l'étape 4 et dans les étapes facultatives qui suivent.

1. Appuyez sur **Commande + Espace**, tapez **Terminal**, puis appuyez sur **Retour**.
2. Une fenêtre s'ouvre avec un curseur qui clignote.

## Étape 4 : installer ce dont l'agent a besoin

Copiez chaque ligne ci-dessous, collez-la dans le Terminal et appuyez sur **Retour**. Attendez que chacune
soit terminée (le curseur revient) avant de coller la suivante.

```bash
cd ~/Documents/A11y_Agent
```

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/playwright install chromium
```

Les deux dernières téléchargent plusieurs fichiers et peuvent prendre quelques minutes. C'est normal de
voir beaucoup de texte défiler.

Si vous voyez **« No such file or directory »** après la première ligne, le dossier n'est pas dans
Documents ou porte un autre nom. Revenez à l'étape 2.

## Étape 5 (facultative) : ajouter votre clé WAVE

WAVE est l'un des trois outils de vérification. Il est géré par WebAIM et coûte un petit montant par page.
Vous pouvez sauter cette étape et utiliser gratuitement les deux autres outils.

1. Obtenez une clé sur [wave.webaim.org/api](https://wave.webaim.org/api/).
2. Collez ces deux lignes dans le Terminal, une à la fois :

   ```bash
   cd ~/Documents/A11y_Agent
   ```

   ```bash
   cp .env.example a11y_agent.env && open -e a11y_agent.env
   ```

3. Un fichier texte s'ouvre. Après `WAVE_API_KEY=`, collez votre clé sans espace, puis enregistrez et fermez le fichier.

Gardez ce fichier privé. C'est votre clé, et le dossier est réglé pour qu'elle ne soit jamais envoyée sur GitHub.

## Étape 6 (facultative) : ajouter Lighthouse

Lighthouse est l'outil de vérification gratuit de Google. Il a besoin d'un autre logiciel, Node.js.

Lighthouse fonctionne dans votre propre [Google Chrome](https://www.google.com/chrome/) : installez Chrome d'abord si
vous ne l'avez pas.

1. Allez sur [nodejs.org](https://nodejs.org/), puis téléchargez et installez la version marquée **LTS**.
2. Collez ceci dans le Terminal et appuyez sur **Retour** :

   ```bash
   npm install -g lighthouse
   ```

Si vous sautez cette étape, décochez simplement **Lighthouse** quand vous lancez un audit.

## Également facultatif : vérifier les PDF

L'agent peut vérifier l'accessibilité des PDF avec **veraPDF**, un outil gratuit. Il a besoin de Java.

1. Allez sur [adoptium.net](https://adoptium.net/), puis téléchargez et installez la dernière version **LTS**
   (elle peut s'appeler Temurin). Choisissez l'installateur adapté à votre Mac (puce Apple ou Intel).
2. Allez sur [verapdf.org/software](https://verapdf.org/software/) et téléchargez l'installateur de la dernière
   version. Ouvrez le fichier ZIP téléchargé.
3. Dans le dossier qui s'ouvre, double-cliquez sur **verapdf-install**. Si votre Mac le bloque, ouvrez
   **Réglages Système**, allez dans **Confidentialité et sécurité**, puis choisissez **Ouvrir quand même**.
4. Quand l'installateur demande quels éléments installer, gardez **veraPDF Greenfield**. Gardez le dossier
   d'installation proposé (**verapdf** dans votre dossier de départ) pour que l'agent le trouve tout seul.

Si vous sautez cette étape, l'agent fonctionne quand même ; il indique simplement que les PDF n'ont pas été vérifiés.

## Étape 7 : lancer l'agent

1. Ouvrez votre dossier **A11y_Agent** dans le Finder.
2. Double-cliquez sur **Start A11y Agent.command**.
3. Une fenêtre de Terminal s'ouvre, puis l'agent s'ouvre dans votre navigateur.

**Laissez cette fenêtre de Terminal ouverte** pendant que vous utilisez l'agent. Fermez-la quand vous avez fini.

La première fois, votre Mac peut refuser d'ouvrir le fichier parce qu'il vient d'Internet. Dans ce cas :

1. Ouvrez **Réglages Système**, puis **Confidentialité et sécurité**.
2. Faites défiler et cliquez sur **Ouvrir quand même** à côté du message concernant **Start A11y Agent.command**.
3. Double-cliquez de nouveau sur le fichier et confirmez avec **Ouvrir** ou **Ouvrir quand même**.

Vous n'aurez à le faire qu'une fois.

## Étape 8 : faire votre premier audit

1. Choisissez **Français** ou **English** en haut de la page. L'agent retient votre choix.
2. Sous **Que voulez-vous auditer ?**, choisissez :
   - **Une page** pour vérifier une seule adresse,
   - **Un site entier** pour vérifier chaque page du plan du site (sitemap). La page explique où le trouver, ou
   - **Un PDF** pour vérifier l'adresse d'un fichier PDF (nécessite l'installation **vérifier les PDF** ci-dessus).
3. Saisissez ou collez l'adresse.
4. Cochez les outils à utiliser. Si vous avez sauté les étapes 5 ou 6, décochez **WAVE API** ou **Lighthouse**.
5. Choisissez **Auditer la page**, **Auditer le site** ou **Vérifier le PDF**. (Les cases des outils sont masquées pour un PDF.)

Les résultats s'affichent en dessous. **Exporter en PDF** les enregistre sous forme de rapport.

**Les PDF de vos pages :** après l'audit d'une page, les PDF liés depuis cette page sont listés avec un bouton
**Vérifier ce PDF**. L'audit d'un site entier vérifie de lui-même les PDF liés une fois les pages terminées, sauf
si vous décochez **Vérifier aussi les PDF liés depuis les pages**. Les résultats PDF ne couvrent que ce qu'une
machine peut vérifier ; l'ordre de lecture, les textes de remplacement et les tableaux demandent un contrôle
avec un lecteur d'écran.

L'audit d'un site entier prend du temps : environ une minute par page avec les trois outils, moins avec axe
seul. Vous pouvez continuer à travailler pendant ce temps, ou choisir **Arrêter l'audit** pour l'interrompre.
Ce qui a déjà été vérifié est conservé.

## Les fois suivantes

Double-cliquez sur **Start A11y Agent.command**. C'est tout.

**Récupérer les mises à jour (si vous avez cloné avec VS Code) :** ouvrez le dossier A11y_Agent dans VS Code, allez
dans **Source Control** et choisissez **Pull** dans le menu **...** (ou cliquez sur les flèches de synchronisation en bas
à gauche). Arrêtez ensuite l'agent et relancez-le. Si une mise à jour demande une nouvelle étape d'installation, comme
un nouvel outil, Dave vous le dira ; quand **requirements.txt** change, relancez les lignes de l'étape 4.

## Bon à savoir

- **Les outils automatiques ne trouvent qu'une partie des problèmes.** Un résultat sans erreur ne veut pas
  dire qu'un site est entièrement accessible. Les menus, fenêtres, formulaires et paiements doivent encore
  être testés à la main, au clavier et avec un lecteur d'écran.
- **Ne vérifiez que des sites qui vous appartiennent ou que vous avez le droit de tester.** L'audit d'un site
  entier visite beaucoup de pages.
- **WAVE est payant à la page.** Pour un site entier, **Une page de chaque type** limite le coût.
  L'agent vous prévient si un audit risque d'utiliser plus de crédits WAVE que vous n'en avez.
- **Si iCloud synchronise votre dossier Documents** (Réglages Système > votre nom > iCloud > iCloud Drive > **Dossiers
  Bureau et Documents**), les milliers de petits fichiers ajoutés au dossier A11y_Agent pendant l'installation seront
  synchronisés eux aussi, et **Optimiser le stockage du Mac** peut retirer les copies locales et empêcher l'agent de
  fonctionner. Pour l'éviter, gardez le dossier A11y_Agent à un endroit qu'iCloud ne synchronise pas, comme un dossier
  **developer** dans votre dossier de départ, et utilisez ce chemin dans les lignes `cd`.
- **Les résultats complets sont enregistrés** dans un dossier `.a11y_agent/runs` de votre dossier personnel.
  La page indique l'emplacement exact après l'audit d'un site entier.

## En cas de problème

| Ce que vous voyez | Que faire |
|---|---|
| « Impossible de joindre le serveur d'audit » | La fenêtre de Terminal de l'étape 7 a été fermée. Double-cliquez de nouveau sur **Start A11y Agent.command**. |
| « command not found: python3 » à l'étape 4 | Python n'est pas installé. Revenez à l'étape 1, puis ouvrez une nouvelle fenêtre de Terminal. |
| Une erreur axe qui parle de Playwright ou de Chromium | L'étape 4 n'est pas allée au bout. Collez de nouveau ses lignes dans le Terminal. |
| « WAVE_API_KEY is not configured » | Faites l'étape 5, ou décochez **WAVE API**. |
| « Lighthouse CLI not found » | Faites l'étape 6, ou décochez **Lighthouse**. |
| « EACCES: permission denied » à l'étape 6 | Collez plutôt `sudo npm install -g lighthouse`, appuyez sur Retour et tapez le mot de passe de votre Mac (rien ne s'affiche pendant la saisie). |
| Une erreur Lighthouse à propos de Chrome (« No Chrome installations found ») | Installez [Google Chrome](https://www.google.com/chrome/), puis réessayez. |
| « veraPDF not found » | Suivez les étapes **vérifier les PDF** après l'étape 6. Si vous avez installé veraPDF ailleurs, ajoutez une ligne comme `VERAPDF_PATH=/Applications/verapdf/verapdf` dans **a11y_agent.env**. |
| Double-cliquer sur le fichier de lancement ne fait rien | Dans le Terminal, collez `cd ~/Documents/A11y_Agent` et appuyez sur Retour, puis collez `chmod +x "Start A11y Agent.command"` et appuyez sur Retour. Réessayez. |
