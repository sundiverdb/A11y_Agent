# Bien démarrer avec A11y Agent sur un PC Windows

[English](Getting%20started%20for%20PC.md) | **Français**

A11y Agent vérifie l'accessibilité des pages web et des PDF. Vous saisissez une adresse, choisissez quelques
options, et il vous montre ce qu'il a trouvé. Tout se passe sur votre propre ordinateur.

**Vous n'avez pas besoin de Claude** pour l'utiliser ainsi. (Claude peut aussi lancer l'agent pour vous, mais
cette installation s'adresse aux utilisateurs techniques. Voir le [README](README.fr.md).)

Ce guide est pour Windows 10 et 11. Sur Mac, suivez [Bien démarrer sur Mac](Getting%20started%20for%20Mac.fr.md).
L'installation prend environ 10 minutes, et **vous n'avez aucune commande à taper**.

## Avant de commencer : ce qu'il faut installer

Voici tout dans une seule liste, pour que vous puissiez le préparer d'avance. Seul Python est obligatoire. L'agent
installe lui-même le reste de ce dont il a besoin (dont le navigateur qu'utilise axe) au premier lancement.

| Quoi | Sert à | Où le trouver |
|---|---|---|
| **Python** 3.11 ou plus récent | L'agent lui-même (obligatoire) | [python.org/downloads](https://www.python.org/downloads/) (étape 1 : cochez **Add python.exe to PATH**) |
| **Clé API WAVE** | Résultats WAVE (facultatif, payant) | [wave.webaim.org/api](https://wave.webaim.org/api/) |
| **Google Chrome** | Résultats Lighthouse (facultatif) | [google.com/chrome](https://www.google.com/chrome/) |
| **Node.js** (version LTS) | Résultats Lighthouse (facultatif) | [nodejs.org](https://nodejs.org/) |
| **Java** (Temurin, version LTS) | Vérification des PDF (facultatif) | [adoptium.net](https://adoptium.net/) |
| **veraPDF** (Greenfield) | Vérification des PDF (facultatif) | [verapdf.org/software](https://verapdf.org/software/) |

Il vous faut aussi un PC Windows 10 ou 11 connecté à Internet et le dossier A11y Agent (étape 2). Les éléments
facultatifs sont expliqués dans [Compléments facultatifs](#compléments-facultatifs) ; vous pouvez les ajouter
quand vous voulez.

Sur un ordinateur professionnel, votre entreprise peut bloquer l'installation de logiciels. Si un installateur ne
se lance pas, demandez à votre service informatique.

## Étape 1 : installer Python

1. Allez sur [python.org/downloads](https://www.python.org/downloads/) et cliquez sur le bouton jaune **Download Python**.
2. Ouvrez le fichier téléchargé.
3. **Important :** sur le premier écran, cochez la case en bas qui dit **Add python.exe to PATH**.
   C'est l'étape la plus souvent oubliée, et rien ne fonctionne sans elle.
4. Cliquez sur **Install Now** et attendez le message **Setup was successful**. Puis cliquez sur **Close**.

Il vous faut Python 3.11 ou plus récent. Le bouton de téléchargement propose toujours la dernière version.

## Étape 2 : récupérer le dossier A11y Agent

1. Enregistrez le fichier **A11y_Agent.zip** qu'on vous a envoyé. Ou allez sur
   [github.com/sundiverdb/A11y_Agent](https://github.com/sundiverdb/A11y_Agent), cliquez sur le bouton vert
   **Code**, puis sur **Download ZIP**. Pas besoin de compte GitHub.
2. Ouvrez votre dossier **Téléchargements**, faites un clic droit sur le fichier ZIP et choisissez
   **Extraire tout**, puis **Extraire**.
3. Si le nouveau dossier porte un autre nom (comme `A11y_Agent-main`), renommez-le **A11y_Agent**.
4. Déplacez le dossier **A11y_Agent** dans votre dossier personnel : dans l'Explorateur de fichiers, cliquez dans
   la barre d'adresse, tapez **%USERPROFILE%**, appuyez sur **Entrée** et faites-y glisser le dossier.

Pourquoi votre dossier personnel ? Si OneDrive sauvegarde votre Bureau et vos Documents, il synchroniserait aussi
les milliers de petits fichiers installés par l'agent. C'est lent et peut causer des problèmes. Votre dossier
personnel n'est pas synchronisé.

## Étape 3 : lancer l'agent (il s'installe lui-même la première fois)

1. Dans le dossier **A11y_Agent**, double-cliquez sur **Start A11y Agent.bat**.
   Windows peut masquer la partie « .bat ». Si vous voyez deux fichiers **Start A11y Agent**, choisissez celui
   dont le type est **Fichier de commandes Windows**. (L'autre est pour Mac.)

La première fois, Windows peut afficher un cadre bleu **« Windows a protégé votre ordinateur »**. Dans ce cas,
cliquez sur **Informations complémentaires**, puis sur **Exécuter quand même**.

Une fenêtre noire s'ouvre. **La première fois, elle installe ce dont l'agent a besoin.** Cela prend quelques
minutes, et beaucoup de texte qui défile est normal. À la fin, elle indique quels compléments facultatifs sont
prêts, et l'agent s'ouvre dans votre navigateur.

**Gardez cette fenêtre noire ouverte** pendant que vous utilisez l'agent. Fermez-la quand vous avez fini.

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

Double-cliquez sur **Start A11y Agent.bat**. C'est tout.

**Récupérer les mises à jour :** téléchargez le nouveau ZIP et remplacez votre dossier, en gardant votre fichier
**a11y_agent.env** si vous y avez mis une clé WAVE. Relancez ensuite l'agent. Si une mise à jour demande de nouveaux
paquets, le fichier de lancement les installe tout seul.

## Compléments facultatifs

L'agent fonctionne sans eux. Ajoutez-les quand vous voulez.

### WAVE (payant, de WebAIM)

WAVE coûte une petite somme par page.

1. Obtenez une clé sur [wave.webaim.org/api](https://wave.webaim.org/api/).
2. Dans votre dossier **A11y_Agent**, faites un clic droit sur **a11y_agent.env** et choisissez
   **Ouvrir avec > Bloc-notes**. (Il faudra peut-être d'abord choisir **Choisir une autre application**. Le fichier
   apparaît après le premier lancement de l'agent.)
3. Après `WAVE_API_KEY=`, collez votre clé sans espace. Appuyez sur **Ctrl + S** pour enregistrer, puis fermez le Bloc-notes.

Gardez ce fichier privé. C'est votre clé, et le dossier est réglé pour qu'il ne soit jamais envoyé sur GitHub.

### Lighthouse (gratuit, de Google)

Lighthouse fonctionne dans votre propre Google Chrome, et c'est le seul complément qui demande une commande.

1. Installez [Google Chrome](https://www.google.com/chrome/) si vous ne l'avez pas.
2. Allez sur [nodejs.org](https://nodejs.org/), téléchargez la version marquée **LTS** et installez-la avec les
   options par défaut.
3. Ouvrez le menu **Démarrer**, tapez **cmd** et appuyez sur **Entrée**. Collez ceci et appuyez sur **Entrée** :

   ```bat
   npm install -g lighthouse
   ```

### Vérification des PDF (gratuite, avec veraPDF)

veraPDF a besoin de Java.

1. Allez sur [adoptium.net](https://adoptium.net/), puis téléchargez et installez la dernière version **LTS**
   (elle peut s'appeler Temurin). Dans l'installateur, activez **Set JAVA_HOME variable** et **Add to PATH** si
   vous les voyez.
2. Allez sur [verapdf.org/software](https://verapdf.org/software/) et téléchargez l'installateur de la dernière
   version. Faites un clic droit sur le fichier ZIP téléchargé, choisissez **Extraire tout**, puis ouvrez le
   dossier extrait.
3. Double-cliquez sur **verapdf-install.bat**. Si Windows affiche « Windows a protégé votre ordinateur »,
   choisissez **Informations complémentaires**, puis **Exécuter quand même**.
4. Quand l'installateur demande quels éléments installer, gardez **veraPDF Greenfield**. Gardez le dossier
   d'installation proposé (**verapdf** dans votre dossier personnel) pour que l'agent le trouve tout seul.

Sous Windows, l'application gratuite [PAC](https://pac.pdf-accessibility.org/) est aussi utile pour vérifier des
PDF à la main.

Après avoir ajouté un complément, fermez la fenêtre noire de l'agent et relancez-le. Il indique ce qui est prêt.

## Bon à savoir

- **Les outils automatiques ne trouvent qu'une partie des problèmes.** Un résultat sans erreur ne veut pas
  dire qu'un site est entièrement accessible. Les menus, fenêtres, formulaires et paiements doivent encore
  être testés à la main, au clavier et avec un lecteur d'écran.
- **Ne vérifiez que des sites qui vous appartiennent ou que vous avez le droit de tester.** L'audit d'un site
  entier visite beaucoup de pages.
- **WAVE est payant à la page.** Pour un site entier, **Une page de chaque type** limite le coût.
  L'agent vous prévient si un audit risque d'utiliser plus de crédits WAVE que vous n'en avez.
- **Les résultats complets sont enregistrés** dans un dossier `.a11y_agent\runs` de votre dossier personnel
  (par exemple `C:\Users\VotreNom\.a11y_agent\runs`). La page indique l'emplacement exact après l'audit d'un
  site entier.

## En cas de problème

| Ce que vous voyez | Que faire |
|---|---|
| « A11y Agent needs Python 3.11 or newer » | Faites l'étape 1 en cochant bien **Add python.exe to PATH**, puis double-cliquez de nouveau sur le fichier de lancement. |
| « Setup stopped before this step finished » | En général, une coupure d'Internet. Double-cliquez de nouveau sur le fichier de lancement ; il reprend où il s'était arrêté. |
| « Impossible de joindre le serveur d'audit » | La fenêtre noire de l'agent a été fermée. Double-cliquez de nouveau sur **Start A11y Agent.bat**. |
| « WAVE_API_KEY is not configured » | Ajoutez votre clé (voir **WAVE** ci-dessus), ou décochez **WAVE API**. |
| « Lighthouse CLI not found » | Installez Lighthouse (ci-dessus), ou décochez **Lighthouse**. |
| « 'npm' n'est pas reconnu… » | Node.js n'est pas installé, ou l'invite de commandes a été ouverte avant de l'installer. Installez Node.js, puis ouvrez une nouvelle invite de commandes. |
| Une erreur Lighthouse à propos de Chrome (« No Chrome installations found ») | Installez [Google Chrome](https://www.google.com/chrome/), puis réessayez. |
| « veraPDF not found » | Installez la vérification des PDF (ci-dessus). Si vous avez installé veraPDF ailleurs, ajoutez une ligne comme `VERAPDF_PATH=C:\veraPDF\verapdf.bat` dans **a11y_agent.env**. |
| L'installateur ou le fichier de lancement est bloqué par votre entreprise | Demandez à votre service informatique. Certains ordinateurs professionnels n'autorisent que des logiciels approuvés. |
