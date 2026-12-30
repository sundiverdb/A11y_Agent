# A11y Agent

[English](README.md) | **Français**

Vous débutez ? Suivez le guide pas à pas pour [Mac](Getting%20started%20for%20Mac.fr.md) ou [PC Windows](Getting%20started%20for%20PC.fr.md). Vous n'avez pas besoin de Claude pour utiliser l'agent dans votre navigateur.

A11y Agent audite des pages web avec axe-core, WAVE et Lighthouse, et des PDF avec veraPDF. Il s'utilise depuis une interface dans le navigateur (`a11yagent.html`) ou comme serveur MCP pour Claude et d'autres clients MCP. La page du navigateur existe en français et en anglais (bouton **Français** / **English** en haut de la page). Les résultats bruts des outils et les rapports restent en anglais.

Les outils automatiques ne détectent qu'une partie des problèmes WCAG. Un résultat sans erreur ne prouve pas la conformité, et ces outils ne testent pas les menus, les boîtes de dialogue ni les tunnels de commande.

## Installer le serveur MCP

Nécessite Python 3.11 ou une version plus récente.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium
cp .env.example a11y_agent.env   # puis ajoutez votre clé WAVE
```

Lighthouse est facultatif : `npm install -g lighthouse`.

Asqatasun est facultatif. Il lance des audits RGAA sur un serveur [Asqatasun](https://asqatasun.org/) auto-hébergé. Renseignez `ASQATASUN_URL`, `ASQATASUN_USER` et `ASQATASUN_PASSWORD` dans `a11y_agent.env` (voir `.env.example`), puis cochez **RGAA (Asqatasun)** sur la page du navigateur, ou ajoutez `asqatasun` aux outils dans Claude. Le serveur charge lui-même la page : il doit donc pouvoir l'atteindre. Chaque page prend une minute ou plus, donc il est échantillonné par gabarit, comme WAVE et Lighthouse. Chaque test en échec est accompagné de son intitulé officiel du RGAA et d'un lien vers le test sur le [site officiel du RGAA](https://accessibilite.numerique.gouv.fr/methode/criteres-et-tests/). Ce site ne présente que la version en vigueur, la 4.1.2 : un audit RGAA 4.0 affiche donc l'intitulé de la version 4.0, mais renvoie au test correspondant de la version 4.1.2.

La vérification des PDF est facultative : installez Java et [veraPDF](https://verapdf.org/software/) (Greenfield). L'agent cherche
`VERAPDF_PATH` (variable d'environnement ou `a11y_agent.env`), puis `verapdf` dans le PATH, puis `~/verapdf/verapdf`
(`verapdf.bat` sous Windows). Sans veraPDF, les PDF ne sont pas vérifiés et un message l'indique.

Ajoutez ce bloc aux réglages de votre client MCP. Dans l'application de bureau Claude, ce fichier s'appelle `claude_desktop_config.json`. Utilisez des chemins absolus, puis redémarrez l'application.

```json
{
  "mcpServers": {
    "a11y-agent": {
      "command": "/absolute/path/to/A11y_Agent/.venv/bin/python",
      "args": ["/absolute/path/to/A11y_Agent/mcp_server.py"]
    }
  }
}
```

## Outils

| Outil | Ce qu'il fait |
|---|---|
| `audit_url` | Audite une page ; axe liste aussi les PDF liés depuis la page |
| `check_pdf` | Vérifie un PDF (adresse web ou fichier local) selon PDF/UA-1 avec veraPDF |
| `start_batch_audit` | Lance un audit en arrière-plan à partir d'une liste d'URL ou d'un `sitemap_url` ; avec `check_pdfs` (activé par défaut), vérifie aussi les PDF liés depuis les pages |
| `get_batch_status` | Affiche l'avancement |
| `get_batch_report` | Résume les résultats et écrit `pages.csv`, `issues.csv` et, si des PDF ont été vérifiés, `documents.csv` |
| `make_site_report` | Écrit `rapport-site.pdf` (ou `site-report.pdf` en anglais) dans le dossier de l'audit : un résumé, un constat par problème avec ses pages, du code et une capture d'écran, puis les Easy Checks du W3C |
| `stop_batch_audit` | S'arrête après la page en cours |
| `resume_batch_audit` | Reprend un audit en sautant les pages déjà enregistrées |
| `list_batch_audits` | Liste les audits enregistrés |
| `check_wave_credits` | Affiche le solde de crédits WAVE enregistré lors de la dernière requête WAVE (gratuit) ; avec `live=True`, une petite requête WAVE payante le met à jour |
| `list_access_topics` | Liste les thèmes (access topics) de l'Accessibility Considerations Toolkit de Microsoft |
| `get_access_consideration` | Renvoie la liste de contrôle d'un thème, ses modèles de technologies d'assistance et ses stratégies de test, avec les garde-fous obligatoires |
| `get_evaluation_guide` | Renvoie un document de méthodologie ou d'heuristiques, comme l'échelle de gravité |
| `get_wcag_criterion` | Renvoie le texte d'un critère de succès des WCAG 2.2, pour annoter les résultats |

Les résultats sont enregistrés dans `~/.a11y_agent/runs/<run_id>/`. Importez les fichiers CSV dans Google Sheets ou Excel. Pour parcourir un audit de site, utilisez **Ouvrir le rapport (PDF)** dans la page de l'agent (ou demandez à Claude de lancer `make_site_report`). Le PDF présente un constat par problème, avec les pages concernées, un exemple de code et une capture d'écran de la première page où il apparaît. Les Easy Checks du W3C sont appliqués à une page de chaque type (5 au maximum). Les captures sont conservées dans le dossier `evidence` de l'audit.

## Accessibility Considerations Toolkit

Les quatre outils du toolkit couvrent ce qu'axe, WAVE et Lighthouse ne savent pas vérifier : les tests au clavier, au lecteur d'écran, au zoom et à la commande vocale, ainsi que les tests cognitifs, classés selon la norme EN 301 549. Ils lisent une copie figée du
[toolkit de Microsoft](https://github.com/microsoft/Microsoft-Accessibility/tree/main/Accessibility-Considerations-Toolkit)
dans `vendor/ms-act/`. Ils fonctionnent donc hors ligne et ne changent pas tant que vous ne mettez pas cette copie à jour.
Consultez `vendor/ms-act/VENDORED.md` pour le commit utilisé, les licences et la procédure de mise à jour.

## Easy Checks du W3C

L'audit d'une page lance aussi les neuf bookmarklets des
[Easy Checks – A First Review of Web Accessibility](https://www.w3.org/WAI/test-evaluate/easy-checks/) de la WAI du W3C
(titre de la page, langue, titres, textes de remplacement, contraste, focus clavier, lien d'évitement,
étiquettes de formulaire, champs obligatoires). Chacun s'exécute sans modification sur un nouveau
chargement de la page, et le rapport montre une capture d'écran de chaque résultat, à examiner par une personne.

**Crédits :** les Easy Checks sont de la Web Accessibility Initiative (WAI) du W3C, sous la direction de
Kevin White et Shawn Lawton Henry. Les bookmarklets ont été adaptés par Kevin White (W3C) à partir de
travaux de Paul Adam, Hinderling Volkart, Ian Lloyd et Jim Thatcher. Copyright © World Wide Web Consortium (W3C®),
utilisé avec attribution. Le rapport les cite partout où les vérifications apparaissent. Consultez
`vendor/w3c-easy-checks/VENDORED.md` pour les remerciements complets, le commit source et les conditions.

## Utiliser la page dans le navigateur

1. Double-cliquez sur `Start A11y Agent.command` dans le Finder. La première fois, il lance `setup_agent.py`
   (crée `.venv`, installe `requirements.txt` et le Chromium de Playwright, et réinstalle quand `requirements.txt`
   change). Il démarre le serveur local et ouvre `a11yagent.html`. Fermez sa fenêtre Terminal pour arrêter le serveur. (Vous pouvez aussi lancer
   `.venv/bin/python audit_server.py` et ouvrir la page vous-même.)
2. Choisissez **Français** en haut de la page. Ce choix est mémorisé, et la page s'ouvre en français si votre
   navigateur est réglé en français.
3. Choisissez **Une page** et saisissez l'adresse d'une page, **Un site entier** et saisissez son plan du site
   (souvent `/sitemap.xml` ; WordPress utilise `/wp-sitemap.xml`, ou `/sitemap_index.xml` avec Yoast SEO),
   ou **Un PDF** et saisissez l'adresse d'un PDF ou choisissez un fichier PDF sur votre ordinateur. Après l'audit d'une page, les PDF liés depuis cette page sont
   listés avec un bouton **Vérifier ce PDF**.
4. Pour un site entier, choisissez où WAVE et Lighthouse s'exécutent. **Une page de chaque type** limite la
   consommation de crédits WAVE ; axe vérifie quand même chaque page.

Les audits de site utilisent le même moteur que les outils d'audit par lots du serveur MCP. Les résultats sont enregistrés
dans `~/.a11y_agent/runs/`, la page affiche l'avancement et un résumé, et **Arrêter l'audit** met fin à
l'audit après la page en cours.

## Partager l'agent avec des personnes de confiance

Un seul Mac peut faire fonctionner l'agent pour plusieurs personnes, qui l'ouvrent dans un navigateur via
[Tailscale](https://tailscale.com/) avec un certificat HTTPS gratuit. Seules les personnes de votre liste y ont accès,
chacune ne voit que ses propres résultats, WAVE est désactivé sauf si vous l'autorisez, et les adresses de réseaux
privés sont refusées. Les étapes sont dans [Partager l'agent](Sharing%20the%20agent.fr.md).

## Fonctionnement des audits par lots

- **Rythme :** une page à la fois, avec un délai de 2 secondes par défaut.
- **Crédits WAVE :** WAVE et Lighthouse s'exécutent sur la première page de chaque gabarit. Réglez `sampled_tools_per_template` sur 0 pour les lancer sur chaque page. Le résultat du lancement indique le nombre de requêtes prévu.
- **Blocages :** une page qui renvoie 403, 429 ou 503 est retentée une fois après 60 secondes. Cinq pages bloquées d'affilée mettent l'audit en pause.
- **PDF :** une fois les pages terminées, jusqu'à 50 PDF liés depuis ces pages (ou listés dans le plan du site) sont
  vérifiés avec veraPDF, un à la fois. `documents.csv` contient une ligne par PDF. veraPDF ne couvre que la partie
  de PDF/UA vérifiable par une machine ; les numéros WCAG sont approximatifs, et l'ordre de lecture, la qualité
  des textes de remplacement et les tableaux demandent un contrôle manuel.
- **Regroupement :** `issues.csv` liste chaque règle une seule fois, avec le nombre de pages touchées et les gabarits concernés. Les noms de gabarits sont déduits des chemins d'URL.

## Tests

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest tests/
```

## Licence

A11y Agent est publié sous [licence MIT](LICENSE) (texte en anglais). Chacun peut le forker, l'utiliser et l'adapter,
y compris dans un cadre commercial, à condition de conserver la mention de copyright et la licence avec le code.

Le Microsoft Accessibility Considerations Toolkit inclus dans `vendor/ms-act/` garde sa propre licence :
MIT de Microsoft, plus les conditions de la licence de document du W3C pour les contenus WCAG et d'accessibilité
cognitive qu'il adapte. Consultez `vendor/ms-act/VENDORED.md` pour plus de détails.

Les bookmarklets Easy Checks du W3C WAI dans `vendor/w3c-easy-checks/` sont des documents du W3C, utilisés
sans modification et avec attribution selon les conditions du W3C. Consultez `vendor/w3c-easy-checks/VENDORED.md`.
