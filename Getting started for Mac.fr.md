# Bien démarrer avec A11y Agent sur Mac

[English](Getting%20started%20for%20Mac.md) | **Français**

A11y Agent vérifie l'accessibilité des pages web et des PDF. Vous saisissez une adresse, choisissez quelques
options, et il vous montre ce qu'il a trouvé. Tout se passe sur votre propre ordinateur.

**Vous n'avez pas besoin de Claude** pour l'utiliser ainsi. (Claude peut aussi lancer l'agent pour vous, mais
cette installation s'adresse aux utilisateurs techniques. Voir le [README](README.fr.md).)

Ce guide est pour Mac. Sur un PC Windows, suivez [Bien démarrer sur PC](Getting%20started%20for%20PC.fr.md). L'installation prend environ 10 minutes, et **vous n'avez aucune commande à taper**.

## Avant de commencer : ce qu'il faut installer

Voici tout dans une seule liste, pour que vous puissiez le préparer d'avance. Seul Python est obligatoire. L'agent
installe lui-même le reste de ce dont il a besoin (dont le navigateur qu'utilise axe) au premier lancement.

| Quoi | Sert à | Où le trouver |
|---|---|---|
| **Python** 3.11 ou plus récent | L'agent lui-même (obligatoire) | [python.org/downloads](https://www.python.org/downloads/) (étape 1) |
| **Clé API WAVE** | Résultats WAVE (facultatif, payant) | [wave.webaim.org/api](https://wave.webaim.org/api/) |
| **Google Chrome** | Résultats Lighthouse (facultatif) | [google.com/chrome](https://www.google.com/chrome/) |
| **Node.js** (version LTS) | Résultats Lighthouse (facultatif) | [nodejs.org](https://nodejs.org/) |
| **Java** (Temurin, version LTS) | Vérification des PDF (facultatif) | [adoptium.net](https://adoptium.net/) |
| **veraPDF** (Greenfield) | Vérification des PDF (facultatif) | [verapdf.org/software](https://verapdf.org/software/) |

Il vous faut aussi un Mac connecté à Internet et le dossier A11y Agent (étape 2). Les éléments facultatifs sont
expliqués dans [Compléments facultatifs](#compléments-facultatifs) ; vous pouvez les ajouter quand vous voulez.

## Étape 1 : installer Python

1. Allez sur [python.org/downloads](https://www.python.org/downloads/) et cliquez sur le bouton jaune **Download Python**.
2. Ouvrez le fichier téléchargé et suivez l'installateur. Cliquez sur **Continuer** et **Accepter** jusqu'à la fin.
3. Ensuite, ouvrez **Applications**, puis le dossier **Python 3** (par exemple **Python 3.13**), et
   double-cliquez sur **Install Certificates.command**. Une fenêtre s'ouvre, travaille un instant et indique
   que c'est terminé. Vous pouvez la fermer. (L'installateur ouvre parfois ce dossier pour vous.)

Il vous faut Python 3.11 ou plus récent. Le bouton de téléchargement propose toujours la dernière version.

## Étape 2 : récupérer le dossier A11y Agent

1. Allez sur la page du projet : [github.com/sundiverdb/A11y_Agent](https://github.com/sundiverdb/A11y_Agent).
   Pas besoin de compte GitHub.
2. Cliquez sur le bouton vert **Code**, puis sur **Download ZIP**.
3. Ouvrez votre dossier **Téléchargements** et double-cliquez sur le fichier ZIP pour le décompresser.
4. Renommez le nouveau dossier **A11y_Agent** (il s'appelle peut-être `A11y_Agent-main`).
5. Dans le Finder, choisissez **Aller > Départ**, et déplacez-y le dossier **A11y_Agent**.

Pourquoi votre dossier de départ ? Si iCloud synchronise votre Bureau et vos Documents, il synchroniserait aussi les
milliers de petits fichiers installés par l'agent, ce qui peut l'empêcher de fonctionner. Le dossier de départ
n'est pas synchronisé.

**Si vous utilisez VS Code,** vous pouvez plutôt cloner le projet. Vous récupérerez ensuite les mises à jour en un clic.

1. Ouvrez VS Code. Appuyez sur **Commande + Maj + P**, tapez **Git: Clone**, puis appuyez sur **Retour**.
2. Collez `https://github.com/sundiverdb/A11y_Agent.git` et appuyez sur **Retour**.
3. Choisissez où l'enregistrer : un dossier de projets de code qu'iCloud ne synchronise pas, comme **developer/GitHub**
   dans votre dossier de départ. Choisissez **Open** une fois terminé.

Si votre Mac propose d'installer les **outils de développement en ligne de commande** (Git en a besoin), choisissez
**Installer**, attendez la fin, puis réessayez.

## Étape 3 : lancer l'agent (il s'installe lui-même la première fois)

1. Ouvrez votre dossier **A11y_Agent** dans le Finder.
2. Double-cliquez sur **Start A11y Agent.command**.

La première fois, votre Mac peut refuser d'ouvrir le fichier parce qu'il vient d'Internet. Dans ce cas :

1. Ouvrez **Réglages Système**, puis **Confidentialité et sécurité**.
2. Faites défiler et cliquez sur **Ouvrir quand même** à côté du message sur **Start A11y Agent.command**.
3. Double-cliquez de nouveau sur le fichier et confirmez avec **Ouvrir** ou **Ouvrir quand même**.

Une fenêtre de Terminal s'ouvre. **La première fois, elle installe ce dont l'agent a besoin.** Cela prend quelques
minutes, et beaucoup de texte qui défile est normal. À la fin, elle indique quels compléments facultatifs sont
prêts, et l'agent s'ouvre dans votre navigateur.

**Gardez cette fenêtre de Terminal ouverte** pendant que vous utilisez l'agent. Fermez-la quand vous avez fini.

Si Python n'est pas encore installé, la fenêtre l'indique et ouvre python.org pour vous. Faites l'étape 1, puis
double-cliquez de nouveau sur le fichier de lancement.

## Étape 4 : faire votre premier audit

1. Choisissez **Français** ou **English** en haut de la page. L'agent retient votre choix.
2. Sous **Que voulez-vous auditer ?**, choisissez :
   - **Une page** pour vérifier une seule adresse,
   - **Un site entier** pour vérifier chaque page du plan du site (sitemap). La page explique où le trouver, ou
   - **Un PDF** pour vérifier un PDF, par son adresse web ou avec le bouton de choix de fichier pour un PDF
     de votre ordinateur (nécessite le complément PDF).
3. Saisissez ou collez l'adresse.
4. Cochez les outils à utiliser. Décochez **WAVE API** ou **Lighthouse** si vous ne les avez pas installés.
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

**Récupérer les mises à jour :** téléchargez de nouveau le ZIP et remplacez votre dossier, en gardant votre fichier
**a11y_agent.env** si vous y avez mis une clé WAVE. Si vous avez cloné avec VS Code, ouvrez le dossier dans VS Code,
allez dans **Source Control** et choisissez **Pull** dans le menu **...**. Fermez ensuite la fenêtre de Terminal de
l'agent et relancez-le. Si une mise à jour demande de nouveaux paquets, le fichier de lancement les installe tout seul.

## Compléments facultatifs

L'agent fonctionne sans eux. Ajoutez-les quand vous voulez.

### WAVE (payant, de WebAIM)

WAVE coûte une petite somme par page.

1. Obtenez une clé sur [wave.webaim.org/api](https://wave.webaim.org/api/).
2. Dans votre dossier **A11y_Agent**, faites un clic droit sur **a11y_agent.env** et choisissez **Ouvrir avec > TextEdit**.
   (Le fichier apparaît après le premier lancement de l'agent.)
3. Après `WAVE_API_KEY=`, collez votre clé sans espace. Enregistrez et fermez le fichier.

Gardez ce fichier privé. C'est votre clé, et le dossier est réglé pour qu'il ne soit jamais envoyé sur GitHub.

### Lighthouse (gratuit, de Google)

Lighthouse fonctionne dans votre propre Google Chrome, et c'est le seul complément qui demande une commande.

1. Installez [Google Chrome](https://www.google.com/chrome/) si vous ne l'avez pas.
2. Allez sur [nodejs.org](https://nodejs.org/), puis téléchargez et installez la version marquée **LTS**.
3. Appuyez sur **Commande + Espace**, tapez **Terminal** et appuyez sur **Retour**. Collez ceci et appuyez sur **Retour** :

   ```bash
   npm install -g lighthouse
   ```

### Vérification des PDF (gratuite, avec veraPDF)

veraPDF a besoin de Java.

1. Allez sur [adoptium.net](https://adoptium.net/), puis téléchargez et installez la dernière version **LTS**
   (elle peut s'appeler Temurin). Choisissez l'installateur adapté à votre Mac (puce Apple ou Intel).
2. Allez sur [verapdf.org/software](https://verapdf.org/software/) et téléchargez l'installateur de la dernière
   version. Ouvrez le fichier ZIP téléchargé.
3. Dans le dossier qui s'ouvre, double-cliquez sur **verapdf-install**. Si votre Mac le bloque, ouvrez
   **Réglages Système**, allez dans **Confidentialité et sécurité**, puis choisissez **Ouvrir quand même**.
4. Quand l'installateur demande quels éléments installer, gardez **veraPDF Greenfield**. Gardez le dossier
   d'installation proposé (**verapdf** dans votre dossier de départ) pour que l'agent le trouve tout seul.

Après avoir ajouté un complément, fermez la fenêtre de Terminal de l'agent et relancez-le. Il indique ce qui est prêt.

## Bon à savoir

- **Les outils automatiques ne trouvent qu'une partie des problèmes.** Un résultat sans erreur ne veut pas
  dire qu'un site est entièrement accessible. Les menus, fenêtres, formulaires et paiements doivent encore
  être testés à la main, au clavier et avec un lecteur d'écran.
- **Ne vérifiez que des sites qui vous appartiennent ou que vous avez le droit de tester.** L'audit d'un site
  entier visite beaucoup de pages.
- **WAVE est payant à la page.** Pour un site entier, **Une page de chaque type** limite le coût.
  L'agent vous prévient si un audit risque d'utiliser plus de crédits WAVE que vous n'en avez.
- **Les résultats complets sont enregistrés** dans un dossier `.a11y_agent/runs` de votre dossier personnel.
  La page indique l'emplacement exact après l'audit d'un site entier.

## En cas de problème

| Ce que vous voyez | Que faire |
|---|---|
| « A11y Agent needs Python 3.11 or newer » | Faites l'étape 1, puis double-cliquez de nouveau sur le fichier de lancement. |
| « Setup stopped before this step finished » | En général, une coupure d'Internet. Double-cliquez de nouveau sur le fichier de lancement ; il reprend où il s'était arrêté. |
| « Impossible de joindre le serveur d'audit » | La fenêtre de Terminal de l'agent a été fermée. Double-cliquez de nouveau sur **Start A11y Agent.command**. |
| Double-cliquer sur le fichier de lancement ne fait rien | Appuyez sur **Commande + Espace**, tapez **Terminal**, appuyez sur **Retour**, puis tapez `chmod +x ` (avec une espace à la fin), faites glisser **Start A11y Agent.command** dans la fenêtre et appuyez sur **Retour**. Réessayez. |
| « WAVE_API_KEY is not configured » | Ajoutez votre clé (voir **WAVE** ci-dessus), ou décochez **WAVE API**. |
| « Lighthouse CLI not found » | Installez Lighthouse (ci-dessus), ou décochez **Lighthouse**. |
| « EACCES: permission denied » en installant Lighthouse | Collez plutôt `sudo npm install -g lighthouse`, appuyez sur **Retour** et tapez le mot de passe de votre Mac (rien ne s'affiche pendant la saisie). |
| Une erreur Lighthouse à propos de Chrome (« No Chrome installations found ») | Installez [Google Chrome](https://www.google.com/chrome/), puis réessayez. |
| « veraPDF not found » | Installez la vérification des PDF (ci-dessus). Si vous avez installé veraPDF ailleurs, ajoutez une ligne comme `VERAPDF_PATH=/Applications/verapdf/verapdf` dans **a11y_agent.env**. |
